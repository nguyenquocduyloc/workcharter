"""Keep the builder's self-review before its hand-over in step with review-work; no agent runs."""
import re
from pathlib import Path

import pytest
from _text_oracles import assert_affirmative_match

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def steps(text):
    """Keep step numbers meaningful while allowing wrapped paragraphs."""
    found = re.findall(r"(?ms)^(\d+)\. (.*?)(?=^\d+\. |^## |\Z)", text)
    numbers = [number for number, _ in found]
    assert len(numbers) == len(set(numbers)), f"duplicate numbered steps: {numbers}"
    return dict(found)


def rule(text, pattern):
    assert_affirmative_match(text, pattern)


def test_the_builder_charter_self_reviews_before_handing_over():
    charter = read("template/agents/roles/builder/ROLE.md")
    step_4 = steps(charter)["4"]
    rule(step_4, r"Build in small commits with tests; run checks and tests")
    rule(step_4, r"Log decisions/dead ends in the pull request \(durable ones in `memory/`\)")
    rule(step_4, r"before step 5, self-review your diff \(no `review\.md`, no verdict\)")
    rule(step_4, r"sweep `agents/skills/case-breakdown/references/selection\.md` once for triggered lenses plus trigger-gated checks")
    rule(step_4, r"tests, fail-on-base, triggered mutation, retired-term grep, prose reread")
    rule(step_4, r"fix what you can in at most 2 self-passes\. Report per lens and hand over all remaining findings as open")
    assert charter.index(step_4) < charter.index(steps(charter)["5"])


def test_the_builder_brief_asks_for_the_self_review_and_its_result():
    brief = read("template/agents/skills/orchestrate-work/assets/builder-brief.md")
    block = brief.split("## Before your final report\n", 1)[1].split("\n## ", 1)[0]
    for pattern in (
        r"Run at most 2 builder self-passes",
        r"Hand over any remaining findings as open \(what, where and what you tried\)",
        r"agents/skills/case-breakdown/references/selection\.md.*once before your self-passes.*load only the triggered and added `lens-\*\.md` files.*`## Builder self-check`.*`## Mechanical checks`",
        r"trigger-gated checks \(every check runs when its method's trigger fires\)",
        r"each success criterion met on the version you hand over, with the command and its result; read your whole diff against the base and list any file you changed that this brief did not name",
        r"Run the project's checks and tests yourself.*fail-on-base",
        r"when the change adds a rule, check, or test that a test can pin, mutate each one at a time in a disposable scratch copy and confirm a test fails \(`mutation`; not loaded for docs-only changes or projects without a test suite\)",
        r"Grep for retired terms, leftover placeholders, secrets, personal paths, or forbidden tool/model names, and reread every sentence you wrote for a single unambiguous meaning and zero contradictions with existing rules",
        r"Commit, re-run checks and report the remaining findings",
        r"Write no review record\. Then stop: a separate review starts after your report\. Never post `agent-review`, unless I send you a message that tells you to finish at Tier 0, or a line above allows that in advance",
    ):
        rule(block, pattern)
