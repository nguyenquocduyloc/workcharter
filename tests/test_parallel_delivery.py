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


def has(text: str, pattern: str) -> None:
    assert re.search(pattern, flat(text), re.I), pattern


def step(text: str, number: int) -> str:
    m = re.search(rf"(?ms)^{number}\. (.*?)(?=^\d+\. |^## |\Z)", text)
    assert m, f"step {number} missing"
    return m.group(1)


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


def test_l1_h1_parallel_work_protocol_defines_vertical_waves_integrating_builder_and_single_author():
    text = read(PARALLEL_WORK)
    # Preserved mechanisms and worktree/grant rule
    has(text, r"One writer per path.*`owner_role`.*per-role `writes_files`.*`item_files`")
    has(text, r"Remove the sibling worktree when the item is `done` or `canceled`.*"
              r"Under a `grant` or `grant-authority` run, keep it and list it in the run's report instead\.")
    # L1 / Item 4: vertical PRs in waves; only dependent work waits for contracts/shared files, disjoint runs beside
    has(text, r"vertical pull requests.*code, tests,? and docs together.*in waves.*"
              r"contracts.*shared files.*earlier wave before work that depends on them.*"
              r"disjoint work may run beside them")
    # L1 / Item 1 & Item 2: contributors work in own worktrees/branches or send patches;
    # only the integrating builder commits to PR branch and writes shared/overlapping files
    has(text, r"several contributors inside one pull request.*only under one integrating builder.*"
              r"holds the (?:work )?item.*pull request's branch.*"
              r"each contributor works in its own worktree on its own contributor branch or returns a patch.*"
              r"only the integrating builder commits to the pull request's branch.*"
              r"only the integrating builder writes shared or overlapping files.*"
              r"contributors supply changes to them as patches.*"
              r"full self-check")
    has(text, r"two contributors editing the same file inside one pull request.*"
              r"only the integrating builder writes shared or overlapping files.*"
              r"taking other contributors' changes as patches")
    assert "owns overlapping or shared files" not in text.lower()
    # L1 / Item 5: one home written by one author; other files point to it; path ownership still decides commits
    has(text, r"one author per normative rule across all files.*"
              r"each normative rule has one home, written by one author in one pull request.*"
              r"other files point to that home instead of restating it.*"
              r"path ownership still decides who commits each file")
    # H1 / H4 / CB-18 / Item 4: dependent work waits while disjoint runs beside; shared indexes serialize after merge
    has(text, r"only work that depends on a contract or shared file waits for it to merge.*"
              r"disjoint work may run beside it.*overlapping files are sequenced")
    has(text, r"hard or blocked work.*sequential")
    has(text, r"pull requests that restate decision records or edit the same shared index file never run at once.*"
              r"each starts after the previous one merges.*"
              r"allocate.*numbers.*after checking open pull requests")
    assert "`agents/skills/orchestrate-work/references/split-work.md`" in text


def test_l3_split_work_reference_exists_is_portable_and_has_examples_and_dispatch_table():
    assert not (ROOT / "template/agents/skills/split-work").exists(), "L3 chose a reference over a split-work skill"
    split = read(SPLIT_WORK)
    has(split, r"when to split")
    has(split, r"vertical (?:pull requests|slices).*waves")
    has(split, r"only work that depends on a contract or shared file.*waits for it to merge.*"
               r"disjoint slices may run beside Wave 1")
    has(split, r"each contributor works in its own worktree on its own contributor branch or returns a patch.*"
               r"only the integrating builder commits to the pull request's branch and writes shared or overlapping files.*"
               r"full self-check")
    assert "owns shared or overlapping files" not in split.lower()
    assert "no new step" not in split.lower()
    has(split, r"each normative rule has one home.*written by one author in one pull request.*"
               r"other files point to that home.*path ownership still decides who commits each file")
    has(split, r"overlapping files are sequenced")
    has(split, r"hard or blocked work.*sequential")
    has(split, r"pull requests that restate decision records or edit the same shared index file never run at once.*"
               r"each starts after the previous one merges")
    has(split, r"allocate.*numbers.*checking.*open pull requests")
    # Dispatch table and two worked examples (one code change, one policy/rule-text change)
    assert re.search(
        r"^\| Situation \| Split and wave order \| Parallel vs sequential \| Ownership and self-check \|",
        split,
        re.M,
    ), "dispatch table missing"
    has(split, r"### Example 1: Code feature.*Wave 1.*Wave 2")
    has(split, r"### Example 2: Policy or rule-text change.*Single rule author.*Serialized decision-record restatements")
    # Portability: no markdown links leaving orchestrate-work/
    skill_dir = (ROOT / "template/agents/skills/orchestrate-work").resolve()
    split_path = (ROOT / SPLIT_WORK).resolve()
    for number, target in md_links(split):
        local = target.split("#", 1)[0]
        if not local or re.match(r"^(?:https?:|mailto:)", local, re.I):
            continue
        assert (split_path.parent / local).resolve().is_relative_to(skill_dir), (number, target)


def test_l3_advisor_modes_points_to_split_work_before_confirm_with_standalone_fallback():
    modes = read(ADVISOR_MODES)
    confirm = modes.split("**Confirm.**", 1)[1].split("**Write the brief", 1)[0]
    has(confirm, r"`agents/skills/orchestrate-work/references/split-work\.md` before Confirm")
    has(confirm, r"when `orchestrate-work` is not installed.*vertical pull requests in waves.*"
                 r"contracts and shared files first.*one integrating builder.*one author per normative rule.*"
                 r"overlapping files sequenced")
    # Must not link outside advisor-partner/
    for number, target in md_links(modes):
        assert "orchestrate-work" not in target, (number, target)


def test_d5_rf_cb01_orchestrator_task_coverage_map():
    skill = read(ORCHESTRATE_SKILL)
    body = skill.split("---", 2)[2]
    assert len(body.strip().splitlines()) <= 40, "orchestrate-work SKILL.md body must stay <= 40 lines"

    step2 = step(skill, 2)
    has(step2, r"references/split-work\.md")
    has(step2, r"vertical pull requests.*in waves.*`agents/protocols/parallel-work\.md`.*"
               r"dependent work waits for contracts and shared files while disjoint work runs beside them.*"
               r"one integrating builder.*one author at one home per normative rule.*overlapping files.*sequential")
    has(step2, r"the orchestrator's task coverage map.*confirmed decision and case id.*"
               r"pull request.*evidence.*intermediate.*plan slice.*repo-wide consistency.*"
               r"full plan-vs-all-pull-requests check.*final pull request or a closeout sweep")

    step10 = step(skill, 10)
    has(step10, r"the orchestrator's task coverage map")

    verify = skill.split("## Verify", 1)[1].split("## Stop and ask", 1)[0]
    has(verify, r"the orchestrator's task coverage map.*confirmed decision and case id.*pull request.*evidence.*"
                r"final pull request or closeout sweep.*full plan-vs-all-pull-requests check")


def test_h4_cb19_quota_parallelism_and_strict_reviewer_no_substitution():
    skill = read(ORCHESTRATE_SKILL)
    step2 = step(skill, 2)
    has(step2, r"declared quota limits.*`~/\.agents/models\.md`.*`agents/models\.md`.*cap how many independent agents run at once")
    has(step2, r"once any declared quota window reaches 80%, start no new agent.*"
               r"builder, reader, reviewer, or other worker.*"
               r"let work already running finish and report it.*then report the reset time")
    assert "no new step" not in step2.lower()
    has(step2, r"never substitute a different reviewer when the strict reviewer's quota runs out.*"
               r"pause that step and report the reset time")

    step10 = step(skill, 10)
    has(step10, r"declared quota status at each agent launch")

    verify = skill.split("## Verify", 1)[1].split("## Stop and ask", 1)[0]
    has(verify, r"quota status at each launch")


def test_i2_cb13_per_pr_measurement_recounted_from_review_records():
    skill = read(ORCHESTRATE_SKILL)
    step10 = step(skill, 10)
    has(step10, r"per-pull-request measurement recounted from the review records.*never from memory.*"
                r"fix rounds.*strict-review rounds.*blocker/major findings per 100 changed lines.*"
                r"share of findings introduced by fix rounds.*finding-thread recurrences.*"
                r"one root cause, rule or invariant.*counted across rounds even when reworded")

    verify = skill.split("## Verify", 1)[1].split("## Stop and ask", 1)[0]
    has(verify, r"per-pull-request measurement recounted from the review records")


def test_cb11_cb16_constraints_and_restating_docs():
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

    # Ownership and contributing docs align with one integrating builder and vertical waves
    ownership = read(OWNERSHIP_DOC)
    assert "owns overlapping or shared files" not in ownership.lower()
    has(ownership, r"several contributors.*one pull request.*one integrating builder.*"
                   r"only that integrating builder commits to the pull request branch or writes shared and overlapping files.*"
                   r"full self-check.*one author.*path ownership still decides who commits each file")
    has(read(CONTRIBUTING_DOC), r"vertical pull requests.*waves.*contracts and shared files first.*"
                                r"one integrating builder")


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
    assert (skills / "orchestrate-work" / "references" / "split-work.md").is_file()
    modes = (skills / "advisor-partner" / "references" / "modes.md").read_text(encoding="utf-8")
    has(modes, r"when `orchestrate-work` is not installed.*vertical pull requests in waves")
    skill = (skills / "orchestrate-work" / "SKILL.md").read_text(encoding="utf-8")
    assert len(skill.split("---", 2)[2].strip().splitlines()) <= 40
