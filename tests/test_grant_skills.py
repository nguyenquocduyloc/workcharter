"""The `grant` and `grant-authority` skills, escalation pointer, and ADR 0042.

Reads the template directly for static checks, and uses the shared `default_project`
fixture to verify generated adapters set the user-only invocation flag.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("grant", "grant-authority")
PROTOCOL = "template/agents/protocols/escalation.md"
ADVISOR_ROLE = "template/agents/roles/advisor/ROLE.md"
ADR_0042 = "docs/decisions/0042-asking-and-authority.md"
ADR_0041_OLD = "docs/decisions/0041-asking-and-authority.md"
ADR_0041_SUPERSEDED = "docs/decisions/superseded/0041-asking-and-authority.md"
DECISIONS_INDEX = "docs/decisions/README.md"
ADR_CITATION = re.compile(r"\bADR[- ]?0\d{3}\b|decisions/(?:superseded/)?\d{4}")
TOOL_TOKENS = (
    "anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
    "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini",
)


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def has(text: str, pattern: str) -> None:
    assert re.search(pattern, flat(text), re.I), pattern


def skill_files(name: str) -> list[Path]:
    folder = ROOT / "template" / "agents" / "skills" / name
    assert folder.is_dir(), f"missing skill folder: {folder}"
    files = sorted(folder.rglob("*.md"))
    assert files, f"no markdown files under {folder}"
    return files


def skill_text(name: str) -> str:
    return "\n\n".join(p.read_text(encoding="utf-8") for p in skill_files(name))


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
    never_items = (
        r"changing rulesets, branch protection or repository settings",
        r"reading, creating or moving secrets or credentials",
        r"force-push or history rewrite",
        r"deleting a repository, branches or releases",
        r"spending money.*forbids any new payment, purchase, plan change, or pay-per-use charge beyond prepaid or subscribed capacity",
        r"harm outside the project",
    )
    for name in SKILLS:
        text = skill_text(name)
        for item in never_items:
            has(text, item)
        has(text, r"harness's deny rules or permission settings")
        has(text, r"merge guard")
        has(text, r"token's own scope")
        has(text, r"enforced by <control>.*held by text only")
        has(text, r"do not start the run before that confirmation")
        has(text, r"repeat every item marked.*held by text only.*morning report")


def test_grant_questions_default_to_deny_with_no_recommendation():
    for name in SKILLS:
        text = skill_text(name)
        has(text, r"default(?:s)? to deny")
        has(text, r"no recommendation")
        has(text, r"grant questions.*permission for an action.*opening grill.*may I do X")
        has(text, r"every other question queued during a run.*normal format.*with a recommendation")

    grant = skill_text("grant")
    has(grant, r"only what agents may already do in the project")
    has(grant, r"decisions the user answered beforehand")
    has(grant, r"no new kind of action")
    has(grant, r"never.*covers an `owner`-policy merge")

    auth = skill_text("grant-authority")
    has(auth, r"one multi-select question.*lists of at most 6 options each")
    has(auth, r"confirmed plan")
    has(auth, r"none preselected")
    has(auth, r"no answer means nothing is granted")
    has(auth, r"scope.*expiry|expiry.*scope")
    has(auth, r"once its scope is done.*used up.*not reused for other targets")


def test_unexpected_case_rule_no_relay_unattended_caps_and_morning_report():
    for name in SKILLS:
        text = skill_text(name)
        # Unexpected cases: reversible choice inside granted work -> decide and log; unnamed wins even if reversible.
        has(text, r"unexpected case.*choice that comes up while doing the granted work")
        has(text, r"reversible choice.*how to do that work.*decided and logged")
        has(text, r"irreversible.*(?:unnamed|did not name).*deny.*do not perform it.*even if the unnamed action is reversible.*unnamed wins")
        # Origin (in-session only, no reuse) and no relay.
        has(text, r"only in the session.*invoker's own words.*written record.*never starts, extends or renews")
        has(text, r"later session never reuses it")
        has(text, r"advisor's session.*never relays it|never relays it.*delegates")
        has(text, r"delegates build and hand back")
        # Unattended option with caps and spend-cap clarification.
        has(text, r"end time")
        has(text, r"time cap")
        has(text, r"pull requests cap.*distinct pull requests that the run opens")
        has(text, r"fix loops cap")
        has(text, r"spend cap")
        has(text, r"spend cap limits only use of services already paid for.*prepaid or subscribed capacity.*model quota.*CI minutes")
        has(text, r"spending money.*forbids any new payment, purchase, plan change, or pay-per-use charge beyond prepaid or subscribed capacity")
        has(text, r"first cap.*end time|end time.*first cap")
        # Morning report contents.
        has(text, r"morning report")
        has(text, r"done \(with evidence\)|what was done.*evidence|completed.*evidence")
        has(text, r"decided for the user")
        has(text, r"queued questions")
        has(text, r"held by text only")
        # Workcharter integration.
        has(text, r"`work/HUMAN\.md`")


def test_grant_authority_limits_to_invoker_authority_and_owner_reserved_to_owner():
    for name in SKILLS:
        text = skill_text(name)
        has(text, r"cannot tell whether the invoker is the owner.*collaborator.*owner-reserved actions are denied and queued for the owner")
    auth = skill_text("grant-authority")
    has(auth, r"only authority the invoker holds")
    has(auth, r"owner-reserved actions.*granted only by the owner|owner-reserved actions.*can be granted only by the owner")
    has(auth, r"collaborator.*invoke")
    has(read(ADVISOR_ROLE), r"cannot tell whether the invoker is the owner.*collaborator.*owner-reserved actions are denied and queued for the owner")


def test_escalation_protocol_points_to_grant_skills_and_preserves_rule_1():
    protocol = read(PROTOCOL)
    ambiguous = protocol.split("## Ambiguous directives", 1)[1].split("\n## ", 1)[0]
    has(ambiguous, r"bounded exception.*`grant` or `grant-authority`.*reversible choice of how to do that work.*goal, the scope or a new action is never decided that way")
    queue = protocol.split("## The queue", 1)[1].split("\n## ", 1)[0]
    has(queue, r"except a grant question.*`grant` or `grant-authority`.*defaults to deny with no recommendation")
    grants = protocol.split("## Grants and delegation", 1)[1].split("\n## ", 1)[0]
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
