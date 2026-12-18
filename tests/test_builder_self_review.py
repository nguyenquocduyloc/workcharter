"""Keep the builder's self-review before its hand-over in step with review-work; no agent runs."""
import re
from pathlib import Path

import pytest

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
    assert re.search(pattern, " ".join(text.split()), re.I), pattern


def test_the_builder_charter_self_reviews_before_the_docs_hand_over():
    charter = read("template/agents/roles/builder/ROLE.md")
    step_4 = steps(charter)["4"]
    rule(step_4, r"before step 5.*self-review your diff")
    rule(step_4, r"no `review\.md`.*no verdict")
    rule(step_4, r"triggered lenses in `agents/skills/case-breakdown/references/selection\.md`")
    rule(step_4, r"tests.*fail-on-base.*rule mutation.*retired-term grep.*reread prose")
    rule(step_4, r"fix blockers/majors until none remain.*at most 2 passes.*report per lens.*list minors")
    assert charter.index(step_4) < charter.index(steps(charter)["5"])


def test_review_work_separates_builder_self_review_from_independent_review():
    skill = read("template/agents/skills/review-work/SKILL.md")
    preamble = skill.split("\n1. ", 1)[0]
    rule(preamble, r"(?:must not|cannot).*role that (?:built|implemented)")
    rule(preamble, r"builder's self-review uses triggered lenses in `case-breakdown` and its charter checks")
    rule(preamble, r"no `review\.md`, no verdict")
    rule(preamble, r"defer.*`Docs to update:`.*completion.*criteria.*after the docs return")
    checklist = steps(skill)
    for number, pattern in (
        ("1", r"cold-reader.*brief.*pull request.*diff"),
        ("2", r"explicit security pass.*review-security"),
        ("3", r"Pass 1.*check\.py.*test command yourself.*task coverage map"),
        ("4", r"Pass 2.*acceptance criterion.*runnable evidence.*triggered lenses"),
        ("5", r"Pass 3.*trace every factual claim.*case-breakdown table"),
        ("6", r"refute-or-promote.*reproduction.*static proof"),
        ("7", r"review\.md.*Land the record, then post the status"),
    ):
        rule(checklist[number], pattern)
    with pytest.raises(AssertionError, match="duplicate numbered steps"):
        steps("1. first\n1. second\n")


def test_the_builder_brief_asks_for_the_self_review_and_its_result():
    brief = read("template/agents/skills/orchestrate-work/assets/builder-brief.md")
    block = brief.split("## Before your final report\n", 1)[1].split("\n## ", 1)[0]
    for pattern in (
        r"review your own work first",
        r"at most 2 self-passes.*stopping when no blocker or major remains",
        r"agents/skills/case-breakdown/references/selection\.md.*`## Builder self-check`.*`## Mechanical checks`",
        r"each success criterion.*committed head",
        r"list.*file.*brief did not name",
        r"fail-on-base",
        r"mutation.*skipped only when docs-only or no test suite",
        r"retired terms.*reread every sentence",
        r"list remaining minors in your report instead of looping",
        r"no review record",
        r"Tier 1 and 2.*independent review.*after your report",
    ):
        rule(block, pattern)
    report = brief.split("## Final report", 1)[1]
    rule(report, r"self-review report per triggered lens.*found and fixed.*remaining minors")
