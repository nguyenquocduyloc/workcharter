"""Who ranks an ordinary fault at `hardcore` and `extreme`, and why no rank opens a merge."""

import re
from pathlib import Path

import pytest

from _text_oracles import assert_affirmative_match, flat, markdown_section

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / "template/agents"
COMPONENT = AGENTS / "components/quality-levels.md"
COPIES = [COMPONENT, *sorted(AGENTS.glob("skills/*/references/components/quality-levels.md"))]
ORCHESTRATE = AGENTS / "skills/orchestrate-work"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


@pytest.mark.parametrize("copy", COPIES, ids=lambda path: path.relative_to(AGENTS).parts[1])
def test_the_person_settles_a_rank_and_never_opens_a_merge_with_it(copy):
    rule = markdown_section(read(copy), "Who ranks a fault")
    for sentence in (
        # Ordinary faults only: a security fault, a secret or a red check is never the person's to rank.
        "At `hardcore` the person settles the ordinary faults chosen at Confirm: those that block (default), or majors too.",
        "The reviewer proposes a rank, which counts until the answer, and says who is harmed and how.",
        "The answer, one question for each, may raise a fault or settle it among faults that do not block.",
        "Letting through a fault proposed as blocking is a decision over a block.",
    ):
        assert_affirmative_match(rule, re.escape(sentence))


def test_the_orchestrator_and_the_advisor_say_the_same():
    """Issue 208, point 2: an answer of the user never becomes a pass, on either side."""
    running = markdown_section(read(AGENTS / "skills/advisor-partner/references/running.md"), "Faults the user judges")
    assert_affirmative_match(running, r"An answer that would let a fault through that the reviewer proposed as blocking "
                                      r"is a decision to go on")
    assert_affirmative_match(running, r"Never post or ask for a pass because the user accepted the fault")
    severity = flat(markdown_section(read(ORCHESTRATE / "references/findings.md"), "Severity and verdict"))
    assert ("At `hardcore` and `extreme` the user settles the ranks of ordinary faults as "
            "[Who ranks a fault](components/quality-levels.md#who-ranks-a-fault) says.") in severity
    # Only a fix or a new version leads to the verdict that closes a blocking finding; a rank does not.
    assert "[What lifts a block](components/what-lifts-a-block.md)" in severity
    assert ("A blocking finding is closed only by the reviewer's next verdict. A fault in the files needs changed files: "
            "a fix that removes it, or the new version that [When patching stops](quality-levels.md#when-patching-stops) "
            "asks for.") in flat(read(AGENTS / "components/what-lifts-a-block.md"))


def test_both_briefs_carry_the_intensity_and_the_choice():
    line = ("- Intensity and the ordinary faults whose rank the user decides: <`hardcore`: those that block, or majors too; "
            "`extreme`: all; any other intensity: none>")
    for role in ("builder", "reviewer"):
        assert line in read(ORCHESTRATE / f"assets/{role}-brief.md").splitlines(), role
