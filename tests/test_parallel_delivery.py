"""Parallel delivery: vertical waves, split-work reference, task coverage map, measurement, and quota parallelism.

Reads template files directly and runs the standalone skill installer.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PARALLEL_WORK = "template/agents/protocols/parallel-work.md"
ORCHESTRATE_SKILL = "template/agents/skills/orchestrate-work/SKILL.md"
SPLIT_WORK = "template/agents/skills/orchestrate-work/references/split-work.md"
ADVISOR_MODES = "template/agents/skills/advisor-partner/references/modes.md"
ADVISOR_SKILL = "template/agents/skills/advisor-partner/SKILL.md"
OWNERSHIP_DOC = "template/docs/dev/explanation/ownership-and-handoffs.md"
CONTRIBUTING_DOC = "template/CONTRIBUTING.md"

FORBIDDEN_TOOL_TOKENS = (
    "anthropic",
    "antigravity",
    "claude",
    "codex",
    "copilot",
    "cursor",
    "gemini",
    "gpt-",
    "haiku",
    "o1-",
    "o3-",
    "o4-",
    "openai",
    "opencode",
    "opus",
    "sonnet",
    "windsurf",
)


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def section(text: str, heading: str) -> str:
    m = re.search(rf"(?ms)^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text)
    assert m, f"section missing: {heading}"
    return m.group(1)


def step(text: str, number: int) -> str:
    m = re.search(rf"(?ms)^{number}\. (.*?)(?=^\d+\. |^## |\Z)", text)
    assert m, f"step {number} missing"
    return m.group(1)


def confirm_section(modes_text: str) -> str:
    return modes_text.split("**Confirm.**", 1)[1].split("**Write the brief", 1)[0]


def verify_section(skill_text: str) -> str:
    return skill_text.split("## Verify", 1)[1].split("## Stop and ask", 1)[0]


def assert_sentences(container: str, sentences: list[str]) -> None:
    normalized = flat(container)
    for sentence in sentences:
        assert sentence in normalized, f"missing exact sentence:\n  {sentence}\nin:\n  {normalized}"


def dispatch_rows(split_text: str) -> list[list[str]]:
    table_sec = section(split_text, "Dispatch table")
    lines = [line.strip() for line in table_sec.splitlines() if line.strip().startswith("|")]
    assert len(lines) >= 3, "dispatch table missing header/separator/rows"
    assert lines[0] == "| Situation | Split and wave order | Parallel vs sequential | Ownership, handoffs, and self-check |"
    rows = []
    for line in lines[2:]:
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        assert len(cells) == 4, line
        rows.append(cells)
    return rows


def md_links(text: str):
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


def test_l1_h1_parallel_work_protocol_sections_pin_complete_rules():
    text = read(PARALLEL_WORK)

    # Preserved mechanisms and worktree/grant rules
    mech = section(text, "Three mechanisms")
    assert_sentences(mech, [
        "**One writer per path.** Folder ownership (`owner_role` in folder READMEs), per-role `writes_files` and per-role `item_files` mean two roles never write the same file.",
    ])
    merging = section(text, "Merging")
    assert_sentences(merging, [
        "Remove the sibling worktree when the item is `done` or `canceled`: `python3 tools/worktree.py remove <item-id>`.",
        "Under a `grant` or `grant-authority` run, keep it and list it in the run's report instead.",
    ])

    # Canonical home for inter-role delivery rules
    delivery = section(text, "Delivery shape and boundaries")
    assert_sentences(delivery, [
        "Default to vertical pull requests (code, tests, and docs together in one pull request), delivered in waves.",
        "Contracts (interfaces, schemas) and hand-maintained shared files (hand-maintained indexes, manifests, changelogs, and serialized decision-record restatements) land in an earlier wave before work that depends on them; disjoint work may run beside them.",
        "Several contributors inside one pull request are allowed only under one integrating builder who holds the work item (when tracked).",
        "Each contributor works in its own worktree on its own contributor branch or returns a patch, and contributes only (no work-item status moves and no pull request writes).",
        "Integrating-builder exclusivity covers the building phase and builder-owned paths only: during the building phase on builder-owned paths, only the integrating builder commits to the pull request's branch and writes shared or overlapping files (contributors supply changes to them as patches), integrates every contribution, and runs the full self-check before handing off to review.",
        "The orchestrator's and reviewer's own record commits and hand-offs stay as `agents/protocols/lifecycle.md` and `agents/skills/orchestrate-work/references/review-tiers.md` specify.",
        "Each normative rule has one home, written by one author in one pull request so two builders never write competing versions of the same rule; other files point to that home instead of restating it, while path ownership still decides who commits each file.",
        "Only work that depends on a contract or hand-maintained shared file waits for it to merge; disjoint work may run beside it within the user's declared quota and concurrency limits in `agents/skills/orchestrate-work/SKILL.md` (step 2) and `agents/models.md`.",
        "Never overlap edits on the same file and hope to resolve conflicts at merge: overlapping files are sequenced, and hard or blocked work runs sequentially.",
        "Serialization applies to hand-maintained shared files (shared indexes, changelogs, and decision-record index lines) and decision-record restatements: pull requests that restate decision records or edit the same hand-maintained shared file never run at once (each starts after the previous one merges), and record numbers are allocated only when each pull request is built after checking open pull requests and existing records.",
        "Generated outputs regenerated from disjoint sources (for example `work/ACTIVE.md`) do not serialize pull requests: after syncing with `main`, the later pull request regenerates them and its review covers the regenerated head.",
        "For the decomposition procedure, worked examples, and dispatch table, resolve `references/split-work.md` inside the installed `orchestrate-work` skill wherever it is installed (such as `agents/skills/orchestrate-work/references/split-work.md` or `.agents/skills/orchestrate-work/references/split-work.md`, or the default branch's canonical skill directory).",
    ])

    parallel_sec = section(text, "What can run in parallel")
    assert_sentences(parallel_sec, [
        "Vertical pull requests in the same wave whose non-generated files and normative rules do not overlap (including tracked items that regenerate `work/ACTIVE.md` or other generated outputs from disjoint sources).",
        "Review of one pull request while another independent pull request is built, within the quota limits in `agents/skills/orchestrate-work/SKILL.md` (one strict reviewer at a time).",
    ])

    must_not = section(text, "What must not")
    assert_sentences(must_not, [
        "Two items or pull requests that edit the same non-generated source or hand-maintained shared file, unless sequenced: with work items, set the later one to `blocked` with `--next \"wait for <item-id> to merge\"`.",
        "Generated outputs regenerated from disjoint sources (such as `work/ACTIVE.md`) do not serialize pull requests: sync with `main`, regenerate, and review the regenerated head.",
        "Two contributors editing the same file inside one pull request, or a contributor other than the integrating builder committing builder-owned paths to the pull request's branch, making work-item moves, or writing to the pull request: during the building phase on builder-owned paths, only the integrating builder commits and writes shared or overlapping files, taking other contributors' changes as patches.",
    ])


def test_l3_split_work_reference_points_to_canonical_homes_has_procedure_dispatch_and_examples():
    assert not (ROOT / "template/agents/skills/split-work").exists(), "L3 chose a reference over a split-work skill"
    split = read(SPLIT_WORK)

    # Top pointer & standalone fallback (one home per rule; no duplicated 80% threshold)
    intro = split.split("## When to split and procedure", 1)[0]
    assert_sentences(intro, [
        "Inter-role delivery boundaries, integrating-builder scoping, single-home rule authoring, and the generated-output exception live in `agents/protocols/parallel-work.md`; this reference does not redefine them.",
        "Quota limits, concurrency caps, the stop threshold, and strict-reviewer handling live in `SKILL.md` step 2; follow them rather than repeating thresholds here.",
        "**Standalone guidance (when `agents/protocols/parallel-work.md` is absent):** split into vertical pull requests (code, tests, and docs together) in waves with contracts and hand-maintained shared files before dependent work; let disjoint work run beside contracts and regenerate disjoint generated outputs after syncing with `main`; allow several contributors inside one pull request only under one integrating builder on builder-owned paths during the building phase (contributors use their own worktrees/branches or return patches with no item moves or PR writes); give each normative rule one home written by one author; keep overlapping files and hard or blocked work sequential; serialize PRs touching hand-maintained shared indexes or decision-record numbering.",
    ])
    assert "80%" not in split, "quota threshold belongs only in orchestrate-work/SKILL.md step 2"
    assert "no new step" not in split.lower()
    assert "owns shared or overlapping files" not in split.lower()

    proc = section(split, "When to split and procedure")
    assert_sentences(proc, [
        "**Check Confirm coverage first.** Verify the Confirm pull request plan maps every confirmed decision and case id to a pull request and its planned consumer files (seed **the orchestrator's task coverage map** in `SKILL.md` step 2).",
        "**Partition waves and dependencies.** Place interfaces, contracts, and hand-maintained shared files before slices that depend on them; let disjoint work run beside Wave 1.",
        "Never run two pull requests that restate decision records or edit the same hand-maintained shared file at once, and allocate decision-record numbers only when each pull request is built after checking existing records and open pull requests.",
        "Disjoint tracked items that only collide on generated outputs (such as `work/ACTIVE.md`) run in parallel; the later merge syncs `main`, regenerates outputs, and gets review on the regenerated head.",
        "**Sequence overlaps and bound concurrency.** Keep hard, blocked, or overlapping-file work sequential (marking later tracked items `blocked` on upstream merge).",
        "Dispatch maximum disjoint pull requests and agents in parallel within `SKILL.md` step 2's declared quota rule.",
    ])

    # Every row in the dispatch table pinned cleanly
    rows = dispatch_rows(split)
    assert len(rows) == 6
    assert rows[0] == [
        "Small cohesive change",
        "One vertical pull request (one topic: code, tests, docs)",
        "Sequential (one builder)",
        "Builder runs full self-check; normal orchestrator/reviewer handoffs (`lifecycle.md`, `review-tiers.md`)",
    ]
    assert rows[1] == [
        "Contract or hand-maintained shared file plus slices",
        "Wave 1: contract/shared file PR; Wave 2+: dependent PRs; disjoint PRs beside Wave 1",
        "Dependent slices wait for Wave 1 merge; disjoint slices run beside Wave 1 within `SKILL.md` step 2 quota limits",
        "Sync and regenerate disjoint generated outputs (such as `work/ACTIVE.md`) after merge and review the regenerated head (`parallel-work.md`)",
    ]
    assert rows[2] == [
        "Policy/rule-text change or decision-record restatements",
        "One PR per topic; serialize hand-maintained shared indexes, changelogs, and decision-record restatements",
        "Sequential (each starts after previous merges) for shared indexes/numbering; parallel only when files and rules are disjoint",
        "One home written by one author (`parallel-work.md`); path ownership governs commits; check open PRs right before allocating record numbers",
    ]
    assert rows[3] == [
        "One vertical PR with several contributors",
        "Contract/shared files first, disjoint contributor slices, then integration",
        "Contributors in own worktrees/branches or sending patches; shared/overlapping files integrated sequentially",
        "Follow `parallel-work.md`: contributors only contribute (no item moves, no PR writes); integrating builder commits builder-owned paths in building phase and runs self-check; orchestrator/reviewer keep normal handoffs",
    ]
    assert rows[4] == [
        "Overlapping non-generated files or hard/blocked work",
        "Dependent slices wait for upstream merge",
        "Sequential",
        "Mark later tracked work `blocked` on upstream merge",
    ]
    assert rows[5] == [
        "Independent PRs at different stages",
        "Review of one PR while building disjoint PRs",
        "Parallel within `SKILL.md` step 2 quota limits (one strict reviewer at a time)",
        "Follow `SKILL.md` step 2 on quota stops and strict-reviewer exhaustion",
    ]

    examples = section(split, "Worked examples")
    assert_sentences(examples, [
        "### Example 1: Code feature (shared schema, two consumers, tracked work items, and optional multi-contributor PR)",
        "Creating both items updates generated `work/ACTIVE.md` from their disjoint item folders: that generated file does not serialize `email` and `webhook`.",
        "Whichever PR merges second syncs with `main`, regenerates `work/ACTIVE.md`, and gets review on the regenerated head.",
        "If the `email` PR uses separate code and test/doc contributors, each works in its own worktree on its own contributor branch or sends a patch, with no work-item moves and no PR writes.",
        "### Example 2: Policy or rule-text change across several files",
        "Place the normative rule in one home written by one author in one PR, and have the skill reference and contributor docs point to that home instead of restating it; path ownership still decides who commits each file (`parallel-work.md`).",
        "Never run the two decision-record restatement PRs at once because both edit the hand-maintained decisions index and allocate record numbers: each starts after the previous one merges, checking existing records and open pull requests right before allocating its number.",
    ])

    # Portability: no markdown links leaving orchestrate-work/
    skill_dir = (ROOT / "template/agents/skills/orchestrate-work").resolve()
    split_path = (ROOT / SPLIT_WORK).resolve()
    for number, target in md_links(split):
        local = target.split("#", 1)[0]
        if not local or re.match(r"^(?:https?:|mailto:)", local, re.I):
            continue
        assert (split_path.parent / local).resolve().is_relative_to(skill_dir), (number, target)


def test_l3_advisor_modes_resolves_split_work_wherever_installed_and_maps_confirm_decisions():
    modes = read(ADVISOR_MODES)
    confirm = confirm_section(modes)
    assert_sentences(confirm, [
        "Before Confirm, resolve `references/split-work.md` inside the installed `orchestrate-work` skill wherever it is installed (such as `.agents/skills/orchestrate-work/references/split-work.md`, `agents/skills/orchestrate-work/references/split-work.md`, or the default branch's canonical skill directory), using the standalone fallback only when the `orchestrate-work` skill is absent (follow `agents/protocols/parallel-work.md` if present, else split into vertical pull requests in waves—contracts and hand-maintained shared files before dependent work—with one integrating builder per multi-contributor pull request during the building phase on builder-owned paths, one home and author per normative rule, and overlapping files sequenced), so the Confirm pull request plan maps each confirmed decision and case id to a pull request and its planned consumer files.",
    ])
    # Must not link outside advisor-partner/
    for number, target in md_links(modes):
        assert "orchestrate-work" not in target, (number, target)


def test_d5_rf_cb01_orchestrator_task_coverage_map():
    skill = read(ORCHESTRATE_SKILL)
    body = skill.split("---", 2)[2]
    assert len(body.strip().splitlines()) <= 40, "orchestrate-work SKILL.md body must stay <= 40 lines"

    step2 = step(skill, 2)
    assert_sentences(step2, [
        "Keep one topic per pull request, follow `agents/protocols/parallel-work.md` for delivery boundaries and integrating builders, and read `references/split-work.md` on demand to split into pull requests and waves.",
        "Build and maintain **the orchestrator's task coverage map** (`decision or case id -> PR -> consumer file(s) -> evidence`), pass the map into each reviewer brief, run intermediate pull request reviews covering each pull request's plan slice plus repo-wide consistency, and run the full plan-vs-all-pull-requests check on the final pull request or a closeout sweep where any unmapped decision fails the final check.",
    ])

    step10 = step(skill, 10)
    assert_sentences(step10, [
        "**the orchestrator's task coverage map** (each confirmed decision or case id mapped to its pull request, consumer file(s), and evidence)",
    ])

    verify = verify_section(skill)
    assert_sentences(verify, [
        "- The orchestrator's task coverage map covers every confirmed decision and case id with its pull request, consumer file(s), and evidence, each reviewer brief carried the map, the final pull request or closeout sweep passed the full plan-vs-all-pull-requests check, and any unmapped decision fails the final check.",
    ])


def test_h4_cb19_quota_parallelism_and_strict_reviewer_no_substitution():
    skill = read(ORCHESTRATE_SKILL)
    step2 = step(skill, 2)
    assert_sentences(step2, [
        "Dispatch as many independent pull requests and agents in parallel as the user's declared quota limits allow (`~/.agents/models.md`, else `agents/models.md`), keeping hard or blocked work sequential; by default, once any declared quota window reaches 80%, start no new agent (builder, reader, reviewer, or other worker), let work already running finish and report it, then report the reset time.",
        "Never substitute a different reviewer when the strict reviewer's quota runs out (pause that step and report the reset time).",
    ])
    assert "no new step" not in step2.lower()

    step10 = step(skill, 10)
    assert_sentences(step10, [
        "declared quota status at each agent launch (and any pause and reset time)",
    ])

    verify = verify_section(skill)
    assert_sentences(verify, [
        "and quota status at each launch.",
    ])

    # Quota threshold belongs in SKILL.md step 2 alone (one home per rule)
    for other_rel in (PARALLEL_WORK, SPLIT_WORK, ADVISOR_MODES):
        assert "80%" not in read(other_rel), other_rel


def test_i2_cb13_per_pr_measurement_recounted_from_review_records():
    skill = read(ORCHESTRATE_SKILL)
    step10 = step(skill, 10)
    assert_sentences(step10, [
        "per-pull-request measurement recounted from the review records (never from memory: fix rounds, strict-review rounds, blocker/major findings per 100 changed lines, share of findings introduced by fix rounds, and finding-thread recurrences, where a finding thread is one root cause, rule or invariant, counted across rounds even when reworded), plus the series closeout five-pull-request measurement review checkpoint",
    ])

    verify = verify_section(skill)
    assert_sentences(verify, [
        "- The report to your parent carries every item in step 10, including per-pull-request measurement recounted from the review records, the series closeout five-pull-request measurement review checkpoint, and quota status at each launch.",
    ])


def test_cb11_cb16_constraints_and_one_home_pointers():
    for rel in (PARALLEL_WORK, ORCHESTRATE_SKILL, SPLIT_WORK, ADVISOR_MODES, OWNERSHIP_DOC, CONTRIBUTING_DOC):
        text = read(rel)
        lower = text.lower()
        for token in FORBIDDEN_TOOL_TOKENS:
            assert token not in lower, (rel, token)
        assert "/users/" not in lower and "/home/" not in lower, rel
        assert not re.search(r"[\u3040-\u30ff\u4e00-\u9fff\u0400-\u04ff\u0600-\u06ff]", text), rel
        assert not re.search(r'owner\s+said\s*["\u201c]', text, re.I), rel

    for skill_rel in (ORCHESTRATE_SKILL, SPLIT_WORK, ADVISOR_MODES):
        assert not re.search(r"\bADR\s+\d{4}\b", read(skill_rel), re.I), skill_rel

    # Startup description bytes stay <= baseline (orchestrate-work: 215 B, advisor-partner: 339 B)
    for skill_rel, max_bytes in ((ORCHESTRATE_SKILL, 215), (ADVISOR_SKILL, 339)):
        header = re.match(rb"\A---\n(.*?)\n---\n", (ROOT / skill_rel).read_bytes(), re.DOTALL)
        assert header, skill_rel
        lines = re.findall(rb"^description:[^\r\n]*\n", header[1] + b"\n", re.MULTILINE)
        assert len(lines) == 1 and len(lines[0]) <= max_bytes, (skill_rel, len(lines[0]))

    # Ownership and contributing docs point cleanly to parallel-work.md without duplicating rules
    ownership = read(OWNERSHIP_DOC)
    assert "integrating builder" not in ownership.lower()
    assert "../../../agents/protocols/parallel-work.md" in ownership
    contributing = read(CONTRIBUTING_DOC)
    assert "integrating builder" not in contributing.lower()
    assert "agents/protocols/parallel-work.md" in contributing


def test_standalone_install_of_advisor_and_orchestrate_work_preserves_split_work_and_fallbacks(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    result = subprocess.run(
        [sys.executable, "-B", str(ROOT / "template/tools/install_skills.py"), "--target", "agents", "--all",
         "--project", str(project)],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    skills = project / ".agents" / "skills"
    installed_split = skills / "orchestrate-work" / "references" / "split-work.md"
    assert installed_split.is_file()
    assert not (project / "agents" / "skills" / "orchestrate-work" / "references" / "split-work.md").exists()
    assert not (project / "agents" / "protocols" / "parallel-work.md").exists()

    modes = (skills / "advisor-partner" / "references" / "modes.md").read_text(encoding="utf-8")
    confirm = confirm_section(modes)
    # Points directly to `.agents/skills/orchestrate-work/references/split-work.md` wherever installed
    assert ".agents/skills/orchestrate-work/references/split-work.md" in flat(confirm)
    assert "using the standalone fallback only when the `orchestrate-work` skill is absent" in flat(confirm)

    # Installed split-work.md carries standalone guidance when parallel-work.md is absent
    split_installed = installed_split.read_text(encoding="utf-8")
    assert "**Standalone guidance (when `agents/protocols/parallel-work.md` is absent):**" in flat(split_installed)

    skill = (skills / "orchestrate-work" / "SKILL.md").read_text(encoding="utf-8")
    assert len(skill.split("---", 2)[2].strip().splitlines()) <= 40
