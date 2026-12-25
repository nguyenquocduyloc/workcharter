"""What GitHub, the workflows, the merge script and the lists of high-risk files must agree on.

The ruleset lives in GitHub, not in this repository, so EXPECTED_CI_CHECKS records the names it can see.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
CI = ".github/workflows/test.yml"
SENSITIVE = ".github/sensitive-paths.txt"
SHIPPED_SENSITIVE = "template/agents/sensitive-paths.txt"

# Every check name that test.yml produces. The ruleset `protect-main` requires only `ci-gate`: another name may change
# with the workflow, that one only in steps ("A required check" in docs/maintainers/runbook.md).
EXPECTED_CI_CHECKS = {
    "already-tested", "ci-gate", "template (3.13, copier-floor)",
    *(f"template ({version}, {part}/3)" for version in ("3.13", "3.14", "3.15") for part in (1, 2, 3)),
}


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def tracked(*under: str) -> list[str]:
    """Paths from Git, NUL-separated: without `-z` it quotes a name with accents, and no entry would match that."""
    done = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--", *under], capture_output=True, check=True)
    return [path for path in done.stdout.decode("utf-8").split("\0") if path]


@pytest.fixture(scope="module")
def tier_tool():
    from test_merge_guard import _load_review_tier  # loads the tool without leaving bytecode or sys.path behind
    return _load_review_tier()


def ci_check_names(workflow: dict) -> set[str]:
    """Each job name, with the values of every matrix entry filled in."""
    names = set()
    for key, job in workflow["jobs"].items():
        name = job.get("name", key)
        for entry in job.get("strategy", {}).get("matrix", {}).get("include", [{}]):
            filled = name
            for field, value in entry.items():
                assert isinstance(value, str), f"{key}: quote {field}: {value}, or YAML reads 3.10 as the number 3.1"
                filled = filled.replace("${{ matrix.%s }}" % field, value)
            assert "${{" not in filled, f"{key}: {filled} has no value in the matrix"
            names.add(filled)
    return names


def test_the_workflow_reports_the_check_names_the_ruleset_knows():
    names = ci_check_names(yaml.safe_load(read(CI)))
    assert names == EXPECTED_CI_CHECKS, "change the ruleset in GitHub first when `ci-gate` changes, then this constant"


def test_the_merge_script_waits_for_a_check_that_the_workflow_reports():
    waited = re.findall(r'\.name == "([^"]+)"', read(".github/scripts/merge_guarded.sh"))
    assert waited and set(waited) <= EXPECTED_CI_CHECKS, waited


def test_codeowners_gives_every_file_the_current_owner():
    rows = [line.split("#", 1)[0].split() for line in read(".github/CODEOWNERS").splitlines()]
    rows = [row for row in rows if row]
    # A line without an owner takes the owner away from what it names.
    assert "*" in {row[0] for row in rows}
    assert {tuple(row[1:]) for row in rows} == {("@nguyenquocduyloc",)}


def test_every_entry_of_the_high_risk_list_names_files_that_exist(tier_tool):
    files = tracked()
    entries = tier_tool.parse_patterns(read(SENSITIVE))
    assert entries
    assert not [entry for entry in entries if not any(tier_tool.matches(entry, path) for path in files)]


def local_imports(path: Path) -> set[str]:
    """The modules beside a tool that it imports: what they decide, it decides."""
    names = set(re.findall(r"(?m)^(?:from|import) (\w+)", path.read_text(encoding="utf-8")))
    return {(path.parent / f"{name}.py").relative_to(ROOT).as_posix() for name in names
            if (path.parent / f"{name}.py").is_file()}


def test_the_high_risk_list_covers_the_scripts_and_workflows_that_decide_a_merge(tier_tool):
    guard = local_imports(ROOT / "template/tools/merge_guarded.py")
    needed = {SENSITIVE, SHIPPED_SENSITIVE, ".github/CODEOWNERS", "AGENTS.md", "template/AGENTS.md.jinja",
              "copier.yml", *tracked(".github/workflows", ".github/scripts", "template/.github/workflows", "template/.github/rulesets",
                                     "migrations"),
              "template/tools/merge_guarded.py", *guard}
    assert len(guard) == 2, guard
    found = tier_tool.compute_floor(needed, tier_tool.parse_list(read(SENSITIVE)))
    assert sorted(needed - set(found["sensitive"])) == []


def test_the_shipped_list_names_tools_and_rules_that_a_project_gets(tier_tool):
    shipped = [path.removeprefix("template/").removesuffix(".jinja") for path in tracked("template")]
    parts = tier_tool.parse_list(read(SHIPPED_SENSITIVE))
    own = [entry for entries in parts.values() for entry in entries
           if entry.lstrip("!").startswith(("tools/", "agents/", "**/components/", "AGENTS.md"))]
    assert len(own) >= 5, own
    assert not [entry for entry in own if not any(tier_tool.matches(entry, path) for path in shipped)]


def test_no_maintainer_note_ships():
    """Generated projects get only `template/`, so nothing there may name this repository's reviewer or its notes."""
    private = re.compile(rb"gpt-6\.3-astra|docs/maintainers", re.IGNORECASE)
    files = tracked("template")
    assert files
    assert not [path for path in files if (ROOT / path).is_file() and private.search((ROOT / path).read_bytes())]
