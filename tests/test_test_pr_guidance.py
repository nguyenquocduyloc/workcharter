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
    has(loop, r"split that part into a follow-up")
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

def test_every_backlog_entry_has_the_problem_why_and_first_step_fields():
    text = read(BACKLOG)
    headings = re.findall(r"^## (.+)$", text, re.M)
    assert len(headings) >= 6, headings  # M8, M4 and the four follow-up areas
    for heading in headings:
        body = section(text, heading)
        for field in ("**Problem.**", "**Why it matters.**", "**First step.**"):
            assert field in body, (heading, field)
        assert len(body.split()) >= 30, heading


def test_the_backlog_covers_every_open_follow_up_area():
    text = flat(read(BACKLOG)).lower()
    for phrase in ("outcome", "outcome picture", "upgrade suggestion",
                   "escalation.md", "work/research/", "standalone",
                   "escalation-discipline", "ambiguous-directive", "worth-and-pushback",
                   "item-flow-close", "security-lens",
                   "advisor/worth-eval", "#62", "agent-aecdd8fe821016bb1",
                   "floors", "requirements-dev.txt"):
        assert phrase in text, phrase
    ignored_plan_folder = "work/" + "plans/"
    assert ignored_plan_folder not in text, "the backlog must not point at a git-ignored advisor plan"


def test_the_backlog_does_not_reopen_closed_or_expired_items():
    text = flat(read(BACKLOG)).lower()
    for gone in ("delegated mode", "clarify-confirm", "missing trailer", "quota window"):
        assert gone not in text, gone
