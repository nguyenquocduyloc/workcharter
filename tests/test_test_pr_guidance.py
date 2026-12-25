"""The orchestration skill's files stay portable, both pull request templates keep their two prompts, and the backlog
keeps its shape. Reads the files directly: generates nothing and starts no agent."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ROOT_TEMPLATE = ".github/pull_request_template.md"
SHIPPED_TEMPLATE = "template/.github/pull_request_template.md"
BACKLOG = "docs/maintainers/backlog.md"
SKILL_DIR = (ROOT / "template" / "agents" / "skills" / "orchestrate-work").resolve()
SKILL_FILES = sorted(path.relative_to(ROOT).as_posix() for path in SKILL_DIR.rglob("*.md"))

# The same tool and vendor tokens the other shipped-skill tests refuse (ADR 0033 keeps skills neutral).
TOOL_TOKENS = ("anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
               "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini")
ADR_CITATION = re.compile(r"\bADR[- ]?0\d{3}\b|decisions/(?:superseded/)?\d{4}")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def section(text, heading):
    marker = f"## {heading}\n"
    assert marker in text, f"missing '## {heading}'"
    return text.split(marker, 1)[1].split("\n## ", 1)[0]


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


@pytest.mark.parametrize("path", SKILL_FILES)
def test_the_skill_stays_tool_neutral_and_links_only_inside_its_folder(path):
    text = read(path)
    lowered = text.lower()
    for token in TOOL_TOKENS:
        assert token not in lowered, token
    assert not ADR_CITATION.search(text), "a shipped file must not cite a root decision record"
    for number, target in md_links(text):
        local = target.split("#", 1)[0]
        if not local or re.match(r"^(https?:|mailto:)", local, re.I):
            continue
        resolved = (ROOT / path).parent.joinpath(local).resolve()
        assert resolved.is_relative_to(SKILL_DIR), \
            f"{path}:{number}: link leaves the skill folder: {target}"


# --- both pull request templates -----------------------------------------------------------------

def test_both_pull_request_templates_ask_for_the_door_type_and_the_blast_radius():
    for path in (ROOT_TEMPLATE, SHIPPED_TEMPLATE):
        danger = section(read(path), "Merge danger")
        lines = {line.strip() for line in danger.splitlines()}
        assert "Door type:" in lines, (path, "the Door type: prompt line is gone")
        assert "Blast radius:" in lines, (path, "the Blast radius: prompt line is gone")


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


def test_the_backlog_does_not_point_at_a_folder_that_git_ignores():
    assert "work/" + "plans/" not in read(BACKLOG)
