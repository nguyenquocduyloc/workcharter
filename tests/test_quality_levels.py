"""Check the shipped Markdown decision table and the clauses that apply it."""
import itertools
import json
import os
import re
from pathlib import Path

import pytest

from _text_oracles import assert_affirmative_match

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "template/agents"
SKILLS = AGENTS / "skills"
COMPONENT = AGENTS / "components/quality-levels.md"
DECISIONS = ROOT / "docs/decisions"
ADR = DECISIONS / "0058-quality-levels-and-fix-loops.md"
BRIEFS = SKILLS / "orchestrate-work/references/briefs.md"
MERGE = SKILLS / "merge-work/SKILL.md"
LEVELS = {"prototype": 2, "usable": 3, "solid": 6, "polished": 10}
SEVERITIES = ("blocker", "major", "minor")
CONDITIONS = (
    "Ordinary defect", "Required evidence missing", "Red CI", "Harm beyond project",
    "Secrets", "Hard rule", "Security, block", "Data loss, block",
    "Security, allow", "Data loss, allow", "Safety scope or required consent unresolved",
)
ACTION_HEADER = (
    "| Level | Severity | Condition | Below backstop | At backstop | "
    "Unattended grant-authority, below | Unattended grant-authority, at |"
)
CONSUMERS = {
    "advisor-partner", "case-breakdown", "merge-work", "orchestrate-work", "review-security", "review-work",
}
ROUTES = [
    (BRIEFS, "Use the [quality-level decision table](components/quality-levels.md) to decide what blocks and what becomes an accepted defect.", "components/quality-levels.md"),
    (SKILLS / "orchestrate-work/assets/reviewer-brief.md", "use the [quality-level decision table](../references/components/quality-levels.md).", "../references/components/quality-levels.md"),
    (SKILLS / "review-work/SKILL.md", "Apply the [quality-level decision table](references/components/quality-levels.md) and run the tester and cold-reader methods selected there and in the selection reference.", "references/components/quality-levels.md"),
    (MERGE, "For every pull request, verify the review against the trusted [quality-level decision table](references/components/quality-levels.md), including accepted defects, exact-head evidence and any fallback.", "references/components/quality-levels.md"),
    (ADR, "Use the [quality-level decision table](../../template/agents/components/quality-levels.md) for the verdict, fix loop and merge eligibility, including unattended runs.", "../../template/agents/components/quality-levels.md"),
]


def table_rows(text, width):
    rows = []
    for line in text.splitlines():
        if line.startswith("| "):
            cells = tuple(cell.strip() for cell in line.strip("|").split("|"))
            if len(cells) == width and cells[0] not in ("Level", "---"):
                rows.append(cells)
    assert rows, f"missing {width}-column table"
    return rows


def action(rows, level, severity, condition, at, unattended):
    column = 3 + 2 * unattended + at
    matching = [
        row[column] for row in rows
        if row[0] in ("Any", level) and (row[1] == "Any" or severity in row[1].split(" or "))
        and row[2] == condition
    ]
    assert len(matching) == 1, (level, severity, condition, matching)
    if matching[0] == "Use severity":
        assert condition in ("Security, allow", "Data loss, allow")
        return action(rows, level, severity, "Ordinary defect", at, unattended)
    return matching[0]


def expected_action(level, severity, condition, at, unattended):
    if condition in ("Red CI", "Required evidence missing"):
        return "Fall back" if at else "Fix"
    if condition in {"Harm beyond project", "Secrets", "Hard rule", "Security, block", "Data loss, block", "Safety scope or required consent unresolved"} or (
        unattended and condition in {"Security, allow", "Data loss, allow"}
    ):
        return "Hold and fall back" if at else "Hold"
    allowed = {
        "prototype": {"blocker", "major", "minor"},
        "usable": {"major", "minor"},
        "solid": {"minor"},
        "polished": set(),
    }
    if severity in allowed[level]:
        return "Record"
    return "Fall back" if at else "Fix"


# These consumers defer eligibility to the table. Check for independent decision
# sentences even outside the linked section (for example in Verify or in a new appendix).
LEVEL_DECISION = re.compile(
    r"\b(?:prototype|usable|solid|polished)\b[^.!?]*\b(?:blockers?|majors?|minors?)\b[^.!?]*"
    r"|\b(?:blockers?|majors?|minors?)\b[^.!?]*\b(?:prototype|usable|solid|polished)\b",
    re.I,
)
ACTION_OVERRIDE = re.compile(
    r"\b(?:merge automatically|automatically merge|auto.merge)\b"
    r"|\bunattended\b[^.!?]*\b(?:can|may)\s+(?:clear|lift|override|change|set|waive)\b"
    r"|\badjudicat\w+\b[^.!?]*\b(?:budget|backstop)\b[^.!?]*\b(?:spent|exhaust\w+)\b",
    re.I,
)


def assert_consumer_prose(text):
    # Match within sentences, including statements wrapped across lines.
    prose = " ".join(text.split())
    assert not LEVEL_DECISION.search(prose), "eligibility belongs in the quality-level table"
    assert not ACTION_OVERRIDE.search(prose), "fallback and hold authority belong in the quality-level table"
    assert not re.search(r"no open (?:blocker|major)|a blocker or a major is \*\*blocking", prose, re.I)


def read_policy(path):
    assert not any(part.is_symlink() for part in (path, *path.parents) if part.is_relative_to(ROOT))
    return path.read_text(encoding="utf-8")


POLICY_CONSUMERS = [
    *(path for path, _, _ in ROUTES),
    *(DECISIONS / name for name in ("0059-advisor-method.md", "0060-roles.md", "0061-review-method.md")),
]


@pytest.mark.parametrize("consumer", POLICY_CONSUMERS, ids=lambda p: str(p.relative_to(ROOT)))
def test_consumers_delegate_normative_decisions(consumer):
    text = read_policy(consumer)
    assert_consumer_prose(text)
    for opposite in (
        "At solid, always pass open majors.",
        "At polished minor defects may always merge.",
        "Open majors can merge at solid if the tester passes.",
        "At the backstop, automatically merge.",
        "An unattended grant may clear a hold.",
        "Run blind adjudication when the review budget is spent.",
    ):
        with pytest.raises(AssertionError):
            assert_consumer_prose(text + "\n\n" + opposite)


def assert_component_actions(text):
    expected = [
        '# Quality levels',
        'Use the level in the confirmed brief. If it is omitted, use `solid` and list the effective level in the pull request body. Count from 1. One round is one consolidated review verdict on one pinned head, regardless of parallel lens reviewers. Fix batches and reviewer changes carry the count forward.',
        'Apply the first matching row for each finding and condition. Check all applicable red lines. `Any` matches every value. Evaluate the table after the review on the pinned head. For a mix of findings take the most restrictive action: Hold and fall back, Fall back, Hold, Fix, Record. Use the evidence row even when there are no findings.',
        '- **Use severity:** Apply the ordinary defect row for the level and severity. The security setting defaults to `block`. Only the user may set `allow` for the project, in their own words in session. An agent never changes the security setting. Read the setting from the trusted project rules in effect before the change. Missing, unreadable or unknown values mean `block`. Use `allow` only for an established defect with verified in-project impact and any separate named-risk consent required by project policy.',
        '- **Hold:** Keep the merge for the user, report the red line and continue other work. Safe fixes within the brief may proceed below the backstop. An unattended grant never clears the hold or changes the setting.',
        "- **Fix:** Continue the fix loop. Count a round once toward a method change if it first reports a blocking regression introduced by a fix, including a new regression inside a recurring thread. After two such rounds, change method (use the reviewer's tested fix or a stronger model). If that attempt fails, fall back. At the backstop, fall back without another round.",
        "- **Fall back:** Run the item's pre-set fallback from Confirm or the brief. With none, split only if the reviewer says the finished part is safe to merge alone. Otherwise leave the pull request draft, continue other work and report it. At fallback, put any scope-reduced work on a new pull request with its own backstop, independent review at the required tier and gates. A fallback never merges automatically. **Hold and fall back** keeps the red-line hold while running the fallback.",
        '- **Record:** Keep the finding open as an accepted defect with what it is, its severity, why it is accepted, the workaround and the paydown. The orchestrator files the follow-up within its authority or records it for the parent. The selected level supplies the acceptance threshold and conveys no authority to accept a separate risk.',
        "The reviewer gives `pass` only when the required evidence is present and every remaining finding resolves to Record. Otherwise give `blocking`. A red CI always blocks. Merge still requires the project's hard rules, never-list, exact-head review and CI gates, guard and authority.",
    ]
    assert [line for line in text.splitlines() if line and not line.startswith("|")] == expected


def test_component_action_prose_rejects_conflicting_instructions():
    text = read_policy(COMPONENT)
    assert_component_actions(text)
    for mutation in (
        text.replace("A fallback never merges automatically.", "A fallback merges automatically."),
        text.replace("An unattended grant never clears the hold", "An unattended grant can clear the hold"),
        text + "\nAn unattended grant may change the security setting.\n",
        text + "\nAt the backstop, automatically merge.\n",
    ):
        with pytest.raises(AssertionError):
            assert_component_actions(mutation)


@pytest.mark.parametrize(("consumer", "clause", "target"), ROUTES, ids=["briefs", "reviewer-brief", "review-work", "merge-work", "ADR"])
def test_cb01_every_consumer_routes_every_cell(consumer, clause, target):
    text = read_policy(consumer)
    assert_affirmative_match(text, re.escape(clause))
    assert_consumer_prose(text)
    path = consumer.parent / target
    table = read_policy(Path(os.path.abspath(path)))
    assert path.read_bytes() == COMPONENT.read_bytes()
    assert ACTION_HEADER in table.splitlines()
    rows = table_rows(table, 7)
    assert {row[2] for row in rows} == set(CONDITIONS)
    for cell in itertools.product(LEVELS, SEVERITIES, CONDITIONS, (False, True), (False, True)):
        assert action(rows, *cell) == expected_action(*cell), cell


def test_component_copies_and_evidence():
    manifest = json.loads((COMPONENT.parent / "manifest.json").read_text())
    assert set(manifest[COMPONENT.name]) == CONSUMERS
    text = COMPONENT.read_text()
    rows = table_rows(text, 3)
    assert [(level, int(rounds)) for level, rounds, _ in rows] == list(LEVELS.items())
    assert [evidence for _, _, evidence in rows] == [
        "The intended function works.",
        "The intended function works. A fresh tester compares it with the old way on real tasks.",
        "Usable evidence and a reasonable measurement of the intended result. Cold reader for changes to rules, documentation or skill text.",
        "Solid evidence with testers on at least two models.",
    ]
    for skill in CONSUMERS:
        assert (SKILLS / skill / "references/components/quality-levels.md").read_bytes() == COMPONENT.read_bytes()
    selection = (SKILLS / "case-breakdown/references/selection.md").read_text()
    assert_affirmative_match(selection, re.escape(
        "Use the [quality-level decision table](components/quality-levels.md) to select "
        "[tester](method-tester.md) and [cold-reader](method-cold-reader.md). Also run the cold reader "
        "when the project's review policy or same-model Tier 2 rule requires it."
    ))
    tester = (SKILLS / "case-breakdown/references/method-tester.md").read_text()
    for clause in (
        "Choose representative real tasks and state the expected outcomes before running them.",
        "Give a fresh session the same task inputs for the result and the old way.",
        "Repeat affected comparisons on the reviewed head.",
    ):
        assert_affirmative_match(tester, re.escape(clause))


def below_threshold(level, rounds, introduced, method_changed=False, condition="Ordinary defect"):
    text = COMPONENT.read_text()
    backstop = {name: int(count) for name, count, _ in table_rows(text, 3)}[level]
    if rounds > backstop:
        return "Unreachable"
    result = action(table_rows(text, 7), level, "blocker", condition, rounds == backstop, True)
    if result == "Fix" and introduced >= 2:
        return "Fall back" if method_changed else "Change method"
    return result


def test_cb02_review_backstops_and_replay_145():
    text = COMPONENT.read_text()
    for clause in (
        "One round is one consolidated review verdict on one pinned head, regardless of parallel lens reviewers.",
        "Count a round once toward a method change if it first reports a blocking regression introduced by a fix, including a new regression inside a recurring thread.",
        "After two such rounds, change method (use the reviewer's tested fix or a stronger model). If that attempt fails, fall back.",
        "At the backstop, fall back without another round.",
        "Run the item's pre-set fallback from Confirm or the brief.",
        "With none, split only if the reviewer says the finished part is safe to merge alone. Otherwise leave the pull request draft, continue other work and report it.",
        "A fallback never merges automatically.",
    ):
        assert_affirmative_match(text, re.escape(clause))
    for level, n in LEVELS.items():
        results = [below_threshold(level, r, 0, condition="Required evidence missing") for r in (n - 1, n, n + 1)]
        assert results == ["Fix", "Fall back", "Unreachable"]
    replay = (ROOT / "tests/fixtures/pr-145-review-rounds.md").read_text()
    entries = table_rows(replay, 5)[1:]  # discard the descriptive column headings
    expected = ["Fix", "Fix", "Fix", "Change method", "Fall back"]
    assert replay_actions(entries) == expected
    replacement = [
        (head, kind, "replacement" if head == "af66f83" else reviewer, targets, findings)
        for head, kind, reviewer, targets, findings in entries
    ]
    assert replay_actions(replacement) == expected


def replay_actions(entries):
    actions = []
    introduced_rounds = set()
    t2_batches = 0
    reviewed_heads = []
    for head, kind, _, targets, findings in entries:
        if kind != "verdict":
            assert kind == "lens" and head in reviewed_heads
            continue
        assert head not in reviewed_heads
        reviewed_heads.append(head)
        t2_batches += "T2" in targets.split(",")
        if re.search(r"introduced by fix round \d+", findings):
            introduced_rounds.add(head)
        assert "Fall back" not in actions, "a fallback ends further review on this PR"
        actions.append(below_threshold(
            "solid", len(reviewed_heads), len(introduced_rounds),
            method_changed="Change method" in actions,
        ))
    assert t2_batches == 4
    assert introduced_rounds == {"2ebe930", "99f9c66"}
    return actions


def test_fix_loop_keeps_contract_review_and_root_cause_trace():
    text = BRIEFS.read_text()
    for clause in (
        "Before the first fix of any parser, grader or validator finding, check its threat model and contract.",
        "Scratch-test the proposal only if uncertain, risky or disputed, outside the worktree, and remove it afterwards.",
        "Only for a genuinely disputed finding, Orchestrate mode may ask a fresh, qualified reviewer to adjudicate from the contract, head diff and finding.",
        "Withhold prior verdicts and arguments.",
        "Adjudication cannot buy another fix round.",
        "For a fix, pin the new head, recompute the tier and re-review through the [landing procedure](review-tiers.md#land-the-record-then-post-the-status).",
        "with a short reference to the earlier thread or change",
        "If a fix regresses within a recurring thread, keep its thread id and record both tags when first reported. Preserve its introduction round on later recurrences",
        "Append one consolidated verdict per round to the same review record, including the pinned head, targeted thread ids and finding tags. Per-lens results feed that verdict.",
    ):
        assert_affirmative_match(text, re.escape(clause))



def test_verdict_and_exact_head_gate_follow_the_table():
    text = COMPONENT.read_text()
    for clause in (
        "If it is omitted, use `solid` and list the effective level in the pull request body.",
        "Apply the first matching row for each finding and condition. Check all applicable red lines.",
        "For a mix of findings take the most restrictive action: Hold and fall back, Fall back, Hold, Fix, Record.",
        "Use the evidence row even when there are no findings.",
        "Keep the finding open as an accepted defect with what it is, its severity, why it is accepted, the workaround and the paydown.",
        "The orchestrator files the follow-up within its authority or records it for the parent.",
        "The reviewer gives `pass` only when the required evidence is present and every remaining finding resolves to Record. Otherwise give `blocking`.",
        "A red CI always blocks.",
        "Merge still requires the project's hard rules, never-list, exact-head review and CI gates, guard and authority.",
    ):
        assert_affirmative_match(text, re.escape(clause))

def test_cb20_red_lines_with_allow_and_shipped_default():
    root_rule = (ROOT / "template/AGENTS.md.jinja").read_text()
    assert re.findall(r"^Quality security setting: .*$", root_rule, re.M) == ["Quality security setting: `block`."]
    rows = table_rows(COMPONENT.read_text(), 7)
    for level, severity, condition, at, unattended in itertools.product(
        LEVELS, SEVERITIES, ("Harm beyond project", "Secrets", "Hard rule", "Red CI"), (False, True), (False, True)
    ):
        assert action(rows, level, severity, condition, at, unattended) != "Record"


def test_cb22_only_user_changes_security_and_unattended_merges_hold():
    text = COMPONENT.read_text()
    for clause in (
        "Only the user may set `allow` for the project, in their own words in session.",
        "An agent never changes the security setting.",
        "Read the setting from the trusted project rules in effect before the change. Missing, unreadable or unknown values mean `block`.",
        "An unattended grant never clears the hold or changes the setting.",
    ):
        assert_affirmative_match(text, re.escape(clause))
    assert_affirmative_match(MERGE.read_text(), re.escape(
        "An agent never changes the security setting. A red-line hold keeps the merge for the user even in an unattended run."
    ))
    rows = table_rows(text, 7)
    for level, severity, condition, at in itertools.product(
        LEVELS, SEVERITIES, ("Security, allow", "Data loss, allow"), (False, True)
    ):
        assert action(rows, level, severity, condition, at, True) == ("Hold and fall back" if at else "Hold")


def test_cb21_decision_index_supersession_and_interim_reserve():
    live = list(DECISIONS.glob("[0-9]*.md"))
    archived = list((DECISIONS / "superseded").glob("[0-9]*.md"))
    numbers = [path.name[:4] for path in live + archived]
    assert len(numbers) == len(set(numbers))
    index = (DECISIONS / "README.md").read_text()
    current, superseded = index.split("## Superseded", 1)
    for old, new, slug, replacement in (
        ("0048", "0058", "fix-loops", "quality-levels-and-fix-loops"),
        ("0056", "0059", "advisor-method", "advisor-method"),
        ("0051", "0060", "roles", "roles"),
        ("0053", "0061", "review-method", "review-method"),
    ):
        assert not (DECISIONS / f"{old}-{slug}.md").exists()
        assert f'superseded_by: ["{new}"]' in (DECISIONS / "superseded" / f"{old}-{slug}.md").read_text()
        assert f"[{new}]({new}-{replacement}.md)" in current
        assert f"[{old}](superseded/{old}-{slug}.md)" in superseded
    # PR-3 will restate ADR 0055. Allow its one legacy reserve clause until then.
    reserve = [(path.name, line) for path in live for line in path.read_text().splitlines()
               if "reserve of extra fix rounds" in line]
    assert len(reserve) == 1
    assert reserve[0][0] == "0055-asking-and-authority.md"
    assert reserve[0][1].startswith("- **Delegation and review findings.**")
    assert "PR-3 restates ADR 0055 and the grant skills" in ADR.read_text()
    assert "Its fix-loop reference to ADR 0048 now resolves to this record." in ADR.read_text()
    assert "may request blind adjudication only for a genuinely disputed finding" in read_policy(DECISIONS / "0060-roles.md")
    methods = read_policy(DECISIONS / "0061-review-method.md")
    assert "Store 19 small, flat method modules" in methods and "`tester`" in methods
    assert "hands over the remaining findings as open" in methods
    assert "record its scenario or static argument and apply the [quality-level decision table]" in methods


def test_builder_handoff_and_tier_zero_use_the_same_decision_table():
    builder = read_policy(AGENTS / "roles/builder/ROLE.md")
    brief = read_policy(SKILLS / "orchestrate-work/assets/builder-brief.md")
    assert "at most 2 self-passes. Report per lens and hand over all remaining findings as open" in builder
    assert "At Tier 1 and 2 the independent reviewer applies the quality-level decision table." in brief
    assert "Require a pass on the prepared SHA." in brief
    for text in (builder, brief):
        assert re.search(r"apply the (?:same )?quality-level decision table and fix loop, including polished minors", text, re.I)
    rows = table_rows(read_policy(COMPONENT), 7)
    assert action(rows, "usable", "major", "Ordinary defect", False, False) == "Record"
    assert action(rows, "polished", "minor", "Ordinary defect", False, False) == "Fix"


def test_attended_allow_requires_established_scope_and_separate_consent():
    text = read_policy(COMPONENT)
    assert "verified in-project impact and any separate named-risk consent required by project policy" in text
    rows = table_rows(text, 7)
    for condition in ("Security, allow", "Data loss, allow"):
        assert action(rows, "prototype", "blocker", condition, False, False) == "Record"
    assert action(rows, "prototype", "blocker", "Safety scope or required consent unresolved", False, False) == "Hold"
    for path in (
        SKILLS / "case-breakdown/references/lens-trust.md",
        SKILLS / "case-breakdown/references/method-refute-or-promote.md",
        SKILLS / "review-security/SKILL.md",
        ROOT / "template/docs/dev/explanation/ownership-and-handoffs.md",
    ):
        method = read_policy(path)
        link = re.search(r"\[quality-level decision table\]\(([^)]+)\)", method)
        assert link and read_policy(Path(os.path.abspath(path.parent / link[1]))) == text
        assert not re.search(r"hold approval on any|keep it blocking|security blockers must be fixed", method, re.I)


def test_fallback_disposition_and_independent_replacement_review():
    component = read_policy(COMPONENT)
    assert_component_actions(component)
    guide = read_policy(SKILLS / "orchestrate-work/SKILL.md")
    for clause in (
        "On draft or hold, report the open findings, fallback, next owner and what unblocks the item.",
        "A draft or hold completes this run's handling with the report in step 10.",
        "Leave an in-flight tracked item `blocked` with its next owner and unblock condition.",
        "If it was already `done`, leave it unarchived and report the merge hold.",
        "Send a scope-reduced replacement through its own review and gates under the decision table.",
    ):
        assert_affirmative_match(guide, re.escape(clause))
