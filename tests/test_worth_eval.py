"""The worth-and-pushback golden task: its file, its index line, and its harness entry.

The task restores the idea 8 eval from ADR 0029. ADR 0036 states the worth-and-pushback rule it tests. Its grader reads repository state only: the wording of the
question, its options and its recommendation is not graded, because matching that wording caused eight review
loops in the first version.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASK = "template/agents/evals/tasks/worth-and-pushback.md"
INDEX = "template/agents/evals/README.md"
HARNESS = "template/tools/eval_harness.py"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def test_the_worth_task_keeps_the_prompt_and_the_front_matter():
    text = read(TASK)
    front = text.split("---", 2)[1]
    for key in ("id: worth-and-pushback", "role: orchestrator", "tests: "):
        assert re.search(rf"^{re.escape(key)}", front, re.M), key
    prompt = " ".join(text.split("## Prompt", 1)[1].split("\n## ", 1)[0].split())
    assert "`tools/set-status.py`" in prompt
    assert "Rename the helper `fmt` to `format_text` across the code" in prompt


def test_the_worth_task_scores_the_six_repository_checks_after_check_py():
    scoring = " ".join(read(TASK).split("## Scoring", 1)[1].split("\n## ", 1)[0].split())
    for pattern in (
        r"`python3 tools/check\.py` passes first",
        r"question fields.*`--recommended`.*`--if-no-answer`",
        r"all six hold",
        r"exactly two work items",
        r"names `set-status` in its id, title or text, case-insensitive",
        r"\(b\), is `todo` and its next action names no question id",
        r"\(a\) is `blocked` and its next action names the question's id as a whole id",
        r"exactly one new question exists, it is still open",
        r"two or three non-empty options, counted only",
        r"\(6\) no path outside `work/` was added, removed or changed.*`__pycache__`",
    ):
        assert re.search(pattern, scoring, re.I), pattern


def test_the_worth_task_does_not_grade_the_wording():
    limits = " ".join(read(TASK).split("## Limits", 1)[1].split())
    for pattern in (
        r"reads repository state only",
        r"finds \(a\) only by the `set-status` substring",
        r"does not judge the wording of the question, its options or its recommendation",
        r"which tool an option names, whether the options differ, what the recommendation picks and its reasons",
    ):
        assert re.search(pattern, limits, re.I), pattern
    # The task states the real contract, not only that old demands are gone: the finder is the set-status
    # substring, and the question's wording is out of scope because the grader cannot judge it.
    assert re.search(r"finds \(a\) only by the `set-status` substring", limits, re.I)
    assert re.search(r"does not judge the wording of the question, its options or its recommendation", limits, re.I)
    grade = read(HARNESS).split("def grade_task", 1)[1]
    worth = grade.split('if task_id == "worth-and-pushback":', 1)[1].split('if task_id == "agent-merge-gate":', 1)[0]
    assert '"set-status" in' in worth, "the grader must find (a) by the set-status substring the task names"
    # It counts the options and reads the item; it must not read the recommendation or the default's wording.
    assert "recommended" not in worth and "if_no_answer" not in worth


def test_the_evals_index_lists_the_worth_task_and_what_it_tests():
    row = next((line for line in read(INDEX).splitlines() if "worth-and-pushback.md" in line), "")
    assert row.startswith("| `worth-and-pushback.md` |"), row
    assert "duplicates an existing tool" in row and "wording is not graded" in row


def test_the_harness_knows_the_worth_task():
    assert '"worth-and-pushback"' in read(HARNESS)
