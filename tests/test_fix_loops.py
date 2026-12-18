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
SHARED_EARLY_STOP = (
    "Stop early, without waiting for the pull-request round budget, after two blocking rounds that were introduced by "
    "fixes (each such round has a new blocking finding tagged `introduced by fix round`). Repeatedly damaging inputs "
    "that used to be valid counts as an introduced blocking finding."
)
SHARED_SPLIT_SENTENCE = (
    "move the stalled thread at its cap to a new follow-up item (`work/inbox/` if the project has one, or an issue); "
    "the finished part merges only after its own review passes, with no open blocker or major in its scope, and only "
    "when the reviewer confirms it is safe to merge without the moved thread. A blocker is never accepted, but moving "
    "it under the split rule is not accepting it."
)
SHARED_RANK_SENTENCE = (
    "A finding's rank is the reviewer's, and the orchestrator never downgrades a major to a minor "
    "(it may escalate, request adjudication under the blind adjudication rule, or split)."
)
SHARED_ADJUDICATION = (
    "once per pull request, when majors remain after round 4 (before any fifth round), run one blind adjudication pass "
    "for the remaining open majors only, using the strongest or strictest reviewer the project has (or "
    "the same model at higher effort with the full review method"
)
SHARED_BLIND = "withholding prior round arguments"
SHARED_ADJUDICATION_TRIGGER = (
    "A thread cap or a grader, fixture or golden-task sub-cap never triggers adjudication: those go to triage by state"
)
SHARED_OSCILLATING = (
    "**Oscillating:** run the fixability check, then stop and escalate if the thread is still unresolved."
)
SHARED_OPEN_ENDED = (
    "**Open-ended:** stop so the owner decides the contract or whether the idea stays in scope."
)
SHARED_ACCEPTANCE = (
    "only the owner accepts an open major: in their own words scoped to that named finding, or through a "
    "`grant-authority` grant that explicitly covers accepting majors, naming one finding per acceptance"
)
SHARED_ACCEPTANCE_TAIL = (
    "acceptance closes the finding; the merge still follows the project's merge policy, and then open a follow-up issue."
)
SHARED_MINOR = (
    "A minor finding is fixed only inside a round that was opened for blocking findings (1 round in the pull request); "
    "it never opens a round by itself. Otherwise it becomes a follow-up issue (or an item in `work/inbox/` if the "
    "project has one)."
)
SHARED_FIXABILITY = (
    "Before the first fix of any parser, grader or validator finding, check its threat model and contract first rather "
    "than tuning tests, assertions or code blindly."
)
SKILL_DIR = Path(BRIEFS).parent

EVIDENCE_NOTE_PERMALINK = (
    "https://github.com/nguyenquocduyloc/workcharter/blob/"
    "01e7d0048ba2833c48e4568a8d1dd2445d9960a5/work/research/2026-12-18-review-pipeline-evidence.md"
)


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def has(text: str, pattern: str) -> None:
    assert re.search(pattern, flat(text), re.I), pattern


def pins(text: str, *fragments: str) -> None:
    """Each fragment is in the text exactly (whitespace-normalized, case-insensitive), so an edit to it is caught."""
    body = flat(text).lower()
    for fragment in fragments:
        assert flat(fragment).lower() in body, fragment


def absent(text: str, *fragments: str) -> None:
    body = flat(text).lower()
    for fragment in fragments:
        assert flat(fragment).lower() not in body, fragment


def section(text: str, heading: str) -> str:
    marker = f"## {heading}\n"
    assert marker in text, f"missing heading: {marker!r}"
    rest = text.split(marker, 1)[1]
    return re.split(r"\n## ", rest, maxsplit=1)[0]


def numbered(text: str, prefix: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(prefix))


def test_adr_0048_exists_and_records_fix_loop_policy():
    text = read(ADR_0048)
    fm = text.split("---\n", 2)[1]
    assert "status: accepted" in fm
    assert "decision_makers: human" in fm
    assert "date: 2026-12-18" in fm
    assert "# 0048: Fix loops" in text

    pins(
        text,
        "`new` (assigning thread id `Tn` and introduction round `r`), `recurrence of thread Tn`, or `introduced by fix round r`",
        "Thread identity is judged by root cause, never by wording.",
        "Renaming a finding or changing the reviewer never resets a count.",
        "is created once and appended at each review: it stores each reviewed head's round number and the thread ids its "
        "batch was sent to fix, and each finding's thread id and introduction round",
        "Count rounds cumulatively across reviewers and fix batches.",
        "charges `1` pull-request round, plus `1` round to each thread it was sent to fix, whether or not the fix worked "
        "(a recurrence still counts",
        "starts at `0` and is first charged by the next batch sent to fix it",
        "Tightest cap fires first; the owner's Confirm override changes only the pull-request round budget",
        "**Pull-request round budget:** default `4` rounds (the owner may change it at Confirm).",
        "**Per-thread cap:** `3` rounds on any single finding thread `Tn`.",
        "**Fixtures, graders and golden tasks sub-cap:** `2` rounds on one fixture, grader or golden task.",
        "**Minors:** fixed only inside a round that was opened for blocking findings (`1` round in the pull request); it "
        "never opens a round by itself. Otherwise it becomes a follow-up issue",
        SHARED_EARLY_STOP,
        SHARED_FIXABILITY,
        SHARED_ADJUDICATION,
        SHARED_BLIND,
        SHARED_ADJUDICATION_TRIGGER,
        "Send minors to follow-up issues.",
        "If the review already runs at maximum strength, skip adjudication or switch method.",
        "This pass preserves every cap and stop rule. The landing reviewer still reads the full record.",
        "At a thread cap, a grader, fixture or golden-task sub-cap, early stop, or the pull-request round budget/reserve "
        "limit, route by state",
        "**Converging:** " + SHARED_SPLIT_SENTENCE,
        SHARED_OSCILLATING,
        SHARED_OPEN_ENDED,
        SHARED_ACCEPTANCE,
        SHARED_ACCEPTANCE_TAIL,
        SHARED_RANK_SENTENCE,
        "live once in shipped text inside `template/agents/skills/orchestrate-work/references/briefs.md`",
        "`orchestrate-work/SKILL.md` points to `references/briefs.md` instead of restating the numbers",
        "ADRs (`0048`, `0049`) may restate the rules as decision records",
    )
    absent(text, "disputed major", "oscillating:** run the fixability check or stop", "adjudicate once at a cap")
    # Sources: what each supports, and the numbers are local policy.
    pins(
        text,
        "first three to four repair iterations yielded most of the gains in the workflows they studied.",
        "[Kiecker et al., 2026 preprint, arXiv:2607.05197](https://arxiv.org/abs/2607.05197)",
        "iterative blind fixing can damage correct programs and oscillate.",
        "[Wang-Lin et al., 2026 preprint, arXiv:2609.10123](https://arxiv.org/abs/2609.10123)",
        "validating the grader against the task specification and checking that it cannot be bypassed.",
        "[Anthropic Engineering, January 2026](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)",
        "The caps, early-stop threshold, pre-fix check, and adjudication pass are local policy choices.",
        EVIDENCE_NOTE_PERMALINK,
    )
    assert "47e566506f551c23ce63babceba261480391c" not in text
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

    fix_loops_row = next(line for line in current.splitlines() if "[0048](0048-fix-loops.md)" in line)
    pins(fix_loops_row, "blind adjudication for open majors before round 5")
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

    pins(
        sev,
        "`new` with thread id `Tn` and introduction round `r`, `recurrence of thread Tn`, or `introduced by fix round r` with new thread id `Tm`",
        "judged by root cause",
        SHARED_RANK_SENTENCE,
        "A blocker is closed only by a fix.",
        "the reviewer and the builder never accept one",
        "The holder's acceptance never covers a security or safety major, or a major about the grant rules themselves",
        "Each such acceptance covers one named finding and never another.",
        SHARED_ACCEPTANCE.replace("only the owner accepts", "only the owner (the human above) accepts") + ", within the limits above",
        "(never widening who may accept, never closing a blocker, and never closing a security, safety, or grant-rules "
        "major through a grant holder)",
        SHARED_ACCEPTANCE_TAIL,
    )

    pins(
        loop,
        "the reviewer checks its proposed fix in a throwaway scratch copy outside the pull request worktree",
        "the orchestrator never builds",
        "Count rounds cumulatively across reviewers and fix batches.",
        "charges 1 pull-request round, plus 1 round to each thread it was sent to fix, whether or not the fix worked "
        "(a recurrence still counts",
        "starts at `0` and is first charged by the next batch sent to fix it",
        "renaming a finding or changing the reviewer never resets a count",
        "the orchestrator recounts cumulatively from the review record, which holds for each reviewed head its round "
        "number and the thread ids its batch was sent to fix, plus each finding's thread id and introduction round.",
        "Preserve the record across rounds, including passing re-reviews and projects without a tracker.",
        "Give the reviewer the round number and the thread ids the batch was sent to fix, for the review record.",
        SHARED_FIXABILITY,
        "the tightest cap fires first, and the owner's Confirm override changes only the pull-request round budget",
        "Default pull-request round budget is 4 (the owner may change it at Confirm).",
        ". Cap each single finding thread at 3 rounds,",
        "at two rounds on one fixture, grader or golden task",
        "when one stalls, triage it by state as step 8 says",
        SHARED_MINOR,
        SHARED_EARLY_STOP,
        "Then triage or escalate.",
        "7. **Blind adjudication before round 5:**",
        SHARED_ADJUDICATION,
        SHARED_BLIND,
        SHARED_ADJUDICATION_TRIGGER + " (step 8)",
        "Send minors to follow-up issues.",
        "If the review already runs at maximum strength, skip adjudication or switch method.",
        "This pass preserves every cap and stop rule. The landing reviewer still reads the full record.",
        "8. **Triage at a cap (thread cap, grader, fixture or golden-task sub-cap, early stop, or pull-request round "
        "budget/reserve limit):** route by state.",
        "**Converging:** " + SHARED_SPLIT_SENTENCE,
        SHARED_OSCILLATING,
        SHARED_OPEN_ENDED,
        "**Open major closed by acceptance:** " + SHARED_ACCEPTANCE + ', within `"Severity and verdict"` limits',
        "acceptance closes the finding, the merge still follows the project's merge policy, and then open a follow-up issue",
        "(without widening those limits: a blocker is never accepted, and a security or safety major is never closed by a grant holder)",
    )
    absent(
        loop,
        "disputed major",
        "adjudication at a cap",
        "split that part into a follow-up",
        "run the fixability check or stop and escalate",
    )
    # Steps 3 and 4 name the same items: the fixability list holds parsers, graders and validators only.
    assert "golden-task" not in numbered(loop, "3. ")
    # The adjudication step fires on round 4 and never on a cap.
    adjudication = numbered(loop, "7. ")
    assert "at a cap" not in adjudication.replace(SHARED_ADJUDICATION_TRIGGER, "")
    # Oscillation never skips the fixability check.
    assert "or stop" not in numbered(loop, "8. ").split("**Oscillating:**", 1)[1].split("**Open-ended:**", 1)[0]


def test_orchestrator_reviewer_and_grant_skills_agree_with_briefs():
    orch = read(ORCHESTRATOR_SKILL)
    orch_body = orch.split("---", 2)[2].strip()
    assert len(orch_body.splitlines()) <= 40

    step7 = numbered(orch, "7. **Fix loop.**")
    pins(
        step7,
        "`references/briefs.md` (\"Fix loop\")",
        "Under a `grant-authority` grant with a reserve of extra fix rounds, the grant holder draws it down past the "
        "pull-request round budget in force within `references/briefs.md` limits; every other cap, stop rule, and the "
        "end time still apply.",
    )
    assert not re.search(r"\b[12346]\b", step7), f"step 7 must point to briefs.md without restating loop numbers: {step7!r}"

    stop_line = next(line for line in orch.splitlines() if line.startswith("- A fix loop ") and "step 7" in line.lower())
    pins(stop_line, "hits a cap or early stop (step 7, `references/briefs.md`)")

    rev_brief = read(REVIEWER_BRIEF)
    pins(
        rev_brief,
        "thread tag (`new`, `recurrence of thread Tn`, or `introduced by fix round r` judged by root cause), thread id and introduction round",
    )

    rev_work = read(REVIEW_WORK)
    rev_work_body = rev_work.split("---", 2)[2].strip()
    assert len(rev_work_body.splitlines()) <= 40
    step7_rw = numbered(rev_work, "7. **Record and route:**")
    pins(
        step7_rw,
        "For a full item, create `review.md` once with `python3 tools/item_file.py <id> review`.",
        "Use `## Review` for a light item or the project's review notes if it has no tracker.",
        "On each review, preserve previous entries and append the reviewed head, round number and thread ids its fix "
        "batch was sent to fix",
        "each finding's thread tag, thread id and introduction round",
    )

    # The reserve: the grant's own restrictions are pinned in the grant rules; the numbers live in briefs.md only.
    ga_rules = read(GRANT_AUTHORITY_RULES)
    ga_bullet = next(line for line in ga_rules.splitlines() if "reserve of extra fix rounds" in line)
    pins(
        ga_bullet,
        "reserve of extra fix rounds (per run, not per pull request), usable only for non-safety findings and never used "
        "for safety or security findings",
        "draws it down one round at a time, and it extends only the pull-request round budget",
        "Every other cap and stop rule, and the end time, still apply",
        "use the project’s trusted fix-loop policy for its limits.",
        "`orchestrate-work`'s `references/briefs.md` (\"Fix loop\").",
        "Leave the reserve unused if those limits are unavailable.",
    )
    assert not re.search(r"\(\d\)|default \d|\b\d+ rounds?\b", ga_bullet), ga_bullet
    for rel in (GRANT_AUTHORITY_SKILL, GRANT_RULES):
        assert "default 4" not in read(rel), rel
    pins(read(BRIEFS), SHARED_RESERVE_SENTENCE)
    pins(read(ADR_0048), "Under [ADR 0049](0049-asking-and-authority.md): " + SHARED_RESERVE_SENTENCE)
    pins(read(ADR_0049), SHARED_RESERVE_SENTENCE)

    # ADR 0048 and briefs.md share exact early-stop, rank, split, fixability, adjudication and triage wording.
    adr48, briefs = read(ADR_0048), read(BRIEFS)
    for fragment in (
        SHARED_RANK_SENTENCE, SHARED_SPLIT_SENTENCE, SHARED_EARLY_STOP, SHARED_FIXABILITY, "fixed only inside a round that was opened for blocking findings", "never opens a round by itself",
        SHARED_ADJUDICATION, SHARED_BLIND, SHARED_ADJUDICATION_TRIGGER, SHARED_OSCILLATING, SHARED_OPEN_ENDED,
        SHARED_ACCEPTANCE, SHARED_ACCEPTANCE_TAIL,
    ):
        pins(adr48, fragment)
        pins(briefs, fragment)
    adr48_fixability = numbered(adr48, "- **Pre-fix fixability check.**")
    assert "golden-task" not in adr48_fixability
    assert "parser, grader or validator finding" in adr48_fixability

    for rules_path in (GRANT_AUTHORITY_RULES, GRANT_RULES):
        has(read(rules_path), r"\*\*Fix loops cap\*\*.*per pull request")

    decisions = read(MAINTAINER_DECISIONS)
    pins(
        decisions,
        "A minor finding is fixed only inside a round already opened for blocking findings; otherwise it is filed as a "
        "follow-up (an issue or the inbox) and never opens a round by itself.",
        "The PR budget defaults to 4 rounds (Confirm may change it), with per-thread cap 3, grader sub-cap 2, tightest cap "
        "first, early stop after two fix-introduced blocking rounds, and one blind adjudication pass for remaining majors "
        "before round 5 ([ADR 0048](../decisions/0048-fix-loops.md))",
    )
    absent(decisions, "fixed in the same pull request if it takes one round", "blind adjudication before escalating")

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
