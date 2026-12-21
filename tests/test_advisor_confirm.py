"""Pin the advisor's Confirm controls and the ADR 0059 restatement."""

import re

import pytest

from _text_oracles import assert_affirmative_clause
from test_advisor_method import ADR_INDEX, MODES, PLAN, ROOT, confirm_section, read
from tests._escalation_oracles import assert_document, assert_section

ADR = ROOT / "docs/decisions/0064-advisor-method.md"
DELIVERY = MODES.with_name("delivery.md")
SPAWNING = MODES.with_name("spawning.md")
SUPERSEDED = ROOT / "docs/decisions/superseded/0059-advisor-method.md"


@pytest.mark.parametrize(("path", "heading"), [
    ("template/agents/skills/advisor-associate/SKILL.md", "Confirm checklist"),
    ("template/agents/components/advisor-domain-design.md", "Key questions to settle"),
], ids=["associate-confirm", "design-questions"])
def test_cb16_confirm_uses_canonical_checklist(path, heading):
    assert_section(read(ROOT / path), path, heading)


def test_q_e5_confirm_uses_the_catalog_and_records_lens_choices():
    text = read(DELIVERY)
    assert_document(text, DELIVERY.relative_to(ROOT).as_posix())
    assert "Preselect triggered lenses by slug and keep confirmed and added lenses in separate plan fields." in text
    implementation = read(PLAN).split("## Implementation\n", 1)[1].split("\n## ", 1)[0]
    assert "- Lenses: <confirmed lens slugs>" in implementation
    assert "- Added lenses: <lens slugs explicitly added at Confirm, or none>" in implementation
    assert "## Lens removals" not in read(PLAN)
    assert "A triggered lens stays in scope unless the user makes a permitted removal with recorded risk and date." in text


def test_confirm_implementation_rule():
    text = read(DELIVERY)
    assert_document(text, DELIVERY.relative_to(ROOT).as_posix())
    assert "concurrency and any per-lens parallelism" in text
    assert "The orchestrator model floor is medium in dispatch mode and medium-high in orchestrate mode." in text
    assert "- Parallelism level: <confirmed level and whether per-lens reviews run in parallel>" in read(PLAN)


def test_confirm_resolves_authoritative_references_before_dispatch():
    assert_document(read(MODES), MODES.relative_to(ROOT).as_posix())
    assert "Resolve optional integrations only from the project's trusted default branch or a trusted installation." in read(MODES)
    assert "Where a project requires a specific charter or gate, withhold the affected dispatch until the trusted rule is available." in read(SPAWNING)
    assert "Without a charter use those built-in briefs." in read(SPAWNING)


def test_confirmed_implementation_reaches_each_brief():
    assert_document(read(SPAWNING), SPAWNING.relative_to(ROOT).as_posix())
    assert "Include quality level, review-round backstop, the item's measurable kill criterion and fallback, concurrency, triggered and added lenses, and per-lens review choice when relevant." in read(SPAWNING)
    associate_delivery = ROOT / "template/agents/skills/advisor-associate/references/delivery.md"
    assert "each item's measurable kill criterion and fallback into the handoff" in read(associate_delivery)
    for role in ("builder", "reviewer"):
        brief = read(MODES.parents[2] / f"orchestrate-work/assets/{role}-brief.md").split("## Confirmed implementation\n", 1)[1].split("\n## ", 1)[0]
        assert "- Quality level: <confirmed level or solid by default>" in brief
        assert "- Review-round backstop: <from the quality-level decision table>" in brief
        assert "- Fallback: <confirmed item fallback or none>" in brief
        assert "- Parallelism: <confirmed concurrency ceiling and whether per-lens review runs in parallel>" in brief


def test_added_lenses_reach_builder_and_reviewer_briefs():
    assert_document(read(SPAWNING), SPAWNING.relative_to(ROOT).as_posix())
    assert "Put added lenses in Added lenses." in read(SPAWNING)


def test_second_opinion_keeps_provider_preference_and_distinct_model_fallback():
    text = read(SPAWNING)
    assert_document(text, SPAWNING.relative_to(ROOT).as_posix())
    assert "Prefer models whose provider differs from the main advisor's when eligible options are available" in text
    assert "When the advisor's provider is the only eligible one, use a distinct model and report that fallback." in text
    assert "`references/briefs.md` (optional integration: orchestrate-work)" in text


def test_confirmed_concurrency_bounds_dispatch_and_per_lens_checks():
    skill = read(MODES.parents[2] / "orchestrate-work/SKILL.md")
    step = next(line for line in skill.splitlines() if line.startswith("2. **Plan.**"))
    assert (
        "Apply the confirmed parallelism level, when present, as an additional concurrency ceiling on dispatch. "
        "Run parallel per-lens checks only when confirmed and within that ceiling and the quota limits, with one landing "
        "reviewer responsible for the whole verdict, review record and status."
    ) in step


def test_review_method_keeps_the_original_0046_followup():
    review_method = read(ADR.parent / "superseded/0053-review-method.md")
    assert (
        "- [ADR 0046](0046-advisor-method.md) remains untouched here and will be "
        "restated in a follow-up pull request to point to this record."
    ) in review_method.splitlines()

def test_0059_keeps_its_answer_format_reference():
    assert "Use the advisor's question formats and authority rules under [ADR 0063](0063-asking-and-authority.md)." in read(ADR)


def test_orchestrator_charter_defines_dispatch_mode():
    charter = read(ROOT / "template/agents/roles/orchestrator/ROLE.md.jinja")
    dispatch = re.search(r"^- \*\*Dispatch mode\*\* (?P<definition>[^\n]+)$", charter, re.M)
    assert dispatch, "The orchestrator charter must define dispatch mode"
    definition = dispatch.group("definition")
    assert "`medium` model tier" in definition
    assert "dispatch from a confirmed plan, read results, and run the gates" in definition


def test_0059_restates_and_indexes_0056():
    index = read(ADR_INDEX)
    assert "| Working with the owner | [0064](0064-advisor-method.md) |" in index
    assert "| [0059](superseded/0059-advisor-method.md) | Advisor method | [0064](0064-advisor-method.md) |" in index
    assert not (ROOT / "docs/decisions/0059-advisor-method.md").exists()
    _, old_metadata, old_body = read(SUPERSEDED).split("---\n", 2)
    _, metadata, body = read(ADR).split("---\n", 2)
    assert 'status: superseded\nsuperseded_by: ["0064"]' in old_metadata
    assert 'supersedes: ["0028", "0029", "0030", "0037", "0045", "0046", "0052", "0056", "0059"]' in metadata
    assert "status: accepted" in metadata.splitlines()
    assert "decision_makers: human" in metadata.splitlines()
    assert re.findall(r"^## (.*)$", body, re.M) == re.findall(r"^## (.*)$", old_body, re.M)
    for unchanged in ("Version rule", "Evaluation Lens", "Vendor rule", "No delegated mode", "Recommendation reminder"):
        regex = rf"^- \*\*{unchanged}\.\*\* .*"
        assert re.search(regex, body, re.M).group(0) == re.search(regex, old_body, re.M).group(0)
    assert "- Capping lenses or skipping applicable lenses for budget: an unexamined applicable lens misses material cases that cause review rounds." in body
    assert "The reviewer first decides" in body or "the reviewer first decides" in body
    assert "This record restates [ADR 0059]" in body


def test_confirm_derives_the_backstop_and_records_a_fallback():
    assert_document(read(DELIVERY), DELIVERY.relative_to(ROOT).as_posix())
    assert "Derive the review-round backstop from the [quality-level decision table]" in read(DELIVERY)
    assert "Record the fallback for each delivery item." in read(DELIVERY)
    assert "- By delivery item: <kill criterion, fallback and evidence that triggers it>" in read(PLAN)
    assert "derive the review-round backstop from the confirmed quality level" in read(ADR).lower()
