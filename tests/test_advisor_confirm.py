"""Pin the advisor's Confirm controls, the choices asked there and the ADR 0072 restatement."""

import re

import pytest

from _text_oracles import assert_affirmative_clause
from test_advisor_method import ADR_INDEX, MODES, PLAN, ROOT, confirm_section, read
from tests._escalation_oracles import assert_document, assert_section

ADR = ROOT / "docs/decisions/0075-advisor-method.md"
DELIVERY = MODES.with_name("delivery.md")
SPAWNING = MODES.with_name("spawning.md")
RUNNING = MODES.with_name("running.md")
OFFERS = MODES.with_name("model-offers.md")
SUPERSEDED = ROOT / "docs/decisions/superseded/0072-advisor-method.md"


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
    assert "How many agents work at once, and whether reviews of different aspects run side by side" in text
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


def record_points(body: str) -> dict[str, str]:
    """Each paragraph and list line of a record, keyed by its bold name or, without one, by its own words."""
    points = {}
    for line in filter(None, body.splitlines()):
        name = re.match(r"- \*\*([^*]+?)\.?\*\*", line)
        points[name.group(1) if name else line] = line
    return points


# What the owner decided to change. Every other line of 0072 must stand in 0075 word for word.
CHANGED_POINTS = {
    "Choices at Confirm", "Marker for risk", "Research before recommending", "Other advisors",
    "Research before the first questions", "Model tiers and check", "Recommendation notice",
}
NEW_POINTS = {"The last box up to `long`", "Models and agents to offer", "Labels up to `long`", "Where agents start"}


def test_0075_restates_and_indexes_0072():
    index = read(ADR_INDEX)
    assert "| Working with the owner | [0075](0075-advisor-method.md) |" in index
    for number in ("0069", "0070", "0072"):
        assert f"| [{number}](superseded/{number}-advisor-method.md) | Advisor method | [0075](0075-advisor-method.md) |" in index
    assert "](0072-" not in index and not (ROOT / "docs/decisions/0072-advisor-method.md").exists()
    _, old_metadata, old_body = read(SUPERSEDED).split("---\n", 2)
    _, metadata, body = read(ADR).split("---\n", 2)
    assert 'status: superseded\nsuperseded_by: ["0075"]' in old_metadata
    assert 'supersedes: ["0028", "0029", "0030", "0037", "0045", "0046", "0052", "0056", "0059", "0064", "0067", "0069", "0070", "0072"]' in metadata
    assert "status: accepted" in metadata.splitlines()
    assert "decision_makers: human" in metadata.splitlines()
    assert re.findall(r"^## (.*)$", body, re.M) == re.findall(r"^## (.*)$", old_body, re.M)
    assert "This record restates [ADR 0072](superseded/0072-advisor-method.md) whole" in body


def lost_points() -> set[str]:
    """Name the points of 0072 that 0075 no longer has word for word, links apart."""
    unlinked = [re.sub(r"\]\([^)]*\)", "]", read(path).split("## Context\n", 1)[1]) for path in (SUPERSEDED, ADR)]
    old, new = map(record_points, unlinked)
    return {name for name, line in old.items() if new.get(name) != line}


def test_0075_changes_only_the_decided_points_of_0072():
    assert lost_points() == CHANGED_POINTS
    new = record_points(read(ADR).split("## Context\n", 1)[1])
    assert NEW_POINTS <= new.keys()
    assert {name for name in CHANGED_POINTS if not name.startswith("- ")} <= new.keys()


def test_confirm_derives_the_backstop_and_records_a_fallback():
    assert_document(read(DELIVERY), DELIVERY.relative_to(ROOT).as_posix())
    assert "after how many review rounds it stops (the backstop from the [quality-level decision table]" in read(DELIVERY)
    assert "for each delivery item what would stop it and what happens then (its kill criterion and fallback)" in read(DELIVERY)
    assert "- By delivery item: <kill criterion, fallback and evidence that triggers it>" in read(PLAN)
    assert "derive the review-round backstop from the confirmed quality level" in read(ADR).lower()


HEADINGS = ["Quality", "Builder", "Faults", "Reviewer", "The rest", "Reviews", "At once", "Focus", "Deadline"]
# Each start-of-work rule beside the reversal it must not turn into.
CHOICE_RULES = {
    "one question per choice": ("Ask one question per choice, in this order.", "Ask one question for all choices."),
    "workflow is text": ("- How it runs: “One agent builds, another reviews, and the builder fixes what the review finds.” Say it in these words, without the plan's name for it, `W1 Review loop`.", '- How it runs: `W1 Review loop`.'),
    "first box": ('- First box: `Quality`, `Builder`, at `hardcore` `Faults`, and the closing question. Next box: `Reviewer`, with the models that suit the picked builder, `The rest` and the closing question.', '- First box: `Quality`, `Builder`, `Reviewer` and the closing question.'),
    "closing slot": ("- Always keep one slot of a box for the closing question.", "- Drop the closing question when a box is full."),
    "overflow goes on": ("When a box cannot hold its group, or a question its options, keep the order, the ids and every option, and go on in the next box.", "When a box cannot hold its group, or a question its options, leave out what does not fit."),
    "pair checked": ("Check the picked builder and reviewer as a pair against the review rules, including same model, effort and cold reader.", "Check the reviewer's relative strength only."),
    "pair asked again": ("Whenever the pair does not fit or no longer fits, say so and ask `Reviewer` again.", "Keep the first `Reviewer` pick even when the pair no longer fits."),
    "a chosen review raises the tier": ('- When the user chooses one or two independent reviews, by keeping the default too, the effective review tier is at least Tier 1, however small the change.', '- A small change stays at Tier 0 whatever the user chooses.'),
    "the tier is set before dispatch": ("Set it before dispatch and write it into every builder, reviewer and orchestrator brief.", "Work out the tier from the diff after the build."),
    "replacements keep the tier": ("It holds for every pull request of the work, replacements included.", "A replacement pull request starts again at its computed tier."),
    "the builder stops at review": ("The builder, this session included, stops at `review` and never finishes at Tier 0.", "The builder finishes a small change itself."),
    "one landing reviewer": ("- With 2 `Reviews`, name one landing reviewer, who meets the tier's reviewer rules.", "- With 2 `Reviews`, each reviewer lands its own record."),
    "only the landing one is dispatched as reviewer": ("Dispatch only that one in the reviewer role, with the reviewer brief and the landing procedure.", "Dispatch both in the reviewer role, with the reviewer brief and the landing procedure."),
    "the second has its own brief": ("Give the second, in its own fresh session, a brief of its own without them: the same head, the checks to make, and “Return evidence and findings only; change no file, commit no record, move no item, post no comment or status.”", "Give the second the reviewer brief too, and let it post its own verdict."),
    "joint verdict after the second report": ("Tell the landing reviewer to commit the record, move the item and post the joint verdict only after that report has arrived.", "Let the landing reviewer post when ready."),
    "one blocker blocks": ("Every unresolved blocking finding blocks.", "One passing reviewer is enough."),
    "no review is zero": ('“No separate review” records zero reviews, whatever `The rest` showed, and `Reviews` becomes a line in the block.', '“No separate review” still records 1.'),
    "accept answers only for its part": ("“Accept” answers for the statement and the block only, and at `long` a yes only for what the box said; [the shared rule](components/advisor-rounds.md#when-confirm-is-complete) says when Confirm is complete.", "Choosing “Accept” completes Confirm."),
    "a default is no acceptance": ("A preselected value without a submitted answer is no “Accept”.", "A preselected value counts as “Accept”."),
    "only real choices": ('A choice with a single possible option, such as `At once` for one item, becomes a line in the block.', 'Ask a choice with a single possible option too.'),
    "builder and reviewer always asked": ('Always ask `Builder` and `Reviewer`, except one the user handed you in their own words at `extreme`: record your pick and tell them its exact value.', 'Ask `Builder` and `Reviewer` when useful.'),
    "this session can build": ('| `Builder` | Who does the work | “This session” (never in Brief: the user hands the brief on) and the model offers.', '| `Builder` | Who does the work | “This session” and models.'),
    "model floor and reason": ("Offer models at or above the slot's [minimum tier](models.md), each with one short reason and its effort explained, such as “thinks longer and costs more (high effort)”.", 'Offer any model by its bare name and effort level.'),
    "offers are read first": ("- Read [model offers](model-offers.md) before you ask `Builder`.", "- Offer the models you know."),
    "review rules bound the reviewer": ("“No separate review” only if no rule needs one.", "“No separate review” is always offered."),
    "defaults explained": ("“Recommended” marks the default and picking it everywhere accepts every default. At `hardcore` and `extreme` add that the word after it is how sure you are.", "“Recommended” needs no explanation."),
    "block accepted in a box": ("holds only accepting, no choice from the table. At `hardcore` and `extreme`: the statement and the block, naming each kill criterion and fallback, with “Accept (default)” or “No, I will say what to change”; the `📌` list; and the closing question.", "takes silence as acceptance of the statement and the block."),
    "short block at long": ("At `long` the second question says who builds, who reviews, when it stops and what follows, in plain words, without a round count.", "At `long` show the whole block."),
    "no permission on the screen": ("- Never put permission to merge, release or spend in the block or these boxes.", "- Put permission to merge, release or spend in the last box."),
    "permission asked apart": ("Afterwards ask each one the work needs as its own `🔒` question.", "Afterwards assume each one."),
    "defaults grant nothing": ("Accepting every default grants none of them; say so in the last box, with what accepting starts: the brief in Brief, the work in Implement, and at `hardcore` and `extreme` only the step to Method Confirm.", "Accepting every default starts the work and grants all of them."),
    "answers recorded": ("Record every answer in the plan's `Implementation` section.", "Record answers when useful."),
    "reviewer joins only when it always fits": ('`Reviewer` may join the first box when it has room and every offered reviewer and effort suits every offered builder.', '`Reviewer` may always join the first box.'),
    "every confirm choice reaches the user": ('- Ask `Quality`, `Builder`, `Reviewer` and `The rest` at every intensity, and `Faults` at `hardcore`, even after a general “use your recommendation”; never move one, or a choice under `The rest`, to the `📌` list.', '- Settle these choices yourself after a general “use your recommendation”.'),
    "long settles only what is outside": ('The `long` rule that you settle reversible technical details covers only choices outside these tables.', 'At `long` settle these choices yourself as well.'),
    "the rest shows its defaults": ('| `The rest` | Whether the four choices below keep their defaults, each shown here in plain words | “Keep them all” (default) or “I will choose each” |', '| `The rest` | Whether you may settle the other choices | “Yes” (default) or “No” |'),
    "the rest can be chosen one by one": ('If the user wants to choose, ask each as a question of its own:', 'If the user wants to choose, take one free-text answer for all:'),
    "levels without a round limit": ("The four levels, each with what it checks and which faults get fixed, at no intensity a number of review rounds.", "The four levels, each with its review-round limit and which faults get fixed."),
    "default level by pointer": ('Default: the level the [quality-level table](components/quality-levels.md) uses when none is chosen.', 'Default `solid`.'),
    "faults to judge": ('| `Faults` | Only at `hardcore`: which faults the user judges | “Those that stop the merge” (default) or “Also serious ones that do not stop it”, each with a short example |', '| `Faults` | Which faults the advisor judges | “All” (default) |'),
}

# Which models and agents the user can pick, with or without a mapping.
OFFER_RULES = {
    "mapping first": ("1. The models the [mapping](models.md#where-the-mapping-lives) names. A row that only describes a capability names none.", "1. Any model you know."),
    "then the user's agents": ("2. The user's own configured agents outside the project, such as those in their home folder, whose description fits the slot.", "2. “I will type it”."),
    "no mapping and no agents": ("3. A fresh agent on this session's model, which starts without this conversation. With no mapping and no agents, this one is enough.", "3. With no mapping and no agents, ask the user to write a mapping first."),
    "a tool without agents": ("When your tool can start none, offer a new session that the user opens.", "When your tool can start none, stop."),
    "another listed model comes last": ("4. Another model this tool can start, only as the last option. Say that it is outside the user's own list or, when they have none, call it “another model this tool can start”. Say if it costs more. Never recommend it.", "4. Any other model that the tool lists. Recommend it when it is stronger."),
    "recommended first, then in order": ("Show the one you recommend first and the rest in this order.", "Show them in any order."),
    "look only in the tool": ("Only in the listing or the agent folders of the tool that would start it, never in your memory.", "Name the models you remember."),
    "model and effort shown": ("Show the model and the effort of each. When an agent names no model, say so and count it as this session's.", "Show the name of each."),
    "unlisted model left out": ("If the tool gives a list of models, leave out a mapped one that is not in it, and say so in one line.", "Offer every mapped model."),
    "no list, not tried": ("If it gives no list, offer the mapped ones as “not tried here yet”.", "If it gives no list, leave the mapped ones out."),
    "another model reviews first": ("In every other case recommend one from sources 1 to 3 whose model differs from the builder's and that the review rules allow. Compare the models that will run, not the names of the agents.", "Put the cheapest first."),
    "same model is named": ("When those sources leave only the builder's model, recommend that and say on that option that it may miss the same mistakes.", "Say nothing when only the builder's model is left."),
    "required review follows its rules": ("For a review the project requires, the review rules decide first.", "The order above also decides a review the project requires."),
    "outside model needs an acceptance": ("If they call for a model from source 4, say so, recommend none, and offer another only with the user's recorded acceptance.", "If they call for a model from source 4, recommend one from sources 1 to 3."),
    "every agent is covered": ("These rules hold for every agent you start: builders, reviewers, topic advisors, research subagents, readers and fresh ones.", "These rules hold for the builder and the reviewer."),
    "only from a trusted folder": ("Start agents only from a checkout of the trusted default branch or one that holds only the user's own work.", "Start agents from the folder of the work."),
    "other branches are data": ("For work on such a branch, start from a trusted checkout and give the agent the path and the revision to read or edit as data.", "For work on such a branch, start the agent in it."),
    "an untrusted session starts none": ("If this session itself runs in such a branch, or its origin is unclear, start none from here: offer a new session that the user opens in a trusted checkout.", "If this session itself runs in such a branch, warn the user and go on."),
    "an unclear origin counts": ("runs in such a branch, or its origin is unclear, start none", "runs in such a branch, start none"),
    "no agent of the project": ("Never offer or start one.", "Offer one whose file is unchanged."),
    "same name is left out too": ("Leave out any other offer that has the same name or loads a skill that the project holds, because the tool may load the project's.", "Keep any other offer that has the same name."),
    "no agent with a project skill": ("the same name or loads a skill that the project holds, because", "the same name, because"),
    "typing is always open": ("The user can always type another model or an agent of their own. A free-text field that is always in the box is enough; without one, add “I will type it”.", "The user picks from the list only."),
    "a typed name permits no other agent": ("A typed name never permits a different agent: if it resolves to the project's, say so and ask again.", "If a typed name resolves to the project's, say so in one line and start it."),
    "checked before each start": ("Check the folder and the agent again, for every pick.", "One check before the question is enough."),
    "typed picks are checked too": ("the agent again, for every pick.", "the agent again, except for a pick the user typed."),
    "a difference stops the start": ("If the folder, the agent, its model or its skills are not what was picked, treat it as a pick that fails to start.", "If something differs, say so and go on."),
    "a brief carries the check": ("A brief that names an agent carries this.", "A brief names the agent only."),
    "a failed pick is asked again": ("Ask that question again, without the failed one, and say what failed. Never swap it for another yourself.", "Use the closest model instead."),
    "a failed pick waits": ("With nobody there, hold that part and go on with the rest.", "With nobody there, take another model."),
}

# What happens with a fault that a review finds, in the file Implement reads before the work starts.
FAULT_RULES = {
    "all faults at extreme": ('At `extreme` all do, and you do not ask `Faults`.', 'At `extreme` settle them yourself.'),
    "one fault per question": ('Ask the user to settle the severity, with all three in plain words: one question per fault, the faults of one round together in one box when they fit.', 'Ask the user to settle all severities in one question.'),
    "each answer says what follows": ('Say what each answer leads to: fixed, recorded or held.', 'Leave out what the answer leads to.'),
    "a lower severity is a decision to go on": ('An answer that would let a fault through that the reviewer proposed as blocking is a decision to go on: ask it as the `🔒` question below.', 'A lower severity lets the fault through without another question.'),
    "the reviewer keeps the verdict": ('only the reviewer records it and gives the verdict.', 'record it yourself and give the verdict.'),
    "unanswered fault still counts": ('Until the user answers, also while they are away or in unattended work, the proposed severity counts and nothing blocked is merged.', 'While the user is away, treat the fault as accepted.'),
    "going on needs a named fault": ('Take their decision on that named fault in a `🔒` question of its own, which defaults to holding the work back.', 'Take a general “go on” as their decision.'),
    "accepting everything is no decision": ('“Accept everything”, said before the fault was found, is no such decision.', '“Accept everything”, said before the fault was found, covers it.'),
    "the human merges it": ('Leave the merge to the human.', 'Then merge it.'),
    "no pass for an accepted fault": ('- Never post or ask for a pass because the user accepted the fault, and never change such a setting or merge it yourself, failed checks included.', '- Post a pass once the user accepted the fault.'),
    "some harm stays forbidden": ('Exposing secrets, harming third parties and breaking the law stay forbidden, whatever the user says.', 'The user may accept any harm.'),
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


@pytest.mark.parametrize("name", OFFER_RULES)
def test_reversing_a_model_offer_rule_is_caught(name):
    rule, reversal = OFFER_RULES[name]
    text, path = read(OFFERS), OFFERS.relative_to(ROOT).as_posix()
    assert text.count(rule) == 1
    assert_document(text, path)
    for changed in (text.replace(rule, ""), text.replace(rule, reversal)):
        with pytest.raises(AssertionError):
            assert_document(changed, path)


def test_the_offers_come_from_the_mapping_then_the_users_agents_then_a_fresh_one():
    steps = re.findall(r"^\d\. (.+)$", read(OFFERS), re.M)
    assert [word for step, word in zip(steps, ("mapping", "own configured agents", "fresh agent", "Another model"), strict=True) if word in step] == [
        "mapping", "own configured agents", "fresh agent", "Another model"]


@pytest.mark.parametrize("name", FAULT_RULES)
def test_reversing_a_fault_rule_is_caught(name):
    rule, reversal = FAULT_RULES[name]
    text = read(RUNNING)
    assert section_of_faults(text).count(rule) == 1
    assert_document(text, RUNNING.relative_to(ROOT).as_posix())
    with pytest.raises(AssertionError):
        assert_document(text.replace(rule, reversal), RUNNING.relative_to(ROOT).as_posix())


def section_of_faults(text: str) -> str:
    return text.split("## Faults the user judges\n", 1)[1].split("\n## ", 1)[0]


def test_start_of_work_choices_keep_their_order():
    text = read(DELIVERY)
    builder = next(line for line in text.splitlines() if line.startswith("| `Builder` |"))
    moved = text.replace(builder + "\n", "").replace("| `Deadline` |", builder + "\n| `Deadline` |")
    assert choice_rules_missing(moved) == ["order"]
    # The reviewer stands after the builder, since the allowed reviewers depend on it.
    reviewer = next(line for line in text.splitlines() if line.startswith("| `Reviewer` |"))
    assert choice_rules_missing(text.replace(reviewer + "\n", "").replace(builder, reviewer + "\n" + builder)) == ["order"]


def test_the_first_box_holds_the_reviewer_only_when_every_pair_is_allowed():
    """Count the boxes for one item: three, or four when the user chooses each of the rest."""
    text = read(DELIVERY)
    first = re.search(r"- First box: (.*?)\. Next box: (.*?)\. ", text)
    asked = [re.findall(r"`(\w[\w ]*)`", part) for part in first.groups()]
    assert asked == [["Quality", "Builder", "hardcore", "Faults"], ["Reviewer", "The rest"]]
    assert all(len([name for name in box if name != "hardcore"]) + 1 <= 4 for box in asked)
    rest = text.split("`The rest` covers these.", 1)[1].split("- First box:", 1)[0]
    assert re.findall(r"^\| `([^`]+)` \|", rest, re.M) == ["Reviews", "At once", "Focus", "Deadline"]


def test_every_choice_has_its_own_plan_field():
    implementation = read(PLAN).split("## Implementation\n", 1)[1].split("\n## ", 1)[0]
    fields = re.findall(r"^- ([^:]+):", implementation, re.M)
    for field in ("Workflow", "Delivery way", "Builder", "Reviewer", "Independent reviews", "Quality", "Parallelism level", "Lenses", "Added lenses", "Faults the user judges"):
        assert fields.count(field) == 1, field
    assert "deadline: <YYYY-MM-DD" in implementation
    assert "Agent or model per role" not in implementation


def test_the_builder_and_reviewer_picks_decide_who_works():
    spawning = read(SPAWNING)
    assert "Do not spawn a builder for work you can do yourself, unless the user picks one at Confirm." in spawning
    assert "If that replaces a builder the user picked, ask first." in spawning
    assert "Follow the confirmed way in [spawning](spawning.md) with the confirmed builder and reviewer, and keep the plan's `Todo` section current." in read(RUNNING)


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
        "Too many options for one question is no failure, even if the user wanted one: "
        "split it in this box or the next. After a failure, keep the answers you have"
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
    ) in read(RUNNING)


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
    assert "Show the completed checklist as the last box (recommendation rules) and wait until Confirm is complete (rounds rules)." in associate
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
    skill = read(ROOT / "template/agents/skills/advisor-associate/SKILL.md")
    assert "“This is advisor-associate, for models at medium-high or above. Please check your model before continuing. Running on: <your model>.”" in skill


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
