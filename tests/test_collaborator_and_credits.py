"""The collaborator stance and the credit it owes.

Pins three documents that are not generated and one line of the rules template: the README's
`## Why`, the inspiration record in `ACKNOWLEDGEMENTS.md`, the advisor skill's own credit record,
and the collaborator sentence every generated project's `AGENTS.md` carries. The rules template
stays at 52 lines, because every session loads it (`tests/test_intent_signal.py`).
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = "README.md"
ACKNOWLEDGEMENTS = "ACKNOWLEDGEMENTS.md"
RULES = "template/AGENTS.md.jinja"
CREDITS = "template/agents/skills/advisor-partner/CREDITS.md"
SKILL_DIR = ROOT / "template" / "agents" / "skills" / "advisor-partner"
UPSTREAM = "https://github.com/mattpocock/skills"
SKILLS = ("grill-me", "grill-with-docs", "grilling", "domain-modeling")
MOVED = ("This project was built by one human working with AI models and agent harnesses as "
         "collaborators, not tools.")
SENTENCE = ("Work with the human as a collaborator: give your honest judgement, say when you "
            "disagree and why.")
ADR_CITATION = re.compile(r"\bADR[- ]?0\d{3}\b|decisions/(?:superseded/)?\d{4}")
TOOL_TOKENS = ("anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
               "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def flat(text):
    return " ".join(text.split())


def has(text, pattern):
    assert re.search(pattern, flat(text), re.I), pattern


def section(text, heading):
    start = text.index(f"## {heading}\n")
    end = text.find("\n## ", start + 1)
    return text[start:end if end != -1 else None]


def sentences(text):
    return re.findall(r"[.!?](?=\s|$)", flat(text))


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


# --- the README's stance ----------------------------------------------------------------------

def test_the_readme_opens_with_a_short_why_before_quick_start():
    text = read(README)
    why = section(text, "Why")
    assert text.index("## Why") < text.index("## Quick start"), "## Why sits above ## Quick start"
    assert 6 <= len(sentences(why)) <= 8, "the owner asked for three or four sentences, plus two or three on the origin"
    has(why, r"one human")
    has(why, r"several AI agents")
    has(why, r"collaborators, not tools")
    has(why, r"professional")
    has(why, r"warm")
    has(why, re.escape(UPSTREAM))
    has(why, r"Matt Pocock")


def test_the_built_with_section_points_to_the_record_without_repeating_the_moved_sentence():
    text = read(README)
    built_with = flat(section(text, "Built with"))
    assert MOVED in flat(section(text, "Why")), "the collaborator sentence moved into ## Why"
    assert MOVED not in built_with, "the sentence must not also stay under ## Built with"
    assert "[ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md)" in built_with


# --- the root inspiration record --------------------------------------------------------------

def test_acknowledgements_records_the_inspiration_and_what_grew_from_it():
    inspiration = section(read(ACKNOWLEDGEMENTS), "Inspiration")
    for phrase in ("Matt Pocock", UPSTREAM, *SKILLS, "rounds of questions",
                   "recommendation on an option", "glossary discipline"):
        assert phrase in inspiration, phrase
    has(inspiration, r"`model-domain` adapts `domain-modeling`")
    has(inspiration, r"`advisor-partner` draws inspiration.*does not copy their text")


# --- the advisor skill's own record -----------------------------------------------------------

def test_advisor_partner_credits_inspiration_and_states_no_text_was_copied():
    assert (ROOT / CREDITS).is_file(), CREDITS
    text = read(CREDITS)
    for phrase in ("Matt Pocock", UPSTREAM, *SKILLS, "Rounds of questions",
                   "Recommendation on an option", "Glossary discipline"):
        assert phrase in text, phrase
    has(text, r"inspired by Matt Pocock's skills")
    has(text, r"does not copy their text")
    has(text, r"this folder is written for workcharter")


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


# --- the shipped collaborator sentence --------------------------------------------------------

def test_the_rules_template_carries_the_sentence_on_line_24_and_stays_at_52_lines():
    lines = read(RULES).splitlines()
    assert len(lines) == 52, "the rules file is always loaded; keep it at 52 lines"
    assert SENTENCE in lines[23], lines[23]
    assert read(RULES).count(SENTENCE) == 1


def test_the_sentence_renders_into_a_generated_project(default_project):
    agents = (default_project / "AGENTS.md").read_text(encoding="utf-8")
    assert SENTENCE in flat(agents), "the generated rules file drops the collaborator sentence"
