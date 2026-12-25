"""orchestrate-work runs installed alone: its files, their links and the component names it may take."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

import skill_paths
from test_template import generate

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "template"
TOOLS = TEMPLATE / "tools"
SKILL = TEMPLATE / "agents/skills/orchestrate-work"

sys.path.insert(0, str(TOOLS))
# The template ships as it is on disk: importing its tools must leave no bytecode there.
BYTECODE, sys.dont_write_bytecode = sys.dont_write_bytecode, True
import _lib  # noqa: E402
import check  # noqa: E402
import sync_components  # noqa: E402
sys.dont_write_bytecode = BYTECODE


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
    skill_paths.check_skill_paths(root, folder, check.skill_sources(root, folder), report)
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
        "assets/builder-brief.md", "assets/reviewer-brief.md", "references/standalone.md"))
    assert len(named) >= 8
    assert not [path for path in named if not path.is_file()]
    assert "requires" not in _lib.read_skill_fm(folder / "SKILL.md").get("metadata", {})
    assert path_findings(project, folder) == []


def files(folder):
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*")
            if path.is_file() and "__pycache__" not in path.parts}


@pytest.mark.parametrize("select", (("--skill", "orchestrate-work"), ("--all",)), ids=("skill", "all"))
@pytest.mark.parametrize("target", ("agents", "claude", "opencode"))
def test_installed_it_is_exactly_the_source_folder(tmp_path, target, select):
    _, folder = install_alone(tmp_path, target, select)
    installed, expected = files(folder), files(SKILL)
    # The installer writes the user-invoked flag for two targets, each in its own form; opencode gets a plain copy.
    if target == "agents":
        assert installed.pop("agents/openai.yaml")
    if target == "claude":
        expected["SKILL.md"] = _lib.claude_skill_text(expected["SKILL.md"].decode("utf-8")).encode("utf-8")
    assert installed == expected


def test_path_findings_are_empty_where_the_outside_files_exist(pristine):
    folder = pristine / "agents/skills/orchestrate-work"
    assert path_findings(pristine, folder) == []


def sync_root(root, manifest):
    (root / "agents/components").mkdir(parents=True)
    (root / "agents/components/manifest.json").write_text(manifest, encoding="utf-8")
    folder = root / "agents/skills/orchestrate-work"
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text("x\n", encoding="utf-8")
    return root


@pytest.mark.parametrize("name", (
    "tools/x.py", "scripts/x.sh", "scripts/X.py", "assets/x.py", "x.py", "../x.md", "scripts/../x.py",
    "references/x.md", "scripts/a/x.py", "x_y.md", "scripts/x_y.py", "assets/x.txt", "tools/review_tier.py"))
def test_the_manifest_rejects_these_names(tmp_path, name):
    with pytest.raises(ValueError, match="invalid component filename"):
        sync_components.pending_copies(sync_root(tmp_path, json.dumps({name: ["orchestrate-work"]})))


def test_the_manifest_rejects_every_lean_project_file_in_a_folder_other_than_assets_and_scripts(pristine, tmp_path):
    root = sync_root(tmp_path, "{}")
    # A top-level file, or one in assets/ or scripts/, may have the shape of a component name: the list above tries those.
    paths = sorted(path for path in files(pristine) if "/" in path and path.split("/")[0] not in ("assets", "scripts"))
    assert "tools/review_tier.py" in paths
    for path in paths:
        (root / "agents/components/manifest.json").write_text(json.dumps({path: ["orchestrate-work"]}), encoding="utf-8")
        with pytest.raises(ValueError, match="invalid component filename"):
            sync_components.pending_copies(root)


def test_the_skill_stays_a_consumer_of_the_capability_definitions():
    manifest = json.loads((TEMPLATE / "agents/components/manifest.json").read_text(encoding="utf-8"))
    assert "orchestrate-work" in manifest["advisor-model-capability.md"]


def test_brief_templates_name_the_skill_files_by_placeholder():
    named = [name for path in (SKILL / "assets").glob("*-brief.md")
             for name in re.findall(r"<orchestrate-work>/([\w./-]+\.\w+)", path.read_text(encoding="utf-8"))]
    assert named and not [name for name in named if not (SKILL / name).is_file()]
    # A skill path without the placeholder would not resolve from a filled brief.
    bare = [(path.name, found) for path in (SKILL / "assets").glob("*-brief.md")
            for found in re.findall(r"(?<![\w/.>-])(?:references|assets|scripts)/[\w./-]*",
                                    path.read_text(encoding="utf-8"))]
    assert not bare, bare
    # A filled brief leaves this folder, so a relative link in a template would break.
    relative = [(path.name, link) for path in (SKILL / "assets").glob("*-brief.md")
                for link in re.findall(r"\]\((?!https?://|#)([^)]*)\)", path.read_text(encoding="utf-8"))]
    assert not relative, relative
