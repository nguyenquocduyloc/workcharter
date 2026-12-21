"""Check the shipped Markdown decision table and the clauses that apply it."""
import itertools
import json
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
    "Security, allow", "Data loss, allow",
)
ACTION_HEADER = (
    "| Level | Severity | Condition | Below backstop | At backstop | "
    "Unattended grant-authority, below | Unattended grant-authority, at |"
)
CONSUMERS = {
    "advisor-partner", "case-breakdown", "merge-work", "orchestrate-work", "review-work",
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
    if condition in {"Harm beyond project", "Secrets", "Hard rule", "Security, block", "Data loss, block"} or (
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


@pytest.mark.parametrize(("consumer", "clause", "target"), ROUTES, ids=["briefs", "reviewer-brief", "review-work", "merge-work", "ADR"])
def test_cb01_every_consumer_routes_every_cell(consumer, clause, target):
    text = consumer.read_text()
    assert_affirmative_match(text, re.escape(clause))
    assert not re.search(r"no open (?:blocker|major)|a blocker or a major is \*\*blocking", text, re.I)
    path = consumer.parent / target
    assert path.read_bytes() == COMPONENT.read_bytes()
    table = path.read_text()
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
    assert "[tester](method-tester.md) and [cold-reader](method-cold-reader.md)" in selection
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
        "Count completed review rounds from 1 across heads, fix batches and reviewers.",
        "After two rounds with blocking findings introduced by fixes, change method (use the reviewer's tested fix or a stronger model). If that attempt fails, fall back.",
        "At the backstop, fall back without another round.",
        "Run the item's pre-set fallback from Confirm or the brief.",
        "With none, split only if the reviewer says the finished part is safe to merge alone. Otherwise leave the pull request draft, continue other work and report it.",
        "A fallback never merges automatically.",
    ):
        assert_affirmative_match(text, re.escape(clause))
    for level, n in LEVELS.items():
        results = [below_threshold(level, r, 0, condition="Required evidence missing") for r in (n - 1, n, n + 1)]
        assert results == ["Fix", "Fall back", "Unreachable"]
    # PR #145, rounds 1–5. Fixes introduced blockers in reviews 2 and 4.
    # T2's fourth targeted batch was reviewed at round 5 under an exception.
    # Hold findings constant to replay the route if the changed method fails.
    trace = [(1, 0, 0), (2, 1, 1), (3, 2, 1), (4, 3, 2), (5, 4, 2)]
    actions = [
        below_threshold("solid", review, introduced, method_changed=review == 5)
        for review, _t2_batches, introduced in trace
    ]
    assert actions == ["Fix", "Fix", "Fix", "Change method", "Fall back"]


def test_fix_loop_keeps_contract_review_and_root_cause_trace():
    text = BRIEFS.read_text()
    for clause in (
        "Before the first fix of any parser, grader or validator finding, check its threat model and contract.",
        "Scratch-test the proposal only if uncertain, risky or disputed, outside the worktree, and remove it afterwards.",
        "Only for a genuinely disputed finding, Orchestrate mode may ask a fresh, qualified reviewer to adjudicate from the contract, head diff and finding.",
        "Withhold prior verdicts and arguments.",
        "Adjudication cannot buy another fix round.",
        "For a fix, pin the new head, recompute the tier and re-review through the [landing procedure](review-tiers.md#land-the-record-then-post-the-status).",
        "with new thread id `Tm` and a short reference to the earlier thread or change",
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
