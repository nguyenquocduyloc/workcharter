"""Pin the advisor's Confirm controls, the choices asked there and the ADR 0069 restatement."""

import re

import pytest

from _text_oracles import assert_affirmative_clause
from test_advisor_method import ADR_INDEX, MODES, PLAN, ROOT, confirm_section, read
from tests._escalation_oracles import assert_document, assert_section

ADR = ROOT / "docs/decisions/0070-advisor-method.md"
DELIVERY = MODES.with_name("delivery.md")
SPAWNING = MODES.with_name("spawning.md")
SUPERSEDED = ROOT / "docs/decisions/superseded/0069-advisor-method.md"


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
    assert "Include workflow, quality level, the confirmed builder and reviewer, number of independent reviews and, with 2, the landing reviewer and [the rule for 2 `Reviews`](delivery.md#choices-at-confirm) copied in full, review-round backstop, the item's measurable kill criterion and fallback, concurrency, triggered and added lenses, and per-lens review choice when relevant." in read(SPAWNING)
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


def test_0070_restates_and_indexes_0069():
    index = read(ADR_INDEX)
    assert "| Working with the owner | [0070](0070-advisor-method.md) |" in index
    assert "| [0069](superseded/0069-advisor-method.md) | Advisor method | [0070](0070-advisor-method.md) |" in index
    assert not (ROOT / "docs/decisions/0069-advisor-method.md").exists()
    _, old_metadata, old_body = read(SUPERSEDED).split("---\n", 2)
    _, metadata, body = read(ADR).split("---\n", 2)
    assert 'status: superseded\nsuperseded_by: ["0070"]' in old_metadata
    assert 'supersedes: ["0028", "0029", "0030", "0037", "0045", "0046", "0052", "0056", "0059", "0064", "0067", "0069"]' in metadata
    assert "status: accepted" in metadata.splitlines()
    assert "decision_makers: human" in metadata.splitlines()
    assert re.findall(r"^## (.*)$", body, re.M) == re.findall(r"^## (.*)$", old_body, re.M)
    for unchanged in ("Version rule", "Evaluation Lens", "Vendor rule", "Permission stays apart", "Second opinion"):
        regex = rf"^- \*\*{unchanged}\.\*\* .*"
        assert re.search(regex, body, re.M).group(0) == re.search(regex, old_body, re.M).group(0)
    # The hardcore gates change by exactly one exception the owner decided.
    exception = (
        " When no form of it can run and the user refused any permission one needs, the advisor says what it tried and what "
        "blocks it, and the user chooses to wait or to go on without that result. This waives only that comparison: both "
        "Confirms follow in full, and the comparison becomes the first step of the work."
    )
    gates = r"^- \*\*Hardcore gates\.\*\* .*"
    new_gates = re.search(gates, body, re.M).group(0)
    assert new_gates.count(exception) == 1
    assert new_gates.replace(exception, "") == re.search(gates, old_body, re.M).group(0)
    assert "- Capping lenses or skipping applicable lenses for budget: an unexamined applicable lens misses material cases that cause review rounds." in body
    assert "The reviewer first decides" in body or "the reviewer first decides" in body
    assert "This record restates [ADR 0069]" in body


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
    "a chosen review raises the tier": ("- When the user chooses one or two independent reviews, the effective review tier is at least Tier 1, however small the change.", "- A small change stays at Tier 0 whatever the user chooses."),
    "the tier is set before dispatch": ("Set it before dispatch and write it into every builder, reviewer and orchestrator brief.", "Work out the tier from the diff after the build."),
    "replacements keep the tier": ("It holds for every pull request of the work, replacements included.", "A replacement pull request starts again at its computed tier."),
    "the builder stops at review": ("The builder, this session included, stops at `review` and never finishes at Tier 0.", "The builder finishes a small change itself."),
    "one landing reviewer": ("- With 2 `Reviews`, name one landing reviewer, who meets the tier's reviewer rules.", "- With 2 `Reviews`, each reviewer lands its own record."),
    "only the landing one is dispatched as reviewer": ("Dispatch only that one in the reviewer role, with the reviewer brief and the landing procedure.", "Dispatch both in the reviewer role, with the reviewer brief and the landing procedure."),
    "the second has its own brief": ("Give the second, in its own fresh session, a brief of its own without them: the same head, the checks to make, and “Return evidence and findings only; change no file, commit no record, move no item, post no comment or status.”", "Give the second the reviewer brief too, and let it post its own verdict."),
    "joint verdict after the second report": ("Tell the landing reviewer to commit the record, move the item and post the joint verdict only after that report has arrived.", "Let the landing reviewer post when ready."),
    "one blocker blocks": ("Every unresolved blocking finding blocks.", "One passing reviewer is enough."),
    "no review is zero": ("“No separate review” records zero reviews, and `Reviews` becomes a line in the block.", "“No separate review” still records 1."),
    "accept answers only for its part": ("“Accept” answers for the statement and the block only; [the shared rule](components/advisor-rounds.md#when-confirm-is-complete) says when Confirm is complete.", "Choosing “Accept” completes Confirm."),
    "a default is no acceptance": ("A preselected value without a submitted answer is no “Accept”.", "A preselected value counts as “Accept”."),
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
        "Once every required confirmation is complete, run the work the plan's `Implementation` section names at once, without asking again, "
        "except for each `🔒` permission and each point that is [the user's](questions.md#who-decides-an-open-point), or a `Reviewer` that no longer fits."
    ) in read(MODES)


ROUNDS = "template/agents/components/advisor-rounds.md"
COMPLETE = "components/advisor-rounds.md#when-confirm-is-complete"
COMPLETE_RULES = {
    "every mode, box and chat": ("In every mode, across boxes and chat: Confirm (in Explain, accepting the restated objective)", "In that box: Confirm"),
    "every question answered": ("is complete only when every question of the round is answered.", "is complete once the user accepts the statement."),
    "a changed answer reopens": ("If any answer, a veto in the `📌` list or the closing question included, changes the statement, the block or the list, restate what changed and ask for acceptance again.", "An acceptance stands whatever a later answer changes."),
    "a withdrawn change asks nothing": ("If the user withdraws or postpones the change, so that all three stay exactly as accepted, say so and go on without asking again.", "Ask for acceptance again even when the user withdraws the change."),
    "method confirm follows": ("Required Method Confirm still follows. No brief or work starts before that.", "Work starts at once."),
    "own answer needed": ("The statement and the block always need the user's own answer.", "Silence accepts the statement and the block."),
    "delegation is no answer": ("A general delegation (“do what you think best”) is no such answer.", "A general delegation is such an answer."),
    "a list passed over is accepted": ("The `📌` list and the closing question count as answered when the user has seen them and replies without naming them: the list is accepted and nothing is added.", "The `📌` list stays unanswered until the user names it."),
    "not shown is not silence": ("While either is still to be shown, or its box is still open, it is unanswered.", "A list still to be shown counts as accepted."),
}


def complete_section(text: str) -> str:
    return text.split("\n## When Confirm is complete\n", 1)[1].split("\n## ", 1)[0]


def confirm_state(section: str, steps: list[dict[str, str]], intensity: str = "long") -> str:
    """Follow the shipped rule through steps, one per box or chat message shown.

    A step maps each question to "accept", "change", "withdrawn" (a change taken back or postponed),
    "delegate", "ok", "" (seen, passed over) or "open" (box still open).
    """
    on = {name for name, (rule, _) in COMPLETE_RULES.items() if rule in section}
    # A rule tied to one box cannot see the answers given in the next one or in chat.
    seen = steps if "every mode, box and chat" in on else [step for step in steps if "accept" in step][:1]
    answers = {question: answer for step in seen for question, answer in step.items()}
    # Each box has its own closing question, so a later answer never settles an earlier box's change.
    outstanding: list[str] = []
    for step in seen:
        if step.get("accept") == "accept":
            outstanding = []  # Accepting again covers every change made before it.
        taken_back = [question for question, answer in step.items() if answer == "withdrawn"]
        outstanding = [question for question in outstanding if question not in taken_back]
        outstanding += [question for question, answer in step.items() if answer == "change"]
    if answers.get("accept") == "delegate" and "delegation is no answer" not in on:
        answers["accept"] = "accept"
    if answers.get("accept") != "accept" and "own answer needed" in on:
        return "wait"
    if "a changed answer reopens" in on and outstanding:
        return "ask again"
    if "withdrawn" in answers.values() and "a withdrawn change asks nothing" not in on:
        return "ask again"
    if "every question answered" in on:
        for question in ("list", "closing"):
            answer = answers.get(question, "open")
            if answer == "open" and "not shown is not silence" in on:
                return "wait"
            if answer == "" and "a list passed over is accepted" not in on:
                return "wait"
    if intensity in ("hardcore", "extreme") and "method confirm follows" in on:
        return "method confirm"
    return "complete"


def box_steps(size: int, veto: str, closing: str, first_closing: str = "") -> list[dict[str, str]]:
    """Lay the last group out in boxes that each keep one slot for a closing question."""
    questions = [("accept", "accept"), ("list", veto)]
    boxes = [dict(questions[at:at + size - 1]) for at in range(0, len(questions), size - 1)]
    return [box | {"closing": closing if box is boxes[-1] else first_closing} for box in boxes]


CHAT = [{"accept": "accept", "list": "open", "closing": "open"}]  # The box failed after “Accept”.


@pytest.mark.parametrize("size", [2, 3, 4])
def test_a_changed_answer_reopens_confirm_at_every_box_size(size):
    section = complete_section(read(ROOT / ROUNDS))
    assert len(box_steps(size, "ok", "ok")) == (2 if size == 2 else 1)
    assert confirm_state(section, box_steps(size, "ok", "ok")) == "complete"
    assert confirm_state(section, box_steps(size, "", "")) == "complete"
    assert confirm_state(section, box_steps(size, "change", "")) == "ask again"
    assert confirm_state(section, box_steps(size, "ok", "change")) == "ask again"
    assert confirm_state(section, box_steps(size, "open", "open")) == "wait"
    assert confirm_state(section, box_steps(size, "ok", "ok"), "hardcore") == "method confirm"
    rule, reversal = COMPLETE_RULES["a changed answer reopens"]
    assert confirm_state(section.replace(rule, reversal), box_steps(size, "change", "")) == "complete"


def test_a_change_in_the_first_box_outlives_the_next_closing_answer():
    section = complete_section(read(ROOT / ROUNDS))
    for later in ("", "ok"):
        steps = box_steps(2, "ok", later, first_closing="change")
        assert [step["closing"] for step in steps] == ["change", later]
        assert confirm_state(section, steps) == "ask again"
        assert confirm_state(section, [*steps, {"accept": "accept"}]) == "complete"
        assert confirm_state(section, [*steps, {"closing": "withdrawn"}]) == "complete"
    rule, reversal = COMPLETE_RULES["a changed answer reopens"]
    assert confirm_state(section.replace(rule, reversal), box_steps(2, "ok", "ok", first_closing="change")) == "complete"


def test_an_answer_moved_to_chat_still_counts():
    section = complete_section(read(ROOT / ROUNDS))
    assert confirm_state(section, CHAT) == "wait"
    assert confirm_state(section, [*CHAT, {"list": "change", "closing": ""}]) == "ask again"
    assert confirm_state(section, [*CHAT, {"list": "", "closing": ""}]) == "complete"
    assert confirm_state(section, [{"accept": "", "list": "ok", "closing": "ok"}]) == "wait"


@pytest.mark.parametrize("size", [2, 3, 4])
def test_a_withdrawn_change_goes_on_without_another_question(size):
    section = complete_section(read(ROOT / ROUNDS))
    steps = [*box_steps(size, "change", ""), {"list": "withdrawn"}]
    assert confirm_state(section, steps[:-1]) == "ask again"
    assert confirm_state(section, steps) == "complete"
    rule, reversal = COMPLETE_RULES["a withdrawn change asks nothing"]
    assert confirm_state(section.replace(rule, reversal), steps) == "ask again"


def test_a_general_delegation_does_not_complete_confirm():
    section = complete_section(read(ROOT / ROUNDS))
    steps = [{"accept": "delegate", "list": "ok", "closing": ""}]
    assert confirm_state(section, steps) == "wait"
    rule, reversal = COMPLETE_RULES["delegation is no answer"]
    assert confirm_state(section.replace(rule, reversal), steps) == "complete"


def test_a_rule_tied_to_one_box_misses_the_next_box_and_chat():
    section = complete_section(read(ROOT / ROUNDS))
    rule, reversal = COMPLETE_RULES["every mode, box and chat"]
    narrow = section.replace(rule, reversal)
    assert confirm_state(narrow, box_steps(2, "change", "")) != "ask again"
    assert confirm_state(narrow, [*CHAT, {"list": "change", "closing": ""}]) != "ask again"


@pytest.mark.parametrize("name", COMPLETE_RULES)
def test_reversing_a_confirm_completion_rule_is_caught(name):
    rule, reversal = COMPLETE_RULES[name]
    text = read(ROOT / ROUNDS)
    assert complete_section(text).count(rule) == 1
    assert_document(text, ROUNDS)
    with pytest.raises(AssertionError):
        assert_document(text.replace(rule, reversal), ROUNDS)


def test_both_advisors_point_to_the_one_completion_rule():
    associate = read(ROOT / "template/agents/skills/advisor-associate/SKILL.md")
    assert "Show the completed checklist and wait until Confirm is complete (rounds rules)." in associate
    assert "- Normal-path read: `references/components/advisor-rounds.md`" in associate
    assert f"In every mode, Explain included, [the shared rule]({COMPLETE}) says when acceptance is complete." in read(MODES)
    assert f"Once [understanding Confirm is complete]({COMPLETE}), present each method choice" in read(MODES.with_name("hardcore.md"))
    for path in ("advisor-associate/SKILL.md", "advisor-partner/references/delivery.md", "advisor-partner/references/modes.md"):
        assert "ask for acceptance again" not in read(ROOT / "template/agents/skills" / path)


CHOSEN_REVIEW_RULES = [
    (SPAWNING, "When the user chose one or two independent reviews, every builder, reviewer and orchestrator brief says: “Effective review tier: at least Tier 1, by the user's choice. The builder stops at `review`; nobody confirms or finishes this work at Tier 0.”",
     "Give each brief the tier computed from the diff."),
    (SPAWNING, "The fresh independent reviewer (with 2, only the landing one) posts the required status where applicable.",
     "Each reviewer posts the required status."),
    (ROOT / "template/agents/skills/advisor-associate/references/delivery.md",
     "When the user wants an independent review, the effective review tier is at least Tier 1, however small the change: set it before work starts and write it into the brief. The builder, this session included, stops at `review`; only the reviewer records and posts the verdict.",
     "A small change stays at Tier 0 even when the user wants a review."),
    (SPAWNING, "Outside a governed workflow, get fresh independent verification for substantive or risky work, and always when the user chose a review, and report any check you could not obtain.",
     "Outside a governed workflow, get fresh independent verification only for substantive or risky work."),
    (ROOT / "template/agents/skills/advisor-partner/references/modes.md",
     "reviewed as its effective tier and every review choice at Confirm require,", "reviewed as its computed tier requires,"),
    (ROOT / "template/agents/skills/advisor-associate/references/delivery.md",
     "the confirmed quality level, any review or reviewer the user chose, and each item's measurable kill criterion and fallback into the handoff.",
     "and each item's measurable kill criterion and fallback into the handoff; the recipient picks the quality level and the reviewer."),
]


@pytest.mark.parametrize(("path", "rule", "reversal"), CHOSEN_REVIEW_RULES, ids=[
    "partner-briefs", "partner-status", "associate", "partner-ungoverned", "partner-done", "associate-brief"])
def test_a_chosen_review_is_never_finished_below_the_choice(path, rule, reversal):
    text, name = read(path), path.relative_to(ROOT).as_posix()
    assert text.count(rule) == 1
    assert_document(text, name)
    for changed in (text.replace(rule, ""), text.replace(rule, reversal)):
        with pytest.raises(AssertionError):
            assert_document(changed, name)


def test_the_review_procedure_honors_a_briefed_tier():
    """The advisors rely on this: a tier in the brief is a floor the builder cannot go below."""
    procedure = read(ROOT / "template/agents/skills/orchestrate-work/references/finish-review.md")
    assert "or the briefed tier) is above that review, push nothing, post nothing" in procedure
    assert "The builder stops at `review` above Tier 0" in procedure


def test_the_associate_opens_with_a_plain_banner():
    assert "1. Start with a plain banner in the user's language" in read(ROOT / "template/agents/skills/advisor-associate/SKILL.md")


def test_the_advisor_charter_takes_accept_in_the_box_as_acceptance():
    charter = read(ROOT / "template/agents/roles/advisor/ROLE.md")
    done_when = next(line for line in charter.splitlines() if line.startswith("done_when: "))
    assert done_when == (
        "done_when: the owner has explicitly accepted the shared understanding, "
        "by accepting in the question box or in chat, a lettered answer included, and the confirmed work is delivered "
        "the way the statement names, with every brief self-contained for the agent that receives it; "
        "a decision that needed a record is an ADR with considered options and consequences"
    )


def test_the_decision_record_keeps_permission_out_of_the_choices():
    record = read(ADR)
    assert "Permission to merge, release or spend never sits in the block or in these questions." in record
    assert "Accepting every default grants none of them." in record
    assert "Builder and reviewer are always separate questions." in record
