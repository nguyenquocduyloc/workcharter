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
    "SKILL.md", "assets/builder-brief.md", "assets/reviewer-brief.md", "assets/sensitive-paths.txt",
    "references/briefs.md", "references/components/advisor-model-capability.md",
    "references/components/quality-levels.md", "references/review-tiers.md", "references/split-work.md",
    "references/standalone.md", "scripts/review_tier.py", "scripts/reviewed_files.py"}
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
# Every skill line about posting a status, together. Review all of them before changing the fixture.
POSTING_LINES = ROOT / "tests/fixtures/orchestrate-posting-lines.txt"


def run(*command, cwd, status=0):
    result = subprocess.run([str(part) for part in command], cwd=cwd, capture_output=True, text=True, timeout=60)
    assert result.returncode == status, result.stdout + result.stderr
    return result


def install_alone(tmp_path):
    project = tmp_path / "empty"
    project.mkdir()
    run("git", "init", "-q", cwd=project)
    result = run(sys.executable, "-B", TOOLS / "install_skills.py", "--root", TEMPLATE, "--target", "agents",
                 "--skill", "orchestrate-work", "--project", project, cwd=project)
    assert not result.stderr, result.stderr
    return project, project / ".agents/skills/orchestrate-work"


def path_findings(root, folder):
    report = check.Report()
    check.check_skill_paths(root, folder, check.skill_sources(root, folder), report)
    return [f"{item.where} {item.code} {item.msg}" for item in report.items]


@pytest.fixture(scope="module")
def pristine(tmp_path_factory):
    return generate(tmp_path_factory.mktemp("orchestrate") / "project", profile="lean")


def test_installed_alone_it_has_every_named_file_and_local_links(tmp_path):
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


def test_installed_alone_it_is_exactly_the_reviewed_folder_with_the_project_tools(tmp_path):
    _, folder = install_alone(tmp_path)
    installed = files(folder)
    # The installer writes this one itself, for the user-invoked skill.
    assert installed.pop("agents/openai.yaml")
    assert set(installed) == FILES
    assert installed == files(SKILL)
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
def test_tool_sources_and_copies_keep_the_library_version_check(name):
    for path in (TOOLS / name, SKILL / "scripts" / name):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"(?m)^\s*(?:import|from) _lib\b", text), path
        found = re.findall(r"(?m)^MIN_PYTHON = \((\d+), (\d+)\)$", text)
        assert [tuple(map(int, pair)) for pair in found] == [_lib.MIN_PYTHON], path
        program = ("import runpy, sys; sys.version_info = (3, 12, 0); "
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
            "**/package.json", "**/pyproject.toml", "**/Gemfile", "**/pom.xml", "**/setup.py"} <= own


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


def test_a_project_without_the_skill_needs_no_tool_copies(tmp_path):
    assert sync_components.pending_copies(sync_root(tmp_path, skill=False)) == []


@pytest.mark.parametrize("name", (
    "tools/x.py", "scripts/x.sh", "scripts/X.py", "assets/x.py", "x.py", "../x.md", "scripts/../x.py",
    "references/x.md", "scripts/a/x.py", "x_y.md", "scripts/x_y.py"))
def test_the_manifest_accepts_no_other_names(tmp_path, name):
    with pytest.raises(ValueError, match="invalid component filename"):
        sync_components.pending_copies(sync_root(tmp_path, json.dumps({name: ["orchestrate-work"]})))


def test_the_skill_stays_a_consumer_of_the_capability_definitions():
    manifest = json.loads((TEMPLATE / "agents/components/manifest.json").read_text(encoding="utf-8"))
    assert "orchestrate-work" in manifest["advisor-model-capability.md"]


@pytest.mark.parametrize("name", COPIES)
@pytest.mark.parametrize("side", ("tools", "agents/skills/orchestrate-work/scripts"), ids=("source", "copy"))
def test_one_changed_byte_fails_check_and_names_the_copy(pristine, tmp_path, name, side):
    project = shutil.copytree(pristine, tmp_path / "project")
    path = project / side / name
    data = path.read_bytes()
    path.write_bytes(data[:-1] + b" ")
    result = run(sys.executable, "-B", "tools/check.py", "--strict", "--json", cwd=project, status=1)
    drift = [(f["where"], f["level"]) for f in json.loads(result.stdout) if f["code"] == "component-drift"]
    assert drift == [(f"agents/skills/orchestrate-work/scripts/{name}", "error")]


@pytest.mark.parametrize("name", COPIES)
def test_an_absent_copy_is_named_and_restored(pristine, tmp_path, name):
    project = shutil.copytree(pristine, tmp_path / "project")
    where = f"agents/skills/orchestrate-work/scripts/{name}"
    (project / where).unlink()
    sync = (sys.executable, "-B", "tools/sync_components.py")
    assert where in run(*sync, "--check", cwd=project, status=1).stderr
    result = run(sys.executable, "-B", "tools/check.py", "--json", cwd=project, status=1)
    assert [f["where"] for f in json.loads(result.stdout) if f["code"] == "component-drift"] == [where]
    run(*sync, cwd=project)
    assert (project / where).read_bytes() == (project / "tools" / name).read_bytes()
    run(*sync, "--check", cwd=project)


def test_only_the_synced_tools_are_left_out_of_the_path_warnings(pristine, tmp_path):
    project = shutil.copytree(pristine, tmp_path / "project")
    edit = b'\n# Skips docs/dev/reference/commands.md.\nSKIPPED = "tools/tests/"  # see `agents/roles/ROLE.md`\n'
    for name in COPIES:
        (project / "tools" / name).write_bytes((project / "tools" / name).read_bytes() + edit)
    run(sys.executable, "-B", "tools/sync_components.py", cwd=project)
    run(sys.executable, "-B", "tools/sync_agents.py", cwd=project)
    run(sys.executable, "-B", "tools/check.py", "--strict", cwd=project)
    # The same text anywhere else in the skill, a file of the same name included, still warns.
    others = ("scripts/other.py", "references/review_tier.py")
    for other in others:
        (project / "agents/skills/orchestrate-work" / other).write_bytes(edit)
    folder = project / "agents/skills/orchestrate-work"
    warned = {line.split(":")[0].split("orchestrate-work/")[1] for line in path_findings(project, folder)}
    assert warned == set(others)
    # The exemption is this skill's alone: a tool of the same name in another skill still warns.
    foreign = project / "agents/skills/other-skill"
    (foreign / "scripts").mkdir(parents=True)
    (foreign / "scripts/review_tier.py").write_bytes(edit)
    assert {line.split(":")[0] for line in path_findings(project, foreign)} == {
        "agents/skills/other-skill/scripts/review_tier.py"}


def test_brief_templates_name_the_skill_files_by_placeholder():
    literal = "agents/skills/orchestrate-work"
    holders = {path.relative_to(SKILL).as_posix(): path.read_text(encoding="utf-8").count(literal)
               for path in SKILL.rglob("*.md")}
    # The one line that says what to fill in for the placeholder.
    assert {name: count for name, count in holders.items() if count} == {"references/briefs.md": 1}
    named = [name for path in (SKILL / "assets").glob("*.md")
             for name in re.findall(r"<orchestrate-work>/([\w./-]+\.\w+)", path.read_text(encoding="utf-8"))]
    assert named and not [name for name in named if not (SKILL / name).is_file()]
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


def test_every_authority_and_fallback_clause_is_in_the_skill_folder():
    """Each block is one complete paragraph or list item, or a lead-in with its whole list. It is found
    by its text anywhere in the folder, so moving it keeps the pin and changing a word breaks it."""
    documents = folder_clauses(SKILL)
    expected = Counter(pinned_blocks())
    assert len(expected) > 100
    changed = [block for block, count in expected.items() if occurrences(documents, block) != count]
    assert not changed, "\n\n".join("\n".join(block) for block in changed)


@pytest.mark.parametrize("name, rule", (
    ("SKILL.md", r"If no policy can be read there, post no status, merge nothing and hand back the verdict and head\."),
    ("SKILL.md", r"Under either policy, if neither the project's merge guard nor `merge-work` is available, merge nothing and hand back\."),
    ("SKILL.md", r"Without `grant-authority`, every exception that depends on it is off\."),
    ("SKILL.md", r"A builder never merges or commits to the default branch\."),
    ("references/review-tiers.md",
     r"if it cannot be read, post nothing, merge nothing and hand back the verdict and head\."),
    ("references/review-tiers.md", r"never from the checkout under review\."),
    ("references/review-tiers.md", r"and with neither, or no Python for it, post no `success`"),
))
def test_fail_closed_rules_are_on_the_normal_path(name, rule):
    text = flat((SKILL / name).read_text(encoding="utf-8"))
    assert_affirmative_match(text, rule)


def lines(name):
    return (SKILL / name).read_text(encoding="utf-8").splitlines()


def text_of(name):
    return flat((SKILL / name).read_text(encoding="utf-8"))


# The three cases differ in what stays allowed. Each test reads both directions where the reader acts.
def test_without_a_readable_policy_there_is_no_status_and_no_merge():
    assert ("- If no merge policy can be read from the default branch (its root rules name `agent` or `owner`), "
            "post no status, merge nothing, and hand back the verdict and head.") in lines("references/standalone.md")
    assert ("If no policy can be read there, post no status, merge nothing and hand back the verdict and head. "
            "If it delegates merges to agents") in text_of("SKILL.md")
    assert ("if it cannot be read, post nothing, merge nothing and hand back the verdict and head. "
            "Post only here:") in text_of("references/review-tiers.md")


def test_without_a_merge_route_nothing_merges_and_the_reviewer_may_still_post():
    assert ("- If neither the project's merge guard nor `merge-work` is available, merge nothing and hand back."
            ) in lines("references/standalone.md")
    # Before either policy's route, so it stops the grant holder too.
    assert ("Under either policy, if neither the project's merge guard nor `merge-work` is available, merge nothing and hand back. "
            "If no policy can be read there,") in text_of("SKILL.md")
    assert ("Post only here: under `agent` the reviewer's own verdict after its review, whatever the gate shows "
            "(`success` on a pass, `failure` on a block, as `briefs.md` says)") in text_of("references/review-tiers.md")


def test_without_the_reviewed_files_tool_there_is_no_success_and_a_failure_status_stays_possible():
    assert ("The reviewed-files manifest has no by-hand route. When no trusted copy of the tool can run (it is "
            "missing, or there is no Python for it), post no `success`: hand back the verdict and head, and say in "
            "the handback that the changed files were not reconciled. Step 7 of \"Land the record, then post the "
            "status\" in [review tiers](review-tiers.md) says when a `failure` may still be posted."
            ) in lines("references/standalone.md")
    step = [line for line in lines("references/review-tiers.md") if line.startswith("7. ")]
    assert len(step) == 1 and step[0].startswith(
        "7. When no trusted copy of the reviewed-files tool can run (it is missing, or there is no Python for it), "
        "skip both commands below and post no `success`. Post the `failure` of a `blocking` verdict only when this "
        "session may post it anyway, after checking that the pull request's live head still equals the landed head "
        "(`git rev-parse HEAD`). Then hand back the verdict and head, and say that the changed files were not "
        "reconciled. A tool that runs and reports a difference keeps the stop in \"The status\", and no readable "
        "merge policy still means no post at all. Otherwise, on the landed head (`git rev-parse HEAD`), run "
        "`reviewed_files.py manifest` and `reviewed_files.py reconcile`")
    status = text_of("references/review-tiers.md")
    assert "the reviewed-files manifest (step 7 says what to do when the tool cannot run)" in status
    assert ("and with neither, or no Python for it, post no `success` and take step 7's branch "
            "([Running on its own](standalone.md#tools)).") in status
    assert ("on `blocking`, post `state=failure` whenever this session has independent authority for that "
            "failure write") in text_of("references/briefs.md")


def test_no_other_line_of_the_skill_speaks_about_posting():
    """A ban or a permission added anywhere in the skill would override the cases above."""
    spoken = re.compile(r"(?i)\bpost|`success`|`failure`|state=|\bstatus|manifest|reconcil")
    found = sorted(f"{path.relative_to(SKILL).as_posix()}: {line}" for path in SKILL.rglob("*.md")
                   for line in path.read_text(encoding="utf-8").splitlines() if spoken.search(line))
    changes = difflib.unified_diff(POSTING_LINES.read_text(encoding="utf-8").splitlines(), found,
                                   "fixture", "skill", n=0, lineterm="")
    difference = "\n".join(changes)
    assert not difference, difference
