"""The user-only `progress-report` skill, the advisor plan's weighted Todo format, and grant morning-report pointers.

Reads the template directly for skill and plan checks, and uses `default_project` to verify
generated adapters and standalone installation.
"""
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "template" / "agents" / "skills" / "progress-report"
SKILL_MD = "template/agents/skills/progress-report/SKILL.md"
RULES_MD = "template/agents/skills/progress-report/references/rules.md"
PLAN_TEMPLATE = "template/agents/skills/advisor-partner/assets/plan.md"
ADVISOR_ROLE = "template/agents/roles/advisor/ROLE.md"
ADR_CITATION = re.compile(r"\bADR[- ]?0\d{3}\b|decisions/(?:superseded/)?\d{4}")
TOOL_TOKENS = (
    "anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
    "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini",
)
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def has(text: str, pattern: str) -> None:
    assert re.search(pattern, flat(text), re.I), pattern


def has_raw(text: str, pattern: str) -> None:
    assert re.search(pattern, text, re.I), pattern


def section(text: str, heading: str) -> str:
    m = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=\n## |\Z)", text, re.M | re.S)
    assert m, f"missing section: ## {heading}"
    return m.group(1)


def md_links(text: str) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    in_fence = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in LINK_RE.finditer(line):
            out.append((number, match.group(1)))
    return out


def test_progress_report_skill_exists_user_only_portable_and_clean():
    skill_text = read(SKILL_MD)
    rules_text = read(RULES_MD)
    assert skill_text.startswith("---\n")
    front, body = skill_text.split("---", 2)[1], skill_text.split("---", 2)[2]
    assert re.search(r"^name: progress-report$", front, re.M)
    desc = re.search(r"^description: (.+)$", front, re.M)
    assert desc and 1 <= len(desc.group(1)) <= 1024
    assert re.search(r"^metadata:\n(?:  [a-z]+: .+\n)*  invocation: user$", front, re.M)
    assert "requires:" not in front, "progress-report must stay standalone without requires: work-tracker"
    assert len(body.strip().splitlines()) <= 40, "SKILL.md exceeds 40 body lines"

    charter = read(ADVISOR_ROLE)
    skills_line = next(line for line in charter.splitlines() if line.startswith("skills:"))
    listed = [s.strip() for s in skills_line.split("[", 1)[1].split("]", 1)[0].split(",") if s.strip()]
    assert "progress-report" in listed

    for path in (SKILL_DIR / "SKILL.md", SKILL_DIR / "references" / "rules.md"):
        text = path.read_text(encoding="utf-8")
        lower = text.lower()
        for token in TOOL_TOKENS:
            assert token not in lower, (path.relative_to(ROOT).as_posix(), token)
        assert not ADR_CITATION.search(text), f"{path.name} must not cite a root ADR"
        assert "python3 tools/" not in text, f"{path.name} is portable and must not name repo commands"
        for number, target in md_links(text):
            local = target.split("#", 1)[0]
            if not local or re.match(r"^(https?:|mailto:)", local, re.I):
                continue
            resolved = (path.parent / local).resolve()
            assert resolved.exists(), f"{path.name}:{number}: missing link target {target}"
            assert resolved.is_relative_to(SKILL_DIR.resolve()), f"{path.name}:{number}: link leaves folder: {target}"


def test_progress_report_pins_six_columns_statuses_and_overall_percentage():
    skill_text = read(SKILL_MD)
    rules_text = read(RULES_MD)
    expected_header = "| task | weight | status | evidence | decided for the user | next step |"
    assert expected_header in rules_text
    has(skill_text, r"columns `task`, `weight`, `status`, `evidence`, `decided for the user`, `next step`")
    for text in (skill_text, rules_text):
        has(text, r"`done`.*`in progress`.*`open`")
        has(text, r"overall percentage.*sum of the weights of `done` lines with verified evidence")


def test_progress_report_pins_evidence_rule_and_checkbox_mismatches():
    skill_text = read(SKILL_MD)
    rules_text = read(RULES_MD)
    has(rules_text, r"counts toward completion only with concrete, directly verified evidence")
    has(rules_text, r"merged pull request with green CI.*delivered file")
    has(rules_text, r"claim in text without verified evidence counts as `open`")
    has(rules_text, r"marked `\[x\]`.*no evidence.*does not verify.*set `status` to `open` \(or `in progress`.*missing.*do not count")
    has(rules_text, r"evidence verifies.*unchecked `\[ \]`.*count it as `done`.*note the checkbox mismatch")
    has(skill_text, r"claim without evidence counts as open")
    for text in (skill_text, rules_text):
        has_raw(text, r"delivered file[^.\n!?]*\bread\b")
        has_raw(
            text,
            r"delivered file[^.\n!?]*exists[^.\n!?]*holds the result the Todo line names[^.\n!?]*"
            r"placeholder[^.\n!?]*stub[^.\n!?]*template copy[^.\n!?]*`draft` status[^.\n!?]*"
            r"unchanged since before the work[^.\n!?]*does not verify",
        )
    has_raw(
        rules_text,
        r"delivered file[^.\n!?]*does not verify[^.\n!?]*otherwise the line is `in progress` if active work exists, else `open`",
    )
    has_raw(
        rules_text,
        r"Unchecked `\[ \]`[^.\n!?]*delivered file exists and holds the named result rather than a "
        r"placeholder, stub, template copy, `draft` status, or unchanged file",
    )


def test_progress_report_pins_weights_sum_and_no_todo_cases():
    skill_text = read(SKILL_MD)
    rules_text = read(RULES_MD)
    for text in (skill_text, rules_text):
        has(text, r"weights do not sum to 100")
        has(text, r"report.*at the top.*compute nothing as a? ?percent.*recommend fixing the weights at the next Confirm")
        has(text, r"(?:no|for a) `## Todo` section.*nothing to measure")
    has(rules_text, r"weights across all Todo lines sum to 100")
    has(rules_text, r"set at Confirm")


def test_progress_report_pins_in_progress_apart_read_only_decisions_and_standalone():
    skill_text = read(SKILL_MD)
    rules_text = read(RULES_MD)
    for text in (skill_text, rules_text):
        for prohibition in (
            r"\bnever\b[^.,;\n!?]*\bedits? the plan file\b",
            r"\bnever\b[^.,;\n!?]*\bchanges? the plan's `?status`?\b",
            r"\bnever\b[^.,;\n!?]*\bchecks? or unchecks? (?:`\[ \]` / `\[x\]` )?(?:box|checkbox)(?:es)?\b",
            r"\bnever merges?\b",
            r"\bnever push(?:es)?\b",
            r"\bnever\b[^.,;\n!?]*\bwrites? anything outside (?:the|its) report\b",
        ):
            has_raw(text, prohibition)
    has_raw(skill_text, r"The plan file, its `status`, its checkboxes, branches and pull requests were never changed or merged\.")
    has_raw(skill_text, r"show in-progress work apart \(never counted\)")
    has_raw(skill_text, r"In-progress work is shown apart and does not count toward the overall percentage\.")
    has_raw(
        rules_text,
        r"\*\*In-progress work \(shown apart, not counted\):\*\*[^.\n!?]*\bshown apart\b[^.\n!?]*"
        r"\bnever counts toward the overall percentage\b",
    )
    has_raw(
        rules_text,
        r"\*\*In progress apart:\*\*[^.\n!?]*\bseparate \*\*In progress \(not counted\)\*\*[^.\n!?]*"
        r"\bwithout inflating completion\b",
    )
    has(rules_text, r"`Advisor-decided`.*decision log")
    has(rules_text, r"Installed alone.*without `advisor-partner` or a workcharter project.*no question queue.*no merge guard.*written plan file the user points to")


def test_plan_template_todo_has_weight_and_evidence_format():
    plan = read(PLAN_TEMPLATE)
    todo = section(plan, "Todo")
    has(todo, r"Weights sum to 100, set at Confirm")
    has(todo, r"counts toward completion only with evidence")
    has(todo, r"`progress-report`")
    has(todo, r"-\s*\[\s*\]\s*<weight>% <task>.*evidence:\s*<merged pull request with green CI, or delivered file>")


def test_both_grant_skills_point_to_progress_report_in_morning_report():
    for name, step_num in (("grant", 6), ("grant-authority", 7)):
        skill_text = read(f"template/agents/skills/{name}/SKILL.md")
        rules_text = read(f"template/agents/skills/{name}/references/rules.md")
        steps = section(skill_text, "Steps")
        report_step = next(line for line in steps.splitlines() if line.startswith(f"{step_num}. "))
        has(report_step, r"Include the `progress-report` table in the morning report\.")
        morning = section(rules_text, "Morning report")
        has(morning, r"`progress-report` table")
        for _, target in md_links(skill_text) + md_links(rules_text):
            assert "progress-report" not in target, f"{name} must name `progress-report` in backticks, not link outside its folder"


def test_grant_morning_report_done_section_matches_progress_report_evidence():
    for name in ("grant", "grant-authority"):
        morning = section(read(f"template/agents/skills/{name}/references/rules.md"), "Morning report")
        has(morning, r"merged pull request link or commit SHA, check result, or delivered file")
        has(
            morning,
            r"plan Todo line counts as done, in the Done section and in the progress table alike, only with the "
            r"`progress-report` evidence \(a merged pull request with green CI, or a delivered file\); a commit or "
            r"a check result alone leaves the line in progress",
        )
    rules_text = read(RULES_MD)
    has(
        rules_text,
        r"Done section follows this evidence rule for plan Todo lines \(a merged pull request with green CI, or a "
        r"delivered file; a commit or a check result alone leaves the line `in progress`\)",
    )


def test_progress_report_installs_alone_and_sets_user_only_adapter_flags(default_project, tmp_path):
    roster = (default_project / "agents" / "ROSTER.md").read_text(encoding="utf-8")
    advisor_row = next(line for line in roster.splitlines() if line.startswith("| [`advisor`]"))
    assert "[`progress-report`](skills/progress-report/SKILL.md)" in advisor_row

    claude_skill = default_project / ".claude" / "skills" / "progress-report" / "SKILL.md"
    assert claude_skill.is_file()
    front = claude_skill.read_text(encoding="utf-8").split("---", 2)[1]
    assert re.search(r"^disable-model-invocation: true$", front, re.M)

    advisor_agent = (default_project / ".claude" / "agents" / "advisor.md").read_text(encoding="utf-8")
    advisor_front = advisor_agent.split("---", 2)[1]
    assert "  - progress-report\n" not in advisor_front

    standalone = tmp_path / "standalone"
    standalone.mkdir()
    result = subprocess.run(
        [sys.executable, "-B", str(ROOT / "template/tools/install_skills.py"),
         "--target", "agents", "--skill", "progress-report", "--project", str(standalone)],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    installed = standalone / ".agents" / "skills" / "progress-report"
    assert (installed / "SKILL.md").is_file()
    assert (installed / "references" / "rules.md").is_file()
    assert (installed / "agents" / "openai.yaml").read_text(encoding="utf-8") == (
        "policy:\n  allow_implicit_invocation: false\n"
    )
    assert not (standalone / ".agents" / "skills" / "advisor-partner").exists()
    assert not (standalone / "work" / "HUMAN.md").exists()
