"""Static CB-11 and CB-12 replays and fail-closed pins for the deep grill."""
import re
import subprocess
from pathlib import Path

import pytest

from tests._escalation_oracles import assert_document, sections

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "template/agents/skills/advisor-partner"
REFERENCES = SKILL_DIR / "references"
FAMILIES = (
    "Framing",
    "Appetite and non-goals",
    "Quality scenarios and red lines",
    "Core flows",
    "Options and trade-offs",
    "Devil's advocate and rabbit holes",
    "Cross-cutting concerns and operations",
    "Consequences and reversibility",
    "Proof of done",
)
GRILL = REFERENCES / "hardcore.md"
FAMILY_RULES = REFERENCES / "question-families.md"
ROUNDS = ROOT / "template/agents/components/advisor-rounds.md"
FAMILY_OPENING = (FAMILY_RULES, "Opening")
METHOD_CONFIRM = (GRILL, "Method Confirm")
EXPLANATION = (*METHOD_CONFIRM, "Give each offered method a concrete explanation.",
               "Some offered methods can be left unexplained.")
REPLAY_RULES = {
    "missing-user-pick": (*METHOD_CONFIRM, "Wait for the user's explicit pick at Method Confirm.",
                          "Continue if the user makes no pick."),
    "missing-family": (*FAMILY_OPENING,
                       "Ask at least one question in every family unless the user already answered that family in their own words.",
                       "Skip families at your discretion."),
    "blank-family": (*FAMILY_OPENING, "Treat blank questions and answers as missing.",
                     "A blank question and answer can close a family."),
    "research-only": (*FAMILY_OPENING, "Research informs the question and never satisfies a family on its own.",
                       "Research alone can satisfy a family."),
    "missing-explanations": EXPLANATION,
    "blank-explanations": EXPLANATION,
    "picked-method-not-offered": (*METHOD_CONFIRM, "Validate a pick against the offered options or the user's stated design.",
                                  "Accept any pick without checking which method it names."),
    "delivered-other-method": (*METHOD_CONFIRM, "Use the recorded method for delivery.",
                               "Deliver any method after recording the user's choice."),
}


def read(path):
    return path.read_text(encoding="utf-8")


def check_contract(path, text=None):
    assert_document(read(path) if text is None else text, path.relative_to(ROOT).as_posix())


def test_nine_question_families_in_order_with_purposes_and_examples():
    check_contract(FAMILY_RULES)
    text = read(FAMILY_RULES)
    headings = re.findall(r"^(\d)\. \*\*(.+?)\.\*\*", text, re.M)
    assert [(int(n), name) for n, name in headings] == list(enumerate(FAMILIES, 1))
    for number in range(1, 10):
        body = re.search(rf"(?ms)^{number}\. \*\*.*?(?=^\d\. \*\*|\Z)", text).group(0)
        assert "Purpose:" in body
        assert 2 <= len([line for line in body.splitlines() if line.startswith("   - ")]) <= 4


def test_deep_references_are_lazy_and_long_uses_the_shared_definition():
    skill = read(SKILL_DIR / "SKILL.md")
    check_contract(SKILL_DIR / "SKILL.md")
    check_contract(REFERENCES / "modes.md")
    normal_reads = re.findall(r"Normal-path read: `([^`]+)`", skill)
    assert "references/components/advisor-long.md" in normal_reads
    for filename in ("hardcore.md", "question-families.md", "extreme.md"):
        assert f"references/{filename}" not in normal_reads
        assert (REFERENCES / filename).is_file()


@pytest.fixture
def design_replay():
    # A domain-neutral instructional-design task. Each family is covered by a
    # question and the user's own answer. Research is evidence, not an answer.
    turns = [
        ("Framing", "Who will use this course?", "New staff"),
        ("Appetite and non-goals", "How long may it take?", "One hour"),
        ("Quality scenarios and red lines", "What must work?", "No audio required"),
        ("Core flows", "What sequence should a learner follow?", "Read, practice, check"),
        ("Options and trade-offs", "Can existing worksheets serve?", "Compare them"),
        ("Devil's advocate and rabbit holes", "What failure matters most?", "An ambiguous answer key"),
        ("Cross-cutting concerns and operations", "Who maintains it?", "The facilitator"),
        ("Consequences and reversibility", "May it require a subscription?", "No"),
        ("Proof of done", "What evidence counts?", "One learner completes a sample"),
    ]
    candidates = {
        "a": "Worked examples: demonstrate a task, then ask the learner to repeat it.",
        "b": "Scenario practice: present a problem and compare the response to a rubric.",
    }
    return [
        ("families", [(family, question, ("user", answer)) for family, question, answer in turns]),
        ("explain", candidates),
        ("understanding_confirm", "Accepted"),
        ("method_question", list(candidates)),
        ("user_pick", "b"),
        ("delivery", "b"),
    ]


def test_cb11_design_replay_explains_methods_and_waits_for_the_user(design_replay):
    for path in (GRILL, FAMILY_RULES, ROUNDS):
        check_contract(path)
    validate_design_replay(design_replay)


def assert_replay_rule(source, heading, clause):
    assert clause in sections(source).get(heading, ()), f"missing replay rule: {clause}"


def check_replay_rule(mutation):
    path, heading, clause, reversal = REPLAY_RULES[mutation]
    assert path.is_file(), f"missing replay contract: {path.name}"
    source = read(path)
    assert_replay_rule(source, heading, clause)
    check_contract(path, source)
    return source, heading, clause, reversal


@pytest.mark.parametrize("mutation", REPLAY_RULES)
def test_cb11_shipped_clauses_reject_deleted_or_reversed_rules(mutation):
    source, heading, clause, reversal = check_replay_rule(mutation)
    for replacement in ("", reversal):
        with pytest.raises(AssertionError, match="missing replay rule"):
            assert_replay_rule(source.replace(clause, replacement, 1), heading, clause)


@pytest.mark.parametrize("mutation", REPLAY_RULES)
def test_cb11_replay_validator_rejects_invalid_events(design_replay, mutation):
    check_replay_rule(mutation)
    events = dict(design_replay)
    validate_design_replay(design_replay)
    turns = events["families"]
    family, question, _ = turns[-1]
    invalid = {
        "missing-user-pick": ({"user_pick": None}, "explicit offered pick"),
        "missing-family": ({"families": turns[:-1]}, "family coverage"),
        "blank-family": ({"families": [*turns[:-1], (family, "  ", ("user", " \n"))]}, "question and user answer"),
        "research-only": ({"families": [*turns[:-1], (family, question, ("research", "Sample passed"))]},
                          "question and user answer"),
        "missing-explanations": ({"explain": {}}, "concrete explanation"),
        "blank-explanations": ({"explain": {"a": "", "b": ""}}, "concrete explanation"),
        "picked-method-not-offered": ({"method_question": ["a"]}, "explicit offered pick"),
        "delivered-other-method": ({"delivery": "a"}, "recorded method"),
    }
    change, reason = invalid[mutation]
    with pytest.raises(AssertionError, match=reason):
        validate_design_replay(list((events | change).items()))


def validate_design_replay(events):
    assert [stage for stage, _ in events] == [
        "families", "explain", "understanding_confirm", "method_question", "user_pick", "delivery",
    ]
    named = dict(events)
    assert named["understanding_confirm"] == "Accepted"
    turns = named["families"]
    assert tuple(family for family, _, _ in turns) == FAMILIES, "missing family coverage"
    assert all(question.strip() and speaker == "user" and answer.strip()
               for _, question, (speaker, answer) in turns), "missing question and user answer"
    offered = named["method_question"]
    explained = named["explain"]
    assert all(method in explained and explained[method].strip() for method in offered), "missing concrete explanation"
    pick = named["user_pick"]
    assert pick in offered, "missing explicit offered pick"
    assert named["delivery"] == pick, "delivery changed the recorded method"


def test_uncertain_algorithm_choice_calls_for_a_prototype_in_policy_and_skill():
    sentence = "If algorithm selection stays uncertain after comparing the candidates, offer a small prototype before committing."
    for path in (GRILL, ROOT / "docs/decisions/0072-advisor-method.md"):
        text = read(path)
        assert sentence in text
        if path == GRILL:
            check_contract(path, text)
            with pytest.raises(AssertionError):
                check_contract(path, text.replace(sentence, "Commit to the nearest candidate."))


def test_cb12_search_replay_compares_existing_grep_before_confirm(tmp_path):
    check_contract(GRILL)
    # Replay the local Markdown search proposal at the decision stage.
    # A small disposable sample is enough to decide whether a larger benchmark
    # is warranted. No persistent index or search module is built.
    samples = {
        "review.md": "A fresh reviewer checks the work. Review tier controls the evidence.",
        "planning.md": "The plan records the objective, fallback and success criteria.",
        "release.md": "The release records a version and its compatibility.",
    }
    for filename, content in samples.items():
        (tmp_path / filename).write_text(content, encoding="utf-8")
    queries = {"review tier": "review.md", "success criteria": "planning.md", "compatibility": "release.md"}
    events = [("options", ("Do not build, use what exists: grep", "Build a ranked Markdown search"))]
    baseline = ranked = 0
    for query, expected in queries.items():
        result = subprocess.run(["grep", "-ilF", query, *samples], cwd=tmp_path,
                                capture_output=True, text=True, check=True)
        baseline += expected in result.stdout.splitlines()
        # Cheap proxy for a ranked local search. Score token overlap for this
        # representative sample, without building the proposed production tool.
        scores = {name: sum(term in content.lower()
                            for term in query.split()) for name, content in samples.items()}
        ranked += max(scores, key=scores.get) == expected
    events += [("comparative_check", (baseline, ranked)), ("confirm", "Use grep")]
    assert baseline == ranked == len(queries)
    validate_search_replay(events)
    with pytest.raises(AssertionError):
        validate_search_replay([events[0], events[2], events[1]])
    with pytest.raises(AssertionError):
        validate_search_replay([("options", ("Build a ranked Markdown search",)), *events[1:]])


def validate_search_replay(events):
    order = [event for event, _ in events]
    assert order == ["options", "comparative_check", "confirm"]
    assert any("Do not build, use what exists: grep" in option for option in events[0][1])
    assert len(events[1][1]) == 2


@pytest.mark.parametrize(("path", "clause", "reversal"), [
    (FAMILY_RULES, "Ask at least one question in every family", "Ask in selected families"),
    (FAMILY_RULES, "Research informs the question and never satisfies a family on its own.", "Research satisfies a family on its own."),
    (GRILL, "Explain the candidate methods before each choice.", "Choose the candidate method yourself."),
    (GRILL, "**Do not build, use what exists**", "**Build a new solution**"),
    (GRILL, "before understanding Confirm.", "after delivery."),
    (GRILL, "each item a measurable kill criterion and a fallback", "the project an optional fallback"),
    (GRILL, "The user must explicitly pick each method", "The advisor may pick each method"),
    (GRILL, "Wait for the user's explicit pick at Method Confirm.", "Proceed without a pick."),
    (REFERENCES / "grounding.md", "a recommended model pair and an option to decline", "a required second opinion"),
])
def test_grill_rule_mutations_fail_closed(path, clause, reversal):
    text = read(path)
    check_contract(path, text)
    assert clause in text
    for changed in (text.replace(clause, "", 1), text.replace(clause, reversal, 1)):
        with pytest.raises(AssertionError):
            check_contract(path, changed)


def test_changes_to_the_grill_cannot_be_hidden_in_an_extra_clause():
    check_contract(GRILL)
    with pytest.raises(AssertionError):
        check_contract(GRILL, read(GRILL) + "\nChoose the method yourself if the user is slow.\n")


# Pinned apart from the clause fixture, so that a change to both still fails here.
IMPOSSIBLE_COMPARISON = (
    "There is one exception to that wait. If no sample, dry run, walkthrough or probe can run, and the user refused any "
    "permission one needs, say in a box what you tried, what blocks it and what stays unknown. Ask whether to wait or go on "
    "without that result. Going on waives only that comparison: understanding Confirm and Method Confirm still follow in full. "
    "Record what stays unproven, make the comparison the first step of the work, and ask again if its result speaks against the pick."
)


def test_only_an_impossible_comparison_may_be_waived_and_only_by_the_user():
    text = read(GRILL)
    assert IMPOSSIBLE_COMPARISON in text.splitlines()
    assert "Never propose a lower intensity to get past it." in text
    adr = read(ROOT / "docs/decisions/0072-advisor-method.md")
    assert ("When no form of it can run and the user refused any permission one needs, the advisor says what it tried and what "
            "blocks it, and the user chooses to wait or to go on without that result. This waives only that comparison: both "
            "Confirms follow in full, and the comparison becomes the first step of the work.") in adr


@pytest.mark.parametrize(("rule", "reversal"), [
    ("and the user refused any permission one needs", "or a permission would be needed"),
    ("If no sample, dry run, walkthrough or probe can run", "If the web is unreachable"),
    ("Ask whether to wait or go on", "Go on"),
    ("waives only that comparison", "waives the open checks"),
    ("still follow in full", "are then given"),
    ("make the comparison the first step of the work", "drop the comparison"),
])
def test_the_exception_cannot_be_widened(rule, reversal):
    text = read(GRILL)
    assert text.count(rule) == 1
    with pytest.raises(AssertionError):
        check_contract(GRILL, text.replace(rule, reversal))


@pytest.mark.parametrize("name", ("advisor-associate", "advisor-partner"))
def test_advisor_bundle_has_no_vendor_ids_or_personal_paths(name):
    bundle = SKILL_DIR.parent / name
    check_contract(bundle / "SKILL.md")
    tokens = (
        "anthropic", "claude", "openai", "gpt", "chatgpt", "codex", "gemini", "deepmind", "google",
        "deepseek", "sonnet", "opus", "haiku", "copilot", "opencode", "mistral", "mixtral", "llama",
        "meta", "qwen", "alibaba", "kimi", "moonshot", "glm", "zhipu", "grok", "xai", "cohere",
        "command-r", "perplexity", "cursor", "windsurf", "antigravity", "o1", "o3", "o4",
    )
    reserved_outcome_phrases = {
        "advisor-rounds.md": (
            "reserved ids `O1` (purpose) and `O2` (picture)",
            "in Explain, `O1` then `O2`, before the Explain phase",
        ),
        "advisor-asking.md": ("reserved ids `O1` and `O2`",),
        "advisor-chat-questions.md": ("The user answers `O1: <text>`.",),
        "plan.md": ("Decision-bearing words including O1 and O2",),
    }
    for path in bundle.rglob("*.md"):
        content = read(path)
        for phrase in reserved_outcome_phrases.get(path.name, ()):
            content = content.replace(phrase, "", 1)
        assert not re.search(r"\b(?:" + "|".join(tokens) + r")\b", content, re.I), path
        assert not re.search(r"(?i)/Users/|/home/|owner\s+said\s*[\"“]", content), path
        assert not re.search(r"[\u3040-\u30ff\u4e00-\u9fff\u0400-\u04ff\u0600-\u06ff]", content), path
