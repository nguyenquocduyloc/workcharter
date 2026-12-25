"""The credit that the README, `ACKNOWLEDGEMENTS.md` and the advisor skill's own record owe."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = "README.md"
ACKNOWLEDGEMENTS = "ACKNOWLEDGEMENTS.md"
CREDITS = "template/agents/skills/advisor-partner/CREDITS.md"
SKILL_DIR = ROOT / "template" / "agents" / "skills" / "advisor-partner"
UPSTREAM = "https://github.com/mattpocock/skills"
SKILLS = ("grill-me", "grill-with-docs", "grilling", "domain-modeling")
ADR_CITATION = re.compile(r"\bADR[- ]?0\d{3}\b|decisions/(?:superseded/)?\d{4}")
TOOL_TOKENS = ("anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
               "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def section(text, heading):
    start = text.index(f"## {heading}\n")
    end = text.find("\n## ", start + 1)
    return text[start:end if end != -1 else None]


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


# --- the README -------------------------------------------------------------------------------

def test_the_readme_credits_the_inspiration_and_links_the_record():
    text = read(README)
    assert UPSTREAM in text
    assert "(ACKNOWLEDGEMENTS.md)" in text and (ROOT / ACKNOWLEDGEMENTS).is_file()


# --- the root inspiration record --------------------------------------------------------------

def test_acknowledgements_names_the_source_and_each_skill_it_took_ideas_from():
    inspiration = section(read(ACKNOWLEDGEMENTS), "Inspiration")
    assert not [name for name in (UPSTREAM, *SKILLS) if name not in inspiration]


# --- the advisor skill's own record -----------------------------------------------------------

def test_the_advisor_skill_carries_the_same_credit():
    text = read(CREDITS)
    assert not [name for name in (UPSTREAM, *SKILLS) if name not in text]


def test_advisor_partner_credits_stay_tool_neutral_and_portable():
    text = read(CREDITS)
    assert not ADR_CITATION.search(text), "a shipped file must not cite a root decision record"
    lower = text.lower()
    for token in TOOL_TOKENS:
        assert token not in lower, token
    for number, target in md_links(text):
        local = target.split("#", 1)[0]
        if not local or re.match(r"^(https?:|mailto:)", local, re.I):
            continue
        resolved = (SKILL_DIR / local).resolve()
        assert resolved.is_relative_to(SKILL_DIR.resolve()), \
            f"{CREDITS}:{number}: link leaves the skill folder {target}"
        assert resolved.exists(), f"{CREDITS}:{number}: missing link target {target}"
