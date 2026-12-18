"""Tests for PR-3 fix loops, finding threads, caps, adjudication, reserve, ADR 0048 and ADR 0049."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ADR_0048 = "docs/decisions/0048-fix-loops.md"
ADR_0049 = "docs/decisions/0049-asking-and-authority.md"
ADR_0044_OLD = "docs/decisions/0044-asking-and-authority.md"
ADR_0044_SUPERSEDED = "docs/decisions/superseded/0044-asking-and-authority.md"
DECISIONS_INDEX = "docs/decisions/README.md"

ORCHESTRATOR_SKILL = "template/agents/skills/orchestrate-work/SKILL.md"
BRIEFS = "template/agents/skills/orchestrate-work/references/briefs.md"
REVIEWER_BRIEF = "template/agents/skills/orchestrate-work/assets/reviewer-brief.md"
REVIEW_WORK = "template/agents/skills/review-work/SKILL.md"
GRANT_AUTHORITY_SKILL = "template/agents/skills/grant-authority/SKILL.md"
GRANT_AUTHORITY_RULES = "template/agents/skills/grant-authority/references/rules.md"
GRANT_RULES = "template/agents/skills/grant/references/rules.md"
MAINTAINER_DECISIONS = "docs/maintainers/decisions.md"
MAINTAINER_BACKLOG = "docs/maintainers/backlog.md"

TOOL_TOKENS = (
    "anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
    "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini",
    "nguyenquocduyloc", "/users/", "/home/",
)
ADR_CITATION = re.compile(r"\bADR[- ]?0\d{3}\b|decisions/(?:superseded/)?\d{4}")
RESEARCH_NOTE_PERMALINK = (
    "https://github.com/nguyenquocduyloc/workcharter/blob/"
    "47e566506f551c23ce63babceba261480391c/work/research/2026-12-18-review-pipeline-evidence.md"
)


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def has(text: str, pattern: str) -> None:
    assert re.search(pattern, flat(text), re.I), pattern


def section(text: str, heading: str) -> str:
    marker = f"## {heading}\n"
    assert marker in text, f"missing heading: {marker!r}"
    rest = text.split(marker, 1)[1]
    return re.split(r"\n## ", rest, maxsplit=1)[0]


def test_adr_0048_exists_and_records_fix_loop_policy():
    text = read(ADR_0048)
    fm = text.split("---\n", 2)[1]
    assert "status: accepted" in fm
    assert "decision_makers: human" in fm
    assert "date: 2026-12-18" in fm
    assert "# 0048: Fix loops" in text

    for pattern in (
        r"finding threads?",
        r"\bnew\b.*recurrence of thread.*\bintroduced by fix round\b",
        r"root cause",
        r"cumulative",
        r"(?:default PR round budget|pull-request budget:\*\* default).*4",
        r"Confirm",
        r"per-thread cap.*3",
        r"grader|fixture.*golden",
        r"sub-cap.*2|capped at 2|two rounds",
        r"tightest cap fires first",
        r"early stop.*two fix-introduced blocking rounds|two fix-introduced blocking rounds",
        r"threat model.*contract first",
        r"blind adjudication",
        r"strongest|strictest",
        r"skip adjudication or switch method|skip or change method",
        r"converging",
        r"split.*passes its own (?:verification )?gate",
        r"oscillating",
        r"open-ended",
        r"open major.*accept.*merge.*follow-up issue",
        r"blocker is never accepted|blocker.*never",
        r"minor.*never opens a (?:fix )?round on its own",
        r"grant-authority.*reserve.*(?:PR|pull-request) budget in force",
        r"never (?:draws )?past the per-thread cap.*grader.*sub-cap",
        r"non-safety findings",
        r"2607\.05197.*preprint",
        r"2609\.10123.*preprint",
    ):
        has(text, pattern)

    assert RESEARCH_NOTE_PERMALINK in text
    assert "../../work/research/" not in text


def test_adr_0049_restates_0044_whole_and_points_reserve_to_0048():
    assert not (ROOT / ADR_0044_OLD).exists(), "ADR 0044 must move to docs/decisions/superseded/"
    assert (ROOT / ADR_0044_SUPERSEDED).is_file(), ADR_0044_SUPERSEDED
    assert (ROOT / ADR_0049).is_file(), ADR_0049

    adr44 = read(ADR_0044_SUPERSEDED)
    fm44 = adr44.split("---\n", 2)[1]
    assert "status: superseded" in fm44
    assert 'superseded_by: ["0049"]' in fm44
    assert "date: 2026-12-17" in fm44

    adr49 = read(ADR_0049)
    fm49 = adr49.split("---\n", 2)[1]
    assert "status: accepted" in fm49
    assert "decision_makers: human" in fm49
    assert "date: 2026-12-18" in fm49
    assert '"0044"' in fm49 and "supersedes:" in fm49
    assert "# 0049: Asking the human and authority" in adr49
    assert "## What changed and why" in adr49
    has(adr49, r"ADR 0048|0048-fix-loops\.md")

    def normalize(text: str, *, is_44: bool) -> str:
        body = text.split("---\n", 2)[2]
        body = "## Context" + body.split("## Context", 1)[1]
        if is_44:
            body = body.replace("(../../../template/", "(../../template/")
            old_sentence = (
                "The invoker may set a reserve of extra fix rounds at the grill, usable only for non-safety findings; "
                "the grant holder draws it down past the orchestrator's usual limit of 6 fix loops, one round at a "
                "time, and every other cap and the end time still apply."
            )
            assert old_sentence in body
            return body.replace(old_sentence, "<RESERVE_SENTENCE>")
        new_sentence_match = re.search(
            r"The invoker may set a reserve of extra fix rounds at the grill, usable only for non-safety findings; "
            r"[^\n]+?every other cap and the end time still apply\.",
            body,
        )
        assert new_sentence_match, "missing reserve sentence in ADR 0049"
        return body.replace(new_sentence_match.group(0), "<RESERVE_SENTENCE>")

    assert normalize(adr49, is_44=False) == normalize(adr44, is_44=True)

    reserve_line = next(
        line for line in adr49.splitlines() if line.startswith("- **Delegation and review findings.**")
    )
    has(reserve_line, r"0048|ADR 0048")
    has(reserve_line, r"PR budget in force")
    has(reserve_line, r"never past.*per-thread cap.*grader sub-cap")
    has(reserve_line, r"usable only for non-safety findings")
    assert "6 fix loops" not in reserve_line
    assert "past 6" not in reserve_line


def test_decisions_index_and_live_links_updated_from_0044_to_0048_and_0049():
    index = read(DECISIONS_INDEX)
    current = index.split("## Current", 1)[1].split("## Superseded", 1)[0]
    superseded = index.split("## Superseded", 1)[1]

    assert "[0048](0048-fix-loops.md)" in current
    assert "[0049](0049-asking-and-authority.md)" in current
    assert "0044-asking-and-authority.md" not in current

    assert "| [0044](superseded/0044-asking-and-authority.md) | Asking the human and authority | [0049](0049-asking-and-authority.md) |" in superseded
    for num in ("0016", "0023", "0028", "0029", "0036", "0041", "0042"):
        row = next(line for line in superseded.splitlines() if line.startswith(f"| [{num}]"))
        assert "[0049](0049-asking-and-authority.md)" in row, row
        assert "(0044-asking-and-authority.md)" not in row, row

    for folder in ("docs", "template"):
        for path in sorted((ROOT / folder).rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            for match in re.finditer(r"[^\s()]*0044-asking-and-authority\.md", text):
                target = match.group(0)
                if path.relative_to(ROOT).as_posix().startswith(("docs/decisions/superseded/", "docs/maintainers/release-notes/")):
                    continue
                assert "superseded/0044-asking-and-authority.md" in target, (path, target)


def test_briefs_is_single_home_for_fix_loop_rules():
    briefs = read(BRIEFS)
    sev = section(briefs, "Severity and verdict")
    loop = section(briefs, "Fix loop")

    # Severity and verdict: thread tags, non-widened acceptance, owner-accepted major -> merge + issue
    has(sev, r"\bnew\b.*recurrence of thread.*\bintroduced by fix round\b")
    has(sev, r"root cause")
    has(sev, r"A blocker is closed only by a fix")
    has(sev, r"holder's acceptance never covers a security or safety major, or a major about the grant rules themselves")
    has(sev, r"open major is closed by acceptance.*merge.*follow-up issue")

    # Fix loop: cumulative counting, caps, single precedence rule, early stop, F3, F4, F2
    for pattern in (
        r"one PR round charged once to each touched thread",
        r"cumulatively across reviewers and fix batches",
        r"renaming.*or changing the reviewer never resets",
        r"default PR round budget is 4.*owner may change.*at Confirm",
        r"Cap each single finding thread at 3 rounds",
        r"two rounds on one fixture, grader or golden task",
        r"minor.*one round.*never opens a round on its own",
        r"tightest cap fires first.*Confirm override changes only the PR budget",
        r"grant-authority.*reserve draws only past the PR budget in force.*non-safety findings.*never past the per-thread cap or the grader sub-cap",
        r"stop early after two fix-introduced blocking rounds",
        r"before the first fix of any parser, grader or validator finding.*threat model and contract first",
        r"blind adjudication.*once.*disputed major.*strongest or strictest reviewer.*same model strength at higher effort with the full review method",
        r"already runs at max strength.*skip adjudication or switch method",
        r"minors go straight to follow-up",
        r"converging.*split only a part that passes its own gate.*merge the finished part.*stalled thread (?:becomes|into) a new follow-up",
        r"oscillating.*fixability check.*stop",
        r"open-ended.*stop.*owner decides the contract or idea",
        r"open major closed by acceptance\*\* — accepted by the owner in their own words scoped to the named finding, or by a `grant-authority` holder within `\"Severity and verdict\"` limits.*blocker never closes by acceptance, and a security or safety major is never closed by a grant holder.*merge plus a follow-up issue",
    ):
        has(loop, pattern)


def test_orchestrator_reviewer_and_grant_skills_agree_with_briefs():
    orch = read(ORCHESTRATOR_SKILL)
    orch_body = orch.split("---", 2)[2].strip()
    assert len(orch_body.splitlines()) <= 40

    step7 = next(line for line in orch.splitlines() if line.startswith("7. **Fix loop.**"))
    has(step7, r"Default PR budget is 4 rounds.*owner may change it at Confirm")
    has(step7, r"tightest cap.*early stop")
    has(step7, r"`grant-authority` grant with a reserve.*past the PR budget in force.*non-safety findings only.*never past the per-thread cap or grader sub-cap")
    has(step7, r"references/briefs\.md")

    stop_line = next(line for line in orch.splitlines() if line.startswith("- A fix loop ") and "step 7" in line.lower())
    has(stop_line, r"cap|budget|early stop")

    rev_brief = read(REVIEWER_BRIEF)
    has(rev_brief, r"thread tag.*new.*recurrence of thread.*introduced by fix round")
    has(rev_brief, r"thread id.*introduction round")

    rev_work = read(REVIEW_WORK)
    rev_work_body = rev_work.split("---", 2)[2].strip()
    assert len(rev_work_body.splitlines()) <= 40
    step7_rw = next(line for line in rev_work.splitlines() if line.startswith("7. **Record and route:**"))
    has(step7_rw, r"thread id.*introduction round")

    ga_rules = read(GRANT_AUTHORITY_RULES)
    has(ga_rules, r"draws it down past the PR budget in force \(set at Confirm, default 4\), one round at a time; never past the per-thread cap \(3\) or the grader sub-cap \(2\); every other cap and the end time still apply")
    has(ga_rules, r"usable only for non-safety findings")

    for rules_path in (GRANT_AUTHORITY_RULES, GRANT_RULES):
        has(read(rules_path), r"\*\*Fix loops cap\*\*.*per pull request")

    decisions = read(MAINTAINER_DECISIONS)
    has(decisions, r"PR budget defaults to 4 rounds.*per-thread cap 3.*grader sub-cap 2")
    has(decisions, r"0048-fix-loops\.md")

    backlog = read(MAINTAINER_BACKLOG)
    assert "six fix loops" not in backlog.lower()


def test_modified_template_files_stay_tool_neutral_and_cite_no_adrs():
    for rel in (
        ORCHESTRATOR_SKILL,
        BRIEFS,
        REVIEWER_BRIEF,
        REVIEW_WORK,
        GRANT_AUTHORITY_SKILL,
        GRANT_AUTHORITY_RULES,
        GRANT_RULES,
    ):
        text = read(rel)
        lowered = text.lower()
        for token in TOOL_TOKENS:
            assert token not in lowered, (rel, token)
        assert not ADR_CITATION.search(text), f"{rel} must not cite a root ADR"
