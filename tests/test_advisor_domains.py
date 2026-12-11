"""The advisor's on-demand domain checklists (product, design and UX, marketing).

Reads the template directly; generates nothing. Each checklist has four sections, the design one carries
the five vetting criteria for third-party design skills, none names a vendor or product (ADR 0033), and
`references/modes.md` routes to them with an at-most-two limit. The mutation tests prove each pin can fail.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "template" / "agents" / "skills" / "advisor-partner"
DOMAINS = SKILL_DIR / "references" / "domains"
MODES = SKILL_DIR / "references" / "modes.md"

NAMES = ("product", "design", "marketing")
SECTIONS = ("Key questions to settle", "Frameworks to draw on", "Red lines", "Builder skill to look for")
CRITERIA = ("Size", "Hooks", "Audit flags", "License", "Scope")
# The same tool and vendor tokens the other shipped-skill tests refuse (ADR 0033 keeps skills neutral),
# plus design, marketing and analytics products the checklists must not name.
TOKENS = ("anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex", "opencode",
          "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini", "figma", "sketch", "canva",
          "adobe", "hubspot", "mailchimp", "google", "meta ads", "semrush", "notion", "jira")
ROUTING = re.compile(r"\*\*Domain\.\*\*.*product.*design.*marketing.*at most two", re.I)


def read(name):
    return (DOMAINS / f"{name}.md").read_text(encoding="utf-8")


def sections(text):
    return re.findall(r"^## (.+)$", text, re.M)


def missing_sections(text):
    return [s for s in SECTIONS if s not in sections(text)]


def missing_criteria(text):
    return [c for c in CRITERIA if not re.search(rf"^- \*\*{c}\*\*:", text, re.M)]


def has_routing(text):
    return any(ROUTING.search(line) for line in text.splitlines())


def vendor_tokens(text):
    lower = text.lower()
    return [t for t in TOKENS if re.search(rf"(?<![a-z]){re.escape(t)}(?![a-z])", lower)]


@pytest.mark.parametrize("name", NAMES)
def test_each_checklist_exists_with_the_four_sections_and_a_sensible_size(name):
    path = DOMAINS / f"{name}.md"
    assert path.is_file(), path
    text = read(name)
    assert text.startswith(f"# Domain checklist: "), name
    assert missing_sections(text) == [], name
    assert sections(text) == list(SECTIONS), "the four sections come in this order"
    assert 25 <= len(text.splitlines()) <= 55, (name, len(text.splitlines()))


def test_only_the_three_checklists_exist():
    assert sorted(p.stem for p in DOMAINS.glob("*.md")) == sorted(NAMES)


def test_the_design_checklist_carries_the_five_vetting_criteria():
    assert missing_criteria(read("design")) == []


@pytest.mark.parametrize("name", NAMES)
def test_the_checklists_name_no_vendor_or_product_and_link_only_inside_the_skill(name):
    text = read(name)
    assert vendor_tokens(text) == [], name
    for target in re.findall(r"\]\(([^)]+)\)", text):
        local = target.split("#", 1)[0]
        if not local or re.match(r"^(https?:|mailto:)", local, re.I):
            continue
        resolved = (DOMAINS / local).resolve()
        assert resolved.exists(), (name, target)
        assert resolved.is_relative_to(SKILL_DIR.resolve()), (name, target)


@pytest.mark.parametrize("name", NAMES)
def test_the_checklists_keep_the_decision_with_the_owner(name):
    text = " ".join(read(name).split())
    assert re.search(r"never replaces them|feeds your research and your questions; it never replaces them", text, re.I)
    assert "agents/protocols/escalation.md" in text


def test_modes_routes_to_the_matching_checklist_at_most_two_at_a_time():
    modes = MODES.read_text(encoding="utf-8")
    assert has_routing(modes)
    for name in NAMES:
        assert f"(domains/{name}.md)" in modes, name
        assert (MODES.parent / "domains" / f"{name}.md").is_file()
    line = next(l for l in modes.splitlines() if ROUTING.search(l))
    assert re.search(r"never replaces them or changes who decides", line)


# --- mutation tests: each pin must be able to fail --------------------------------------------------

@pytest.mark.parametrize("section", SECTIONS)
def test_removing_a_section_fails_the_check(section):
    mutated = re.sub(rf"^## {re.escape(section)}$", "## Other", read("product"), flags=re.M)
    assert missing_sections(mutated) == [section]


@pytest.mark.parametrize("criterion", CRITERIA)
def test_removing_a_vetting_criterion_fails_the_check(criterion):
    mutated = re.sub(rf"^- \*\*{criterion}\*\*:.*$", "", read("design"), flags=re.M)
    assert missing_criteria(mutated) == [criterion]


def test_removing_the_routing_line_or_its_limit_fails_the_check():
    modes = MODES.read_text(encoding="utf-8")
    assert has_routing(modes)
    without_line = "\n".join(l for l in modes.splitlines() if "**Domain.**" not in l)
    assert not has_routing(without_line)
    assert not has_routing(modes.replace("at most two", "any number"))


def test_a_vendor_or_product_name_fails_the_check():
    assert vendor_tokens(read("design") + "\nUse Figma.") == ["figma"]
    assert vendor_tokens(read("marketing") + "\nAsk Claude.") == ["claude"]
