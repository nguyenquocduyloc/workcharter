"""orchestrate-work runs installed alone: its files, its two tool copies and its fail-closed rules."""

import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from _text_oracles import assert_affirmative_match, flat, markdown_clauses
from test_template import generate

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "template"
TOOLS = TEMPLATE / "tools"
SKILL = TEMPLATE / "agents/skills/orchestrate-work"
FIXTURE = ROOT / "tests/fixtures/orchestrate-authority-clauses.txt"
COPIES = ("review_tier.py", "reviewed_files.py")
FILES = {
    "SKILL.md", "assets/builder-brief.md", "assets/reviewer-brief.md", "assets/sensitive-paths.txt", "assets/tier-0-finish.md",
    "references/briefs.md", "references/components/advisor-model-capability.md",
    "references/components/control-levels.md", "references/persons-word.md",
    "references/components/dependent-prs-chain.md", "references/components/dependent-prs-stack.md",
    "references/components/look-it-up.md", "references/components/merge-over-a-block.md", "references/components/quality-levels.md",
    "references/components/what-lifts-a-block.md", "references/findings.md", "references/finish-review.md", "references/fix-loop.md", "references/merge.md",
    "references/places/folder.md", "references/places/git.md", "references/places/github.md", "references/request-review.md",
    "references/review-tiers.md", "references/reviewer-strength.md", "references/split-work.md", "references/standalone.md",
    "references/tier-0.md", "references/tier-by-hand.md", "scripts/review_tier.py",
    "scripts/reviewed_files.py"}
# The reviewed default list, header included. A change to it needs a new review and a new digest.
DEFAULT_LIST_SHA256 = "c827c803cd403b9b03a69933e912dfce14831c91511c95d3b5aa4bb42185bc23"

sys.path.insert(0, str(TOOLS))
# The template ships as it is on disk: importing its tools must leave no bytecode there.
BYTECODE, sys.dont_write_bytecode = sys.dont_write_bytecode, True
import _lib  # noqa: E402
import check  # noqa: E402
import review_tier  # noqa: E402
import sync_components  # noqa: E402
sys.dont_write_bytecode = BYTECODE
# The skill lines with the words posting_line_changes looks for. Review all of them before changing the fixture.
POSTING_LINES = ROOT / "tests/fixtures/orchestrate-posting-lines.txt"


def run(*command, cwd, status=0):
    result = subprocess.run([str(part) for part in command], cwd=cwd, capture_output=True, text=True, timeout=60)
    assert result.returncode == status, result.stdout + result.stderr
    return result


def install_alone(tmp_path, target="agents", select=("--skill", "orchestrate-work")):
    project = tmp_path / "empty"
    project.mkdir()
    run("git", "init", "-q", cwd=project)
    result = run(sys.executable, "-B", TOOLS / "install_skills.py", "--root", TEMPLATE, "--target", target,
                 *select, "--project", project, cwd=project)
    assert not result.stderr, result.stderr
    return project, project / f".{target}/skills/orchestrate-work"


def path_findings(root, folder):
    report = check.Report()
    check.check_skill_paths(root, folder, check.skill_sources(root, folder), report)
    return [f"{item.where} {item.code} {item.msg}" for item in report.items]


@pytest.fixture(scope="module")
def pristine(tmp_path_factory):
    return generate(tmp_path_factory.mktemp("orchestrate") / "project", profile="lean")


def test_installed_alone_it_has_the_placeholder_paths_routine_reads_and_link_targets(tmp_path):
    project, folder = install_alone(tmp_path)
    named = set()
    for source in folder.rglob("*.md"):
        text = source.read_text(encoding="utf-8")
        named.update(folder / name for name in re.findall(r"Normal-path read: `([^`]+)`", text))
        named.update(folder / name for name in re.findall(r"<orchestrate-work>/([\w./-]+\.\w+)", text))
        for link in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", text):
            if "://" not in link:
                target = (source.parent / link).resolve()
                assert target.is_relative_to(folder.resolve()) and target.is_file(), (source, link)
    named.update(folder / name for name in (
        "assets/builder-brief.md", "assets/reviewer-brief.md", "assets/sensitive-paths.txt",
        "references/standalone.md", "scripts/review_tier.py", "scripts/reviewed_files.py"))
    assert len(named) >= 8
    assert not [path for path in named if not path.is_file()]
    assert "requires" not in _lib.read_skill_fm(folder / "SKILL.md").get("metadata", {})
    assert path_findings(project, folder) == []


def files(folder):
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*")
            if path.is_file() and "__pycache__" not in path.parts}


@pytest.mark.parametrize("select", (("--skill", "orchestrate-work"), ("--all",)), ids=("skill", "all"))
@pytest.mark.parametrize("target", ("agents", "claude", "opencode"))
def test_installed_it_is_exactly_the_reviewed_folder_with_the_project_tools(tmp_path, target, select):
    _, folder = install_alone(tmp_path, target, select)
    installed, expected = files(folder), files(SKILL)
    assert set(expected) == FILES
    # The installer writes the user-invoked flag for two targets, each in its own form; opencode gets a plain copy.
    if target == "agents":
        assert installed.pop("agents/openai.yaml")
    if target == "claude":
        expected["SKILL.md"] = _lib.claude_skill_text(expected["SKILL.md"].decode("utf-8")).encode("utf-8")
    assert installed == expected
    for name in COPIES:
        assert installed[f"scripts/{name}"] == (TOOLS / name).read_bytes(), name


def test_path_findings_are_empty_where_the_outside_files_exist(pristine):
    folder = pristine / "agents/skills/orchestrate-work"
    assert path_findings(pristine, folder) == []


def test_installed_scripts_run_isolated_from_an_empty_folder(tmp_path):
    _, folder = install_alone(tmp_path)
    nowhere = tmp_path / "nowhere"
    nowhere.mkdir()
    for name in COPIES:
        result = run(sys.executable, "-I", "-B", folder / "scripts" / name, "--help", cwd=nowhere)
        assert "usage:" in result.stdout
    assert list(nowhere.iterdir()) == []


@pytest.mark.parametrize("name", COPIES)
def test_tool_sources_and_copies_keep_the_library_version_number_message_and_exit_code(name):
    for path in (TOOLS / name, SKILL / "scripts" / name):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"(?m)^\s*(?:import|from) _lib\b", text), path
        found = re.findall(r"(?m)^MIN_PYTHON = \((\d+), (\d+)\)$", text)
        assert [tuple(map(int, pair)) for pair in found] == [_lib.MIN_PYTHON], path
        for older in ((3, 9, 0), (3, 12, 0)):
            program = (f"import runpy, sys; sys.version_info = {older}; "
                       f"runpy.run_path({str(path)!r}, run_name='probe')")
            result = run(sys.executable, "-I", "-B", "-c", program, cwd=path.parent, status=2)
            assert f"error: these tools need Python {_lib.MIN_PYTHON[0]}.{_lib.MIN_PYTHON[1]} or newer" in result.stderr


def commit(repo, message):
    run("git", "add", "-A", cwd=repo)
    run("git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
        "commit", "-q", "--allow-empty", "-m", message, cwd=repo)
    return run("git", "rev-parse", "HEAD", cwd=repo).stdout.strip()


def test_the_copies_give_the_same_tier_and_manifest_as_the_project_tools(tmp_path):
    repo, folder = install_alone(tmp_path)
    (repo / "old.py").write_text("a = 1\n" * 4, encoding="utf-8")
    base = commit(repo, "base")
    (repo / "old.py").rename(repo / "new.md")
    (repo / "agents").mkdir()
    (repo / "agents/rule.md").write_text("rule\n" * 60, encoding="utf-8")
    head = commit(repo, "change")
    sensitive = folder / "assets/sensitive-paths.txt"
    results, manifests = [], []
    for tools in (TOOLS, folder / "scripts"):
        results.append(json.loads(run(
            sys.executable, "-I", "-B", tools / "review_tier.py", "--base", base, "--head", head,
            "--sensitive", sensitive, "--json", cwd=repo).stdout))
        parent = tmp_path / f"manifest-{len(manifests)}"
        parent.mkdir()
        output = run(sys.executable, "-I", "-B", tools / "reviewed_files.py", "manifest", "--base", base,
                     "--head", head, "--pr", "1", "--directory", parent, cwd=repo).stdout.strip()
        written = [path for path in parent.rglob("*") if path.is_file()]
        assert len(written) == 1 and str(written[0].name) in output
        manifests.append((written[0].name, written[0].read_bytes()))
    assert results[0] == results[1]
    assert results[0]["tier"] == 2
    assert manifests[0] == manifests[1]


def test_default_sensitive_list_covers_every_shipped_pattern():
    def patterns(path):
        return set(review_tier.parse_patterns(path.read_text(encoding="utf-8")))

    own = patterns(SKILL / "assets/sensitive-paths.txt")
    shipped = patterns(TEMPLATE / "agents/sensitive-paths.txt")
    assert shipped and not shipped - own, shipped - own
    assert {".agents/", ".codex/", ".opencode/"} <= own
    # Kinds that other forges, package managers and agents use.
    assert {".gitlab-ci.yml", ".circleci/", "Jenkinsfile", "azure-pipelines.yml", "Gemfile", "pom.xml",
            "composer.json", "setup.py", "GEMINI.md", "CODEOWNERS"} <= own
    # Nested manifest, pipeline and agent files count as well.
    assert {"**/AGENTS.md", "**/CLAUDE.md", "**/GEMINI.md", "**/CODEOWNERS", "**/Jenkinsfile",
            "**/package.json", "**/pyproject.toml", "**/Gemfile", "**/pom.xml", "**/setup.py", "**/composer.json"} <= own


def test_the_default_sensitive_list_is_the_reviewed_one():
    data = (SKILL / "assets/sensitive-paths.txt").read_bytes()
    assert hashlib.sha256(data).hexdigest() == DEFAULT_LIST_SHA256


def test_the_synced_tools_are_exactly_these_two():
    assert sync_components.TOOL_SKILL == "orchestrate-work"
    assert sync_components.TOOL_COPIES == {f"tools/{name}": f"scripts/{name}" for name in COPIES}


def sync_root(root, manifest="{}", skill=True):
    (root / "agents/components").mkdir(parents=True)
    (root / "agents/components/manifest.json").write_text(manifest, encoding="utf-8")
    if skill:
        folder = root / "agents/skills/orchestrate-work"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text("x\n", encoding="utf-8")
    return root


def test_a_missing_tool_source_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="expected a regular tool file"):
        sync_components.pending_copies(sync_root(tmp_path))


def test_without_the_skill_folder_and_manifest_entry_no_tool_copy_is_needed(tmp_path):
    assert sync_components.pending_copies(sync_root(tmp_path, skill=False)) == []


@pytest.mark.parametrize("name", (
    "tools/x.py", "scripts/x.sh", "scripts/X.py", "assets/x.py", "x.py", "../x.md", "scripts/../x.py",
    "references/x.md", "scripts/a/x.py", "x_y.md", "scripts/x_y.py", "assets/x.txt", "tools/review_tier.py"))
def test_the_manifest_rejects_these_names(tmp_path, name):
    with pytest.raises(ValueError, match="invalid component filename"):
        sync_components.pending_copies(sync_root(tmp_path, json.dumps({name: ["orchestrate-work"]})))


def test_the_manifest_rejects_every_lean_project_file_in_a_folder_other_than_assets_and_scripts(pristine, tmp_path):
    root = sync_root(tmp_path)
    # A top-level file, or one in assets/ or scripts/, may have the shape of a component name: the list above tries those.
    paths = sorted(path for path in files(pristine) if "/" in path and path.split("/")[0] not in ("assets", "scripts"))
    assert set(sync_components.TOOL_COPIES) < set(paths)
    for path in paths:
        (root / "agents/components/manifest.json").write_text(json.dumps({path: ["orchestrate-work"]}), encoding="utf-8")
        with pytest.raises(ValueError, match="invalid component filename"):
            sync_components.pending_copies(root)


def test_the_skill_stays_a_consumer_of_the_capability_definitions():
    manifest = json.loads((TEMPLATE / "agents/components/manifest.json").read_text(encoding="utf-8"))
    assert "orchestrate-work" in manifest["advisor-model-capability.md"]


@pytest.mark.parametrize("name", COPIES)
@pytest.mark.parametrize("side", ("tools", "agents/skills/orchestrate-work/scripts"), ids=("source", "copy"))
@pytest.mark.parametrize("change", ("replaced", "cut", "added"))
def test_one_byte_replaced_cut_or_added_fails_check_and_names_the_copy(pristine, tmp_path, name, side, change):
    project = shutil.copytree(pristine, tmp_path / "project")
    path = project / side / name
    data = path.read_bytes()
    middle = len(data) // 2
    other = b"#" if data[middle:middle + 1] != b"#" else b" "
    # A middle byte replaced, the last byte cut, or one byte added at the end, on either side.
    path.write_bytes({"replaced": data[:middle] + other + data[middle + 1:],
                      "cut": data[:-1],
                      "added": data + b"\n"}[change])
    where = f"agents/skills/orchestrate-work/scripts/{name}"
    sync = run(sys.executable, "-B", "tools/sync_components.py", "--check", cwd=project, status=1)
    assert sync.stderr == f"{where}: differs from tools/{name}; run tools/sync_components.py\n"
    result = run(sys.executable, "-B", "tools/check.py", "--strict", "--json", cwd=project, status=1)
    drift = [(f["where"], f["level"]) for f in json.loads(result.stdout) if f["code"] == "component-drift"]
    assert drift == [(where, "error")]


@pytest.mark.parametrize("name", COPIES)
def test_an_absent_copy_is_named_and_restored_and_no_other_file_changes(pristine, tmp_path, name):
    project = shutil.copytree(pristine, tmp_path / "project")
    before = files(project)
    where = f"agents/skills/orchestrate-work/scripts/{name}"
    (project / where).unlink()
    sync = (sys.executable, "-B", "tools/sync_components.py")
    assert (run(*sync, "--check", cwd=project, status=1).stderr
            == f"{where}: differs from tools/{name}; run tools/sync_components.py\n")
    result = run(sys.executable, "-B", "tools/check.py", "--json", cwd=project, status=1)
    assert [f["where"] for f in json.loads(result.stdout) if f["code"] == "component-drift"] == [where]
    run(*sync, cwd=project)
    assert files(project) == before
    run(*sync, "--check", cwd=project)


# A link's target differs from the copy, so a sync that followed it would have something to write.
def link_source(project, name, outside):
    source = project / "tools" / name
    outside.write_bytes(source.read_bytes() + b"# outside\n")
    source.unlink()
    source.symlink_to(outside)


def link_tools_folder(project, name, outside):
    # The target stays inside the project: the tools take their root from the folder they really stand in.
    (project / "tools").rename(project / "moved-tools")
    (project / "tools").symlink_to("moved-tools", target_is_directory=True)
    with (project / "moved-tools" / name).open("ab") as handle:
        handle.write(b"# outside\n")


def folder_as_source(project, name, outside):
    (project / "tools" / name).unlink()
    (project / "tools" / name).mkdir()


def link_destination(project, name, outside):
    copy = project / "agents/skills/orchestrate-work/scripts" / name
    outside.write_bytes(copy.read_bytes() + b"# outside\n")
    copy.unlink()
    copy.symlink_to(outside)


def folder_as_destination(project, name, outside):
    copy = project / "agents/skills/orchestrate-work/scripts" / name
    copy.unlink()
    copy.mkdir()


# With tools/ itself a link, the refusal names the first tool, so one case covers both.
@pytest.mark.parametrize("name, damage, message", [
    pytest.param(name, damage, message.format(name=name), id=f"{damage.__name__}-{name}")
    for damage, message, names in (
        (link_source, "tools/{name} uses a symlink", COPIES),
        (link_tools_folder, "tools/{name} uses a symlink", COPIES[:1]),
        (folder_as_source, "tools/{name}: expected a regular tool file", COPIES),
        (link_destination, "agents/skills/orchestrate-work/scripts/{name} uses a symlink", COPIES),
        (folder_as_destination, "agents/skills/orchestrate-work/scripts/{name}: expected a regular file", COPIES))
    for name in names])
def test_a_tool_path_that_is_a_link_or_a_folder_is_refused_and_no_file_changes(
        pristine, tmp_path, name, damage, message):
    project = shutil.copytree(pristine, tmp_path / "project")
    scripts = project / "agents/skills/orchestrate-work/scripts"
    # The other tool has an edit waiting: a refusal must not write it either.
    other = next(tool for tool in COPIES if tool != name)
    with (project / "tools" / other).open("ab") as handle:
        handle.write(b"# edit\n")
    original = {tool: (scripts / tool).read_bytes() for tool in COPIES}
    source = (project / "tools" / name).read_bytes()
    outside = tmp_path / "outside.py"
    damage(project, name, outside)
    before = files(project), outside.read_bytes() if outside.exists() else None
    sync = (sys.executable, "-B", "tools/sync_components.py")
    for command in (sync, (*sync, "--check")):
        assert run(*command, cwd=project, status=1).stderr == f"{sync_components.MANIFEST}: {message}\n"
    result = run(sys.executable, "-B", "tools/check.py", "--strict", "--json", cwd=project, status=1)
    assert [(f["code"], f["level"], f["msg"]) for f in json.loads(result.stdout)
            if f["code"].startswith("component-")] == [("component-manifest", "error", message)]
    assert (files(project), outside.read_bytes() if outside.exists() else None) == before
    for tool in set(COPIES) - ({name} if damage in (link_destination, folder_as_destination) else set()):
        assert (scripts / tool).read_bytes() == original[tool], tool

    if damage is link_tools_folder:
        (project / "tools").unlink()
        (project / "moved-tools").rename(project / "tools")
    for path in (project / "tools" / name, scripts / name):
        if path.is_symlink():
            path.unlink()
        elif path.is_dir():
            path.rmdir()
    (project / "tools" / name).write_bytes(source)
    if not (scripts / name).exists():
        (scripts / name).write_bytes(original[name])
    run(*sync, cwd=project)
    run(*sync, "--check", cwd=project)


def test_only_the_synced_tools_are_left_out_of_the_path_warnings(pristine, tmp_path):
    project = shutil.copytree(pristine, tmp_path / "project")
    line = b"\n# Skips docs/dev/reference/commands.md, see `agents/roles/ROLE.md`.\n"
    for name in COPIES:
        with (project / "tools" / name).open("ab") as handle:
            handle.write(line)
    run(sys.executable, "-B", "tools/sync_components.py", cwd=project)
    run(sys.executable, "-B", "tools/sync_agents.py", cwd=project)
    run(sys.executable, "-B", "tools/check.py", "--strict", cwd=project)
    # From here each tool is its real text without the lines that could warn themselves (a slash or a backtick, the
    # interpreter line aside), and the line above.
    tier, manifest = tools = [b"".join(
        text for number, text in enumerate((TOOLS / name).read_bytes().splitlines(keepends=True))
        if number == 0 or not (b"/" in text or b"`" in text)) + line for name in COPIES]
    assert all(data.startswith(b"#!") for data in tools)
    skill = project / "agents/skills/orchestrate-work"
    copies = [skill / "scripts" / name for name in COPIES]
    for name, copy, data in zip(COPIES, copies, tools):
        (project / "tools" / name).write_bytes(data)
        copy.write_bytes(data)
    for path in skill.rglob("*"):
        if path.is_file() and path not in copies:
            path.write_bytes(path.read_bytes() + line)
    # In every folder of the skill and two new ones, with five endings: byte-equal copies of the tools under their own
    # and another name, and files with only the line under names next to theirs.
    (skill / "scripts/sub/deep").mkdir(parents=True)
    folders = [skill, *(path for path in skill.rglob("*") if path.is_dir())]
    for path, data in ((folder / (stem + suffix), data) for folder in folders for stem, data in (
            ("review_tier", tier), ("reviewed_files", manifest), ("review_notes", tier),
            ("review_tier2", line), ("reviewed_files_old", line), ("old_review_tier", line))
            for suffix in (".py", ".md", ".txt", ".sh", "")):
        if path not in copies:
            path.write_bytes(data)
    # The same files under names next to the skill's own, and the two tools in every other portable skill.
    for name in ("other-skill", "orchestrate-work-old", "old-orchestrate-work"):
        shutil.copytree(skill, skill.with_name(name))
    for other in skill.parent.iterdir():
        if other.is_dir() and "requires" not in _lib.read_skill_fm(other / "SKILL.md").get("metadata", {}):
            (other / "scripts").mkdir(exist_ok=True)
            for name, data in zip(COPIES, tools):
                (other / "scripts" / name).write_bytes(data)
    # A link to a left-out copy is not left out. A copy that differs from its tool still is.
    for folder in folders:
        (folder / "linked.py").symlink_to(copies[0])
    copies[1].write_bytes(manifest + line)
    expected = Counter()
    for path in skill.parent.rglob("*"):
        if path.is_file() and path not in copies and path.read_bytes().endswith(line):
            where = f"{path.relative_to(project).as_posix()}:{len(path.read_bytes().splitlines())}"
            expected.update((where, "warn", code) for code in ("skill-bare-path", "skill-outside-path"))
    # Wrong skill names and the changed copy fail the check too; only the two codes are compared.
    result = run(sys.executable, "-B", "tools/check.py", "--json", cwd=project, status=1)
    found = Counter((f["where"], f["level"], f["code"]) for f in json.loads(result.stdout)
                    if f["code"] in ("skill-bare-path", "skill-outside-path"))
    assert found == expected


def test_brief_templates_name_the_skill_files_by_placeholder():
    literal = "agents/skills/orchestrate-work"
    holders = {path.relative_to(SKILL).as_posix(): path.read_text(encoding="utf-8").count(literal)
               for path in SKILL.rglob("*.md")}
    # The one line that says what to fill in for the placeholder.
    assert {name: count for name, count in holders.items() if count} == {"references/briefs.md": 1}
    named = [name for path in (SKILL / "assets").glob("*.md")
             for name in re.findall(r"<orchestrate-work>/([\w./-]+\.\w+)", path.read_text(encoding="utf-8"))]
    assert named and not [name for name in named if not (SKILL / name).is_file()]
    # A skill path without the placeholder would not resolve from a filled brief.
    bare = [(path.name, found) for path in (SKILL / "assets").glob("*.md")
            for found in re.findall(r"(?<![\w/.>-])(?:references|assets|scripts)/[\w./-]*",
                                    path.read_text(encoding="utf-8"))]
    assert not bare, bare
    # A filled brief leaves this folder, so a relative link in a template would break.
    relative = [(path.name, link) for path in (SKILL / "assets").glob("*.md")
                for link in re.findall(r"\]\((?!https?://|#)([^)]*)\)", path.read_text(encoding="utf-8"))]
    assert not relative, relative


def pinned_blocks():
    return [tuple(block.split("\n")) for block in FIXTURE.read_text(encoding="utf-8").strip().split("\n\n")]


def folder_clauses(folder):
    return [markdown_clauses(path.read_text(encoding="utf-8")) for path in sorted(folder.rglob("*.md"))]


def occurrences(documents, block):
    return sum(clauses[start:start + len(block)] == block
               for clauses in documents for start in range(len(clauses) - len(block) + 1))


def test_every_clause_in_the_fixture_is_in_the_skill_folder():
    """Each block is one complete paragraph or list item, or a lead-in with its whole list. It is found
    by its text anywhere in the folder, so moving it keeps the pin and changing a word breaks it."""
    documents = folder_clauses(SKILL)
    expected = Counter(pinned_blocks())
    assert len(expected) > 100
    changed = [block for block, count in expected.items() if occurrences(documents, block) != count]
    assert not changed, "\n\n".join("\n".join(block) for block in changed)


def normal_path():
    declared = re.findall(r"^Normal-path read: `([^`]+)`$", (SKILL / "SKILL.md").read_text(encoding="utf-8"), re.M)
    return {"SKILL.md", *declared}


@pytest.mark.parametrize("name, rule", (
    ("SKILL.md", r"Without that file, merge nothing and hand back\."),
    ("SKILL.md", r"Without `grant-authority`, every exception that depends on it is off\."),
    ("SKILL.md", r"If a file that a step names is missing from those sources, hold at that step and report\."),
    ("SKILL.md", r"Never run or follow a copy of this skill's files from the checkout under review"),
    ("SKILL.md", r"If a gate is missing and the place file does not name it, finish the review and hand back\. A missing gate alone never widens what you may do\."),
    ("SKILL.md", r"Without that file, merge nothing and hand back\. Where nothing merges in this run, leave that file closed and hand back: where your place file says so,"),
    ("assets/builder-brief.md", r"With or without a charter, you never merge, never mark your own work done above Tier 0"),
    ("assets/builder-brief.md", r"Never commit to the default branch\."),
    ("assets/builder-brief.md", r"Never post `agent-review`, unless I send you a message that tells you to finish at Tier 0, or a line above allows that in advance\."),
))
def test_fail_closed_rules_are_on_the_normal_path(name, rule):
    assert name in normal_path()
    text = flat((SKILL / name).read_text(encoding="utf-8"))
    assert_affirmative_match(text, rule)


@pytest.mark.parametrize("step, name, rule", (
    (8, "references/merge.md", r"If the policy cannot be read there, post no status, merge nothing and hand back the verdict and head\."),
    (8, "references/merge.md", r"Under either policy, if neither the project's merge guard nor `merge-work` is available, merge nothing and hand back\."),
    (5, "references/request-review.md", r"Read that file from the source `SKILL\.md` step 3 names\. Without it, set no tier and start no review: hold and report"),
))
def test_fail_closed_rules_of_one_step_stand_in_the_file_that_step_names(step, name, rule):
    assert [f"`{name}`" in line for line in lines("SKILL.md") if line.startswith(f"{step}. ")] == [True]
    text = flat((SKILL / name).read_text(encoding="utf-8"))
    assert_affirmative_match(text, rule)


def lines(name):
    return (SKILL / name).read_text(encoding="utf-8").splitlines()


def text_of(name):
    return flat((SKILL / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", ("assets/reviewer-brief.md", "assets/tier-0-finish.md"))
@pytest.mark.parametrize("rule", (
    r"if it cannot be read, post nothing, merge nothing and hand back the verdict and head\.",
    r"and with neither, or no Python for it, post no `success`",
))
def test_fail_closed_rules_of_finishing_stand_in_the_file_that_the_finishing_session_is_sent_to(name, rule):
    assert "`<orchestrate-work>/references/finish-review.md`" in text_of(name)
    assert_affirmative_match(text_of("references/finish-review.md"), rule)


# The three cases differ in what stays allowed. The last two tests read both directions where the reader acts.
def test_the_no_policy_sentences_stand_where_they_are_read():
    """A sentence elsewhere that contradicts them is seen by the whole-file fingerprints, not here."""
    assert ("| A merge policy you can read (a file or lookup failed) | Post no status, merge nothing, hand back the "
            "verdict and head |") in lines("references/places/github.md")
    assert ("If the policy cannot be read there, post no status, merge nothing and hand back the verdict and head. "
            "Where the rules were read and name none, go on with \"Without a merge policy\" below instead. "
            "Any other policy holds as it is written, and what it does not give an agent is handed back. "
            "If it delegates merges to agents") in text_of("references/merge.md")
    assert ("if it cannot be read, post nothing, merge nothing and hand back the verdict and head. "
            "Post only here:") in text_of("references/finish-review.md")


def test_without_a_merge_route_nothing_merges_and_the_reviewer_may_still_post():
    assert ("| The merge guard | Under a policy, `merge-work` is the route. With neither, merge nothing and hand back |"
            ) in lines("references/places/github.md")
    assert "Never merge by hand instead" in text_of("references/places/git.md")
    assert "Nothing is merged. The work stops at the hand-back." in text_of("references/places/folder.md")
    # Before either policy's route, so it stops the grant holder too.
    assert ("Under either policy, if neither the project's merge guard nor `merge-work` is available, merge nothing and hand back. "
            "If the policy cannot be read there,") in text_of("references/merge.md")
    assert ("Post only here: under `agent` the reviewer's own verdict after its review, whatever the gate shows "
            "(`success` on a pass once step 7 allows it, `failure` on a block, as \"Post a verdict\" says)") in text_of("references/finish-review.md")


def test_without_the_reviewed_files_tool_there_is_no_success_and_a_failure_status_stays_possible():
    assert ("The reviewed-files manifest has no by-hand route: step 7 in "
            "[Finish a review](finish-review.md#land-the-record-then-post-the-status) says when it is needed and what "
            "to do then.") in text_of("references/review-tiers.md")
    numbered = lines("references/finish-review.md")
    start = next(number for number, line in enumerate(numbered) if line.startswith("7. "))
    step = numbered[start:start + 7]
    assert step[2].strip() == (
        "- **A gate, but no trusted copy of the reviewed-files tool can run** (it is missing, or there is no Python for it). "
        "Skip both commands below and post no `success`. Post the `failure` of a `blocking` verdict only when this "
        "session may post it anyway, after checking that the pull request's live head still equals the landed head "
        "(`git rev-parse HEAD`). Then hand back the verdict and head, and say in the handback that the changed files "
        "were not reconciled.")
    assert step[3].strip() == (
        "- **A gate and the tool.** On the landed head (`git rev-parse HEAD`), run `reviewed_files.py manifest` and "
        "`reviewed_files.py reconcile` as \"The status\" says. A tool that runs and reports a difference keeps the stop "
        "in \"The status\".")
    assert step[5].strip().startswith(
        "Then post, if nothing above stopped you. No readable merge policy still means no post at all.")
    status = text_of("references/finish-review.md")
    assert ("and with neither, or no Python for it, post no `success` and take step 7's branch "
            "([Tools](review-tiers.md#tools)).") in status
    assert ("on `blocking`, post `state=failure` whenever this session has independent authority for that "
            "failure write") in status


def test_only_a_project_where_no_gate_reads_the_manifest_goes_without_it():
    """`merge-work` asks for the manifest without a guard too, so its presence counts as a gate."""
    text = text_of("references/finish-review.md")
    assert ("Then see whether a merge gate reads the reviewed-files manifest: the default branch has "
            "`tools/merge_guarded.py` (optional integration: merge-guard), its root rules name another guard, or "
            "`merge-work` is available, whose gate asks for the manifest without a guard too. If you cannot tell, treat "
            "the project as having one.") in text
    assert ("**No such gate.** Make no manifest and skip both commands below. Check that the pull request's live head "
            "still equals the landed head (`git rev-parse HEAD`). That exact SHA is the record of what was reviewed.") in text
    gate = (TEMPLATE / "agents/skills/merge-work/references/github.md").read_text(encoding="utf-8")
    assert "manifest" in gate.split("## The gate under policy `agent`", 1)[1].split("\n## ", 1)[0]


def posting_line_changes(folder):
    spoken = re.compile(r"(?i)\bpost|`success`|`failure`|state=|\bstatus|manifest|reconcil|agent-review")
    found = sorted(f"{path.relative_to(folder).as_posix()}: {line}" for path in folder.rglob("*.md")
                   for line in path.read_text(encoding="utf-8").splitlines() if spoken.search(line))
    return "\n".join(difflib.unified_diff(POSTING_LINES.read_text(encoding="utf-8").splitlines(), found,
                                          "fixture", "skill", n=0, lineterm=""))


def test_the_lines_with_the_posting_words_are_the_reviewed_ones():
    """Holds the skill lines that use the words above. A change in other words is seen only by the
    whole-file fingerprints in tests/test_quality_levels.py."""
    difference = posting_line_changes(SKILL)
    assert not difference, difference


@pytest.mark.parametrize("added", (
    "Without a merge route, never write `agent-review`.",
    "Without a merge route, the builder may write `agent-review`.",
    "Without a merge route, the builder may write `Agent-Review`."), ids=("ban", "permission", "capitals"))
def test_an_added_line_that_names_the_status_is_reported(tmp_path, added):
    folder = shutil.copytree(SKILL, tmp_path / "skill")
    with (folder / "references/standalone.md").open("a", encoding="utf-8") as handle:
        handle.write(f"\n{added}\n")
    assert f"+references/standalone.md: {added}" in posting_line_changes(folder).splitlines()
