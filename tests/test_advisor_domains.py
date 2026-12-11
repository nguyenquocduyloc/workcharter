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
    assert re.search(r"never replaces them or changes who decides, and it is a prompt for research, not a source", line)
    assert not re.search(r"a prompt for research, not a source", line.replace("a prompt for research, not a source", "a source"))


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


# --- comprehension round 1: wording pins, each paired with a mutation ------------------------------

BARE_USER = re.compile(r"(?<!the )(?<!end )(?<!end-)(?<![A-Za-z])users?(?![A-Za-z])", re.I)


def bare_users(text):
    """`user` names only the person the advisor works for; the product's people are end users, customers or audience."""
    return BARE_USER.findall(text)


def routing_line(modes):
    return next(l for l in modes.splitlines() if ROUTING.search(l))


def has_tiebreak(line):
    return bool(re.search(r"the one or two checklists closest to the objective", line)
                and re.search(r"if a third field also applies, still check its red lines", line))


def has_clarifying_carve_out(text):
    text = " ".join(text.split())
    return ("decision questions reach the user only through the owner-decision filter" in text
            and "clarifying questions about intent are asked as usual" in text)


def has_absolute_data_red_line(text):
    text = " ".join(text.split())
    return ("Never collect or use personal data, scraped lists or unsolicited contact without a lawful basis "
            "and the consent the law requires. If either is unclear, stop and ask; never judge it yourself as fine."
            ) in text


@pytest.mark.parametrize("name", NAMES)
def test_user_means_only_the_person_the_advisor_works_for(name):
    assert bare_users(read(name)) == [], name


def test_the_product_checklist_names_its_people_end_users():
    assert "Who are the end users," in read("product")
    assert "Who is the user" not in read("product")


def test_a_bare_users_wording_fails_the_check():
    assert bare_users(read("product").replace("what end users expect", "what users expect")) == ["users"]
    assert "Who are the end users," not in read("product").replace("Who are the end users", "Who are the users")
    assert bare_users(read("design").replace("real end users", "real users")) == ["users"]
    assert bare_users(read("design").replace("End-user journey", "User journey")) == ["User"]


def test_the_product_checklist_does_not_forbid_clarifying_questions():
    text = read("product")
    assert has_clarifying_carve_out(text)
    assert "only the owner-decision filter sends a question" not in text
    assert not has_clarifying_carve_out(text.replace(", and clarifying questions about intent are asked as usual", ""))


def test_the_routing_line_breaks_ties_and_still_checks_a_third_fields_red_lines():
    line = routing_line(MODES.read_text(encoding="utf-8"))
    assert has_tiebreak(line)
    assert not has_tiebreak(line.replace("the one or two checklists closest to the objective", "the matching checklist"))
    assert not has_tiebreak(line.replace("if a third field also applies, still check its red lines", ""))


def builder_section(text):
    return " ".join(text.split()).split("## Builder skill to look for")[-1]


def vet_first_user_decides(text):
    """Vetting gates the recommendation; installing a third-party skill is a risky choice the user decides."""
    section = builder_section(text)
    return ("before you recommend it" in section
            and "Installing a third-party skill runs someone else's code (and possibly hooks) in the user's environment" in section
            and "a risky choice under escalation \"Other decisions\" (\"Costly or risky\"): the user decides it, after the vetting" in section
            and "record the source, revision, author and license you checked" in section
            and "adopt" not in section
            and "as for any new tool" not in section
            and "before you recommend, install or use it" not in section)


def points_to_design_vet(text):
    section = builder_section(text)
    return ("before you recommend it. Installing one is the user's decision; vet it first, see design." in section
            and "adopt" not in section
            and "before you recommend, install or use it" not in section)


def test_vetting_comes_first_and_the_user_decides_installing():
    assert vet_first_user_decides(read("design"))
    for name in ("product", "marketing"):
        assert points_to_design_vet(read(name)), name
        assert "[design](design.md)" in read(name), name


def test_a_vet_that_lets_the_advisor_install_a_skill_fails_the_check():
    design = read("design")
    assert not vet_first_user_decides(design.replace("before you recommend it", "before you recommend, install or use it"))
    assert not vet_first_user_decides(design.replace("the user decides it, after the vetting", "install it once vetted"))
    assert not vet_first_user_decides(design.replace("a risky choice under escalation", "a choice under escalation"))
    assert not vet_first_user_decides(design.replace("the user decides it, after the vetting", "the user decides whether to install or adopt it, as for any new tool"))
    assert not vet_first_user_decides(design.replace("record the source, revision, author and license you checked", "note what you checked"))
    for name in ("product", "marketing"):
        text = read(name)
        assert not points_to_design_vet(text.replace("before you recommend it. Installing one is the user's decision; vet it first, see design.", "before you recommend, install or use it."))
        assert not points_to_design_vet(text.replace("Installing one is the user's decision", "Install one"))
        assert not points_to_design_vet(text.replace("Installing one", "Installing or adopting one"))


def test_the_marketing_data_red_line_is_absolute_and_stops_to_ask():
    text = read("marketing")
    assert has_absolute_data_red_line(text)
    assert "the user's agreement" not in text
    assert not has_absolute_data_red_line(text.replace("the consent the law requires", "the user's agreement"))
    assert not has_absolute_data_red_line(text.replace("stop and ask; never judge it yourself as fine", "use your judgement"))


def test_the_testing_group_size_is_not_stated_as_a_law():
    text = read("design")
    assert "small rounds of testing find many major problems early" in text
    assert "a handful of users per round surfaces most major problems" not in text
    assert "surfaces most major problems" not in text
