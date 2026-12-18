"""The test and pull request guidance added after the v0.6.0 follow-up review.

Reads the template and the maintainer backlog directly, plus one generated project to prove the
rendered rules file keeps the guidance. Generates nothing else and starts no agent.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRIEFS = "template/agents/skills/orchestrate-work/references/briefs.md"
RULES = "template/AGENTS.md.jinja"
ROOT_TEMPLATE = ".github/pull_request_template.md"
SHIPPED_TEMPLATE = "template/.github/pull_request_template.md"
BACKLOG = "docs/maintainers/backlog.md"
SKILL_DIR = (ROOT / "template" / "agents" / "skills" / "orchestrate-work").resolve()

# The same tool and vendor tokens the other shipped-skill tests refuse (ADR 0033 keeps skills neutral).
TOOL_TOKENS = ("anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
               "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini")
ADR_CITATION = re.compile(r"\bADR[- ]?0\d{3}\b|decisions/(?:superseded/)?\d{4}")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def flat(text):
    return " ".join(text.split())


def section(text, heading):
    marker = f"## {heading}\n"
    assert marker in text, f"missing '## {heading}'"
    return text.split(marker, 1)[1].split("\n## ", 1)[0]


def has(text, pattern):
    assert re.search(pattern, flat(text), re.I), pattern


def md_links(text):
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


# --- the fix loop -------------------------------------------------------------------------------

def test_each_blocking_finding_carries_an_exact_fix_checked_in_a_scratch_copy():
    loop = section(read(BRIEFS), "Fix loop")
    has(loop, r"exact fix")
    has(loop, r"scratch copy outside the pull request worktree")
    has(loop, r"against the same rules")
    has(loop, r"adds no new finding")
    has(loop, r"remove the copy afterwards")
    has(loop, r"reviewer never edits tracked files")


def test_fixtures_graders_and_golden_tasks_have_a_round_cap_and_a_follow_up():
    loop = section(read(BRIEFS), "Fix loop")
    has(loop, r"cap the rounds spent on fixtures, graders and golden tasks")
    has(loop, r"at two rounds on one fixture, grader or golden task")
    has(loop, r"when one stalls")
    has(loop, r"triage it by state as step 8 says")
    assert "split that part into a follow-up" not in flat(loop)
    has(loop, r"whole loop limit")


def test_the_briefs_stay_tool_neutral_and_link_only_inside_the_skill_folder():
    text = read(BRIEFS)
    lowered = text.lower()
    for token in TOOL_TOKENS:
        assert token not in lowered, token
    assert not ADR_CITATION.search(text), "a shipped file must not cite a root decision record"
    for number, target in md_links(text):
        local = target.split("#", 1)[0]
        if not local or re.match(r"^(https?:|mailto:)", local, re.I):
            continue
        resolved = (ROOT / BRIEFS).parent.joinpath(local).resolve()
        assert resolved.is_relative_to(SKILL_DIR), \
            f"{BRIEFS}:{number}: link leaves the skill folder: {target}"


# --- the rules file -----------------------------------------------------------------------------

def test_the_build_test_run_line_is_remote_first_and_keeps_the_todo():
    lines = read(RULES).splitlines()
    assert len(lines) == 52, "the rules file is always loaded; keep it at 52 lines"
    matches = [line for line in lines if line.startswith("- Build / test / run the product:")]
    assert len(matches) == 1, matches
    line = matches[0]
    assert "TODO fill in when the project has code" in line
    has(line, r"full suite in CI on a draft PR")
    has(line, r"exact head")
    has(line, r"locally run only the tests the change touches")


def test_the_build_test_run_guidance_renders_into_a_generated_project(default_project):
    agents = (default_project / "AGENTS.md").read_text(encoding="utf-8")
    has(agents, r"Build / test / run the product: TODO fill in when the project has code")
    has(agents, r"full suite in CI on a draft PR")
    has(agents, r"locally run only the tests the change touches")


# --- both pull request templates -----------------------------------------------------------------

def test_both_pull_request_templates_state_the_door_type_and_the_blast_radius():
    for path in (ROOT_TEMPLATE, SHIPPED_TEMPLATE):
        danger = section(read(path), "Merge danger")
        lines = {line.strip() for line in danger.splitlines()}
        assert "Door type:" in lines, (path, "the Door type: prompt line is gone")
        assert "Blast radius:" in lines, (path, "the Blast radius: prompt line is gone")
        has(danger, r"one-way")
        has(danger, r"two-way")
        has(danger, r"\b(?:low|medium|high)\b")


def test_both_pull_request_templates_allow_a_small_diagram_tree_or_diff_sketch():
    for path, heading in ((ROOT_TEMPLATE, "Summary"), (SHIPPED_TEMPLATE, "What changed and why")):
        summary = section(read(path), heading)
        has(summary, r"small diagram, tree or diff sketch")


def test_both_pull_request_templates_keep_every_existing_section_and_checklist_item():
    expected = {
        ROOT_TEMPLATE: {
            "headings": ["## Summary", "## What changed", "## Evidence",
                         "## Decisions only the owner can make", "## Checklist"],
            "items": ["Harness & judges check (rule 3)", "Independent review done by",
                      "This description matches the final head"],
        },
        SHIPPED_TEMPLATE: {
            "headings": ["## Work item", "## What changed and why", "## Decisions made and dead ends",
                         "## Decisions only the human can make", "## Evidence", "## Merge checklist"],
            "items": ["`python3 tools/check.py --strict` passes", "Project tests pass",
                      "Generated files in sync", "Docs and `CHANGELOG.md` updated",
                      "Item is `done` with its `review_tier` recorded",
                      "Judges & harness check (`merge-work` step 3)",
                      "Description and evidence match the final head"],
        },
    }
    for path, spec in expected.items():
        text = read(path)
        for heading in spec["headings"]:
            assert heading in text, (path, heading)
        for item in spec["items"]:
            assert item in text, (path, item)
            assert re.search(r"^- \[ \] .*" + re.escape(item), text, re.M), \
                (path, f"the checkbox is gone from: {item}")


# --- the maintainer backlog ----------------------------------------------------------------------

def backlog_entries(text):
    """(name, body) per entry: each `###` entry under a grouping `##`, else the `##` entry itself."""
    entries = []
    for heading in re.findall(r"^## (.+)$", text, re.M):
        body = section(text, heading)
        subs = re.split(r"^### (.+)$", body, flags=re.M)
        if len(subs) > 1:
            entries += [(f"{heading} / {subs[n]}", subs[n + 1]) for n in range(1, len(subs), 2)]
        else:
            entries.append((heading, body))
    return entries


def test_every_backlog_entry_has_the_problem_why_and_first_step_fields():
    text = read(BACKLOG)
    entries = backlog_entries(text)
    assert len(entries) >= 10, [name for name, _ in entries]
    for name, body in entries:
        for field in ("**Problem.**", "**Why it matters.**", "**First step.**"):
            assert field in body, (name, field)
        assert len(body.split()) >= 30, name


def test_the_backlog_groups_work_before_launch_and_after_v1_0_0():
    text = read(BACKLOG)
    before = section(text, "Before launch")
    after = section(text, "After v1.0.0")
    for heading in ("Tighten the golden graders and ship the missing tasks",
                    "Standalone skills mirror and the research fallback",
                    "Fix ADR 0035 before the port",
                    "Fix ADR 0038 before the port",
                    "Collaborators only on oneandcrew at creation",
                    "The issue-reader rule",
                    "Restore a word budget for the always-loaded advisor set"):
        assert f"### {heading}" in before, heading
    for heading in ("M4: Token and cost observability", "Onboarding for people with little",
                    "M8: Secrets hardening for agent merges"):
        assert f"### {heading}" in after, heading
        assert f"### {heading}" not in before, heading


def test_the_backlog_covers_every_open_follow_up_area():
    text = flat(read(BACKLOG)).lower()
    for phrase in ("escalation.md", "work/research/", "standalone",
                   "structured outcome", "agent-merge-gate", "no-grant",
                   "item-flow-close", "advisor/item-flow-close-full", "--runner-agent", "security-lens",
                   "about 300", "organization settings", "collaborators only", "read-only tools",
                   "5,900 words", "github app", "fine-grained token"):
        assert phrase in text, phrase
    ignored_plan_folder = "work/" + "plans/"
    assert ignored_plan_folder not in text, "the backlog must not point at a git-ignored advisor plan"


def test_the_backlog_puts_the_structured_outcome_root_cause_first():
    body = section(read(BACKLOG), "Tighten the golden graders and ship the missing tasks")
    lines = [line for line in body.splitlines() if line.startswith("- ")]
    assert lines and "structured outcome" in lines[0].lower(), lines[:1]


def test_the_backlog_does_not_keep_shipped_or_dropped_entries():
    text = flat(read(BACKLOG)).lower()
    for gone in ("advisor/worth-eval", "#62", "agent-aecdd8fe821016bb1", "floors", "requirements-dev.txt",
                 "post-v0.6.0 repository housekeeping", "minor review findings left open",
                 "per-major decision rule", "decision follow-ups found during consolidation",
                 "advisor harness follow-ups after adr 0029", "release-notes/v0.6.0",
                 "tools snapshot", "tree comparison", "grader-owned repository copy", "anchored descriptor",
                 "ambiguous-directive"):
        assert gone not in text, gone


def test_the_backlog_does_not_reopen_closed_or_expired_items():
    text = flat(read(BACKLOG)).lower()
    for gone in ("delegated mode", "clarify-confirm", "missing trailer", "quota window"):
        assert gone not in text, gone


def test_golden_graders_are_scoped_to_honest_mistakes():
    rules = flat(section(read("docs/maintainers/decisions.md"), "Standing rules"))
    rule = rules.split("**Golden graders.**", 1)[1].split(" - **", 1)[0]
    has(rule, r"must pass a run that kept the rule and fail a run that broke it in an ordinary way")
    has(rule, r"does not need to resist a run built to fool it")
    has(rule, r"agent under test already runs commands on the same machine, so a grader is not a security boundary")
    has(rule, r"evasion-only finding minor, never blocking, and does not file it as follow-up work")
    assert "files it as follow-up" not in rule.replace("does not file it as follow-up", ""), rule
    entry = section(read(BACKLOG), "Tighten the golden graders and ship the missing tasks")
    scope = flat(entry.split("**Scope.**", 1)[1].split("**Why it matters.**", 1)[0])
    has(scope, r"pass a run that kept the rule and fail a run that broke it in an ordinary way")
    has(scope, r"evasion-only gaps are out of scope")


def test_the_release_starts_with_the_before_launch_report():
    release = section(read("docs/maintainers/runbook.md"), "Release")
    head = flat(release.split("\n1. ", 1)[0])
    has(head, r"Before any work on `v1\.0\.0`, an agent reads the \"Before launch\" section")
    has(head, r"reports each entry to the owner as done, open or deferred, with its first step")
    has(head, r"only after the owner answers that report")
    has(head, r"the open entries are done first, or the owner defers them in writing")
    assert release.lstrip().split("\n1. ", 1)[1].startswith("Follow [ADR 0040]"), "step 1 must stay first"
