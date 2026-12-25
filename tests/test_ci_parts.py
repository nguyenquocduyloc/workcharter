"""CI splits the suite over machines and may leave it out of a push to `main` that was proven green before.

Neither may lose a test or a red result: the parts hold every test once, `ci-gate` is green only when every required part
succeeded or the proof stands, and `.github/scripts/already_tested.sh` proves only what it can read.
"""
import itertools
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
WORKFLOW = yaml.safe_load((REPO / ".github/workflows/test.yml").read_text(encoding="utf-8"))
JOBS = WORKFLOW["jobs"]
PROOF = REPO / ".github/scripts/already_tested.sh"
FILES = ("tests/test_repo_governance.py", "tests/test_supported_versions.py")


def collect(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", "-m", "pytest", *args, "--collect-only", "-q", "-p", "no:cacheprovider"],
                          cwd=REPO, capture_output=True, text=True, timeout=120)


def names(*args: str) -> list[str]:
    result = collect(*args)
    assert result.returncode == 0, result.stdout + result.stderr
    return [line for line in result.stdout.splitlines() if "::" in line]


def test_the_parts_hold_every_test_exactly_once():
    whole = names(*FILES)
    parts = [names(*FILES, "--part", f"{k}/3") for k in (1, 2, 3)]
    assert len(whole) > 90 and all(parts)
    assert sorted(itertools.chain(*parts)) == sorted(whole)


@pytest.mark.parametrize("part", ["0/3", "4/3", "1", "1/0", "", "floor"])
def test_an_unknown_part_is_refused_instead_of_running_less(part):
    result = collect(*FILES, "--part", part)
    assert result.returncode == pytest.ExitCode.USAGE_ERROR, result.stdout + result.stderr


RUN_COPIER = tuple(f"tests/test_{name}.py" for name in (
    "components", "generated_merge_guard", "grant_skills", "independence", "orchestrate_standalone", "record_landing"))


def test_the_copier_floor_part_holds_what_copier_generates_and_not_the_tool_tests():
    assert "::test_tool_tests_pass_in_a_project_with_its_own_data[" in "\n".join(names("tests/test_template.py"))
    chosen = names("tests/test_template.py", *RUN_COPIER, *FILES, "--part", "copier-floor")
    text = "\n".join(chosen)
    assert sorted(name for name in chosen if name.startswith(RUN_COPIER)) == sorted(names(*RUN_COPIER))
    assert "test_profile_generates_a_healthy_repo[" in text
    assert "test_copier_update_merges_improvements_and_respects_cuts" in text
    assert "test_tool_tests_pass_in_a_project_with_its_own_data" not in text
    assert not any(name.startswith(FILES) for name in chosen)


def rows(job: str) -> list[dict]:
    return JOBS[job]["strategy"]["matrix"]["include"]


def test_every_python_version_runs_all_of_its_parts():
    for job, versions in (("template", {"3.13", "3.14"}), ("next-python", {"3.15"})):
        full = [row for row in rows(job) if row["copier-version"] == "latest"]
        assert {row["python-version"] for row in full} == versions
        for version in versions:
            parts = [row["part"] for row in full if row["python-version"] == version]
            total = len(parts)
            assert sorted(parts) == [f"{k}/{total}" for k in range(1, total + 1)], (version, parts)
        assert "fail-fast" in JOBS[job]["strategy"] and JOBS[job]["strategy"]["fail-fast"] is False
    assert [row["part"] for row in rows("template") if row["copier-version"] == "floor"] == ["copier-floor"]


def test_both_suite_jobs_run_the_part_they_name():
    assert JOBS["template"]["steps"] == JOBS["next-python"]["steps"]
    step = JOBS["template"]["steps"][-1]
    assert step["env"] == {"PART": "${{ matrix.part }}"}
    assert step["run"] == ('python -m pytest tests -q --part "$PART" --durations=20 -n auto --maxprocesses 8 '
                           "--dist worksteal")


def test_a_missing_proof_runs_the_suite_and_the_proof_job_only_reads():
    job = JOBS["already-tested"]
    assert job["if"] == "github.event_name == 'push'"
    assert job["permissions"] == {"contents": "read", "checks": "read"}
    assert job["outputs"] == {"proven": "${{ steps.prove.outputs.proven }}"}
    checkout, step = job["steps"]
    assert checkout["uses"].startswith("actions/checkout@") and checkout["with"] == {"persist-credentials": False}
    assert step == {
        "id": "prove", "env": {"GH_TOKEN": "${{ github.token }}", "BEFORE": "${{ github.event.before }}"},
        "run": '.github/scripts/already_tested.sh "$GITHUB_REPOSITORY" "$GITHUB_SHA" "$BEFORE" >> "$GITHUB_OUTPUT"',
    }
    for job in ("template", "next-python"):
        assert JOBS[job]["if"] == "${{ !cancelled() && needs.already-tested.outputs.proven != 'true' }}"


def test_only_a_pull_request_and_a_push_to_main_start_the_workflow():
    assert WORKFLOW[True] == {"push": {"branches": ["main"]}, "pull_request": None}  # YAML reads the key `on` as True


def test_a_newer_push_cancels_only_a_pull_requests_older_run():
    assert WORKFLOW["concurrency"] == {
        "group": "test-${{ github.event.pull_request.number || github.sha }}",
        "cancel-in-progress": "${{ github.event_name == 'pull_request' }}",
    }


def test_ci_gate_is_green_only_when_every_part_passed_or_the_proof_stands():
    gate = JOBS["ci-gate"]
    assert gate["if"] == "always()" and gate["needs"] == ["already-tested", "template"]
    assert "continue-on-error" not in JOBS["template"] and "continue-on-error" not in gate
    (step,) = gate["steps"]
    assert step["env"] == {
        "EVENT": "${{ github.event_name }}", "PROOF_JOB": "${{ needs.already-tested.result }}",
        "PROVEN": "${{ needs.already-tested.outputs.proven }}", "RESULT": "${{ needs.template.result }}",
        "BASE": "${{ github.base_ref }}",
    }
    results = ("success", "failure", "cancelled", "skipped", "")
    green = set()
    for state in itertools.product(("push", "pull_request"), results, ("true", "false", ""), results):
        env = {"PATH": os.environ["PATH"], **dict(zip(("EVENT", "PROOF_JOB", "PROVEN", "RESULT"), state))}
        result = subprocess.run(["bash", "-e", "-c", step["run"]], env={**env, "BASE": "side"}, capture_output=True, text=True)
        if result.returncode == 0:
            green.add(state)
        tested = state[0] == "pull_request" and state[3] == "success"
        assert ("::notice title=tested-against::side\n" in result.stdout) == tested, state
    passed = {s for s in itertools.product(("push", "pull_request"), results, ("true", "false", ""), ("success",))}
    assert green == passed | {("push", "success", "true", "skipped")}


BASE, HEAD, MERGE, TREE = "b" * 40, "a" * 40, "c" * 40, "d" * 40
FAKE_GH = """#!{python}
import json, os, subprocess, sys
args = sys.argv[1:]
url = next(a for a in args if a.startswith("repos/"))
assert not any(a in ("-X", "--method", "-f", "-F", "--field", "--raw-field", "--input") for a in args), args
answer = json.loads(os.environ["ANSWERS"]).get(url.split("/", 3)[3])
if answer is None:
    sys.exit("HTTP 500")
pages = answer["pages"] if "pages" in answer else [answer]
text = "".join(json.dumps(page) for page in (pages if "--paginate" in args else pages[:1]))
if "--jq" in args:
    text = subprocess.run(["jq", "-r", args[args.index("--jq") + 1]], input=text, capture_output=True, text=True, check=True).stdout
print(text)
"""


def gate_run(conclusion="success", status="completed", app=15368, run_id=1, name="ci-gate") -> dict:
    return {"name": name, "status": status, "conclusion": conclusion, "app": {"id": app}, "id": run_id}


def note(branch: str, title: str = "tested-against") -> list[dict]:
    return [{"annotation_level": "notice", "title": title, "message": branch}]


def prove(tmp_path: Path, before: str = BASE, **changes) -> str:
    answers = {
        f"commits/{MERGE}": {"parents": [{"sha": BASE}, {"sha": HEAD}], "commit": {"tree": {"sha": TREE}}},
        f"compare/{BASE}...{HEAD}": {"status": "ahead", "behind_by": 0},
        f"commits/{HEAD}": {"commit": {"tree": {"sha": TREE}}},
        f"commits/{HEAD}/check-runs": {"check_runs": [gate_run()]},
        "check-runs/1/annotations": note("main"),
        **changes.pop("answers", {}),
    }
    gh = tmp_path / "gh"
    gh.write_text(FAKE_GH.format(python=sys.executable), encoding="utf-8")
    gh.chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "ANSWERS": json.dumps(answers)}
    result = subprocess.run([str(PROOF), "o/r", MERGE, before], env=env, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert re.fullmatch(r"proven=(true|false)\n", result.stdout), result.stdout
    return result.stdout.strip()


def test_the_same_files_with_a_green_gate_are_proven(tmp_path):
    assert prove(tmp_path) == "proven=true"


def test_the_newest_gate_is_found_on_any_page(tmp_path):
    def verdict(*pages: list[dict]) -> str:
        return prove(tmp_path, answers={f"commits/{HEAD}/check-runs": {"pages": [{"check_runs": page} for page in pages]},
                                        "check-runs/2/annotations": note("main")})

    red, green = gate_run("failure", run_id=1), gate_run(run_id=2)
    assert verdict([red], [green]) == verdict([green], [red]) == verdict([green, red]) == "proven=true"
    for newer in (gate_run("failure", run_id=3), gate_run(None, "queued", run_id=3)):
        assert verdict([green], [newer]) == verdict([newer], [green]) == verdict([newer, green]) == "proven=false"


def test_a_first_parent_that_was_not_main_runs_the_suite(tmp_path):
    assert prove(tmp_path, before="f" * 40) == "proven=false"


@pytest.mark.parametrize("answers", [
    pytest.param({f"commits/{MERGE}": {"parents": [{"sha": BASE}], "commit": {"tree": {"sha": TREE}}}}, id="one parent"),
    pytest.param({f"commits/{MERGE}": {"parents": [{"sha": BASE}, {"sha": HEAD}, {"sha": TREE}],
                                       "commit": {"tree": {"sha": TREE}}}}, id="three parents"),
    pytest.param({f"compare/{BASE}...{HEAD}": {"status": "diverged", "behind_by": 1}}, id="head behind main"),
    pytest.param({f"commits/{HEAD}": {"commit": {"tree": {"sha": "e" * 40}}}}, id="other files"),
    pytest.param({f"commits/{HEAD}/check-runs": {"check_runs": []}}, id="no gate"),
    pytest.param({f"commits/{HEAD}/check-runs": {"check_runs": [gate_run("failure")]}}, id="red gate"),
    pytest.param({f"commits/{HEAD}/check-runs": {"check_runs": [gate_run(None, "in_progress")]}}, id="gate still runs"),
    pytest.param({f"commits/{HEAD}/check-runs": {"check_runs": [gate_run(app=1)]}}, id="gate of another app"),
    pytest.param({f"commits/{HEAD}/check-runs": {"check_runs": [gate_run(name="lint")]}}, id="another check"),
    pytest.param({f"commits/{HEAD}/check-runs": {"check_runs": [gate_run(run_id=1), gate_run("failure", run_id=2)]}},
                 id="newer red gate"),
    pytest.param({f"commits/{HEAD}/check-runs": "not what the API returns"}, id="malformed checks"),
    pytest.param({"check-runs/1/annotations": []}, id="no note"),
    pytest.param({"check-runs/1/annotations": note("side")}, id="tested against another branch"),
    pytest.param({"check-runs/1/annotations": note("main\n")}, id="a branch that only looks like main"),
    pytest.param({"check-runs/1/annotations": note("main") + note("side")}, id="two notes"),
    pytest.param({"check-runs/1/annotations": note("main", title="other")}, id="another note"),
    *(pytest.param({url: None}, id=f"unreadable {label}") for label, url in (
        ("merge", f"commits/{MERGE}"), ("comparison", f"compare/{BASE}...{HEAD}"), ("head", f"commits/{HEAD}"),
        ("checks", f"commits/{HEAD}/check-runs"), ("note", "check-runs/1/annotations"))),
])
def test_anything_else_runs_the_suite(tmp_path, answers):
    assert prove(tmp_path, answers=answers) == "proven=false"
