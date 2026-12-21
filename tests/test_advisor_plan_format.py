"""Format-1 advisor plans and byte-exact recording, through the shipped CLI."""

import hashlib
from pathlib import Path
import subprocess
import sys

import pytest


COMPONENTS = Path(__file__).resolve().parents[1] / "template/agents/components"
TOOL = COMPONENTS / "scripts/advisor-plan-tool.py"
TEMPLATE = COMPONENTS / "assets/plan.md"
OPEN = b"## Open questions\n"
DECISIONS = b"## Decisions\n"
ANSWERS = b"## Answers\n"
TODO = "- [ ] 100% T1 <deliver or verify the outcome> — evidence: pending".encode()
QUESTION = b"- Q1 What belongs in the catalog?\n"


def run(*args, input=None):
    return subprocess.run([sys.executable, "-B", str(TOOL), *map(str, args)],
                          input=input, capture_output=True)


@pytest.fixture
def plan(tmp_path):
    path = tmp_path / "plan.md"
    path.write_bytes(TEMPLATE.read_bytes().replace(OPEN, OPEN + QUESTION))
    return path


def test_template_checks_as_shipped():
    result = run("check", TEMPLATE)
    assert result.returncode == 0, result.stderr.decode()


@pytest.mark.parametrize("old,new,diagnostic", [
    (b"format: 1", b"format: 2", b"front matter"),
    (b"intensity: normal", b"intensity: extreme", b"selected advisor"),
    (b"## Resume", b"## Preface\n\n## Resume", b"Resume first"),
    (b"## Resume", b"Preface\n\n## Resume", b"Resume first"),
    (b"- Blocker:", b"- State:", b"five labeled lines"),
    (b"## Terms\n", b"## Glossary\n", b"fixed sections"),
    (DECISIONS, DECISIONS + b"- D1 Start\n- D1 Stop\n", b"Duplicate record id"),
    (DECISIONS, DECISIONS + b"- No id\n", b"Invalid record in Decisions"),
    (b"## Advisor-decided\n", b"## Advisor-decided\n- No id\n", b"Invalid record in Advisor-decided"),
    (b"## Advisor-decided\n", b"- D1 Start\n\n## Advisor-decided\n- D1 Stop\n", b"Duplicate record id"),
    (OPEN, OPEN + b"- Who verifies?\n", b"Invalid record in Open questions"),
    (b"## In flight\n", b"## In flight\n- No PR id\n", b"Invalid record in In flight"),
    (TODO, b"", b"weights must total 100"),
    (b"100% T1", b"99% T1", b"weights must total 100"),
    (b"100% T1", b"100.0% T1", b"Invalid record in Todo"),
    (b"100% T1", b"0% T1", b"Invalid record in Todo"),
    (b"100% T1", b"T1", b"Invalid record in Todo"),
    (b"- [ ] 100%", b"- [x] 100%", b"needs evidence"),
    (TODO, "- [x] 100% T1 Deliver — evidence: —".encode(), b"needs evidence"),
    (TODO, "- [x] 100% T1 Deliver — evidence: <file>".encode(), b"needs evidence"),
    (b"## Terms\n", b"```text\n## Terms\n", b"intact fenced blocks"),
    (ANSWERS, ANSWERS + b"### Q2 Sample\n~~~~text\nunfinished\n", b"intact fenced blocks"),
    (ANSWERS, ANSWERS + b"| Q2 | answer |\n", b"intact fenced blocks"),
    (ANSWERS, ANSWERS + b"### Q1 Sample\n~~~~text\nexact\n~~~~\n", b"Duplicate record id"),
    (ANSWERS, ANSWERS + b"### Q2 Sample\n~~~~text\nfirst\n~~~~\n"
     b"### Q2 Again\n~~~~text\nsecond\n~~~~\n", b"Duplicate record id"),
    (ANSWERS, ANSWERS + b"### Q2 Sample\n~~~~text\n\n~~~~\n", b"payload is empty"),
    (ANSWERS, ANSWERS + b"### Q2 Sample\n~~~~text\ncontains ~~~~\n~~~~\n", b"fence also occurs"),
    (DECISIONS, DECISIONS + b"### Q2 Sample\n~~~~text\nmisplaced\n~~~~\n", b"intact fenced blocks"),
    (b"## Todo\n", b"## Todo\r\n", b"Use LF"),
    (b"## Todo\n", b"## Todo\n\x00", b"NUL in plan"),
])
def test_checker_rejects_structural_faults(plan, old, new, diagnostic):
    original = plan.read_bytes()
    assert original.count(old) == 1
    plan.write_bytes(original.replace(old, new))
    result = run("check", plan)
    assert result.returncode == 1
    assert diagnostic in result.stderr


@pytest.mark.parametrize("payload", [
    b"First\rsecond\r",
    b"First\r\nsecond\r\n",
    'Café, “Chưa rõ” | `ink` 🏷️'.encode(),
    b"\n## Open questions\n- Q99 Text only\n~~~~~~~\r\n```\n\n",
])
def test_recorder_preserves_payload_and_other_bytes(plan, payload):
    original = plan.read_bytes()
    result = run("record", plan, "Q1", input=payload)
    assert result.returncode == 0, result.stderr.decode()
    saved = plan.read_bytes()
    prefix, block = saved.split(b"\n### Q1 What belongs in the catalog?\n", 1)
    opening, body = block.split(b"\n", 1)
    fence = opening.removesuffix(b"text")
    assert opening == fence + b"text"
    assert set(fence) == {ord("~")} and len(fence) >= 4
    recorded, suffix = body.split(b"\n" + fence + b"\n", 1)
    assert recorded == payload
    assert prefix + suffix == original.replace(QUESTION, b"")
    checked = run("check", plan)
    assert checked.returncode == 0, checked.stderr.decode()


def test_recorder_rejects_unknown_question_or_nul_without_writing(plan):
    original = plan.read_bytes()
    for question, payload in (("Q99", b"no"), ("Q1", b"\x00"), ("Q1", b"")):
        assert run("record", plan, question, input=payload).returncode == 1
        assert plan.read_bytes() == original


def test_recorder_preserves_earlier_answer_and_rejects_unignored_plan(plan):
    assert run("record", plan, "Q1", input=b"prior\r\n").returncode == 0
    initial = plan.read_bytes().replace(OPEN, OPEN + b"- Q2 Another question?\n")
    plan.write_bytes(initial)
    subprocess.run(["git", "init", "-q", str(plan.parent)], check=True)
    result = run("record", plan, "Q2", input=b"second")
    assert result.returncode == 1 and b"not private" in result.stderr
    assert plan.read_bytes() == initial
    (plan.parent / ".gitignore").write_text("*.md\n")
    assert run("record", plan, "Q2", input=b"second").returncode == 0
    assert b"~~~~text\nprior\r\n\n~~~~\n" in plan.read_bytes()


def test_recorder_rejects_indexed_plan_even_when_temporary_path_is_ignored(plan):
    original = plan.read_bytes()
    subprocess.run(["git", "init", "-q", str(plan.parent)], check=True)
    (plan.parent / ".gitignore").write_text("*.md\n")
    subprocess.run(["git", "-C", str(plan.parent), "add", "-f", "plan.md"], check=True)
    result = run("record", plan, "Q1", input=b"private answer")
    assert result.returncode == 1 and b"Plan path is not private" in result.stderr
    assert plan.read_bytes() == original


def test_existing_loose_plan_can_still_be_updated(tmp_path):
    path = tmp_path / "earlier-plan.md"
    original = b"# Earlier plan\r\n"
    path.write_bytes(original)
    update = original + b"New progress\n"
    result = run("save", "earlier-plan", path, hashlib.sha256(original).hexdigest(), input=update)
    assert result.returncode == 0, result.stderr.decode()
    assert path.read_bytes() == update


def test_concurrent_writer_guard_preserves_plan(plan):
    original = plan.read_bytes()
    (plan.parent / ".advisor-plan-write").mkdir()
    result = run("record", plan, "Q1", input=b"answer")
    assert result.returncode == 1 and b"active write guard" in result.stderr
    assert plan.read_bytes() == original


def test_partner_extreme_is_valid(plan):
    plan.write_bytes(plan.read_bytes().replace(b"advisor-associate", b"advisor-partner")
                     .replace(b"intensity: normal", b"intensity: extreme"))
    assert run("check", plan).returncode == 0


def test_completed_todo_and_distinct_decision_ids_are_valid(plan):
    updated = plan.read_bytes().replace(
        TODO, "- [x] 100% T1 Deliver — evidence: result.md".encode())
    updated = updated.replace(DECISIONS, DECISIONS + b"- D1 Publish\n")
    updated = updated.replace(b"## Advisor-decided\n", b"## Advisor-decided\n- D2 Use plain text\n")
    plan.write_bytes(updated)
    assert run("check", plan).returncode == 0


def test_recorder_handles_question_immediately_before_next_heading(plan):
    contents = plan.read_bytes()
    heading = b"## Todo\n"
    start = contents.index(QUESTION) + len(QUESTION)
    end = contents.index(heading)
    plan.write_bytes(contents[:start] + contents[end:])
    result = run("record", plan, "Q1", input=b"Answer\r\n")
    assert result.returncode == 0, result.stderr.decode()
    assert QUESTION not in plan.read_bytes()
    assert b"~~~~text\nAnswer\r\n\n~~~~\n" in plan.read_bytes()
