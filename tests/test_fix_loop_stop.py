"""When patching stops, and what is enough: one rule, in every copy, that a new start cannot reset."""

import re
from pathlib import Path

import pytest

from _text_oracles import assert_affirmative_match, flat, markdown_section

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / "template/agents"
COMPONENT = AGENTS / "components/quality-levels.md"
COPIES = [COMPONENT, *sorted(AGENTS.glob("skills/*/references/components/quality-levels.md"))]
ORCHESTRATE = AGENTS / "skills/orchestrate-work"
COUNT_LINE = ("- Blocking verdicts so far on this goal: <number and their finding threads, or 0; "
              "earlier pull requests, splits and sessions count>. Red checks sent back before a verdict: <number>")
AGREED_LINE = ("- When patching stops: <the fallback the user confirmed for this item, or the order agreed before; "
               "else the order in the decision table>")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


@pytest.mark.parametrize("copy", COPIES, ids=lambda path: path.relative_to(AGENTS).parts[1])
def test_the_count_follows_the_goal_in_every_copy(copy):
    rule = markdown_section(read(copy), "When patching stops")
    for clause in (
        "The count follows it into each new pull request, session and reviewer, "
        "and each part of a split goes on from it by itself.",
        "The goal is one item of the confirmed plan; without a plan, what the user asked for.",
        "Every `blocking` one counts, also for a red check or missing evidence.",
        "Patching stops at the third `blocking` verdict on one goal,",
        "After any choice at most two more verdicts, each an independent review at the required tier and gates.",
        "The rest stays a draft with its open findings; only the person extends it.",
    ):
        assert_affirmative_match(rule, re.escape(clause))


def test_the_count_travels_with_the_work():
    """A fresh builder, reviewer or pull request learns the count from its brief."""
    for role in ("builder", "reviewer"):
        lines = read(ORCHESTRATE / f"assets/{role}-brief.md").splitlines()
        assert COUNT_LINE in lines and AGREED_LINE in lines, role
    record = read(ORCHESTRATE / "references/request-review.md")
    assert_affirmative_match(read(ORCHESTRATE / "references/fix-loop.md"), r"carry the count into every new brief\.")
    assert_affirmative_match(
        record, r"The pull request description, or without one the record and the hand-back, also carries the effective level, "
                r"the number of `blocking` verdicts so far on this goal, and the change's promise and situations\.")
    assert_affirmative_match(
        read(ORCHESTRATE / "SKILL.md"),
        r"Send a scope-reduced replacement through its own review and gates; it goes on with the goal's count\.")


def test_with_nobody_there_the_lead_chooses_and_never_waits():
    rule = markdown_section(read(COMPONENT), "When patching stops")
    choices = re.findall(r"^(\d)\. \*\*(.+?):?\*\*", rule, re.M)
    assert choices == [("1", "Cut"), ("2", "Promise less"), ("3", "One different method")]
    assert_affirmative_match(
        rule, r"With nobody there, or no answer in the agreed time, the lead takes the first that keeps "
              r"the goal and its confirmed success criteria, in this order or the agreed one\.")
    assert_affirmative_match(rule, r"A fallback in the brief may give up a criterion when the user confirmed exactly that\.")
    assert_affirmative_match(rule, r"Whoever notices a missed stop stops then\.")
    assert_affirmative_match(
        rule, r"The lead leaves and reports one clear question, in the project's queue, linked from the draft, "
              r"or without one on the draft\.")
    assert_affirmative_match(rule, r"It goes on with other work and never asks twice\.")
    # A spawned lead queues nothing itself: the question has one place and one hand.
    assert_affirmative_match(
        read(ORCHESTRATE / "references/fix-loop.md"), r"When you were spawned, your parent places the question it asks for\.")
    assert_affirmative_match(rule, r"No choice hands over a held part or merges anything by itself\.")


def test_the_list_of_situations_closes_after_round_one():
    rule = flat(markdown_section(read(COMPONENT), "What is enough"))
    assert "at most ten situations." in rule
    assert "In round 1 the reviewer may add and has the last word. Then it is closed; " \
           "the builder never narrows it." in rule
    assert "After round 1 a new situation blocks only when it breaks the promise or touches a red line." in rule
    # Whoever writes or reviews rule text reads this in the brief.
    for role in ("builder", "reviewer"):
        assert ("Rule text says what to do in uncovered cases: take the choice that can be undone, else stop and report."
                in read(ORCHESTRATE / f"assets/{role}-brief.md")), role


@pytest.mark.parametrize("copy", COPIES, ids=lambda path: path.relative_to(AGENTS).parts[1])
def test_a_short_promise_or_a_bad_fix_hides_nothing(copy):
    """The builder writes the promise, so it cannot leave out a confirmed criterion or the damage of a fix."""
    rule = flat(markdown_section(read(copy), "What is enough"))
    assert "states its promise (with every confirmed success criterion)" in rule
    assert_affirmative_match(rule, r"A fault that blocked before, or that a fix caused, is never new\.")
    assert_affirmative_match(rule, r"The reviewer records others as known limits; they start no round\.")


def test_a_check_makes_no_round_by_itself():
    """No verdict while a check runs, a red one gets one fix before it counts, and no check holds the work for ever."""
    for copy in COPIES:
        rule = markdown_section(read(copy), "When patching stops")
        for clause in (
            "The reviewer gives no verdict while a required check (never `agent-review`) still runs, "
            "and reports without one when the brief's time is over.",
            # A red run before anybody asks for a verdict is ordinary work and is not counted.
            "If one is red when a verdict is asked for, the first time it goes back to the builder and is no round;",
            "the second time, whichever it is, it blocks and counts.",
        ):
            assert_affirmative_match(rule, re.escape(clause))
    assert_affirmative_match(
        read(ORCHESTRATE / "references/fix-loop.md"),
        r"When a check does not end in time and the reviewer reports without a verdict, go on with other work\.")
    brief = read(ORCHESTRATE / "assets/reviewer-brief.md")
    assert "Give no verdict, whatever the merge policy, while the project's required CI checks" in brief
    assert "makes your verdict `blocking` at once" not in brief
    # The rule holds at every tier, so it stands outside the part that a Tier 1 brief deletes.
    assert "required CI checks (never `agent-review`, which is yours)" in brief.split("[ONLY AT TIER 2]")[0]
    assert brief.count("[ONLY AT TIER 2]") == 1
    assert "For a red one, or one that does not end in time, follow “When patching stops”" in brief
    assert "- Wait for required checks at most: <time; when none is named, report at once>" in brief.splitlines()
    assert "Rerun a required check that fails now and then once, on the same head." in read(
        ORCHESTRATE / "assets/builder-brief.md")


# The advisor session owns these files. Exactly these lines may keep the old words until it changes them.
# The first line is the rule itself: it names the old field in order to switch it off.
ELSEWHERE = {
    ("components/quality-levels.md", 'A "Review-round backstop" filled in from a table is no such limit: the stop below holds.'),
    ("assets/plan.md", "- Review-round backstop: <from the quality-level decision table>"),
    ("advisor-partner/references/delivery.md", "(the backstop from the [quality-level decision table]"),
    ("advisor-partner/references/delivery.md", "| The four levels, each with its review-round limit and which faults get fixed."),
    ("advisor-partner/references/hardcore.md", "so the [quality-level backstop](components/quality-levels.md) can apply them."),
    ("advisor-partner/references/spawning.md", "copied in full, review-round backstop, the item's measurable kill criterion"),
    ("advisor-associate/references/delivery.md", "for checks, red lines and the review-round backstop."),
}


def test_no_shipped_text_names_the_old_limits_or_a_chosen_fallback():
    old = re.compile(r"(?i)review-round (?:backstop|limit)|the backstop from the|quality-level backstop|at the backstop|"
                     r"pre-set fallback|hold and fall back|confirmed item fallback|scope-reduced PR (?:gets|starts) a new")
    found = [f"{path.relative_to(ROOT)}:{number}"
             for path in sorted((ROOT / "template").rglob("*"))
             if path.is_file() and path.suffix in {".md", ".jinja", ".py", ".txt"}
             for number, line in enumerate(read(path).splitlines(), 1)
             if old.search(line)
             and not any(path.as_posix().endswith(name) and words in line for name, words in ELSEWHERE)]
    assert not found, found


@pytest.mark.parametrize("copy", COPIES, ids=lambda path: path.relative_to(AGENTS).parts[1])
def test_only_what_the_user_set_in_a_brief_outlives_an_edition(copy):
    """Older templates told people to fill the backstop field from the table: that number is nobody's choice."""
    text = read(copy)
    assert ("A level the confirmed brief names stands, and so does a limit the user set there. "
            'A "Review-round backstop" filled in from a table is no such limit: the stop below holds. ') in text
    assert "The rest follows this edition, in started work too." in text
    assert "A limit or level that the confirmed brief names itself stands" not in text
    assert text.count("ackstop") == 1 and not re.search(r"(?i)old work|older edition|2, 3, 6", text)


KINDS = ("the case that caused it, the normal one, the likeliest misreading, a clash with another rule, "
         "an unattended run")


@pytest.mark.parametrize("path", ["orchestrate-work/assets/builder-brief.md", "orchestrate-work/assets/reviewer-brief.md",
                                  "review-work/SKILL.md"])
def test_who_writes_and_who_closes_the_list_know_its_kinds(path):
    assert KINDS in flat(read(AGENTS / "skills" / path))
