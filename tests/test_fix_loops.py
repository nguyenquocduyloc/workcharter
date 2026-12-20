"""Tests for PR-3 fix loops, finding threads, caps, adjudication, reserve, ADR 0048 and ADR 0055."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ADR_0048 = "docs/decisions/0048-fix-loops.md"
ADR_0055 = "docs/decisions/0055-asking-and-authority.md"
ADR_0049_OLD = "docs/decisions/0049-asking-and-authority.md"
ADR_0049_SUPERSEDED = "docs/decisions/superseded/0049-asking-and-authority.md"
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
    "once per pull request, only when majors remain after the pull-request round budget set at Confirm is spent, "
    "run a blind adjudication pass for those majors."
)
ADJUDICATION_METHOD = (
    "Use the strongest or strictest reviewer available, or the same model at higher effort with the full review method"
)
SHARED_BLIND = (
    "Give the escalation reviewer the remaining major findings and the head diff to evaluate against the contract. "
    "Withhold earlier verdicts and arguments. Blockers stay open until fixed. Send minors to follow-up issues immediately."
)
SHARED_ADJUDICATION_TRIGGER = (
    "A thread cap or a grader, fixture or golden-task sub-cap never triggers adjudication. "
    "Route those findings to state-based triage"
)
ADJUDICATION_LIMITS = (
    "If the review already runs at maximum strength, keep the model and change the method, or skip adjudication. "
    "This pass preserves every cap and stop rule. The landing reviewer still reads the full record."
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
    decision = section(text, "Decision")
    assert flat(numbered(decision, "- **Blind adjudication")) == flat(
        "- **Blind adjudication when the PR round budget is spent.** "
        f"{SHARED_ADJUDICATION[0].upper() + SHARED_ADJUDICATION[1:]} "
        f"{ADJUDICATION_METHOD} in [ADR 0047](superseded/0047-review-method.md). "
        f"{SHARED_BLIND} {SHARED_ADJUDICATION_TRIGGER}. {ADJUDICATION_LIMITS}"
    )
    absent(text, "disputed major", "oscillating:** run the fixability check or stop", "adjudicate once at a cap",
           "before round 5", "after round 4")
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


def test_adr_0055_restates_0049_whole_and_points_reserve_to_0048():
    assert not (ROOT / ADR_0044_OLD).exists(), "ADR 0044 must move to docs/decisions/superseded/"
    assert (ROOT / ADR_0044_SUPERSEDED).is_file(), ADR_0044_SUPERSEDED
    assert not (ROOT / ADR_0049_OLD).exists(), "ADR 0049 must move to docs/decisions/superseded/"
    assert (ROOT / ADR_0049_SUPERSEDED).is_file(), ADR_0049_SUPERSEDED
    assert (ROOT / ADR_0055).is_file(), ADR_0055

    adr44 = read(ADR_0044_SUPERSEDED)
    fm44 = adr44.split("---\n", 2)[1]
    assert "status: superseded" in fm44
    assert 'superseded_by: ["0049"]' in fm44
    assert "date: 2026-12-17" in fm44

    adr49 = read(ADR_0049_SUPERSEDED)
    fm49 = adr49.split("---\n", 2)[1]
    assert "status: superseded" in fm49
    assert 'superseded_by: ["0055"]' in fm49
    assert "date: 2026-12-18" in fm49

    adr55 = read(ADR_0055)
    fm55 = adr55.split("---\n", 2)[1]
    assert "status: accepted" in fm55
    assert "decision_makers: human" in fm55
    assert "date: 2026-12-20" in fm55
    assert '"0044"' in fm55 and '"0049"' in fm55 and "supersedes:" in fm55
    assert "# 0055: Asking the human and authority" in adr55
    assert "## What changed and why" in adr55
    has(adr55, r"ADR 0048|0048-fix-loops\.md")
    pins(
        section(adr55, "What changed and why"),
        "It also names deceiving people, content meant to make readers believe something false such as fabricated news "
        "or misleading claims presented as fact, as harm beyond the project, refused whatever the grant, while clearly "
        "labelled fiction, satire and opinion stay allowed and sensational but true content is outside the rule.",
    )

    old_question_sentence = (
        "Open questions carry no marker and no label. "
        "The marker list is closed and used at the start of a line only."
    )
    new_question_sentence = (
        "The closed marker list has five markers, used at the start of a line only, with no other emoji anywhere: "
        "`❓` a clarifying question, `✅` the recommended option, `❌` a \"do not do this\" verdict, `⚠️` followed by "
        "`Risk:` or `UNCONFIRMED:`, and `⭐` only the advisor's two open outcome questions; every other role keeps the "
        "four existing markers. The advisor's open outcome questions carry reserved ids `O1` (purpose) and `O2` "
        "(picture), a short label in the user's language after the id, not bold (`Purpose:`, `Picture:`; "
        "`Mục đích:`, `Hình dung:`), and the marker at line start with the id right after it "
        "(`⭐ O1. Purpose: <question>`); the user answers `O1: <text>`, a `---` line before them sets them apart from "
        "the closed questions, the id and the label carry the meaning, never the glyph alone, and topic letters never "
        "use `O`."
    )
    old_harm_sentence = "Harm beyond the project (third parties, the law, a secret) is never done, whatever the grant."
    new_harm_sentence = (
        "Harm beyond the project (third parties, the law, a secret, deceiving people) is never done, whatever the "
        "grant; deceiving people is content meant to make readers believe something false (fabricated news, "
        "misleading claims presented as fact), refused whatever the grant, while clearly labelled fiction, satire and "
        "opinion stay allowed and sensational but true content is outside this rule."
    )

    def normalize(text: str, *, is_49: bool) -> str:
        body = text.split("---\n", 2)[2]
        body = "## Context" + body.split("## Context", 1)[1]
        if is_49:
            body = body.replace("(../../../template/", "(../../template/")
            body = body.replace("(../0048-fix-loops.md)", "(0048-fix-loops.md)")
            assert old_question_sentence in body
            assert old_harm_sentence in body
            return (body.replace(old_question_sentence, "<QUESTION_SENTENCE>")
                        .replace(old_harm_sentence, "<HARM_SENTENCE>"))
        assert new_question_sentence in body, "missing question format in ADR 0055"
        assert new_harm_sentence in body, "missing harm rule in ADR 0055"
        body = body.replace(new_question_sentence, "<QUESTION_SENTENCE>")
        body = body.replace(new_harm_sentence, "<HARM_SENTENCE>")
        assert "Under [ADR 0048](0048-fix-loops.md): " + SHARED_RESERVE_SENTENCE in body, \
            "missing reserve sentence in ADR 0055"
        return body

    reserve = "Under [ADR 0048](0048-fix-loops.md): " + SHARED_RESERVE_SENTENCE
    assert normalize(adr55, is_49=False).replace(reserve, "<RESERVE_SENTENCE>") == \
           normalize(adr49, is_49=True).replace(reserve, "<RESERVE_SENTENCE>")

    reserve_line = next(
        line for line in adr55.splitlines() if line.startswith("- **Delegation and review findings.**")
    )
    has(reserve_line, r"0048|ADR 0048")
    assert SHARED_RESERVE_SENTENCE in flat(reserve_line)
    assert "6 fix loops" not in reserve_line
    assert "past 6" not in reserve_line


def test_decisions_index_and_live_links_updated_from_0044_to_0048_and_0055():
    index = read(DECISIONS_INDEX)
    current = index.split("## Current", 1)[1].split("## Superseded", 1)[0]
    superseded = index.split("## Superseded", 1)[1]

    fix_loops_row = next(line for line in current.splitlines() if "[0048](0048-fix-loops.md)" in line)
    pins(fix_loops_row, "one blind adjudication pass for open majors when the Confirm PR round budget is spent")
    assert "[0055](0055-asking-and-authority.md)" in current
    assert "0044-asking-and-authority.md" not in current
    assert "0049-asking-and-authority.md" not in current

    assert "| [0044](superseded/0044-asking-and-authority.md) | Asking the human and authority | [0055](0055-asking-and-authority.md) |" in superseded
    assert "| [0049](superseded/0049-asking-and-authority.md) | Asking the human and authority | [0055](0055-asking-and-authority.md) |" in superseded
    for num in ("0016", "0023", "0028", "0029", "0036", "0041", "0042"):
        row = next(line for line in superseded.splitlines() if line.startswith(f"| [{num}]"))
        assert "[0055](0055-asking-and-authority.md)" in row, row
        assert "(0044-asking-and-authority.md)" not in row, row

    for folder in ("docs", "template"):
        for path in sorted((ROOT / folder).rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(ROOT).as_posix()
            if rel.startswith(("docs/decisions/superseded/", "docs/maintainers/release-notes/")):
                continue
            for match in re.finditer(r"[^\s()]*0044-asking-and-authority\.md", text):
                target = match.group(0)
                assert "superseded/0044-asking-and-authority.md" in target, (path, target)
            for match in re.finditer(r"[^\s()]*0049-asking-and-authority\.md", text):
                target = match.group(0)
                assert "superseded/0049-asking-and-authority.md" in target, (path, target)


def test_briefs_preserve_severity_acceptance_and_verdict_rules():
    severity = section(read(BRIEFS), "Severity and verdict")
    ranking, definitions, acceptance, verdict = re.split(r"\n\s*\n", severity.strip())

    assert flat(ranking) == (
        "Rank each finding by its impact and tag each blocking finding by finding thread judged by root cause "
        "(`new` with thread id `Tn` and introduction round `r`, `recurrence of thread Tn`, or "
        "`introduced by fix round r` with new thread id `Tm`); a security finding is ranked like any other. "
        + SHARED_RANK_SENTENCE
    )
    assert flat(definitions) == (
        "- **blocker**: wrong, unsafe, or breaks a rule or a contract. A red CI is always a blocker. "
        "- **major**: meets the letter of the spec but misses its intent, or is fragile. "
        "- **minor**: style, naming, small improvements."
    )

    assert acceptance.startswith("A blocker or a major is **blocking**. A blocker is closed only by a fix.")
    pins(
        acceptance,
        "the reviewer and the builder never accept one",
        "The holder's acceptance never covers a security or safety major, or a major about the grant rules themselves",
        "Each such acceptance covers one named finding and never another.",
        ". The orchestrator takes an open major to the human as `agents/protocols/escalation.md` says "
        "(a spawned one reports it to its parent).",
        ". When the project tracks work items, the builder first returns the item from `doing` to `review` through "
        "its usual hand-off and commits and pushes that record.",
        ". A changed brief or light item must pass the field and section checks there, not only the file-list check. "
        "Otherwise do not carry it forward: report the delta for fresh review and any required owner decision. "
        "The status goes on the landed head.",
        SHARED_ACCEPTANCE.replace("only the owner accepts", "only the owner (the human above) accepts") + ", within the limits above",
        "(never widening who may accept, never closing a blocker, and never closing a security, safety, or grant-rules "
        "major through a grant holder)",
        SHARED_ACCEPTANCE_TAIL,
    )
    assert flat(verdict).startswith(
        "The verdict is `pass` (the reviewer approves: no open blocker or major) or `blocking` (it requests "
        "changes or rejects the approach). Posting follows the landing procedure's policy gate."
    )


def test_briefs_is_single_home_for_fix_loop_rules():
    loop = section(read(BRIEFS), "Fix loop")
    expected_steps = (
        "Send each blocking finding back to the builder with its thread id, tag, location and an exact fix from the "
        "reviewer: the reviewer checks its proposed fix in a throwaway scratch copy outside the pull request worktree, "
        "against the same rules, confirms it adds no new finding, and must remove the copy afterwards. A reviewer never "
        "edits tracked files in the worktree, except its review notes and record landing through `review-tiers.md`; "
        "the orchestrator never builds.",
        "Count rounds cumulatively across reviewers and fix batches. Each fix batch pushed and re-reviewed after a "
        "blocking verdict charges 1 pull-request round, plus 1 round to each thread it was sent to fix, whether or not "
        "the fix worked (a recurrence still counts; so one batch sent to fix three threads consumes 1 pull-request "
        "round and adds 1 round to each of those three threads). A thread introduced by fix round `r` "
        "(`introduced by fix round r`, thread id `Tm`) starts at `0` and is first charged by the next batch sent to fix "
        "it. Tag every blocking finding `new` (thread id `Tn`, introduction round `r`), `recurrence of thread Tn`, or "
        "`introduced by fix round r` (new thread id `Tm`) judged by root cause; renaming a finding or changing the "
        "reviewer never resets a count, and the orchestrator recounts cumulatively from the review record, which holds "
        "for each reviewed head its round number and the thread ids its batch was sent to fix, plus each finding's "
        "thread id and introduction round. Preserve the record across rounds, including passing re-reviews and "
        "projects without a tracker.",
        SHARED_FIXABILITY,
        "**Caps and precedence:** the tightest cap fires first, and the owner's Confirm override changes only the "
        "pull-request round budget. Default pull-request round budget is 4 (the owner may change it at Confirm). "
        "Cap each single finding thread at 3 rounds, and cap the rounds spent on fixtures, graders and golden tasks "
        "at two rounds on one fixture, grader or golden task (when one stalls, triage it by state as step 8 says, "
        "instead of spending the pull request's whole loop limit on it). "
        f"{SHARED_MINOR} Under a `grant-authority` grant: {SHARED_RESERVE_SENTENCE}",
        "After each fix push, repeat step 5 of `SKILL.md` to prepare and pin the head and compute its tier. "
        "Re-review the delta (or head diff) and have the reviewer finish "
        "on the new head through `references/review-tiers.md`'s landing procedure. Give the reviewer the round number "
        "and the thread ids the batch was sent to fix, for the review record.",
        f"{SHARED_EARLY_STOP} Then triage or escalate.",
        "**Blind adjudication when the PR round budget is spent:** "
        f"{SHARED_ADJUDICATION} {ADJUDICATION_METHOD}. {SHARED_BLIND} "
        f"{SHARED_ADJUDICATION_TRIGGER} (step 8). {ADJUDICATION_LIMITS} "
        "In Dispatch mode, escalate the adjudication decision to your parent or the user.",
        "**Triage at a cap (thread cap, grader, fixture or golden-task sub-cap, early stop, or pull-request round "
        "budget/reserve limit):** In Dispatch mode, escalate the stalled work to your parent or the user. "
        "In Orchestrate mode, route by state. "
        f"**Converging:** {SHARED_SPLIT_SENTENCE} {SHARED_OSCILLATING} {SHARED_OPEN_ENDED} "
        f'**Open major closed by acceptance:** {SHARED_ACCEPTANCE}, within `"Severity and verdict"` limits '
        "(without widening those limits: a blocker is never accepted, and a security or safety major is never "
        "closed by a grant holder); acceptance closes the finding, the merge still follows the project's merge "
        "policy, and then open a follow-up issue. **Otherwise:** stop and escalate to your parent with the pull "
        "request, open findings and per-loop change summary.",
    )
    # Match each complete instruction in position so a negated phrase cannot satisfy a positive obligation.
    prefix, *steps = re.split(r"(?m)^(?=\d+\. )", loop.strip())
    assert prefix == ""
    assert [flat(line) for line in steps] == [
        flat(f"{number}. {expected}") for number, expected in enumerate(expected_steps, start=1)
    ]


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
    assert not re.search(r"\(\d\)|default \d|\b\d+ rounds?\b", ga_bullet, re.I), ga_bullet
    for rel in (GRANT_AUTHORITY_SKILL, GRANT_RULES):
        assert "default 4" not in read(rel), rel
    pins(read(BRIEFS), SHARED_RESERVE_SENTENCE)
    pins(read(ADR_0048), "Under [ADR 0055](0055-asking-and-authority.md): " + SHARED_RESERVE_SENTENCE)
    pins(read(ADR_0055), SHARED_RESERVE_SENTENCE)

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
        "first, and early stop after two fix-introduced blocking rounds. When the Confirm PR round budget is spent and "
        "majors remain, run one blind adjudication pass for those majors. Give the escalation reviewer the major "
        "findings and head diff. Withhold earlier verdicts and arguments. Thread and grader caps go to triage. "
        "Blockers still require a fix. Send minors to follow-up issues immediately. At maximum review strength, keep the model "
        "and change the method, or skip adjudication. All caps and stop rules still apply. See "
        "[ADR 0048](../decisions/0048-fix-loops.md).",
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


def test_governance_and_role_charter_point_to_the_current_fix_loop_policy():
    governance = read("docs/decisions/0054-merge-gate-and-governance.md")
    policy = "[ADR 0048](0048-fix-loops.md)"
    assert f"Fix-loop limits still follow {policy}." in governance
    assert f"Minor findings, fix-loop limits and escalation follow {policy}." in governance
    assert "A minor finding is fixed in the same pull request" not in governance
    roles = read("docs/decisions/0051-roles.md")
    charter = read("template/agents/roles/orchestrator/ROLE.md.jinja")
    trigger = "run one blind adjudication if majors remain after the PR round budget set at Confirm is spent."
    assert f"may split under {policy} and {trigger}" in roles
    assert ("may split under the [fix-loop rules](../../skills/orchestrate-work/references/briefs.md#fix-loop) and "
            + trigger) in charter
