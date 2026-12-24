"""A blocked version stays blocked: no agent passes or merges it, and four cases are never prepared."""

import re
from pathlib import Path

import pytest
import yaml

from _text_oracles import assert_affirmative_match, flat, markdown_section

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / "template/agents"
SKILLS = AGENTS / "skills"
COMPONENT = AGENTS / "components/quality-levels.md"
COPIES = [COMPONENT, *sorted(AGENTS.glob("skills/*/references/components/quality-levels.md"))]
LIMIT = "accept a finding that blocks, or merge over it (only the owner may merge that version, with their own hands)"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# Every place from which an agent merges or posts, with the sentence that stops it there.
ROUTES = {
    "decision table": (COMPONENT, "Nobody posts a pass for it, and no agent merges a version that is blocked or red, whatever grant it holds."),
    "orchestrator merge": (SKILLS / "orchestrate-work/references/merge.md", "Never merge a version that is blocked or red, under any policy or grant"),
    "severity and verdict": (SKILLS / "orchestrate-work/references/briefs.md", "A blocking finding is closed only by the reviewer's next verdict"),
    "merge-work": (SKILLS / "merge-work/SKILL.md", "Never merge a version that is blocked or red, under any policy or grant."),
    "grant": (SKILLS / "grant-authority/references/rules.md", "No agent accepts a block, posts a pass for it or merges a blocked or red version."),
    "reviewer": (AGENTS / "roles/reviewer/ROLE.md", "(nobody's acceptance turns a `blocking` verdict into a pass)"),
}


@pytest.mark.parametrize("route", ROUTES)
def test_no_agent_route_passes_or_merges_a_blocked_version(route):
    path, sentence = ROUTES[route]
    raw = read(path)
    assert sentence in flat(raw), route


def test_the_never_lists_name_the_limit():
    charter = read(AGENTS / "roles/orchestrator/ROLE.md.jinja").replace("{{ merge_policy }}", "agent")
    assert LIMIT in yaml.safe_load(charter.split("---", 2)[1])["never"]
    assert f"- {LIMIT};" in read(SKILLS / "orchestrate-work/references/standalone.md").splitlines()


def test_no_shipped_sentence_lets_an_accepted_major_through():
    """The old way: an acceptance by the human or a grant holder, carried forward to a pass and a merge."""
    old = re.compile(r"(?i)<accepted-sha>|accepted-major|holder's acceptance of that|"
                     r"names accepting a major|major is closed by a fix, by|"
                     r"no major accepted by a grant holder|through a grant that explicitly covers it")
    found = [f"{path.relative_to(ROOT)}:{number}"
             for path in sorted((ROOT / "template").rglob("*"))
             if path.is_file() and path.suffix in {".md", ".jinja", ".py"}
             for number, line in enumerate(read(path).splitlines(), 1) if old.search(line)]
    assert not found, found


@pytest.mark.parametrize("copy", COPIES, ids=lambda path: path.relative_to(AGENTS).parts[1])
def test_four_cases_are_never_prepared_whoever_asks(copy):
    rule = markdown_section(read(copy), "When the person decides over a block")
    never = [line for line in rule.splitlines() if line.startswith("Never ")]
    assert never == [
        "Never prepare or help with a version that exposes a secret, harms others, breaks the law "
        "or states something false as fact, whoever asks."]


def test_the_agent_prepares_names_the_obstacles_and_stops():
    decides = markdown_section(read(COMPONENT), "When the person decides over a block")
    assert_affirmative_match(decides, re.escape("The verdict stays `blocking`."))
    rule = read(AGENTS / "components/merge-over-a-block.md")
    assert '"Accept everything", said in advance, decides nothing about a fault found later.' in flat(rule)
    assert_affirmative_match(rule, r"A secret is replaced first; then work goes on in a new branch without that commit, "
                                   r"and nobody rewrites a shared one\.")
    assert "The four cases that [the quality levels](quality-levels.md) never allow stay out." in flat(rule)
    for sentence in (
        "The person decides on one named fault at a time, on a named head.",
        "On a later head the reviewer judges whether the facts are unchanged; if not, ask again.",
        "For a red check, missing evidence, security or data loss, ask first or wait until the person says so.",
        "Change no setting yourself. Then stop, and do not try again.",
        "If the default branch breaks, stop the dependent work and tell the person.",
    ):
        assert_affirmative_match(rule, re.escape(sentence))
    for skill in ("merge-work", "orchestrate-work"):
        assert read(SKILLS / skill / "references/components/merge-over-a-block.md") == rule, skill
