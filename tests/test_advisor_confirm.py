"""Pin the advisor's Confirm controls, the choices asked there and the ADR 0067 restatement."""

import re

import pytest

from _text_oracles import assert_affirmative_clause
from test_advisor_method import ADR_INDEX, MODES, PLAN, ROOT, confirm_section, read
from tests._escalation_oracles import assert_document, assert_section

ADR = ROOT / "docs/decisions/0069-advisor-method.md"
DELIVERY = MODES.with_name("delivery.md")
SPAWNING = MODES.with_name("spawning.md")
SUPERSEDED = ROOT / "docs/decisions/superseded/0067-advisor-method.md"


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
    assert "How many agents work at once, and whether lens reviews run side by side" in text
    assert "any orchestrator with its model" in text
    models = read(MODES.with_name("models.md"))
    assert "| orchestrator | medium-high |" in models and "| orchestrator (dispatch), builder, Tier 1 reviewer | medium |" in models
    assert "- Parallelism level: <confirmed level and whether per-lens reviews run in parallel>" in read(PLAN)


def test_confirm_resolves_authoritative_references_before_dispatch():
    assert_document(read(MODES), MODES.relative_to(ROOT).as_posix())
    assert "Resolve optional integrations only from the project's trusted default branch or a trusted installation." in read(MODES)
    assert "Where a project requires a specific charter or gate, withhold the affected dispatch until the trusted rule is available." in read(SPAWNING)
    assert "Without a charter use those built-in briefs." in read(SPAWNING)


def test_confirmed_implementation_reaches_each_brief():
    assert_document(read(SPAWNING), SPAWNING.relative_to(ROOT).as_posix())
    assert "Include workflow, quality level, number of independent reviews and, with 2, the landing reviewer and [this rule](delivery.md#choices-at-confirm), review-round backstop, the item's measurable kill criterion and fallback, concurrency, triggered and added lenses, and per-lens review choice when relevant." in read(SPAWNING)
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
    assert "Use the advisor's question formats and authority rules under [ADR 0066](0066-asking-and-authority.md)." in read(ADR)


def test_orchestrator_charter_defines_dispatch_mode():
    charter = read(ROOT / "template/agents/roles/orchestrator/ROLE.md.jinja")
    dispatch = re.search(r"^- \*\*Dispatch mode\*\* (?P<definition>[^\n]+)$", charter, re.M)
    assert dispatch, "The orchestrator charter must define dispatch mode"
    definition = dispatch.group("definition")
    assert "`medium` model tier" in definition
    assert "dispatch from a confirmed plan, read results, and run the gates" in definition


def test_0069_restates_and_indexes_0067():
    index = read(ADR_INDEX)
    assert "| Working with the owner | [0069](0069-advisor-method.md) |" in index
    assert "| [0067](superseded/0067-advisor-method.md) | Advisor method | [0069](0069-advisor-method.md) |" in index
    assert not (ROOT / "docs/decisions/0067-advisor-method.md").exists()
    _, old_metadata, old_body = read(SUPERSEDED).split("---\n", 2)
    _, metadata, body = read(ADR).split("---\n", 2)
    assert 'status: superseded\nsuperseded_by: ["0069"]' in old_metadata
    assert 'supersedes: ["0028", "0029", "0030", "0037", "0045", "0046", "0052", "0056", "0059", "0064", "0067"]' in metadata
    assert "status: accepted" in metadata.splitlines()
    assert "decision_makers: human" in metadata.splitlines()
    assert re.findall(r"^## (.*)$", body, re.M) == re.findall(r"^## (.*)$", old_body, re.M)
    for unchanged in ("Version rule", "Evaluation Lens", "Vendor rule", "No delegated mode", "Hardcore gates"):
        regex = rf"^- \*\*{unchanged}\.\*\* .*"
        assert re.search(regex, body, re.M).group(0) == re.search(regex, old_body, re.M).group(0)
    assert "- Capping lenses or skipping applicable lenses for budget: an unexamined applicable lens misses material cases that cause review rounds." in body
    assert "The reviewer first decides" in body or "the reviewer first decides" in body
    assert "This record restates [ADR 0067]" in body


def test_confirm_derives_the_backstop_and_records_a_fallback():
    assert_document(read(DELIVERY), DELIVERY.relative_to(ROOT).as_posix())
    assert "The review-round backstop from the [quality-level decision table]" in read(DELIVERY)
    assert "each delivery item's kill criterion and fallback, in plain words" in read(DELIVERY)
    assert "- By delivery item: <kill criterion, fallback and evidence that triggers it>" in read(PLAN)
    assert "derive the review-round backstop from the confirmed quality level" in read(ADR).lower()


HEADINGS = ["Quality", "Builder", "Reviewer", "Reviews", "At once", "Lenses", "Deadline"]
# Each start-of-work rule beside the reversal it must not turn into.
CHOICE_RULES = {
    "one question per choice": ("Ask one question per choice, in this order.", "Ask one question for all choices."),
    "workflow is text": ("- `Workflow`: `W1 Review loop`. One agent builds, another reviews, and the builder fixes what the review finds.", "- `Workflow`: ask which one."),
    "first box": ("- First box: `Quality`, `Builder`, `Reviewer` and the closing question. The rest follow, each box with its closing question.", "- First box: `Quality`, `Lenses`, `Deadline` and the closing question."),
    "closing slot": ("- Always keep one slot of a box for the closing question.", "- Drop the closing question when a box is full."),
    "overflow goes on": ("When a box cannot hold its group, or a question its options, keep the order, the ids and every option, and go on in the next box.", "When a box cannot hold its group, or a question its options, leave out what does not fit."),
    "pair checked": ("Check the picked builder and reviewer as a pair against the review rules, including same model, effort and cold reader.", "Check the reviewer's relative strength only."),
    "pair asked again": ("Whenever the pair does not fit or no longer fits, say so and ask `Reviewer` again.", "Keep the first `Reviewer` pick even when the pair no longer fits."),
    "one landing reviewer": ("- With 2 `Reviews`, name one landing reviewer.", "- With 2 `Reviews`, each reviewer lands its own record."),
    "same head": ("Both review the same head.", "Each may review a different head."),
    "joint verdict after both": ("Only the landing reviewer, who meets the tier's reviewer rules, commits the record, moves the item and posts the joint verdict, after both reports and once conflicting answers are reconciled.", "Either reviewer posts a verdict when ready."),
    "other reviewer reports only": ("Brief the other to return its report only.", "Let the other post its own verdict too."),
    "one blocker blocks": ("One open blocking finding blocks.", "One passing reviewer is enough."),
    "no review is zero": ("“No separate review” records zero reviews, and `Reviews` becomes a line in the block.", "“No separate review” still records 1."),
    "accept completes confirm": ("Choosing “Accept” completes Confirm, up to Method Confirm at `hardcore` and `extreme`.", "Choosing “Accept” does not complete Confirm."),
    "silence is no acceptance": ("Silence, a preselected value without a submitted answer, or general delegation does not.", "Silence, a preselected value without a submitted answer, or general delegation does too."),
    "a changed answer reopens acceptance": ("Nor does “Accept” when another answer in that box (a veto in the `📌` list, or the closing question) changes the statement, the block or the list: restate the change and ask for acceptance again.", "“Accept” stands whatever another answer in that box changes."),
    "only real choices": ("- Ask every choice at every intensity, even after a general “use your recommendation”; never move one to the `📌` list. One with a single possible option, such as `At once` for one item, becomes a line in the block.", "- Ask every choice, also one with a single possible option."),
    "builder and reviewer always asked": ("Always ask `Builder` and `Reviewer`.", "Ask `Builder` and `Reviewer` when useful."),
    "this session can build": ("| `Builder` | Who does the work | “This session” and mapped models.", "| `Builder` | Who does the work | Mapped models."),
    "model floor and reason": ("- Offer models at or above the slot's [minimum tier](models.md), each with effort written out (“medium effort”) and one short reason.", "- Offer any model by its bare name."),
    "no mapping": ("If the mapping names none, offer “Use this session's model” and “I will type it”.", "If the mapping names none, pick a model yourself."),
    "review rules bound the reviewer": ("“No separate review” only if no rule needs one.", "“No separate review” is always offered."),
    "defaults explained": ("“Recommended” marks the default, the word after it is how sure you are, and picking it everywhere accepts every default.", "“Recommended” needs no explanation."),
    "block accepted in a box": ("- The last box holds only accepting, no choice from the table: the statement and the block, naming each kill criterion and fallback, with “Accept (default)” or “No, I will say what to change”; the `📌` list; and the closing question.", "- Take silence as acceptance of the statement and the block."),
    "no permission on the screen": ("- Never put permission to merge, release or spend in the block or these boxes.", "- Put permission to merge, release or spend in the last box."),
    "permission asked apart": ("Afterwards ask each one the work needs as its own `🔒` question.", "Afterwards assume each one."),
    "defaults grant nothing": ("Accepting every default grants none of them; say so in the last box, with what accepting starts: the brief in Brief, the work in Implement, and at `hardcore` and `extreme` only the step to Method Confirm.", "Accepting every default starts the work and grants all of them."),
    "answers recorded": ("Record every answer in the plan's `Implementation` section.", "Record answers when useful."),
}


def choice_rules_missing(text: str) -> list[str]:
    """Name each start-of-work rule the delivery text lost."""
    missing = [name for name, (rule, _) in CHOICE_RULES.items() if rule not in text]
    if re.findall(r"^\| `([^`]+)` \|", text, re.M) != HEADINGS:
        missing.append("order")
    return missing


def test_confirm_asks_each_start_of_work_choice():
    assert_document(read(DELIVERY), DELIVERY.relative_to(ROOT).as_posix())
    assert choice_rules_missing(read(DELIVERY)) == []
    assert "Brief and Implement add the Implementation block and the choices from [delivery](delivery.md#implementation-at-confirm)." in read(MODES)


@pytest.mark.parametrize("name", CHOICE_RULES)
def test_reversing_a_start_of_work_rule_is_caught(name):
    rule, reversal = CHOICE_RULES[name]
    text = read(DELIVERY)
    assert text.count(rule) == 1
    changed = text.replace(rule, reversal)
    assert name in choice_rules_missing(changed)
    with pytest.raises(AssertionError):
        assert_document(changed, DELIVERY.relative_to(ROOT).as_posix())


def test_start_of_work_choices_keep_their_order():
    text = read(DELIVERY)
    builder = next(line for line in text.splitlines() if line.startswith("| `Builder` |"))
    moved = text.replace(builder + "\n", "").replace("| `Deadline` |", builder + "\n| `Deadline` |")
    assert choice_rules_missing(moved) == ["order"]


def test_every_choice_has_its_own_plan_field():
    implementation = read(PLAN).split("## Implementation\n", 1)[1].split("\n## ", 1)[0]
    fields = re.findall(r"^- ([^:]+):", implementation, re.M)
    for field in ("Workflow", "Delivery way", "Builder", "Reviewer", "Independent reviews", "Quality", "Parallelism level", "Lenses", "Added lenses"):
        assert fields.count(field) == 1, field
    assert "deadline: <YYYY-MM-DD" in implementation
    assert "Agent or model per role" not in implementation


def test_the_builder_and_reviewer_picks_decide_who_works():
    spawning = read(SPAWNING)
    assert "Do not spawn a builder for work you can do yourself, unless the user picks one at Confirm." in spawning
    assert "Follow the confirmed way in [spawning](spawning.md) with the confirmed builder and reviewer, and keep the plan's `Todo` section current." in read(MODES)


def test_the_partner_uses_the_case_gate_in_every_mode():
    skill = read(MODES.parents[1] / "SKILL.md")
    assert (
        "Before Confirm, use the case gate in [delivery](references/delivery.md); "
        "in Brief and Implement, read delivery and [spawning](references/spawning.md) in full."
    ) in skill
    assert "Before Confirm, use the [case gate](delivery.md#cases-before-confirm)." in read(MODES)


def test_every_question_goes_in_the_box():
    asking = read(ROOT / "template/agents/components/advisor-asking.md")
    assert (
        "Ask every question in the harness's native question box whenever it has one. "
        "One left over after your advice goes there too."
    ) in asking
    assert (
        "Too many options for one box question is not a failure, even if the user wanted one question: "
        "split it into parts in this box or the next. After a failure, keep the answers you have"
    ) in asking


def test_a_pending_box_call_is_not_a_failed_one():
    asking = read(ROOT / "template/agents/components/advisor-asking.md")
    assert (
        "or the box fails: its call returns an error or no answer. "
        "While answers can still come, a call is pending: wait."
    ) in asking


def test_work_starts_only_once_confirm_is_complete():
    assert (
        "Once Confirm is complete, run the work the plan's `Implementation` section names at once, without asking again, "
        "except for each `🔒` permission or a `Reviewer` that no longer fits."
    ) in read(MODES)


def test_the_advisor_charter_takes_accept_in_the_box_as_acceptance():
    charter = read(ROOT / "template/agents/roles/advisor/ROLE.md")
    done_when = next(line for line in charter.splitlines() if line.startswith("done_when: "))
    assert done_when.startswith(
        "done_when: the owner has explicitly accepted the shared understanding, "
        "by accepting in the question box or in chat, a lettered answer included, and the confirmed work is delivered"
    )


def test_the_decision_record_keeps_permission_out_of_the_choices():
    record = read(ADR)
    assert "Permission to merge, release or spend never sits in the block or in these questions." in record
    assert "Accepting every default grants none of them." in record
    assert "Builder and reviewer are always separate questions." in record
