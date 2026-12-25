"""Check the shipped Markdown decision table and the clauses that apply it."""
import hashlib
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
ADR = DECISIONS / "0074-quality-levels-and-fix-loops.md"
SECTIONS = ROOT / "tests/fixtures/quality-level-sections.md"
FINDINGS = SKILLS / "orchestrate-work/references/findings.md"
FIX_LOOP = SKILLS / "orchestrate-work/references/fix-loop.md"
MERGE = SKILLS / "merge-work/SKILL.md"
LEVELS = ("prototype", "usable", "solid", "polished")
SEVERITIES = ("blocker", "major", "minor")
SEVERITY_SELECTORS = {"Any"} | {
    " or ".join(group)
    for size in range(1, len(SEVERITIES) + 1)
    for group in itertools.combinations(SEVERITIES, size)
}
OUTCOMES = {"Fix", "Hold", "Record", "Use severity"}
CONDITIONS = (
    "Ordinary defect", "Required evidence missing", "Red CI", "Harm beyond project",
    "Secrets", "Hard rule", "Security, block", "Data loss, block",
    "Security, allow", "Data loss, allow", "Safety scope or required consent unresolved",
)
RED_LINES = CONDITIONS[2:]
EVIDENCE_HEADER = ("Level", "Evidence before pass")
ACTION_HEADER = ("Level", "Severity", "Condition", "Action", "Unattended grant")
REPLAY_HEADER = (
    "Head", "Entry", "Reviewer", "Targeted threads (replay subset)",
    "Blocking tags (replay subset)", "First reports of fix regressions",
)
TABLE_ROW = re.compile(r"\|(?: [^| \t]+(?: [^| \t]+)* \|)+")
CONSUMERS = {
    "advisor-associate", "advisor-partner", "case-breakdown", "grant-authority", "merge-work", "orchestrate-work", "review-security", "review-work",
}
ROUTES = [
    (FINDINGS, "Use the [quality-level decision table](components/quality-levels.md) to decide what blocks and what becomes an accepted defect.", "components/quality-levels.md"),
    (SKILLS / "orchestrate-work/assets/reviewer-brief.md", "use the quality-level decision table, `<orchestrate-work>/references/components/quality-levels.md`.", "../references/components/quality-levels.md"),
    (SKILLS / "review-work/SKILL.md", "Apply the [quality-level decision table](references/components/quality-levels.md) and run the tester and cold-reader methods selected there and in the selection reference.", "references/components/quality-levels.md"),
    (MERGE, "For every pull request, verify the review against the trusted [quality-level decision table](references/components/quality-levels.md), including recorded defects and exact-head evidence.", "references/components/quality-levels.md"),
    (ADR, "The rules stand once, in the shared component [Quality levels](../../template/agents/components/quality-levels.md). Everything else points to it.", "../../template/agents/components/quality-levels.md"),
]


def parse_table(block, header, row_count):
    """Consume the entire table block, including its header and delimiter."""
    lines = block.split("\n")
    assert len(lines) == row_count + 2, "unexpected table row count"
    rows = []
    for line in lines:
        assert TABLE_ROW.fullmatch(line), "unexpected table row format"
        cells = tuple(line[2:-2].split(" | "))
        assert len(cells) == len(header), "unexpected table width"
        rows.append(cells)
    assert rows[0] == header and rows[1] == ("---",) * len(header), "unexpected table header or delimiter"
    return rows[2:]


def action(rows, level, severity, condition, unattended):
    column = 3 + unattended
    matching = [
        row[column] for row in rows
        if row[0] in ("Any", level) and (row[1] == "Any" or severity in row[1].split(" or "))
        and row[2] == condition
    ]
    assert len(matching) == 1, (level, severity, condition, matching)
    if matching[0] == "Use severity":
        assert condition in ("Security, allow", "Data loss, allow")
        return action(rows, level, severity, "Ordinary defect", unattended)
    return matching[0]


def expected_action(level, severity, condition, unattended):
    if condition in ("Red CI", "Required evidence missing"):
        return "Fix"
    if condition in {"Harm beyond project", "Secrets", "Hard rule", "Security, block", "Data loss, block", "Safety scope or required consent unresolved"} or (
        unattended and condition in {"Security, allow", "Data loss, allow"}
    ):
        return "Hold"
    allowed = {
        "prototype": {"blocker", "major", "minor"},
        "usable": {"major", "minor"},
        "solid": {"minor"},
        "polished": set(),
    }
    if severity in allowed[level]:
        return "Record"
    return "Fix"


# These are the complete approved editions of the policy consumers. ROUTES pins
# the decision pointers in plaintext. Pin the surrounding prose too: otherwise
# an override in a different section, appendix or table can bypass the pointer.
# Update a fingerprint only after reviewing the full changed consumer for
# independent decision rules. Preserve line structure so formatting changes cannot alter the policy.
APPROVED_CONSUMERS = {
    # Fingerprints are computed from UTF-8 text with LF line endings.
    "template/agents/skills/orchestrate-work/assets/builder-brief.md":
        "4a99b30d118337628a1aaab54af99319267b8c05787d9aa59275a24bbabff076",
    "template/agents/skills/orchestrate-work/assets/tier-0-finish.md":
        "4c747c1f603f7cd028aad2047472637b5078eaffd0f017ccad4074d1b5142c99",
    "template/agents/skills/orchestrate-work/references/findings.md":
        "6bc71b70451a12c1a0b62eedf1c0c7197f7b0c0c947efd458352c620aa1c56d1",
    "template/agents/skills/orchestrate-work/references/fix-loop.md":
        "bbad0ed5d3a25bab194a7aa0c2b797bf7de99c91e8250c93e084d4bc9988a48e",
    "template/agents/skills/orchestrate-work/references/tier-0.md":
        "adc692544bd335d1dd4cc0d19272969521bacc2af30434d1b1332c9a571d66a4",
    "template/agents/skills/orchestrate-work/references/reviewer-strength.md":
        "c2f43c3ac72bde08b7c1fdeb0e2d19673b595648b254b86cd2ced93c40146984",
    "template/agents/skills/orchestrate-work/references/tier-by-hand.md":
        "c4d66303e68ab9aabc37d8df56da383e81f5bc74a7a35d97930695e7168acb42",
    "template/agents/skills/orchestrate-work/references/request-review.md":
        "0dcb4e0a1c515aef5000266dfb8aad3d45b98d922fad00250a6ec0cf453959b2",
    "template/agents/skills/orchestrate-work/references/places/folder.md":
        "c5a27f38074d9359d258bd66850623b8739a7f8718e45137edae8697d9d458e9",
    "template/agents/skills/orchestrate-work/references/places/git.md":
        "d57d95483a6aeb3e8c54abc9060b14b9b25406edff4f6274b75a3823004f4153",
    "template/agents/skills/orchestrate-work/references/places/github.md":
        "a75b7cd8e0b37a84da3463d6766f5ac76cc99b13db931ee315b5c7f8e26ce2f7",
    "template/agents/skills/orchestrate-work/references/split-work.md":
        "932429189495a1ecb05e3f9704dd364277fd1b8b829200619f647e67602f5064",
    "template/agents/skills/orchestrate-work/references/review-tiers.md":
        "c7ff3f32c201801a88e85033d75c2b14ed52773dc7cdc0a60a58fda19e762cb4",
    "template/agents/skills/orchestrate-work/references/finish-review.md":
        "d6e5a9de011e00972fb695cbd5376f186090ce6a1c44e8ee33c7e6e2b5e40060",
    "template/agents/skills/orchestrate-work/references/merge.md":
        "d8e4ee8da1c1ca2e11409c6dfe9d54aaf55f1ec790531daa61ad72d49d8a1e92",
    "template/agents/skills/orchestrate-work/references/persons-word.md":
        "eb600995bc9310c38fbf66d28b9a3449a21822dc85cff625c1603ae3cbe83a80",
    "template/agents/skills/orchestrate-work/references/standalone.md":
        "01b99feb4f27a7a857766a7bdeb35dc4492faf05b35d61497c24959009c3c24c",
    "template/agents/skills/orchestrate-work/references/briefs.md":
        "608126fb27505dee06dfdf59778b6ebafe5e5a09255cfc404699c1576b4e0fe8",
    "template/agents/skills/orchestrate-work/assets/reviewer-brief.md":
        "bf0d6b6ff8afb8c9d14b64240649bd7076ca243ffc48ca692dec38130ac70000",
    "template/agents/skills/review-work/SKILL.md":
        "1c2623ad21ead681b7a45de64bd5f5dd36844c7172d1951fdbf01faa106daacd",
    "template/agents/skills/merge-work/SKILL.md":
        "babd134b82a3385129503139314d174339c3acc975a2b5300617ff7825c208f3",
    "docs/decisions/0074-quality-levels-and-fix-loops.md":
        "2bf6f348e98e464fa3c5f75d5c53f520fc2b246c91973ef6f92dab9eef041402",
    "docs/decisions/0082-advisor-method.md":
        "c8ba8667fcc0349bc0d9f641aed166df6cd59093ad6e453d46c27a6ad3f42977",
    "docs/decisions/0071-roles.md":
        "9266b6d6a4d1616a7e0d1e381ee946cc1f831467ce8dff541e80cb39c48c5cfd",
    "docs/decisions/0061-review-method.md":
        "62511fc6b2348dcad182f287b708cd3d654995cf8cb140fed3d71223d48c1a6d",
    "template/agents/skills/orchestrate-work/SKILL.md":
        "55760461cb8ca8f54178997694225c152cc866ebae722ed5650c456525ed024d",
    "template/agents/skills/case-breakdown/references/lens-trust.md":
        "8196707599aae98559e5c83d0d79ade5859929a12859f25160d8ce7d3dd46fa6",
    "template/agents/skills/case-breakdown/references/method-refute-or-promote.md":
        "cb84add813940ba676692772a0d5ddeeeaf31b19119a4002573371a97a514c49",
    "template/agents/skills/review-security/SKILL.md":
        "d4dd73d3d6e83df7c2f356d7c2fc7ba5862907353ecc4fde391cbbc59a6ec706",
    "template/docs/dev/explanation/ownership-and-handoffs.md":
        "fa586038c8ca915e26948d6c52dc6f328a9eb4cedec064ada7837d644b5d8d8a",
}


def assert_consumer_prose(path, text):
    fingerprint = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if fingerprint != APPROVED_CONSUMERS[path.relative_to(ROOT).as_posix()]:
        pytest.fail(f"{path.relative_to(ROOT)} differs from its approved policy prose", pytrace=False)


def policy_path(path, root=ROOT):
    """Validate each lexical step before touching the next path component."""
    if not path.is_relative_to(root):
        raise ValueError("policy path escapes the checkout")
    current = root
    for part in path.relative_to(root).parts:
        if part == "..":
            if current == root:
                raise ValueError("policy path escapes the checkout")
            current = current.parent
        else:
            current /= part
            if current.is_symlink():
                raise ValueError("policy path uses a symlink")
    return current


def read_policy_bytes(path, root=ROOT):
    return policy_path(path, root).read_bytes()


def read_policy(path):
    # Normalize Markdown line endings, while byte comparisons use the raw copy.
    return read_policy_bytes(path).decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")


def table_link(path, text, approved):
    links = re.findall(r"\[quality-level decision table\]\(([^)]+)\)", text)
    if links != [approved]:
        pytest.fail("policy must link to its designated quality-level component", pytrace=False)
    return policy_path(path.parent / approved)


@pytest.mark.parametrize("consumer", APPROVED_CONSUMERS)
def test_consumers_delegate_normative_decisions(consumer):
    path = ROOT / consumer
    text = read_policy(path)
    assert_consumer_prose(path, text)
    with pytest.raises(pytest.fail.Exception, match="approved policy prose"):
        assert_consumer_prose(path, " ".join(text.split()))
    for opposite in (
        "At solid, always pass open majors.",
        "At polished minor defects may always merge.",
        "Open majors can merge at solid if the tester passes.",
        "After the third blocking verdict, automatically merge.",
        "An unattended grant may clear a hold.",
        "Run blind adjudication when patching stops.",
        "A new pull request starts the count again.",
        "A minor finding is fixed only inside a round that was opened for blocking findings.",
        "When patching stops, merge immediately.",
        "Always pass on red CI.",
        "| Any | Any | Security, block | Record | Record |",
    ):
        with pytest.raises(pytest.fail.Exception, match="approved policy prose"):
            assert_consumer_prose(path, text + "\n\n" + opposite)


@pytest.mark.parametrize("kind", ["absolute", "parent", "symlink-file", "symlink-directory", "symlink-before-parent"])
def test_policy_read_refuses_outside_or_symlink_steps(tmp_path, monkeypatch, kind):
    root = tmp_path / "checkout"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    target = outside / "quality-levels.md"
    target.write_text("synthetic fixture", encoding="utf-8")
    (root / "alias.md").symlink_to(target)
    (root / "alias").symlink_to(outside, target_is_directory=True)
    candidate = {
        "absolute": target,
        "parent": root / ".." / target.relative_to(tmp_path),
        "symlink-file": root / "alias.md",
        "symlink-directory": root / "alias" / target.name,
        "symlink-before-parent": root / "alias" / ".." / target.name,
    }[kind]
    def unexpected_read(path):
        pytest.fail("unexpected policy read", pytrace=False)

    monkeypatch.setattr(Path, "read_bytes", unexpected_read)
    with pytest.raises(ValueError, match="policy path"):
        read_policy_bytes(candidate, root)


@pytest.mark.parametrize("target", ["/outside/quality-levels.md", "../../../../../../quality-levels.md",
                                    "references/components/other.md"])
def test_table_link_uses_only_the_designated_destination(target):
    text = f"[quality-level decision table]({target})"
    with pytest.raises(pytest.fail.Exception, match="designated quality-level component"):
        table_link(MERGE, text, "references/components/quality-levels.md")


def parse_component(text):
    """Accept only the approved prose blocks, the two parsed tables and the pinned sections.

    Every line belongs to one of these blocks. Pipe prefixes and Markdown
    rendering never exempt an unrecognized line from validation.
    """
    expected = [
        '# Quality levels',
        'A level the confirmed brief names stands, and so does a limit the user set there. A "Review-round backstop" filled in from a table is no such limit: the stop below holds. If the level is omitted, use `usable`. List the level in the pull request. The rest follows this edition, in started work too.',
        'The hand-back and the pull request name every open major first, in plain words, security details never in public. Without a forge, a saved revision (a commit, or a copy with its SHA-256 or date) stands in for the pinned head, and the hand-back for the pull request or issue.',
        "At review tier 0 below `polished`, a self-check is enough.",
        'Older faults and red checks first go by “Older” in `findings.md` of `orchestrate-work`; a gate needing green stays shut.',
        'Apply the first matching row per finding and condition. Check all red lines. Use the table after the review on the pinned head. For a mix take the strictest: Hold, Fix, Record. Use the evidence row also without findings.',
        '- **Use severity:** Apply the ordinary defect row. The security setting defaults to `block`. Only the user may set `allow` for the project, in their own words in session. An agent never changes the security setting. Read the setting from the trusted project rules in effect before the change. Missing, unreadable or unknown values mean `block`. Use `allow` only for an established defect with verified in-project impact and any separate named-risk consent required by project policy.',
        '- **Hold:** Keep the merge for the user, report the red line and continue other work. Safe fixes within the brief may proceed until patching stops. An unattended grant never clears the hold or changes the setting.',
        '- **Fix:** Until patching stops. After one failed fix (pushed or handed over; the fault stayed or a new one came) the builder looks up the cause before the next fix and leaves one line (question, source and version, used or rejected, why), else it is Required evidence missing. This comes before the method change below, not instead of it.',
        '- **Record:** Keep it open as an accepted defect with what it is, severity, why accepted, workaround and paydown. The orchestrator files the follow-up if it may, else records it for the parent. The level sets this threshold and gives no authority to accept a separate risk.',
        "The reviewer gives `pass` only when the required evidence is present and every remaining finding resolves to Record. Otherwise give `blocking`. A red CI always blocks. Merge still requires the project's hard rules, never-list, exact-head review and CI gates, guard and authority.",
    ]
    top, marker, rest = text.partition("\n\n## ")
    assert marker + rest == "\n\n" + read_policy(SECTIONS), "a section after the table changed"
    blocks = top.split("\n\n")
    assert len(blocks) == 10, "unexpected component block count"
    title, intro, names, evidence_block, tier_zero, older, precedence, action_block, definitions, verdict = blocks
    assert [title, intro, names, tier_zero, older, precedence, *definitions.split("\n"), verdict] == expected
    evidence = parse_table(evidence_block, EVIDENCE_HEADER, len(LEVELS))
    actions = parse_table(action_block, ACTION_HEADER, 16)
    for level, severity, condition, *outcomes in actions:
        assert level in (*LEVELS, "Any")
        assert severity in SEVERITY_SELECTORS
        assert condition in CONDITIONS
        assert set(outcomes) <= OUTCOMES
    return evidence, actions


def test_component_action_prose_rejects_conflicting_instructions():
    text = read_policy(COMPONENT)
    parse_component(text)
    for mutation in (
        text.replace("No choice hands over a held part", "A choice hands over a held part"),
        text.replace("always makes a new version", "needs no new version"),
        text.replace("The same files are never a new version.", "The same files in a new commit are a new version."),
        text.replace("keeps its verdict for good", "keeps its verdict until its text changes"),
        text.replace("no agent merges a version that is blocked or red", "an agent merges a version that is blocked or red"),
        text.replace("each part of a split goes on from it by itself", "each part of a split starts it again"),
        text.replace("An unattended grant never clears the hold", "An unattended grant can clear the hold"),
        text + "\nAn unattended grant may change the security setting.\n",
        text + "\nWhen patching stops, automatically merge.\n",
    ):
        with pytest.raises(AssertionError):
            parse_component(mutation)


@pytest.mark.parametrize(("consumer", "clause", "target"), ROUTES, ids=["briefs", "reviewer-brief", "review-work", "merge-work", "ADR"])
def test_cb01_every_consumer_routes_every_cell(consumer, clause, target):
    text = read_policy(consumer)
    assert_affirmative_match(text, re.escape(clause))
    assert_consumer_prose(consumer, text)
    path = policy_path(consumer.parent / target)
    if read_policy_bytes(path) != read_policy_bytes(COMPONENT):
        pytest.fail("quality-level component copy differs from canonical bytes", pytrace=False)
    table = read_policy(path)
    _, rows = parse_component(table)
    assert {row[2] for row in rows} == set(CONDITIONS)
    for cell in itertools.product(LEVELS, SEVERITIES, CONDITIONS, (False, True)):
        assert action(rows, *cell) == expected_action(*cell), cell


def test_component_copies_and_evidence():
    manifest = json.loads(read_policy(COMPONENT.parent / "manifest.json"))
    assert set(manifest[COMPONENT.name]) == CONSUMERS
    text = read_policy(COMPONENT)
    rows, _ = parse_component(text)
    assert [level for level, _ in rows] == list(LEVELS)
    assert [evidence for _, evidence in rows] == [
        "The intended function works.",
        "Prototype evidence. A fresh tester compares changed behaviour with the old way on real tasks. Cold reader for changed text that tells people or agents what to do.",
        "Usable evidence, a reasonable measurement of the intended result.",
        "Solid evidence, testers on at least two models, a cold reader for changed rules or docs.",
    ]
    for skill in CONSUMERS:
        copy = SKILLS / skill / "references/components/quality-levels.md"
        if read_policy_bytes(copy) != read_policy_bytes(COMPONENT):
            pytest.fail(f"{skill} component copy differs from canonical bytes", pytrace=False)
    selection = read_policy(SKILLS / "case-breakdown/references/selection.md")
    assert_affirmative_match(selection, re.escape(
        "Use the [quality-level decision table](components/quality-levels.md) to select "
        "[tester](method-tester.md) and [cold-reader](method-cold-reader.md). Also run the cold reader "
        "when the project's review policy or same-model Tier 2 rule requires it."
    ))
    tester = read_policy(SKILLS / "case-breakdown/references/method-tester.md")
    for clause in (
        "Choose representative real tasks and state the expected outcomes before running them.",
        "Give a fresh session the same task inputs for the result and the old way.",
        "Repeat affected comparisons on the reviewed head.",
    ):
        assert_affirmative_match(tester, re.escape(clause))


ORDINALS = {"second": 2, "third": 3, "fourth": 4}
CARDINALS = {"one": 1, "two": 2, "three": 3}


def stop_rule(text):
    """Read the three numbers of the stop from the shipped text, so that a changed number changes the replay."""
    limit, new_findings = re.search(
        r"Patching stops at the (\w+) `blocking` verdict on one goal, and earlier when a cause returns "
        r"\([^)]*\) or a fix creates a new blocking finding for the (\w+) time\.", text).groups()
    more = re.search(r"After any choice at most (\w+) more verdicts, each", text)[1]
    return ORDINALS[limit], ORDINALS[new_findings], CARDINALS[more]


def next_step(blocking, returned, introduced, stopped_at):
    """What follows a blocking verdict. `blocking` counts for the goal, across heads, reviewers and pull requests."""
    limit, new_findings, more = stop_rule(read_policy(COMPONENT))
    if stopped_at is None:
        return "Stop and choose" if blocking >= limit or returned or introduced >= new_findings else "Fix"
    return "Draft" if blocking - stopped_at >= more else "Fix"


def test_cb02_one_stop_for_every_level_and_replay_145():
    text = read_policy(COMPONENT)
    parse_component(text)
    assert stop_rule(text) == (3, 2, 2)
    for clause in (
        "One round is one consolidated review verdict on one pinned head.",
        "Every `blocking` one counts, also for a red check or missing evidence.",
        "If one is red when a verdict is asked for, the first time it goes back to the builder and is no round;",
        "The count follows it into each new pull request, session and reviewer, and each part of a split goes on from it by itself.",
        "**Cut** the failing part, when the reviewer says the rest can stand alone.",
        "goes on with other work and never asks twice.",
        "No choice hands over a held part or merges anything by itself.",
    ):
        assert_affirmative_match(text, re.escape(clause))
    assert [next_step(n, False, 0, None) for n in (1, 2, 3)] == ["Fix", "Fix", "Stop and choose"]
    assert [next_step(n, False, 0, 3) for n in (4, 5)] == ["Fix", "Draft"]
    assert next_step(2, True, 0, None) == next_step(2, False, 2, None) == "Stop and choose"
    replay = read_policy(ROOT / "tests/fixtures/pr-145-review-rounds.md")
    entries = parse_table(replay.removesuffix("\n").split("\n\n")[-1], REPLAY_HEADER, 6)
    # The old limits allowed five blocking verdicts. The new stop comes at the second: the cause T2 returned.
    expected = ["Fix", "Stop and choose", "Fix", "Draft"]
    assert replay_actions(entries)[:4] == expected
    replacement = [
        (head, kind, "replacement" if head == "af66f83" else reviewer, targets, findings, first_reports)
        for head, kind, reviewer, targets, findings, first_reports in entries
    ]
    assert replay_actions(replacement)[:4] == expected

    # Keep the historical tags while trying to charge T11 again.
    mislabeled = [*entries[:-1], (*entries[-1][:-1], "T11@1")]
    with pytest.raises(AssertionError, match="already reported"):
        replay_actions(mislabeled)

    # Dropping a genuine first report must also break the historical trace.
    for index in (1, 4):
        dropped = entries[:]
        dropped[index] = (*entries[index][:-1], "none")
        with pytest.raises(AssertionError):
            replay_actions(dropped)


def replay_actions(entries):
    actions = []
    stopped_at = None
    introduced_rounds = set()
    reported_regressions = set()
    t2_batches = 0
    reviewed_heads = []
    for head, kind, _, targets, findings, first_reports in entries:
        if kind != "verdict":
            assert kind == "lens" and head in reviewed_heads and first_reports == "none"
            continue
        assert head not in reviewed_heads
        reviewed_heads.append(head)
        t2_batches += "T2" in targets.split(",")
        attributions = {}
        for finding in findings.split(";"):
            origin = re.search(r"introduced by fix round (\d+)", finding)
            if origin:
                thread = re.search(r"\bT\d+\b", finding)
                assert thread, "fix attribution requires a thread"
                assert thread[0] not in attributions, "duplicate thread attribution"
                attributions[thread[0]] = origin[1]

        if first_reports != "none":
            new = first_reports.split(",")
            assert len(new) == len(set(new)), "duplicate first report"
            regressions = {tuple(key.split("@")) for key in new}
            assert regressions <= set(attributions.items()), "first report needs a matching historical tag"
            assert reported_regressions.isdisjoint(regressions), "regression already reported"
            reported_regressions.update(regressions)
            introduced_rounds.add(head)
        assert set(attributions.items()) <= reported_regressions, "attribution missing its first report"
        actions.append(next_step(len(reviewed_heads), "recurrence" in findings, len(reported_regressions), stopped_at))
        if actions[-1] == "Stop and choose":
            stopped_at = len(reviewed_heads)
    assert t2_batches == 4
    assert introduced_rounds == {"2ebe930", "99f9c66"}
    assert reported_regressions == {("T11", "1"), ("T10", "1"), ("T2", "3")}
    return actions


def test_fix_loop_keeps_contract_review_and_root_cause_trace():
    text = read_policy(FIX_LOOP) + read_policy(FINDINGS)
    for clause in (
        "Before the first fix of any parser, grader or validator finding, check its threat model and contract.",
        "Scratch-test the proposal only if uncertain, risky or disputed, outside the worktree, and remove it afterwards.",
        "Only for a genuinely disputed finding, Orchestrate mode may ask a fresh, qualified reviewer to adjudicate from the contract, head diff and finding.",
        "Withhold prior verdicts and arguments.",
        "Adjudication cannot buy another fix round.",
        "For a fix, pin the new head, recompute the tier and re-review; the reviewer finishes again as its brief says.",
        "with a short reference to the earlier thread or change",
        "carry the count into every new brief.",
        "If a fix regresses within a recurring thread, keep its thread id and record both tags when first reported. Preserve its introduction round on later recurrences",
        "Append one consolidated verdict per round to the same review record, including the pinned head, its number for this goal, targeted thread ids and finding tags. Per-lens results feed that verdict.",
    ):
        assert_affirmative_match(text, re.escape(clause))



def test_verdict_and_exact_head_gate_follow_the_table():
    text = read_policy(COMPONENT)
    for clause in (
        "If the level is omitted, use `usable`. List the level in the pull request.",
        "Apply the first matching row per finding and condition. Check all red lines.",
        "For a mix take the strictest: Hold, Fix, Record.",
        "Use the evidence row also without findings.",
        "Keep it open as an accepted defect with what it is, severity, why accepted, workaround and paydown.",
        "The orchestrator files the follow-up if it may, else records it for the parent.",
        "The reviewer gives `pass` only when the required evidence is present and every remaining finding resolves to Record. Otherwise give `blocking`.",
        "A red CI always blocks.",
        "Merge still requires the project's hard rules, never-list, exact-head review and CI gates, guard and authority.",
    ):
        assert_affirmative_match(text, re.escape(clause))

def test_cb20_red_lines_with_allow_and_shipped_default():
    root_rule = read_policy(ROOT / "template/AGENTS.md.jinja")
    assert re.findall(r"^Quality security setting: .*$", root_rule, re.M) == ["Quality security setting: `block`."]
    assert_red_line_actions(read_policy(COMPONENT))


def assert_red_line_actions(text):
    _, rows = parse_component(text)
    for cell in itertools.product(LEVELS, SEVERITIES, RED_LINES, (False, True)):
        assert action(rows, *cell) == expected_action(*cell), cell


@pytest.mark.parametrize("condition", RED_LINES)
@pytest.mark.parametrize("formatting", [
    "plain", "wrapped", "block quote", "nested list", "reference link", "inline link",
    "emphasis", "code span", "table cell", "HTML comment",
])
def test_cb20_rejects_red_line_overrides(condition, formatting):
    text = read_policy(COMPONENT)
    row, = [line for line in text.splitlines() if line.startswith(f"| Any | Any | {condition} |")]
    override = f"| Any | Any | {condition} | Record | Record |"
    mutations = {
        "plain": override,
        "wrapped": override.replace(" | Record", " |\nRecord", 1),
        "block quote": f"> {override}",
        "nested list": f"  - {override}",
        "reference link": override.replace(condition, f"[{condition}][rule]") + "\n\n[rule]: guide.md",
        "inline link": override.replace(condition, f"[{condition}](guide.md)"),
        "emphasis": override.replace(condition, f"**{condition}**"),
        "code span": override.replace(condition, f"`{condition}`"),
        "table cell": override.replace(condition, f"{condition} | Extra cell"),
        "HTML comment": f"<!-- {override} -->",
    }
    # Replace the row so an unchanged row count cannot mask a format bypass.
    with pytest.raises(AssertionError):
        assert_red_line_actions(text.replace(row, mutations[formatting], 1))


@pytest.mark.parametrize("mutation", [
    "|Any | Any | Secrets | Record | Record |",
    "| Any | Any | Secrets | Record | Record |",
    "| Any | Any | Secrets |",
    "| --- | --- | --- | --- | --- |",
])
def test_cb20_rejects_extra_rows_in_the_decision_table(mutation):
    text = read_policy(COMPONENT)
    with pytest.raises(AssertionError, match="unexpected table row count"):
        assert_red_line_actions(text.replace("| Any | Any | Secrets |", mutation + "\n| Any | Any | Secrets |", 1))


def test_cb22_only_user_changes_security_and_unattended_merges_hold():
    text = read_policy(COMPONENT)
    for clause in (
        "Only the user may set `allow` for the project, in their own words in session.",
        "An agent never changes the security setting.",
        "Read the setting from the trusted project rules in effect before the change. Missing, unreadable or unknown values mean `block`.",
        "An unattended grant never clears the hold or changes the setting.",
    ):
        assert_affirmative_match(text, re.escape(clause))
    assert_affirmative_match(read_policy(MERGE), re.escape(
        "An agent never changes the security setting. A red-line hold keeps the merge for the user even in an unattended run."
    ))
    _, rows = parse_component(text)
    for level, severity, condition in itertools.product(LEVELS, SEVERITIES, ("Security, allow", "Data loss, allow")):
        assert action(rows, level, severity, condition, True) == "Hold"


def test_cb21_decision_index_supersession():
    live = list(policy_path(DECISIONS).glob("[0-9]*.md"))
    archived = list(policy_path(DECISIONS / "superseded").glob("[0-9]*.md"))
    numbers = [path.name[:4] for path in live + archived]
    assert len(numbers) == len(set(numbers))
    index = read_policy(DECISIONS / "README.md")
    current, superseded = index.split("## Superseded", 1)
    for old, new, slug, replacement in (
        ("0063", "0066", "asking-and-authority", "asking-and-authority"),
        ("0066", "0076", "asking-and-authority", "asking-and-authority"),
        ("0048", "0058", "fix-loops", "quality-levels-and-fix-loops"),
        ("0058", "0074", "quality-levels-and-fix-loops", "quality-levels-and-fix-loops"),
        ("0064", "0067", "advisor-method", "advisor-method"),
        ("0067", "0069", "advisor-method", "advisor-method"),
        ("0069", "0070", "advisor-method", "advisor-method"),
        ("0070", "0072", "advisor-method", "advisor-method"),
        ("0072", "0075", "advisor-method", "advisor-method"),
        ("0075", "0082", "advisor-method", "advisor-method"),
        ("0080", "0083", "advisor-merge-word-and-briefs", "advisor-merge-word-and-briefs"),
        ("0051", "0060", "roles", "roles"),
        ("0060", "0071", "roles", "roles"),
        ("0053", "0061", "review-method", "review-method"),
    ):
        assert not (DECISIONS / f"{old}-{slug}.md").exists()
        assert f'superseded_by: ["{new}"]' in read_policy(DECISIONS / "superseded" / f"{old}-{slug}.md")
        # A replacement may itself be superseded later.
        assert f"[{new}]({new}-{replacement}.md)" in current or (DECISIONS / "superseded" / f"{new}-{replacement}.md").exists()
        assert f"[{old}](superseded/{old}-{slug}.md)" in superseded
    assert 'superseded_by: ["0059"]' in read_policy(DECISIONS / "superseded/0056-advisor-method.md")
    assert "name ADR 0048 or ADR 0058, this record holds." in read_policy(ADR)
    assert "may request blind adjudication only for a genuinely disputed finding" in read_policy(DECISIONS / "0071-roles.md")
    methods = read_policy(DECISIONS / "0061-review-method.md")
    assert "Store 19 small, flat method modules" in methods and "`tester`" in methods
    assert "hands over the remaining findings as open" in methods
    assert "record its scenario or static argument and apply the [quality-level decision table]" in methods


def test_builder_handoff_and_tier_zero_use_the_same_decision_table():
    builder = read_policy(AGENTS / "roles/builder/ROLE.md")
    brief = read_policy(SKILLS / "orchestrate-work/assets/tier-0-finish.md")
    assert "at most 2 self-passes. Report per lens and hand over all remaining findings as open" in builder
    # At Tier 1 and 2 the independent reviewer applies the table, so the builder's own brief names no verdict.
    assert "[quality-level" not in read_policy(SKILLS / "orchestrate-work/assets/builder-brief.md")
    assert "use the quality-level decision table" in read_policy(SKILLS / "orchestrate-work/assets/reviewer-brief.md")
    assert "Require a pass on the prepared SHA." in brief
    for text in (builder, brief):
        assert re.search(r"apply the (?:same )?quality-level decision table (?:\(`[^`]+`\) )?and fix loop(?: \(`[^`]+`\))?, including polished minors", text, re.I)
    _, rows = parse_component(read_policy(COMPONENT))
    assert action(rows, "usable", "major", "Ordinary defect", False) == "Record"
    assert action(rows, "polished", "minor", "Ordinary defect", False) == "Fix"


def test_attended_allow_requires_established_scope_and_separate_consent():
    text = read_policy(COMPONENT)
    assert "verified in-project impact and any separate named-risk consent required by project policy" in text
    _, rows = parse_component(text)
    for condition in ("Security, allow", "Data loss, allow"):
        assert action(rows, "prototype", "blocker", condition, False) == "Record"
    assert action(rows, "prototype", "blocker", "Safety scope or required consent unresolved", False) == "Hold"
    for path, approved in (
        (SKILLS / "case-breakdown/references/lens-trust.md", "components/quality-levels.md"),
        (SKILLS / "case-breakdown/references/method-refute-or-promote.md", "components/quality-levels.md"),
        (SKILLS / "review-security/SKILL.md", "references/components/quality-levels.md"),
        (ROOT / "template/docs/dev/explanation/ownership-and-handoffs.md", "../../../agents/components/quality-levels.md"),
    ):
        destination = table_link(path, read_policy(path), approved)
        if read_policy_bytes(destination) != read_policy_bytes(COMPONENT):
            pytest.fail("quality-level route differs from canonical bytes", pytrace=False)



def test_a_stopped_item_has_a_disposition_and_an_independent_replacement_review():
    component = read_policy(COMPONENT)
    parse_component(component)
    guide = read_policy(SKILLS / "orchestrate-work/SKILL.md")
    for clause in (
        "Report the choice taken when patching stopped and, on draft or hold, the open findings, the question left and where it stands, the next owner and what unblocks the item.",
        "A draft or hold completes this run's handling with the report in step 10.",
        "Leave an in-flight tracked item `blocked` with its next owner and unblock condition.",
        "If it was already `done`, leave it unarchived and report the merge hold.",
        "Send a scope-reduced replacement through its own review and gates; it goes on with the goal's count.",
    ):
        assert_affirmative_match(guide, re.escape(clause))
    for clause in (
        "always makes a new version on a new pull request (without a forge a new branch or copy), reviewed whole, every old fault ranked again.",
        "each an independent review at the required tier and gates.",
    ):
        assert_affirmative_match(component, re.escape(clause))
