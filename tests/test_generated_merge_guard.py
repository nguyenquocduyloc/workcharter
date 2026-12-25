"""The merge guard that generated projects get: shipped with the `github` module, whole and healthy, and with the
same floor from the path list as this repository's own Bash guard. Its behaviour is tested in `tool-tests/`.
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from test_merge_guard import (  # this repository's bash guard harness: the other side of the parity check
    EXTRA_SENSITIVE,
    PARITY_CASES,
    SENSITIVE_PATHS,
    _floor,
    _load_review_tier,
    build_scenario,
    run_guard,
)

TEMPLATE = Path(__file__).resolve().parents[1]
TOOLS = TEMPLATE / "template" / "tools"
GUARD = TOOLS / "merge_guarded.py"
BASH_GUARD = TEMPLATE / ".github" / "scripts" / "merge_guarded.sh"
SHIPPED_TESTS = TEMPLATE / "tool-tests" / "test_merge_guarded.py"
GUARD_ROWS = ("tools/README.md", "docs/dev/reference/commands.md")


def generate(dest: Path, **answers: str) -> Path:
    answers.setdefault("project_name", "Guard Probe")
    data = [x for k, v in answers.items() for x in ("--data", f"{k}={v}")]
    r = subprocess.run([sys.executable, "-m", "copier", "copy", "--defaults", "--trust", "-q", *data,
                        "--vcs-ref", "HEAD", str(TEMPLATE), str(dest)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, f"copier copy failed:\n{r.stdout}\n{r.stderr}"
    return dest


def py(project: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", *args], cwd=project, capture_output=True, text=True, timeout=300,
                          env={**os.environ, "REPO_ROOT": str(project)})


def _healthy(project: Path) -> None:
    for args in (("tools/check.py", "--strict"), ("tools/sync_indexes.py", "--check"), ("tools/sync_agents.py", "--check")):
        r = py(project, *args)
        assert r.returncode == 0, f"{project.name}: {' '.join(args)}\n{r.stdout}{r.stderr}"


def _constant(name: str):
    tree = ast.parse(GUARD.read_text(encoding="utf-8"))
    values = [node.value for node in tree.body if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)]
    assert len(values) == 1, f"{name} must be assigned once at module level"
    return ast.literal_eval(values[0])


# ---------------------------------------------------------------- shipping

def test_the_guard_ships_with_the_github_module_under_both_policies(agent_project, owner_project):
    for project in (agent_project, owner_project):
        for rel in GUARD_ROWS:
            assert "merge_guarded.py" in (project / rel).read_text(encoding="utf-8"), rel
        _healthy(project)
    # One plain file for both: the guard reads who merges from the default branch when it runs.
    assert (agent_project / "tools/merge_guarded.py").read_bytes() == (owner_project / "tools/merge_guarded.py").read_bytes()
    r = py(agent_project, "-I", "tools/merge_guarded.py", "--help")
    assert r.returncode == 0, r.stderr


def test_the_guard_reads_the_lines_a_project_is_generated_with(agent_project, owner_project):
    script = ("import sys; sys.path.insert(0, 'tools'); import _lib, pathlib; "
              "print(_lib.project_lines(pathlib.Path('AGENTS.md').read_text(encoding='utf-8')))")
    for project, who in ((agent_project, "agents"), (owner_project, "the user")):
        r = py(project, "-c", script)
        values, notes = ast.literal_eval(r.stdout)
        assert values["Who may merge"] == who and notes == [], r.stdout


def test_a_command_that_refuses_exits_non_zero_with_a_message_as_the_commands_page_says(agent_project, tmp_path):
    """The intro promises only: exit 0 is success, any other exit is a failure or a refusal and says why. Several
    commands refuse with exit 2 (not 1) and `item_file.py` refuses to overwrite: run that refusal for real."""
    project = shutil.copytree(agent_project, tmp_path / "p")
    made = py(project, "tools/new_item.py", "refusal", "probe")
    assert made.returncode == 0, made.stderr
    item = "refusal-probe"
    first = py(project, "tools/item_file.py", item, "plan")
    assert first.returncode == 0, first.stderr
    second = py(project, "tools/item_file.py", item, "plan")
    assert second.returncode not in (0, 1), "the refusal is exit 2, so the page must not promise exit 1"
    assert second.returncode == 2 and "already exists" in second.stderr and second.stderr.startswith("error:")
    usage = py(project, "tools/new_item.py", "--no-such-flag")
    assert usage.returncode == 2 and "error" in usage.stderr


def test_the_shipped_guard_tests_pass_in_a_generated_project(agent_project, tmp_path):
    project = shutil.copytree(agent_project, tmp_path / "p")
    target = project / "tools" / "tests"
    target.mkdir(parents=True)
    shutil.copyfile(SHIPPED_TESTS, target / SHIPPED_TESTS.name)
    r = py(project, "-m", "unittest", "discover", "-s", "tools/tests", "-p", SHIPPED_TESTS.name)
    assert r.returncode == 0, r.stderr[-3000:]
    ran = re.search(r"^Ran (\d+) tests?", r.stderr, re.M)
    assert ran and int(ran.group(1)) >= 80 and "skipped" not in r.stderr, r.stderr[-1000:]


@pytest.mark.parametrize("answers", [{"profile": "lean", "merge_policy": "agent"},
                                     {"profile": "lean", "merge_policy": "owner"}],
                         ids=["lean-agent", "lean-owner"])
def test_a_project_without_the_github_module_has_no_guard(tmp_path, answers):
    project = generate(tmp_path / "p", **answers)
    assert not (project / "tools/merge_guarded.py").exists()
    for rel in GUARD_ROWS:
        assert "merge_guarded.py" not in (project / rel).read_text(encoding="utf-8"), rel
    assert py(project, "tools/check.py", "--strict").returncode == 0


def test_cutting_the_github_module_removes_the_guard_and_its_rows(agent_project, tmp_path):
    project = shutil.copytree(agent_project, tmp_path / "p")
    dry = py(project, "tools/remove_module.py", "github")
    assert "would remove: tools/merge_guarded.py" in dry.stdout, dry.stdout
    r = py(project, "tools/remove_module.py", "github", "--apply")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "no longer contains the marker" not in r.stdout, r.stdout
    assert not (project / "tools/merge_guarded.py").exists() and not (project / ".github").exists()
    for rel in GUARD_ROWS:
        assert "merge_guarded" not in (project / rel).read_text(encoding="utf-8"), rel
    assert py(project, "tools/check.py", "--strict").returncode == 0


def test_the_guard_is_a_github_module_path_with_a_copier_exclude():
    modules = json.loads((TOOLS / "modules.json").read_text(encoding="utf-8"))["modules"]
    assert "tools/merge_guarded.py" in modules["github"]["paths"]
    assert "merge_guarded.py" in modules["github"]["removal_notes"]
    excludes = (TEMPLATE / "copier.yml").read_text(encoding="utf-8")
    assert "\"{% if 'github' not in enabled_modules %}/tools/merge_guarded.py{% endif %}\"" in excludes


def test_the_required_check_matches_the_shipped_workflow_and_ruleset(agent_project, owner_project):
    yaml = pytest.importorskip("yaml")
    required = _constant("REQUIRED_CHECK")
    jobs = yaml.safe_load((TEMPLATE / "template/.github/workflows/check.yml").read_text(encoding="utf-8"))["jobs"]
    assert required in jobs and jobs[required].get("name", required) == required, \
        "the guard's REQUIRED_CHECK must be the context GitHub reports for the shipped CI job"
    for project in (agent_project, owner_project):
        ruleset = json.loads((project / ".github/rulesets/protect-default-branch.json").read_text(encoding="utf-8"))
        rules = {r["type"]: r.get("parameters", {}) for r in ruleset["rules"]}
        contexts = [c["context"] for c in rules["required_status_checks"]["required_status_checks"]]
        assert contexts[0] == required, contexts
    assert _constant("REVIEW_CONTEXT") == "agent-review"
    push = yaml.safe_load((TEMPLATE / "template/.github/workflows/check.yml").read_text(encoding="utf-8"))[True]["push"]
    assert push["branches"] == [_constant("CI_PUSH_BRANCH")], "the guard waits for push CI on CI_PUSH_BRANCH"
    # The bash guard binds its required check to the same app; the shipped guard is no looser.
    assert f"(.app.id // 0) == {_constant('GITHUB_ACTIONS_APP_ID')}" in BASH_GUARD.read_text(encoding="utf-8")


# ---------------------------------------------------------------- parity of the tier floor

@pytest.mark.parametrize("name", sorted(PARITY_CASES))
def test_the_bash_guard_agrees_with_the_tool_on_the_floor(tmp_path, name):
    tool, files, text = _load_review_tier(), PARITY_CASES[name], SENSITIVE_PATHS + EXTRA_SENSITIVE
    names = [n for f in files for n in (f["filename"], f.get("previous_filename")) if n]
    result = run_guard(tmp_path, build_scenario(file_objects=files, sensitive_paths=text))
    assert result.code == 0, result.err
    assert _floor(result) == (tool.compute_floor(names, tool.parse_list(text))["tier"] or 0)


def test_the_parity_cases_reach_both_floors():
    tool = _load_review_tier()
    parts = tool.parse_list(SENSITIVE_PATHS + EXTRA_SENSITIVE)
    floors = {tool.compute_floor([f["filename"] for f in files], parts)["tier"] for files in PARITY_CASES.values()}
    assert floors == {None, 2}
