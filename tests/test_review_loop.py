"""The review loop: who may finish what, when a version blocks, and what the lead does not have to read."""
import re
from pathlib import Path

import pytest

from _text_oracles import assert_affirmative_match, flat, markdown_section

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "template/agents/skills/orchestrate-work"


def read(name):
    path = SKILL / name
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def part(name, heading):
    text = read(name)
    assert f"\n## {heading}\n" in text, f"{name} has no section {heading}"
    return markdown_section(text, heading)


def block(name, header):
    return flat(read(name).split(f"[{header}]\n", 1)[1].split("[END]", 1)[0].split("\n\n## ", 1)[0])


def words(*names):
    return sum(len(read(name).split()) for name in names)


# Each sentence decides one case in which an agent could otherwise pass, merge or clear too much.
DECIDING = (
    ("SKILL.md", r"In Orchestrate mode you may make a unit yourself that is all Tier 0 and has no work item, never one that touches text telling "
                 r"people or agents what to do; if step 5 raises its tier, a builder takes it over\."),
    ("references/tier-0.md", r"Only without a work item, the builder's brief may allow this finish in advance\."),
    ("SKILL.md", r"The reviewer \(the builder at tier 0\) finishes the review, never you except as that builder\."),
    ("references/request-review.md", r"If it already finished in advance, that self-check is no review, whatever it posted\. "
                                     r"A success it posted must not stand for a merge:"),
    ("references/request-review.md", r"\*\*From round 2 on,\*\* add the block under \[Later rounds\]\(fix-loop\.md#later-rounds\)\."),
    ("assets/tier-0-finish.md", r"rank what you found by \"Severity and verdict\" in `<orchestrate-work>/references/findings\.md`,"),
    ("assets/tier-0-finish.md", r"Only if both leave Tier 0 does it follow the lines below, with that version as the prepared SHA and the other fields from its brief\."),
    ("references/findings.md", r"\*\*Older\*\* means that the same input, or the same check, fails in the same way on the base:"),
    ("references/findings.md", r"resolves to Record, unless the change makes it newly reachable, wider or relied on\."),
    ("references/findings.md", r"A secret that the change touches or relies on is never older\."),
    ("references/findings.md", r"A merge gate that needs it green stays shut\."),
    ("references/findings.md", r"Only where the project's root rules on the default branch or the confirmed brief say so, a test-only "
                               r"improvement resolves to Record once the required behaviour is independently shown to work\."),
    ("references/findings.md", r"A loosened test is no improvement\."),
    ("references/briefs.md", r"Before you send a brief, check its instructions against the rules and the confirmed decisions, their "
                             r"exceptions included\. Correct a mismatch and say what is still uncertain\."),
    ("references/fix-loop.md", r"A changed word in a rule is no typo\."),
    ("references/fix-loop.md", r"The note helps you choose among the ways that section names\. It adds no round and no other way\."),
    ("references/fix-loop.md", r"when a fresh review of the current version confirms that every red-line defect is remedied;"),
    ("references/fix-loop.md", r"when a finding was dismissed with nothing fixed, when harm lies outside the change \(a published "
                               r"secret\), or when a permission is missing\. Until they decide, no agent merges, and the finding "
                               r"stays open and the verdict `blocking`, unless \[What lifts a block\]\(components/what-lifts-a-block\.md\) says otherwise\."),
    ("references/fix-loop.md", r"Only the builder with evidence, or a reviewer, may dispute a finding, never the lead\."),
    ("references/fix-loop.md", r"Each finding is adjudicated once and goes over in the reviewer's own words\."),
    ("references/finish-review.md", r"Of two reviewers in one round, only the strict one posts, once for both\."),
    ("references/request-review.md", r"The strict reviewer always finishes: when both lists are with you, send it the second one, unedited, "
                                     r"for the one verdict and the one status in its own name: one round\. If the second is not done in "
                                     r"the time the brief sets, the strict one goes on alone and says so\."),
    ("references/merge.md", r"The one exception is an exact revert that changes no data and publishes nothing, of a change that fixed "
                            r"no security, data-loss or authority defect: there, above Tier 0 an independent reviewer still gives the verdict,"),
)


@pytest.mark.parametrize(("name", "rule"), DECIDING)
def test_the_sentence_that_decides_a_case_stands_where_its_reader_acts(name, rule):
    assert_affirmative_match(read(name).replace("**", "") if r"\*\*" not in rule else read(name), rule)


def test_the_advance_finish_needs_its_line_in_the_brief_and_no_work_item():
    brief = read("assets/builder-brief.md")
    line = block("assets/builder-brief.md", "ONLY WITHOUT A WORK ITEM, WHEN TIER 0 IS LIKELY")
    assert "finish it without a message from me" in line
    assert "or a line above allows that in advance." in flat(brief)


def test_two_reviewers_pass_only_together_and_only_one_posts():
    two = block("assets/reviewer-brief.md", "ONLY WITH TWO REVIEWERS, IN ROUND 1 AT TIER 2")
    for rule in (
        "First send me your findings and verdict; land and post nothing.",
        "every finding at its higher rank, one verdict, a `pass` only when both pass.",
        "You are the second model: read and judge, then end there.",
        "You are the strict reviewer: finish for both in your own name.",
        "If none came by <time>, finish alone and say so.",
    ):
        assert rule in two
    lead = flat(part("references/request-review.md", "Who reviews"))
    assert "Neither sees the other's findings before sending its own." in lead
    assert "Later, or without a second model, it works alone." in lead


def test_a_lead_fills_a_brief_without_opening_the_files_it_names():
    using = flat(part("references/briefs.md", "Using the templates"))
    assert "A path in a template is for the reader of that brief." in using
    assert "the levels `prototype`, `usable` (default), `solid`, `polished`, and the order when patching stops: cut, promise less, one different method." in using
    for name in ("SKILL.md", "references/briefs.md"):
        assert not re.search(r"\]\([^)]*(?:quality-levels|look-it-up)\.md", read(name)), f"{name} sends the lead to a component"


def test_a_clean_pass_opens_no_fix_loop_file():
    end = part("references/request-review.md", "When the verdict is back")
    assert len(end.split()) <= 80
    assert "](" not in end, "the end of the review request sends a lead with a clean pass to another file"
    assert "leaves nothing to fix, hold or dispute: open no file on the fix loop." in flat(end)
    assert "it never holds up a merge that the policy allows." in flat(end)
    step = next(line for line in read("SKILL.md").splitlines() if line.startswith("7. "))
    assert "After a clean `pass` that is enough. Otherwise open `references/findings.md` and `references/fix-loop.md`" in step


def test_a_fix_brief_carries_what_the_rules_require():
    section = part("references/fix-loop.md", "Fix brief")
    block = flat(re.search(r"```\n(.*?)```", section, re.S)[1])
    assert len(block.split()) <= 80
    for rule in (
        "Findings to fix: <thread id, place, proposed fix>.",
        "what else is broken for the same reason:",
        "look up the cause and write the question, source and version, what you use or reject, and why. Without this line the change is blocked.",
        "Blocking verdicts so far: <number>. The first brief still holds, except:",
    ):
        assert rule in block
    assert "send the builder the [fix brief](#fix-brief)" in read("references/fix-loop.md")


def test_a_later_round_keeps_the_red_lines_and_the_exact_version():
    fenced = re.search(r"```\n(.*?)```", part("references/fix-loop.md", "Later rounds"), re.S)[1]
    for rule in (
        "the red lines on the whole change, and missing evidence.",
        "Tests, checks and CI run on this exact version.",
        "name the version of each older result.",
        "They stay open, and your verdict stays `blocking`, unless `<orchestrate-work>/references/components/what-lifts-a-block.md` says otherwise.",
        "The version changed, so compute the tier again:",
    ):
        assert rule in flat(fenced)


def test_what_a_lead_and_a_reviewer_read_stays_bounded():
    """Before this rule set a lead read 8,728 words after the build, also after a clean pass."""
    common = ("references/request-review.md", "assets/reviewer-brief.md", "references/reviewer-strength.md",
              "references/components/quality-levels.md")
    assert all(read(name) for name in common)
    assert words(*common, "references/review-tiers.md") <= 7358
    assert words(*common) <= 7358 - 1000
