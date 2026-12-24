"""Builders and reviewers look things up at three fixed moments: the rule, its short forms and its pointers."""
import json
import re
from pathlib import Path

import pytest

from _text_oracles import assert_affirmative_match

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "template/agents"
COMPONENT = "components/look-it-up.md"
QUALITY = "components/quality-levels.md"
SKILL = "skills/orchestrate-work/SKILL.md"
FIX_LOOP = "skills/orchestrate-work/references/briefs.md"
BUILDER_BRIEF = "skills/orchestrate-work/assets/builder-brief.md"
REVIEWER_BRIEF = "skills/orchestrate-work/assets/reviewer-brief.md"
REVIEW_WORK = "skills/review-work/SKILL.md"
DEFAULT = r"Where to look: <official sources \(what the tool's makers publish\), also when the plan says nothing; or this computer only; or the open web, official sources first>"

# The question comes before the way to build it: whether something does this already.
FIRST = r"Look before you write: first ask whether something does this already \(this project, the options of what is installed, then official docs\), and only then how to build it\."
TURNED = [("first ask whether something does this already", "first ask how to build it"),
          ("first ask whether", "only then ask whether"), ("and only then how", "and first of all how"),
          ("Look before you write: first ask whether something does this already", "Look before you write"),
          ("Look before", "Look after"), ("the options of what is installed, ", "")]

# id: file, the words that carry the rule, and small wrong changes to them.
RULES = {
    "new": (COMPONENT, r"\*\*Before you build something new:\*\*", [("Before you build", "After you build")]),
    "first-question": (COMPONENT, FIRST, TURNED),
    "builder-first-question": (BUILDER_BRIEF, FIRST, TURNED),
    "outside": (COMPONENT, r"\*\*Before you rely on, or state, how an outside tool, library or platform behaves,\*\*",
                [("Before you rely on, or state,", "Before you state")]),
    "cause": (COMPONENT, r"or act on a fault whose cause no error or local run shows\.",
              [("or act on", "but not when you act on")]),
    "failed-fix": (COMPONENT, r"\*\*Before the next fix, after one failed fix:\*\* a pushed fix after which CI or a reviewer still sees the fault",
                   [("after one failed fix", "after two failed fixes"), ("CI or a reviewer", "CI")]),
    "default": (COMPONENT, r"Without one, use only official outside sources\.",
                [("only official outside sources", "the open web"), ("Without one, use", "Without one, do not use")]),
    "blocks": (COMPONENT, r"After a failed fix, a missing line blocks as missing evidence\.",
               [("line blocks", "line never blocks"), ("After a failed fix, a", "Never: a")]),
    "reviewer-first": (COMPONENT, r"before you read the builder's lines, decide from the change and past findings where a moment applied\.",
                       [("before you read", "after you read")]),
    "builder-moments": (BUILDER_BRIEF, r"at three moments: before you build something new .*?; before you rely on, or state, how an outside tool, library or platform behaves, or act on a fault whose cause is not shown; and before the next fix after one failed fix",
                        [("after one failed fix", "after two failed fixes"), ("Look things up instead", "Do not look things up instead")]),
    "builder-default": (BUILDER_BRIEF, DEFAULT, [("also when the plan says nothing; or", "or"), ("Where to look: <official sources", "Where to look: <the open web")]),
    "builder-blocks": (BUILDER_BRIEF, r"A missing line after a failed fix blocks\.", [("fix blocks", "fix does not block")]),
    "reviewer-default": (REVIEWER_BRIEF, DEFAULT, [("also when the plan says nothing; or", "or")]),
    "reviewer-blocks": (REVIEWER_BRIEF, r"A missing line after a failed fix is \"Required evidence missing\" and blocks\.",
                        [("and blocks", "and does not block"), ("a failed fix is", "two failed fixes is")]),
    "level-table": (QUALITY, r"After one failed fix \(.*?\), the builder looks up the cause before the next fix and leaves the one-line record its brief asks for; a missing line is Required evidence missing\. This comes before the method change below and does not replace it\.",
                    [("After one failed fix", "After two failed fixes"), ("and does not replace", "and replaces")]),
    "fix-loop": (FIX_LOOP, r"After one failed fix, start no further fix round without its \[look-up\]\(components/look-it-up\.md\) line\.",
                 [("After one", "After two"), ("start no further", "start a further")]),
    "orchestrator": (SKILL, r"This covers what is open before the build; the builder goes on from there at the moments in \[Look it up\]",
                     [("the builder goes on", "the builder does not go on")]),
    # Named, not linked: the charter has to stand in a project that removed the skill.
    "reviewer-charter": ("roles/reviewer/ROLE.md", r"The \"Look it up\" rule in `review-work` binds you as well as the builder\.",
                         [("binds you", "does not bind you")]),
    "review-pass": (REVIEW_WORK, r"First decide from the change and the history of findings where a moment in \[Look it up\]\(references/components/look-it-up\.md\) applied, then open the source that decides it, for your findings and for what you let pass\.",
                    [("First decide", "Do not first decide"), ("and for what you let pass", "")]),
}
LINKS = (SKILL, FIX_LOOP, REVIEW_WORK, "roles/builder/ROLE.md")


@pytest.mark.parametrize("name", RULES)
def test_the_rule_stands_and_a_small_wrong_change_fails(name):
    path, pattern, changes = RULES[name]
    text = (AGENTS / path).read_text(encoding="utf-8")
    assert_affirmative_match(text, pattern)
    for old, new in changes:
        assert old in text, old
        with pytest.raises(AssertionError):
            assert_affirmative_match(text.replace(old, new), pattern)


@pytest.mark.parametrize("path", LINKS)
def test_each_consumer_links_the_copy_of_the_component(path):
    source = AGENTS / path
    targets = re.findall(r"\]\(([^)#]*look-it-up\.md)\)", source.read_text(encoding="utf-8"))
    assert len(targets) == 1, targets
    assert (source.parent / targets[0]).read_bytes() == (AGENTS / COMPONENT).read_bytes()


def test_the_two_skills_carry_the_component():
    manifest = json.loads((AGENTS / "components/manifest.json").read_text(encoding="utf-8"))
    assert manifest["look-it-up.md"] == ["orchestrate-work", "review-work"]
    assert "`<orchestrate-work>/references/components/look-it-up.md`" in (AGENTS / REVIEWER_BRIEF).read_text(encoding="utf-8")
