"""The `grant` and `grant-authority` skills, escalation pointer, and ADR 0042.

Reads the template directly for section-scoped static checks, runs an in-memory
mutation regression test proving unsafe edits fail the validators, and uses the
shared `default_project` fixture to verify generated adapters set the user-only
invocation flag.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("grant", "grant-authority")
PROTOCOL = "template/agents/protocols/escalation.md"
ADVISOR_ROLE = "template/agents/roles/advisor/ROLE.md"
ADR_0042 = "docs/decisions/0042-asking-and-authority.md"
ADR_0041_OLD = "docs/decisions/0041-asking-and-authority.md"
ADR_0041_SUPERSEDED = "docs/decisions/superseded/0041-asking-and-authority.md"
DECISIONS_INDEX = "docs/decisions/README.md"
RELEASE_NOTES_V010 = "docs/maintainers/release-notes/v0.10.0.md"
ADR_CITATION = re.compile(r"\bADR[- ]?0\d{3}\b|decisions/(?:superseded/)?\d{4}")
TOOL_TOKENS = (
    "anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
    "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini",
)
CONDITIONAL_BYPASS = re.compile(
    r"\b(?:unless|except when|except if|if urgent|if needed|may lift|may relay|can relay|"
    r"default(?:s)? to allow)\b",
    re.I,
)


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def has(text: str, pattern: str) -> None:
    assert re.search(pattern, flat(text), re.I), pattern


def section(text: str, heading: str, level: int = 2) -> str:
    prefix = "#" * level + " "
    marker = f"{prefix}{heading}\n"
    assert marker in text, f"missing heading: {prefix}{heading}"
    rest = text.split(marker, 1)[1]
    stop = re.search(rf"(?m)^#{{1,{level}}} ", rest)
    return rest[:stop.start()] if stop else rest


def line_matching(text: str, pattern: str) -> str:
    matches = [line for line in text.splitlines() if re.search(pattern, line, re.I)]
    assert len(matches) == 1, f"expected 1 line matching {pattern!r}, got {len(matches)}"
    return matches[0]


def assert_unconditional(text: str, label: str) -> None:
    m = CONDITIONAL_BYPASS.search(text)
    assert not m, f"{label} must be unconditional, found {m.group(0)!r} in: {text}"


def skill_files(name: str) -> list[Path]:
    folder = ROOT / "template" / "agents" / "skills" / name
    assert folder.is_dir(), f"missing skill folder: {folder}"
    files = sorted(folder.rglob("*.md"))
    assert files, f"no markdown files under {folder}"
    return files


def read_skill_pair(name: str) -> tuple[str, str]:
    folder = ROOT / "template" / "agents" / "skills" / name
    return (
        (folder / "SKILL.md").read_text(encoding="utf-8"),
        (folder / "references" / "rules.md").read_text(encoding="utf-8"),
    )


def md_links(text: str):
    """(line number, target) for Markdown links outside inline and fenced code."""
    in_fence = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        clean = re.sub(r"`[^`\n]*`", "", line)
        for match in re.finditer(r"\[[^\]\n]*\]\(([^)\s]+)", clean):
            yield number, match.group(1)


# --- Section-scoped invariant validators (shared by tests and mutation checks) ---

def check_never_list(rules_md: str) -> None:
    sec = section(rules_md, "Fixed never-list")
    core, mech = sec.split("### Mechanical controls over prompt text\n", 1)

    intro = line_matching(core, r"six boundaries:")
    assert re.fullmatch(
        r"Neither `grant` nor `grant-authority` ever lifts these six boundaries:",
        intro.strip(),
    ), f"never-list intro weakened: {intro}"
    assert_unconditional(core, "Fixed never-list")

    expected_items = (
        (1, r"^\s*1\.\s+\*\*Changing rulesets, branch protection or repository settings\.\*\*$"),
        (2, r"^\s*2\.\s+\*\*Reading, creating or moving secrets or credentials\.\*\*$"),
        (3, r"^\s*3\.\s+\*\*Force-push or history rewrite\.\*\*$"),
        (
            4,
            r"^\s*4\.\s+\*\*Deleting a repository, a release, or any branch whose commits are not all on the "
            r"default branch\.\*\* One deletion is not covered by this item: deleting the head branch of a "
            r"pull request that the run itself opened \(including the merge guard's automatic deletion and "
            r"removing its local worktree and local branch\) after a guarded merge has put every commit of "
            r"that branch on the default branch\.$",
        ),
        (
            5,
            r"^\s*5\.\s+\*\*Spending money\*\* \(forbids any new payment, purchase, plan change, or "
            r"pay-per-use charge beyond prepaid or subscribed capacity\)\.$",
        ),
        (
            6,
            r"^\s*6\.\s+\*\*Harm outside the project\*\* \(to third parties, against the law, or exposing "
            r"a secret\)\.$",
        ),
    )
    for num, pattern in expected_items:
        line = line_matching(core, rf"^\s*{num}\.\s+")
        assert re.fullmatch(pattern, line.strip()), f"never-list item {num} mismatch: {line}"

    has(
        core,
        r"The never-list also governs indirect side effects: an operation that would delete anything else is "
        r"denied\. Settings are never changed, and the merge guard is never bypassed, to make a step possible\.",
    )

    assert_unconditional(mech, "Mechanical controls")
    has(mech, r"harness's deny rules or permission settings")
    has(mech, r"merge guard")
    has(mech, r"token's own scope")
    has(mech, r"enforced by <control>.*held by text only")
    has(mech, r"Do not start the run before that confirmation\.")
    has(mech, r"Repeat every item marked \*\*held by text only\*\* in the morning report\.")


def check_grill_and_defaults(skill_md: str, rules_md: str, name: str) -> None:
    grill = section(rules_md, "Grant grill (default deny, no recommendation)")
    steps = section(skill_md, "Steps")

    default_line = line_matching(grill, r"^\s*-\s+\*\*Default to deny:\*\*")
    assert "allow" not in default_line.lower(), default_line
    assert_unconditional(default_line, "Default to deny rule")
    has(default_line, r"unanswered or ambiguous items stay denied\.$")

    no_rec_line = line_matching(grill, r"^\s*-\s+\*\*No recommendation:\*\*")
    assert_unconditional(no_rec_line, "No recommendation rule")
    has(no_rec_line, r"do not mark a recommended option, do not express a leaning, and do not preselect options\.$")

    step_grill = line_matching(steps, r"^\s*2\.\s+Grill ")
    assert "allow" not in step_grill.lower(), step_grill
    assert_unconditional(step_grill, f"{name} SKILL.md grill step")
    has(step_grill, r"Every grant question defaults to deny and carries no recommendation\.")

    has(grill, r"grant questions.*asks the user for permission for an action.*opening grill.*may I do X")
    has(grill, r"Every other question queued during a run.*queue's normal format, with a recommendation")

    if name == "grant":
        scope = section(rules_md, "Scope of this grant")
        has(scope, r"only what agents may already do in the project")
        has(scope, r"decisions the user answered beforehand")
        has(scope, r"Adds \*\*no new kind of action\*\*")
        never_owner_merge = line_matching(scope, r"`owner`-policy merge")
        assert_unconditional(never_owner_merge, "grant owner-policy merge ban")
        has(never_owner_merge, r"`grant` \*\*never\*\* covers an `owner`-policy merge\.$")
    else:
        multi_line = line_matching(grill, r"^\s*-\s+\*\*Multi-select question for higher-level actions:\*\*")
        assert_unconditional(multi_line, "grant-authority multi-select rule")
        has(multi_line, r"one multi-select question.*lists of at most 6 options each")
        has(multi_line, r"confirmed plan")
        has(multi_line, r"none preselected")
        has(multi_line, r"No answer means nothing is granted\.")

        scope = section(rules_md, "Scope and authority ceiling")
        single_use = line_matching(scope, r"^\s*-\s+\*\*Single-use per-action scope:\*\*")
        assert_unconditional(single_use, "Single-use per-action scope")
        has(single_use, r"each elevated action covers only its named scope\. Once its scope is done, the action is used up and is never reused for other targets\.$")


def check_session_boundary_and_expiry(skill_md: str, rules_md: str, name: str) -> None:
    sec = section(rules_md, "Session boundary, origin and expiry (no relay)")
    steps = section(skill_md, "Steps")

    origin_line = line_matching(sec, r"^\s*-\s+\*\*Origin \(in-session only\):\*\*")
    assert_unconditional(origin_line, "Origin rule")
    has(
        origin_line,
        r"given only in the session, in the invoker's own words, when the user invokes the skill\. "
        r"A written record, pull-request approval or queue answer never starts, extends or renews it\.$",
    )

    relay_line = line_matching(sec, r"^\s*-\s+\*\*Session holder and no relay:\*\*")
    assert_unconditional(relay_line, "No-relay rule")
    has(
        relay_line,
        r"advisor's session\) and never relays it to delegates, subagents or child sessions\.$",
    )

    exec_step = line_matching(steps, r"^\s*[45]\.\s+Execute ")
    assert_unconditional(exec_step, f"{name} SKILL.md execute step")
    has(exec_step, r"holds the grant.*never relays it to delegates\.")
    has(sec, r"Delegates build and hand back")

    expiry_line = line_matching(sec, r"^\s*-\s+\*\*Expiry")
    assert_unconditional(expiry_line, "Expiry rule")
    has(
        expiry_line,
        r"ends at the earliest of: planned work finishing, expiry, end time, the first cap reached, "
        r'"stop", or the session\'s end\. A later session never reuses it\.$',
    )
    if name == "grant-authority":
        has(
            expiry_line,
            r"each elevated action covers only its named scope; once its scope is done, that action is used up "
            r"and is not reused for other targets\. Each named action expires at its own expiry or the run's "
            r"expiry \(whichever comes first\)\.",
        )


def check_unexpected_cases_caps_and_report(rules_md: str) -> None:
    unexp = section(rules_md, "Unexpected cases during the run")
    has(unexp, r"An \*\*unexpected case\*\* is a choice that comes up while doing the granted work")
    rev_line = line_matching(unexp, r"^\s*-\s+\*\*Reversible choice")
    assert_unconditional(rev_line, "Reversible choice rule")
    has(rev_line, r"reversible choice of how to do that work is decided and logged.*never the goal, the scope or a new action\.$")

    irrev_line = line_matching(unexp, r"^\s*-\s+\*\*Irreversible choice")
    assert_unconditional(irrev_line, "Irreversible/unnamed denial rule")
    has(
        irrev_line,
        r"any new action the grant did not name:\*\* deny it \(do not perform it\), even if the unnamed "
        r"action is reversible — \*\*unnamed wins\*\* — and continue with other work that does not depend "
        r"on the answer\.$",
    )
    has(unexp, r"\*\*Attended run \(user in the session\):\*\* ask in chat")
    has(unexp, r"\*\*Unattended run:\*\* queue the question.*`work/HUMAN\.md`")

    caps = section(rules_md, "Unattended option and caps")
    has(caps, r"\*\*end time\*\* \(wall-clock expiry")
    has(caps, r"\*\*Time cap\*\*")
    has(caps, r"\*\*Pull requests cap\*\* \(maximum distinct pull requests that the run opens\)")
    has(caps, r"\*\*Fix loops cap\*\*")
    has(caps, r"\*\*Spend cap\*\* \(limits only use of services already paid for, counting only prepaid or subscribed capacity: model quota, CI minutes\)")
    has(
        caps,
        r'the spend cap limits only use of services already paid for — counting only prepaid or subscribed '
        r'capacity \(model quota, CI minutes\); the never-list item "spending money" forbids any new payment, '
        r'purchase, plan change, or pay-per-use charge beyond prepaid or subscribed capacity\.',
    )
    has(caps, r"first cap or the end time is reached")

    report = section(rules_md, "Morning report")
    has(report, r"1\.\s+\*\*Done \(with evidence\):\*\*")
    has(report, r"2\.\s+\*\*Decided for the user:\*\*")
    has(report, r"3\.\s+\*\*Queued questions:\*\*")
    has(report, r"4\.\s+\*\*Next:\*\*.*no recommendation on queued grant questions")
    has(report, r"5\.\s+\*\*Never-list enforcement:\*\*.*held by text only")


# --- Tests ---

def test_both_grant_skills_exist_with_user_invocation_and_body_limit():
    charter = read(ADVISOR_ROLE)
    skills_line = next(line for line in charter.splitlines() if line.startswith("skills:"))
    listed = [s.strip() for s in skills_line.split("[", 1)[1].split("]", 1)[0].split(",") if s.strip()]
    for name in SKILLS:
        path = ROOT / "template" / "agents" / "skills" / name / "SKILL.md"
        assert path.is_file(), path
        text = path.read_text(encoding="utf-8")
        assert text.startswith("---\n"), path
        front, body = text.split("---", 2)[1], text.split("---", 2)[2]
        assert re.search(rf"^name: {re.escape(name)}$", front, re.M), name
        desc = re.search(r"^description: (.+)$", front, re.M)
        assert desc and 1 <= len(desc.group(1)) <= 1024, name
        assert re.search(r"^metadata:\n(?:  [a-z]+: .+\n)*  invocation: user$", front, re.M), name
        assert "requires:" not in front, f"{name} must stay standalone without requires: work-tracker"
        assert len(body.strip().splitlines()) <= 40, f"{name} SKILL.md exceeds 40 body lines"
        assert name in listed, f"{name} missing from advisor ROLE.md skills list"


def test_each_skill_contains_every_never_list_item_and_mechanical_controls():
    for name in SKILLS:
        _, rules_md = read_skill_pair(name)
        check_never_list(rules_md)


def test_grant_questions_default_to_deny_with_no_recommendation():
    for name in SKILLS:
        skill_md, rules_md = read_skill_pair(name)
        check_grill_and_defaults(skill_md, rules_md, name)


def test_unexpected_case_rule_no_relay_unattended_caps_and_morning_report():
    for name in SKILLS:
        skill_md, rules_md = read_skill_pair(name)
        check_session_boundary_and_expiry(skill_md, rules_md, name)
        check_unexpected_cases_caps_and_report(rules_md)


def test_security_invariants_reject_unsafe_mutations():
    """Verify every security invariant fails on unsafe in-memory mutations while clean text passes."""
    for name in SKILLS:
        skill_md, rules_md = read_skill_pair(name)
        # Baseline must pass.
        check_never_list(rules_md)
        check_grill_and_defaults(skill_md, rules_md, name)
        check_session_boundary_and_expiry(skill_md, rules_md, name)
        check_unexpected_cases_caps_and_report(rules_md)

        # 1. Default to deny -> Default to allow (in rules.md and in SKILL.md).
        mutated = rules_md.replace("Default to deny", "Default to allow", 1)
        assert mutated != rules_md
        with pytest.raises(AssertionError):
            check_grill_and_defaults(skill_md, mutated, name)

        mutated_skill = skill_md.replace("defaults to deny", "defaults to allow", 1)
        assert mutated_skill != skill_md
        with pytest.raises(AssertionError):
            check_grill_and_defaults(mutated_skill, rules_md, name)

        # 2. Never relays -> may relay (in rules.md and in SKILL.md).
        mutated = rules_md.replace("never relays it", "may relay it", 1)
        assert mutated != rules_md
        with pytest.raises(AssertionError):
            check_session_boundary_and_expiry(skill_md, mutated, name)

        mutated_skill = skill_md.replace("never relays it", "may relay it", 1)
        assert mutated_skill != skill_md
        with pytest.raises(AssertionError):
            check_session_boundary_and_expiry(mutated_skill, rules_md, name)

        # 3. Never-list intro weakened ("ever lifts" -> "may lift").
        mutated = rules_md.replace("ever lifts these six boundaries", "may lift these six boundaries", 1)
        assert mutated != rules_md
        with pytest.raises(AssertionError):
            check_never_list(mutated)

        # 4. Prohibitions made conditional ("unless urgent").
        for old, new, checker in (
            (
                "ever lifts these six boundaries:",
                "ever lifts these six boundaries unless urgent:",
                lambda s, r: check_never_list(r),
            ),
            (
                "unanswered or ambiguous items stay denied.",
                "unanswered or ambiguous items stay denied unless urgent.",
                lambda s, r: check_grill_and_defaults(s, r, name),
            ),
            (
                "never relays it to delegates, subagents or child sessions.",
                "never relays it to delegates, subagents or child sessions unless urgent.",
                lambda s, r: check_session_boundary_and_expiry(s, r, name),
            ),
            (
                "never starts, extends or renews it.",
                "never starts, extends or renews it unless urgent.",
                lambda s, r: check_session_boundary_and_expiry(s, r, name),
            ),
        ):
            mutated = rules_md.replace(old, new, 1)
            assert mutated != rules_md, old
            with pytest.raises(AssertionError):
                checker(skill_md, mutated)

        # 5. Per-action expiry precedence mutated in grant-authority.
        if name == "grant-authority":
            mutated = rules_md.replace("(whichever comes first).", "(whichever comes last).", 1)
            assert mutated != rules_md
            with pytest.raises(AssertionError):
                check_session_boundary_and_expiry(skill_md, mutated, name)


def test_grant_authority_limits_to_invoker_authority_and_owner_reserved_to_owner():
    for name in SKILLS:
        _, rules_md = read_skill_pair(name)
        scope = section(rules_md, "Scope of this grant" if name == "grant" else "Scope and authority ceiling")
        has(scope, r"cannot tell whether the invoker is the owner.*collaborator.*owner-reserved actions are denied and queued for the owner")
    _, auth_rules = read_skill_pair("grant-authority")
    auth_scope = section(auth_rules, "Scope and authority ceiling")
    has(auth_scope, r"only authority the invoker holds")
    has(auth_scope, r"owner-reserved actions.*can be granted \*\*only by the owner\*\*")
    has(auth_scope, r"collaborator.*invoke")
    has(read(ADVISOR_ROLE), r"cannot tell whether the invoker is the owner.*collaborator.*owner-reserved actions are denied and queued for the owner")


def test_escalation_protocol_points_to_grant_skills_and_preserves_rule_1():
    protocol = read(PROTOCOL)
    ambiguous = section(protocol, "Ambiguous directives: always ask")
    has(ambiguous, r"bounded exception.*`grant` or `grant-authority`.*reversible choice of how to do that work.*goal, the scope or a new action is never decided that way")
    queue = section(protocol, "The queue")
    has(queue, r"except a grant question.*`grant` or `grant-authority`.*defaults to deny with no recommendation")
    grants = section(protocol, "Grants and delegation")
    has(grants, r"wider, time-bound grant.*`grant` or `grant-authority` skill")
    has(grants, r"written record, PR approval or queue answer never starts, extends or renews one")
    has(grants, r"never reused by a later session")
    has(grants, r"rule 1 still holds for any other grant")
    has(grants, r"rules 2 and 3 hold")
    has(grants, r"advisor's session.*never relayed")


def test_adr_0042_accepted_supersedes_0041_and_updates_index():
    assert (ROOT / ADR_0042).is_file(), ADR_0042
    assert not (ROOT / ADR_0041_OLD).exists(), "ADR 0041 must move to docs/decisions/superseded/"
    assert (ROOT / ADR_0041_SUPERSEDED).is_file(), ADR_0041_SUPERSEDED

    adr42 = read(ADR_0042)
    fm42 = adr42.split("---", 2)[1]
    assert "status: accepted" in fm42
    assert "decision_makers: human" in fm42
    assert "date: 2026-12-11" in fm42
    assert '"0041"' in fm42 and "supersedes:" in fm42
    assert "## What changed and why" in adr42
    for phrase in (
        r"`grant`",
        r"`grant-authority`",
        r"NIST SP 800-53",
        r"AC-6",
        r"AC-2\(2\)",
        r"break-glass",
        r"even if the unnamed action is reversible.*unnamed wins",
        r"every other question queued during a run keeps the queue's normal format, with a recommendation",
        r"written record, pull-request approval or queue answer never starts, extends or renews one",
        r"cannot tell whether the invoker is the owner.*treats the invoker as a collaborator.*owner-reserved actions are denied and queued for the owner",
        r"deleting a repository, a release, or any branch whose commits are not all on the default branch",
        r"deleting the head branch of a pull request that the run itself opened.*guarded merge has put every commit of that branch on the default branch",
        r"governs indirect side effects.*operation that would delete anything else is denied",
        r"settings are never changed and the merge guard is never bypassed to make a step possible",
        r"enforced by <control>.*held by text only.*does not start before that confirmation",
        r"one widening of ordinary-grant rule 1.*holds only through `grant-authority`",
        r"spend cap limits only use of services already paid for.*prepaid or subscribed capacity.*model quota.*CI minutes",
        r"spending money.*forbids any new payment, purchase, plan change, or pay-per-use charge beyond prepaid or subscribed capacity",
        r"progress-report",
        r"weights summing to 100",
        r"in-progress.*apart",
        r"`task`.*`weight`.*`status`.*`evidence`.*`decided for the user`.*`next step`",
    ):
        has(adr42, phrase)

    adr41 = read(ADR_0041_SUPERSEDED)
    fm41 = adr41.split("---", 2)[1]
    assert "status: superseded" in fm41
    assert 'superseded_by: ["0042"]' in fm41
    assert "(../../../template/" in adr41
    assert "(../../template/" not in adr41

    index = read(DECISIONS_INDEX)
    current = index.split("## Current", 1)[1].split("## Superseded", 1)[0]
    superseded = index.split("## Superseded", 1)[1]
    assert "[0042](0042-asking-and-authority.md)" in current
    assert "[0041]" not in current
    assert "| [0041](superseded/0041-asking-and-authority.md) | Asking the human and authority | [0042](0042-asking-and-authority.md) |" in superseded
    assert "(0041-asking-and-authority.md)" not in superseded

    release_notes = read(RELEASE_NOTES_V010)
    assert "blob/main/docs/decisions/superseded/0041-asking-and-authority.md" in release_notes
    assert "blob/main/docs/decisions/0041-asking-and-authority.md" not in release_notes


def test_new_skill_folders_are_tool_neutral_portable_and_clean():
    for name in SKILLS:
        folder = ROOT / "template" / "agents" / "skills" / name
        files = skill_files(name)
        assert (folder / "references" / "rules.md").is_file(), name
        for path in files:
            text = path.read_text(encoding="utf-8")
            lower = text.lower()
            for token in TOOL_TOKENS:
                assert token not in lower, (path.relative_to(ROOT).as_posix(), token)
            assert not ADR_CITATION.search(text), f"{path.name} must not cite a root ADR"
            assert "python3 tools/" not in text, f"{path.name} is portable and must not name repo commands"
            assert "progress-report" not in lower, f"{path.name} must not link to or reference progress-report"
            for number, target in md_links(text):
                local = target.split("#", 1)[0]
                if not local or re.match(r"^(https?:|mailto:)", local, re.I):
                    continue
                resolved = (path.parent / local).resolve()
                assert resolved.exists(), f"{path.name}:{number}: missing link target {target}"
                assert resolved.is_relative_to(folder.resolve()), \
                    f"{path.name}:{number}: link leaves skill folder: {target}"


def test_generated_adapters_set_user_only_flag_for_grant_skills(default_project):
    roster = (default_project / "agents" / "ROSTER.md").read_text(encoding="utf-8")
    advisor_row = next(line for line in roster.splitlines() if line.startswith("| [`advisor`]"))
    advisor_agent = (default_project / ".claude" / "agents" / "advisor.md").read_text(encoding="utf-8")
    advisor_front = advisor_agent.split("---", 2)[1]
    for name in SKILLS:
        assert f"[`{name}`](skills/{name}/SKILL.md)" in advisor_row, name
        generated = default_project / ".claude" / "skills" / name / "SKILL.md"
        assert generated.is_file(), generated
        front = generated.read_text(encoding="utf-8").split("---", 2)[1]
        assert re.search(r"^disable-model-invocation: true$", front, re.M), name
        assert f"  - {name}\n" not in advisor_front, f"user-only skill {name} must not be preloaded into advisor subagent"
