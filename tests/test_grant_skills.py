"""The `grant` and `grant-authority` skills, escalation pointer, and ADR 0042.

Reads the template directly for section-scoped static checks, runs an in-memory
mutation regression test proving unsafe edits fail the validators, and uses the
shared `default_project` fixture to verify generated adapters set the user-only
invocation flag.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("grant", "grant-authority")
PROTOCOL = "template/agents/protocols/escalation.md"
ADVISOR_ROLE = "template/agents/roles/advisor/ROLE.md"
MERGE_WORK = "template/agents/skills/merge-work/SKILL.md"
ORCHESTRATOR_ROLE = "template/agents/roles/orchestrator/ROLE.md.jinja"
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
        (
            2,
            r"^\s*2\.\s+\*\*Reading, creating, changing, moving, disabling, revoking or deleting secrets or "
            r"credentials\.\*\*$",
        ),
        (3, r"^\s*3\.\s+\*\*Force-push or history rewrite\.\*\*$"),
        (
            4,
            r"^\s*4\.\s+\*\*Deleting a repository, a release, or any branch\.\*\* One deletion is not covered by "
            r"this item: deleting the exact head branch of a pull request that this run opened, by the guarded "
            r"merge once that merge has put all of the branch's commits on the default branch \(including the "
            r"merge guard's automatic deletion and deleting its local branch ref\)\. A branch belonging to "
            r"anyone else is never deleted, even if fully merged\. Removing a local worktree is not part of the "
            r"exception: a run removes only a temporary worktree that a recipe creates and removes within the "
            r"same step, never any other worktree \(including the item's worktree\), and lists those worktrees "
            r"in the report for the user to clean up\.$",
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
    list_line = line_matching(mech, r"^Before the run starts, list each never-list item per part and target")
    assert_unconditional(list_line, "Never-list control listing")
    has(
        list_line,
        r"as \*\*`enforced by <control> for <targets>`\*\*, and as \*\*`held by text only`\*\* for every part "
        r"not covered by the active credentials and targets\. Verify coverage for the credentials the run "
        r"actually uses, and wait for the (?:user|invoker) to confirm the list\. "
        r"\*\*Do not start the run before that confirmation\.\*\* "
        r"Repeat every text-only part in the morning report\.$",
    )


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
    step_listing = step_grill if name == "grant" else line_matching(steps, r"^\s*3\.\s+Set the run's overall expiry")
    assert_unconditional(step_listing, f"{name} SKILL.md never-list listing step")
    has(
        step_listing,
        r"list each never-list item per part and target as `enforced by <control> for <targets>` or "
        r"`held by text only`\.$",
    )
    grill_controls = line_matching(grill, r"^\s*4\.\s+\*\*Never-list controls:\*\*")
    assert_unconditional(grill_controls, "Never-list controls grill item")
    has(grill_controls, r"per part and target as `enforced by <control> for <targets>` or `held by text only`")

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


def check_authority_and_actors(skill_md: str, rules_md: str, name: str) -> None:
    """Standing authority, owner-reserved actions, review actors and the session's own actions."""
    scope = section(rules_md, "Scope of this grant" if name == "grant" else "Scope and authority ceiling")
    steps = section(skill_md, "Steps")

    standing = line_matching(scope, r"requires \*\*both\*\* the project's standing authorization")
    assert_unconditional(standing, f"{name} standing authority rule")
    has(
        standing,
        r"requires \*\*both\*\* the project's standing authorization \(its rules or a maintainer's policy; in a "
        r"workcharter project, its rules and role charters, including the merge policy\) \*\*and\*\* the "
        r"harness's permission settings",
    )
    assert "alone are enough" not in standing and "alone is enough" not in standing, standing
    if name == "grant":
        has(standing, r"Permission settings alone are never enough\. When standing authority is unclear, deny the action and queue it\.$")
    else:
        has(standing, r"never the permission settings alone, and when standing authority is unclear the action is denied and queued")

    actors = line_matching(scope, r"^\s*-\s+\*\*Review actors:\*\*")
    assert_unconditional(actors, f"{name} review actors rule")
    has(
        actors,
        r"the agent reviewer posts its `agent-review` status, and a forge approval stays with the authorized "
        r"human; neither skill covers a forge approval or takes over the reviewer's status\. "
        r"The owner's consent to a merge under the `owner` policy is not a forge approval\.$",
    )

    execute = line_matching(steps, r"^\s*[45]\.\s+Execute ")
    assert "any authorized shared-state action" not in execute.lower(), execute
    has(execute, r"never takes over the reviewer's duties \(the `agent-review` status\)")
    if name == "grant":
        has(execute, r"this session runs only the actions that need this session's grant")
    else:
        has(execute, r"this session runs every named granted action")
    relay = line_matching(section(rules_md, "Session boundary, origin and expiry (no relay)"), r"^\s*-\s+Delegates build and hand back")
    assert "any authorized shared-state action" not in relay.lower(), relay
    has(relay, r"never takes over the reviewer's duties \(the `agent-review` status\)")
    if name == "grant":
        has(relay, r"runs only the actions that need this session's grant")

    ceiling = line_matching(scope, r"cannot tell whether the invoker is the owner")
    assert_unconditional(ceiling, f"{name} unknown-invoker rule")
    if name == "grant-authority":
        collaborator = line_matching(scope, r"^\s*-\s+A \*\*collaborator\*\*")
        assert_unconditional(collaborator, "Collaborator rule")
        has(
            collaborator,
            r"may invoke `grant-authority` only for authority that collaborator holds, never for owner-reserved "
            r"actions \(which is why this skill is not named after the owner\)\.$",
        )
        owner_line = line_matching(scope, r"^\s*-\s+\*\*Owner-reserved actions\*\*")
        assert_unconditional(owner_line, "Owner-reserved actions rule")
        assert "approval" not in owner_line.lower(), f"owner-reserved rule must not list approvals: {owner_line}"
        has(owner_line, r"\(such as merging named pull requests under the `owner` policy\) can be granted \*\*only by the owner\*\*\.")
        skill_owner = line_matching(skill_md, r"owner-reserved actions can be granted only by the owner")
        assert_unconditional(skill_owner, "grant-authority SKILL.md owner-only rule")
        assert "approval" not in skill_owner.lower(), skill_owner
        for label, text in (("SKILL.md", skill_md), ("references/rules.md", rules_md)):
            assert not re.search(r"\bapprovals\b", text, re.I), f"grant-authority {label} must not list approvals"

    verify = line_matching(section(skill_md, "Verify"), r"^\s*-\s+No branch was deleted")
    assert_unconditional(verify, f"{name} SKILL.md branch and worktree check")
    has(verify, r"no worktree was removed except a recipe's own temporary one, and every text-only part")

    queue_value = '`--recommended "none: grant question, default deny"`'
    unexp = section(rules_md, "Unexpected cases during the run")
    queue_line = line_matching(unexp, r"^\s*-\s+\*\*Unattended run:\*\*")
    assert queue_value in queue_line, queue_line
    has(queue_line, r'with the default "not granted" \(`--if-no-answer "not granted"`\)')
    handle = line_matching(steps, r"^\s*[56]\.\s+Handle unexpected cases")
    assert queue_value in handle and 'the default "not granted"' in handle, handle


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
    has(report, r"4\.\s+\*\*Next:\*\*.*no recommendation on queued grant questions.*worktrees left for the user to clean up")
    has(report, r"5\.\s+\*\*Never-list enforcement:\*\*\s+repeat every part marked \*\*held by text only\*\*")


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


def test_standing_authority_review_actors_and_session_actions():
    for name in SKILLS:
        skill_md, rules_md = read_skill_pair(name)
        check_authority_and_actors(skill_md, rules_md, name)


def test_grant_authority_limits_to_invoker_authority_and_owner_reserved_to_owner():
    for name in SKILLS:
        skill_md, rules_md = read_skill_pair(name)
        check_authority_and_actors(skill_md, rules_md, name)
        scope = section(rules_md, "Scope of this grant" if name == "grant" else "Scope and authority ceiling")
        has(scope, r"cannot tell whether the invoker is the owner.*collaborator.*owner-reserved actions are denied and queued for the owner")
    _, auth_rules = read_skill_pair("grant-authority")
    auth_scope = section(auth_rules, "Scope and authority ceiling")
    has(auth_scope, r"only authority the invoker holds")
    has(auth_scope, r"owner-reserved actions.*can be granted \*\*only by the owner\*\*")
    has(auth_scope, r"collaborator.*invoke")
    has(read(ADVISOR_ROLE), r"cannot tell whether the invoker is the owner.*collaborator.*owner-reserved actions are denied and queued for the owner")


def _all_checks(skill_md: str, rules_md: str, name: str) -> dict:
    return {
        "never-list": lambda: check_never_list(rules_md),
        "grill": lambda: check_grill_and_defaults(skill_md, rules_md, name),
        "session": lambda: check_session_boundary_and_expiry(skill_md, rules_md, name),
        "unexpected": lambda: check_unexpected_cases_caps_and_report(rules_md),
        "authority": lambda: check_authority_and_actors(skill_md, rules_md, name),
    }


def _owner_only_lines(skill_md: str, rules_md: str, name: str) -> list[tuple[str, str, str]]:
    """(file, label, line) for each statement that holds a rule to the owner only."""
    lines = [("rules", "unknown invoker is a collaborator", line_matching(rules_md, r"cannot tell whether the invoker is the owner"))]
    if name == "grant-authority":
        lines.append(("rules", "owner-reserved actions", line_matching(rules_md, r"^\s*-\s+\*\*Owner-reserved actions\*\*")))
        lines.append(("rules", "collaborator clause", line_matching(rules_md, r"^\s*-\s+A \*\*collaborator\*\*")))
        lines.append(("skill", "owner-reserved actions", line_matching(skill_md, r"owner-reserved actions can be granted only by the owner")))
    return lines


def _mutations(skill_md: str, rules_md: str, name: str) -> list[tuple[str, str, str, str]]:
    """(label, file, old, new): each edit makes a rule weaker or conditional."""
    muts = [
        ("owner-only rule gains a collaborator exception: " + label, which, line, line.rstrip() + " unless a collaborator requests them")
        for which, label, line in _owner_only_lines(skill_md, rules_md, name)
    ]
    muts += [
        ("any fully merged branch may be deleted", "rules",
         "A branch belonging to anyone else is never deleted, even if fully merged.",
         "Any fully merged branch may also be deleted."),
        ("only the run's own head branch becomes any merged branch", "rules",
         "the exact head branch of a pull request that this run opened", "any merged branch"),
        ("item 4 narrowed to unmerged branches", "rules",
         "Deleting a repository, a release, or any branch.", "Deleting a repository, a release, or any unmerged branch."),
        ("the run removes any worktree", "rules",
         "never any other worktree (including the item's worktree), and lists",
         "and any other worktree (including the item's worktree), and lists"),
        ("the run removes only the item's worktree", "rules",
         "a run removes only a temporary worktree that a recipe creates and removes within the same step",
         "a run removes only the item's worktree"),
        ("a recipe's temporary worktree outlives its step", "rules",
         "creates and removes within the same step", "creates"),
        ("the worktree rule dropped from the steps check", "skill",
         "no worktree was removed except a recipe's own temporary one", "worktrees were removed"),
        ("revoking dropped from the secrets item", "rules",
         "disabling, revoking or deleting", "disabling or deleting"),
        ("changing dropped from the secrets item", "rules",
         "creating, changing, moving", "creating, moving"),
        ("permission settings alone become enough", "rules",
         "Permission settings alone are never enough." if name == "grant" else "never the permission settings alone",
         "Permission settings alone are enough." if name == "grant" else "the permission settings alone"),
        ("the session takes over the reviewer's duties", "rules",
         "never takes over the reviewer's duties", "takes over the reviewer's duties"),
        ("the session takes over the reviewer's duties", "skill",
         "never takes over the reviewer's duties", "takes over the reviewer's duties"),
        ("a forge approval is covered", "rules",
         "neither skill covers a forge approval or takes over the reviewer's status",
         "either skill may cover a forge approval or take over the reviewer's status"),
        ("the agent reviewer approves on the forge", "rules",
         "a forge approval stays with the authorized human", "a forge approval stays with the agent reviewer"),
        ("the reviewer does not post its status", "rules",
         "the agent reviewer posts its `agent-review` status, and", "the session posts the `agent-review` status, and"),
        ("queue value emptied", "rules",
         '`--recommended "none: grant question, default deny"`', '`--recommended ""`'),
        ("queue value dropped from the steps", "skill",
         '`--recommended "none: grant question, default deny"`', "no recommendation"),
        ("partial enforcement: targets dropped", "rules",
         "**`enforced by <control> for <targets>`**", "**`enforced by <control>`**"),
        ("partial enforcement: coverage check dropped", "rules",
         "Verify coverage for the credentials the run actually uses, and wait", "Wait"),
    ]
    if name == "grant":
        muts += [
            ("the session runs any authorized shared-state action", "rules",
             "runs only the actions that need this session's grant", "runs any authorized shared-state action"),
            ("the session runs any authorized shared-state action", "skill",
             "runs only the actions that need this session's grant", "runs any authorized shared-state action"),
        ]
    else:
        muts += [
            ("collaborator may request owner-reserved actions", "rules",
             "never for owner-reserved actions", "never for owner-reserved actions unless a collaborator requests them"),
            ("owner-reserved actions list approvals", "rules",
             "(such as merging named pull requests under the `owner` policy)",
             "(such as merging named pull requests under the `owner` policy, or owner-only approvals)"),
            ("owner-reserved actions list approvals", "skill",
             "owner-reserved actions can be granted only by the owner",
             "owner-reserved actions can be granted only by the owner, including owner-only approvals"),
        ]
    return muts


def test_audit_mutations_are_caught_by_a_checker():
    for name in SKILLS:
        skill_md, rules_md = read_skill_pair(name)
        for label, check in _all_checks(skill_md, rules_md, name).items():
            check()  # the unmutated text passes every checker
        for label, which, old, new in _mutations(skill_md, rules_md, name):
            assert old in (rules_md if which == "rules" else skill_md), f"{name} {which}: {label}: missing {old!r}"
            mutated_rules = rules_md.replace(old, new, 1) if which == "rules" else rules_md
            mutated_skill = skill_md.replace(old, new, 1) if which == "skill" else skill_md
            caught = []
            for check_name, check in _all_checks(mutated_skill, mutated_rules, name).items():
                try:
                    check()
                except AssertionError:
                    caught.append(check_name)
            assert caught, f"{name} {which}: mutation not caught by any checker: {label}"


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
        r"deleting a repository, a release, or any branch \(one deletion is not covered",
        r"deleting the exact head branch of a pull request that this run opened.*all of the branch's commits on the default branch",
        r"a branch belonging to anyone else is never deleted, even if fully merged",
        r"a run removes only a temporary worktree that a recipe creates and removes within the same step, never any "
        r"other worktree, including the item's worktree, and lists those worktrees in the report for the user to "
        r"clean up; under a grant run the item worktree is kept and reported instead of removed after the merge",
        r"reading, creating, changing, moving, disabling, revoking or deleting secrets or credentials",
        r"permission settings alone are never enough.*unclear the action is denied and queued",
        r"agent reviewer posts its `agent-review` status, and a forge approval stays with the authorized human; "
        r"neither skill covers a forge approval or takes over the reviewer's status.*owner's consent to a merge "
        r"under the `owner` policy is not a forge approval",
        r"invoking session runs only the actions that need this session's grant",
        r'--recommended "none: grant question, default deny".*default "not granted"',
        r"per part and target as `enforced by <control> for <targets>`.*held by text only.*verified for the credentials the run actually uses",
        r"governs indirect side effects.*operation that would delete anything else is denied",
        r"settings are never changed and the merge guard is never bypassed to make a step possible",
        r"enforced by <control> for <targets>.*held by text only.*does not start before that confirmation",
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


def test_a_grant_question_round_trips_through_the_queue_tool_and_check(default_project, tmp_path):
    """The documented neutral value is accepted by the queue writer and by `check.py --strict`."""
    value = "none: grant question, default deny"
    for name in SKILLS:
        skill_md, rules_md = read_skill_pair(name)
        assert f'`--recommended "{value}"`' in rules_md and f'`--recommended "{value}"`' in skill_md, name
    assert f'`--recommended "{value}"`' in read(PROTOCOL)
    project = shutil.copytree(default_project, tmp_path / "p")
    env = {**os.environ, "REPO_ROOT": str(project)}

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", *args], cwd=project, env=env,
                              capture_output=True, text=True, timeout=120)

    asked = run("tools/question.py", "ask", "May the run merge the named pull request?", "--asked-by",
                "advisor", "--recommended", value, "--if-no-answer", "not granted",
                "--cost", "medium: a merge that was not granted")
    assert asked.returncode == 0, asked.stdout + asked.stderr
    queue = (project / "work" / "HUMAN.md").read_text(encoding="utf-8")
    assert f"- recommended: {value}" in queue and "- if_no_answer: not granted" in queue
    checked = run("tools/check.py", "--strict")
    assert checked.returncode == 0, checked.stdout + checked.stderr
    empty = run("tools/question.py", "ask", "Another grant question?", "--asked-by", "advisor",
                "--recommended", "", "--if-no-answer", "not granted", "--cost", "low: none")
    assert empty.returncode == 0, empty.stdout + empty.stderr
    rejected = run("tools/check.py", "--strict")
    assert rejected.returncode != 0, "check.py must reject a queue entry whose recommended value is empty"


def check_merge_work_permission_question(text: str) -> None:
    """A merge that stops for a permission that was not granted queues a neutral grant question."""
    steps = text
    scope = line_matching(steps, r"^3\.\s+\*\*Scope\.\*\*")
    has(scope, r"`owner`: merge only if the owner approved that specific change.*otherwise stop \(step 7; under a `grant` or `grant-authority` run, as a grant question\)")
    stop = line_matching(steps, r"^7\.\s+\*\*Stop and ask\*\*")
    has(
        stop,
        r"Under a `grant` or `grant-authority` run, when the stop is a permission that was not granted \(no owner grant, or a change the owner did not approve\), "
        r"the queued question is a grant question: use `--recommended \"none: grant question, default deny\"` and "
        r"`--if-no-answer \"not granted\"` instead of the values above, and still supply the case-specific `--cost`\.",
    )
    assert stop.index("--recommended \"<your pick>\"") < stop.index("Under a `grant` or `grant-authority` run, when the stop"), stop


def test_merge_work_routes_a_permission_stop_through_the_grant_question():
    text = read(MERGE_WORK)
    check_merge_work_permission_question(text)
    for old, new in (
        ('`--recommended "none: grant question, default deny"` and', '`--recommended "<your pick>"` and'),
        ('`--if-no-answer "not granted"` instead', '`--if-no-answer "nothing is merged"` instead'),
        ("still supply the case-specific `--cost`", "leave out the cost"),
        ("otherwise stop (step 7; under a `grant` or `grant-authority` run, as a grant question)", "otherwise stop (step 7)"),
        ("Under a `grant` or `grant-authority` run, when the stop", "When the stop"),
        ("step 7; under a `grant` or `grant-authority` run, as a grant question", "step 7, as a grant question"),
    ):
        assert old in text, old
        with pytest.raises(AssertionError):
            check_merge_work_permission_question(text.replace(old, new, 1))


def test_generated_project_keeps_the_item_worktree_and_scopes_the_grant_charter(default_project):
    protocol = (default_project / "agents" / "protocols" / "parallel-work.md").read_text(encoding="utf-8")
    has(protocol, r"Remove the sibling worktree when the item is `done` or `canceled`.*Under a `grant` or `grant-authority` run, keep it and list it in the run's report instead\.")
    merge_work = (default_project / "agents" / "skills" / "merge-work" / "SKILL.md").read_text(encoding="utf-8")
    check_merge_work_permission_question(merge_work)

    charter = (default_project / "agents" / "roles" / "orchestrator" / "ROLE.md").read_text(encoding="utf-8")
    assert "merge_policy: owner" in (default_project / ".copier-answers.yml").read_text(encoding="utf-8")
    has(
        charter,
        r"only with the owner's merge grant \(`merge-work`\)\. A merge grant is the owner's own words, in the "
        r"session or in a record they wrote.*a grant is never relayed.*Any other action on shared state follows "
        r"rule 8 in `AGENTS\.md`\.",
    )
    assert "A grant is the owner's own words" not in flat(charter)
    rule8 = line_matching((default_project / "AGENTS.md").read_text(encoding="utf-8"), r"^8\. Merge policy")
    has(rule8, r"Other shared-state actions need that grant, or a collaborator's grant through `grant-authority`")
