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
SHARED_RESERVE_SENTENCE = (
    "The invoker may set, at the grill, a reserve of extra fix rounds (per run, not per pull request), usable only for "
    "non-safety findings and never used for safety or security findings; the grant holder draws it down one round at a "
    "time, extending only the pull-request round budget in force (set at Confirm, default 4), and every other cap and "
    "stop rule still applies: the per-thread cap (3), the grader, fixture and golden-task sub-cap (2), early stop, and "
    "the end time."
)
SHARED_EARLY_STOP_PREFIX = (
    "Stop early, without waiting for the pull-request round budget, after two blocking rounds that were introduced by "
    "fixes (each such round has a new blocking finding tagged `introduced by fix round`"
)
SHARED_SPLIT_SENTENCE = (
    "move the stalled thread at its cap to a new follow-up item (`work/inbox/` if the project has one, or an issue); "
    "the finished part merges only after its own review passes, with no open blocker or major in its scope, and only "
    "when the reviewer confirms it is safe to merge without the moved thread. A blocker is never accepted, but moving "
    "it under the split rule is not accepting it."
)
SHARED_RANK_SENTENCE = (
    "A finding's rank is the reviewer's, and the orchestrator never downgrades a major to a minor "
    "(it may escalate, adjudicate once at a cap, or split)."
)
SKILL_DIR = Path(BRIEFS).parent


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
        r"pull-request round budget:\*\* default.*4",
        r"Confirm",
        r"per-thread cap.*3",
        r"fixtures, graders and golden tasks",
        r"sub-cap:\*\* `2` rounds on one fixture, grader or golden task",
        r"tightest cap fires first",
        r"charges `1` pull-request round, plus `1` round to each thread it was sent to fix, whether or not the fix worked \(a recurrence still counts",
        r"starts at `0` and is first charged by the next batch sent to fix it",
        r"stop early, without waiting for the pull-request round budget, after two blocking rounds that were introduced by fixes.*introduced by fix round.*repeatedly damaging inputs that used to be valid counts as an introduced blocking finding",
        r"before the first fix of any parser, grader or validator finding, check its threat model and contract first",
        r"blind adjudication",
        r"strongest or strictest",
        r"skip adjudication or switch method",
        r"converging",
        r"move the stalled thread at its cap to a new follow-up item.*finished part merges only after its own review passes, with no open blocker or major in its scope, and only when the reviewer confirms it is safe to merge without the moved thread\. a blocker is never accepted, but moving it under the split rule is not accepting it",
        r"oscillating",
        r"open-ended",
        r"only the owner accepts an open major.*explicitly covers accepting majors, naming one finding per acceptance.*acceptance closes the finding; the merge still follows the project's merge policy, and then open a follow-up issue",
        r"finding's rank is the reviewer's, and the orchestrator never downgrades a major to a minor",
        r"a minor.*fixed only inside a round that was opened for blocking findings.*never opens a round by itself.*otherwise it becomes a follow-up issue",
        r"live once in shipped text inside `template/agents/skills/orchestrate-work/references/briefs\.md`.*`orchestrate-work/SKILL\.md` points to `references/briefs\.md` instead of restating the numbers.*ADRs \(`0048`, `0049`\) may restate",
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
            r"Under \[ADR 0048\]\(0048-fix-loops\.md\): " + re.escape(SHARED_RESERVE_SENTENCE),
            body,
        )
        assert new_sentence_match, "missing reserve sentence in ADR 0049"
        return body.replace(new_sentence_match.group(0), "<RESERVE_SENTENCE>")

    assert normalize(adr49, is_44=False) == normalize(adr44, is_44=True)

    reserve_line = next(
        line for line in adr49.splitlines() if line.startswith("- **Delegation and review findings.**")
    )
    has(reserve_line, r"0048|ADR 0048")
    assert SHARED_RESERVE_SENTENCE in flat(reserve_line)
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

    # Severity and verdict: thread tags, reviewer rank rule, non-widened acceptance + merge policy
    has(sev, r"\bnew\b.*recurrence of thread.*\bintroduced by fix round\b")
    has(sev, r"root cause")
    assert SHARED_RANK_SENTENCE in flat(sev)
    has(sev, r"A blocker is closed only by a fix")
    has(sev, r"holder's acceptance never covers a security or safety major, or a major about the grant rules themselves")
    has(sev, r"only the owner.*accepts an open major.*explicitly covers accepting majors, naming one finding per acceptance.*acceptance closes the finding; the merge still follows the project's merge policy, and then open a follow-up issue")

    # Fix loop: cumulative counting, caps, single precedence rule, early stop, F3, F4, F2, cold-reader fixes
    for pattern in (
        r"exact fix from the reviewer: the reviewer checks its proposed fix in a throwaway scratch copy.*the orchestrator never builds",
        r"charges 1 pull-request round, plus 1 round to each thread it was sent to fix, whether or not the fix worked \(a recurrence still counts",
        r"thread introduced by fix round `r` \(`introduced by fix round r`, thread id `Tm`\) starts at `0` and is first charged by the next batch sent to fix it",
        r"cumulatively across reviewers and fix batches",
        r"renaming.*or changing the reviewer never resets",
        r"default pull-request round budget is 4.*owner may change.*at Confirm",
        r"Cap each single finding thread at 3 rounds",
        r"cap the rounds spent on fixtures, graders and golden tasks at two rounds on one fixture, grader or golden task",
        r"minor finding is fixed only inside a round that was opened for blocking findings.*never opens a round by itself\. otherwise it becomes a follow-up issue",
        r"tightest cap fires first.*Confirm override changes only the pull-request round budget",
        r"stop early, without waiting for the pull-request round budget, after two blocking rounds that were introduced by fixes.*introduced by fix round.*repeatedly damaging inputs that used to be valid counts as an introduced blocking finding",
        r"before the first fix of any parser, grader or validator finding.*threat model and contract first",
        r"blind adjudication.*once.*disputed major.*strongest or strictest reviewer.*same model strength at higher effort with the full review method",
        r"already runs at max strength.*skip adjudication or switch method",
        r"minors go straight to follow-up",
        r"converging.*move the stalled thread at its cap to a new follow-up item.*finished part merges only after its own review passes, with no open blocker or major in its scope, and only when the reviewer confirms it is safe to merge without the moved thread\. a blocker is never accepted, but moving it under the split rule is not accepting it",
        r"oscillating.*fixability check.*stop",
        r"open-ended.*stop.*owner decides the contract",
        r"open major closed by acceptance:\*\*.*only the owner accepts an open major.*explicitly covers accepting majors, naming one finding per acceptance.*acceptance closes the finding, the merge still follows the project's merge policy, and then open a follow-up issue",
    ):
        has(loop, pattern)
    fixability_line = next(line for line in loop.splitlines() if line.startswith("3. "))
    assert "golden-task" not in fixability_line
    assert "parser, grader or validator finding" in fixability_line


def test_orchestrator_reviewer_and_grant_skills_agree_with_briefs():
    orch = read(ORCHESTRATOR_SKILL)
    orch_body = orch.split("---", 2)[2].strip()
    assert len(orch_body.splitlines()) <= 40

    step7 = next(line for line in orch.splitlines() if line.startswith("7. **Fix loop.**"))
    has(step7, r"references/briefs\.md")
    has(step7, r"`grant-authority` grant with a reserve of extra fix rounds, the grant holder draws it down past the pull-request round budget in force within `references/briefs\.md` limits; every other cap, stop rule, and the end time still apply")
    assert not re.search(r"\b[12346]\b", step7), f"step 7 must point to briefs.md without restating loop numbers: {step7!r}"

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
    assert SHARED_RESERVE_SENTENCE in flat(ga_rules)
    assert SHARED_RESERVE_SENTENCE in flat(read(ADR_0048))
    assert SHARED_RESERVE_SENTENCE in flat(read(ADR_0049))
    assert SHARED_RESERVE_SENTENCE in flat(read(BRIEFS))

    # ADR 0048 and briefs.md also share exact early-stop, rank, split, and fixability lists.
    assert SHARED_RANK_SENTENCE in flat(read(ADR_0048))
    assert SHARED_RANK_SENTENCE in flat(read(BRIEFS))
    assert SHARED_SPLIT_SENTENCE in flat(read(ADR_0048))
    assert SHARED_SPLIT_SENTENCE in flat(read(BRIEFS))
    assert SHARED_EARLY_STOP_PREFIX in flat(read(ADR_0048))
    assert SHARED_EARLY_STOP_PREFIX in flat(read(BRIEFS))
    adr48_fixability = next(line for line in read(ADR_0048).splitlines() if line.startswith("- **Pre-fix fixability check.**"))
    assert "golden-task" not in adr48_fixability
    assert "parser, grader or validator finding" in adr48_fixability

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
