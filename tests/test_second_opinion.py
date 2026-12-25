"""The `second-opinion` skill, its copied Evaluation Lens, and the removal of delegated mode.

Reads the template and the root decision records directly; generates nothing. The helpers follow
`tests/test_advisor_plan.py`. See ADR 0056 for the current second-opinion method.
"""
import re
from pathlib import Path

from _text_oracles import markdown_clauses, markdown_section
from _wave_one_clauses import BUNDLE_CLAUSES

ROOT = Path(__file__).resolve().parents[1]
SKILL = "template/agents/skills/second-opinion/"
ADVISOR = "template/agents/skills/advisor-partner/"
MODES = ADVISOR + "references/modes.md"
LENS = SKILL + "references/lens.md"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def flat(text):
    return " ".join(text.split())


def has(text, pattern):
    assert re.search(pattern, flat(text), re.I), pattern


def lens_section():
    """The maintained shared Evaluation Lens used by both advisors."""
    return read("template/agents/components/advisor-evaluation.md")


def test_the_skill_has_the_right_front_matter_and_a_short_body():
    assert (ROOT / SKILL / "SKILL.md").is_file()
    text = read(SKILL + "SKILL.md")
    front = text.split("---", 2)[1]
    assert re.search(r"^name: second-opinion$", front, re.M)
    assert re.search(r"^description: .*second, independent opinion.*fresh session.*"
                     r"decision the main advisor is weighing", front, re.M)
    assert "invocation" not in front, "the main advisor starts it, so it is not user-invoked"
    assert "metadata:" not in front
    body = text.split("---", 2)[2]
    lines = body.strip().splitlines()
    assert 20 <= len(lines) <= 40, f"{len(lines)} body lines; stay near 30 and under the checker's 40"
    assert not re.search(r"https?://|www\.", text), "a portable skill names outside sources in backticks"


OPINION_SECTIONS = {
    'Phase 1: answer blind': (
        (
            'If options were disclosed before your blind answer in a delegated session, stop and ask '
            'the advisor to start a fresh session with only the open question and neutral facts. '
            'Reveal options only after the fresh session gives a blind answer. For a direct request '
            'that already disclosed options, label the advice as informed and proceed to phase 2.'
        ),
    ),
    'Phase 2: judge the options': (
        (
            'The requester resumes this same session and reveals the options for your group, '
            'including any candidates the user named. Ground each option as in phase 1. Give a '
            'verdict per option, with "do nothing" as the baseline, through the Evaluation Lens; '
            'state the commitment each makes for 6 to 12 months and what reversing it costs. Verify a '
            'fact that decides a verdict yourself when you can. Compare the options with your blind '
            'answer when there is one and say whether seeing them changed your view and why.'
        ),
    ),
    'Grounding': (
        (
            'For every question and option, first search available project records for prior attempts '
            'and decisions. Ground your judgment in what you find. If project evidence is missing, '
            'state the gap and qualify your answer. Check current primary sources for outside claims.'
        ),
    ),
    'Diverge (on request)': (
        (
            'When the requester asks for N ideas (default 6, at most 10), generate about 30 widely '
            'first and do not return them all. Remove near-duplicates and return at most N, each '
            'judged through the Lens. Mark at least 2 as `unconventional` (all, if N is below 2). '
            'Never pad to reach N.'
        ),
    ),
    'Return format': (
        (
            '- Phase 1: your own answer, the reasons, through the Evaluation Lens, the confidence '
            '(`high`, `medium` or `low`) and what would settle it.'
        ),
        (
            '- Phase 2: a verdict per option, with the reasons, through the Evaluation Lens, and the '
            'confidence (`high`, `medium` or `low`) and what would settle it. `✅` marks a recommended '
            'option, the others stay unmarked; a "do not do this" verdict reads `❌ Advise against: '
            '<verdict>`, never an option line.'
        ),
        (
            '- If you gave a blind answer, whether seeing the options changed your view, and why.'
        ),
        (
            '- Anything the requester missed: a risk, a cheaper option, a fact, a conflict with an '
            'accepted decision.'
        ),
        (
            '- If a fact only the user knows is missing, give advice for each branch. If the main '
            'advisor started you, return the question to it. It asks the user only when the branches '
            'lead to different recommendations. In direct use, ask the user only when the branches '
            'lead to different recommendations.'
        ),
    ),
    'Limits': (
        (
            'Ask the requester to clarify an unclear question or option. In a delegated session, send '
            'questions and answers only to the main advisor. Never decide, build, merge or edit '
            'files. Never expose a secret or private personal data in returned evidence.'
        ),
    ),
}


def test_second_opinion_pins_grounding_independence_and_return_rules():
    text = read(SKILL + "SKILL.md")
    assert re.findall(r"^## (.+)$", text, re.M) == list(OPINION_SECTIONS)
    _, phase_one = BUNDLE_CLAUSES["second-opinion/SKILL.md"]
    for title, clauses in OPINION_SECTIONS.items():
        if title == "Phase 1: answer blind":
            clauses = (phase_one, *clauses)
        assert markdown_clauses(markdown_section(text, title)) == clauses, title
    assert not re.search(r"verdict per option: `✅` recommended, `❌` advise against", flat(text)), (
        "the old verdict wording conflicts with the closed marker list"
    )
    has(read(ADVISOR + "references/spawning.md"),
        r"relevant excerpt of the advisor plan \(never a secret or private data\)")


def test_the_skill_links_only_inside_its_own_folder():
    skill = ROOT / SKILL
    links = []
    for md in sorted(skill.rglob("*.md")):
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", md.read_text(encoding="utf-8")):
            links.append(target)
            path = target.split("#", 1)[0]
            assert path and not re.match(r"^(?:https?:|mailto:)", path, re.I), target
            resolved = (md.parent / path).resolve()
            assert resolved.is_relative_to(skill.resolve()) and resolved.exists(), target
    assert links, "the skill must point at the copied Lens"


def test_the_lens_copy_is_byte_identical_to_the_modes_section():
    expected = lens_section().encode("utf-8")
    actual = (ROOT / LENS).read_bytes()
    assert actual == expected, "the copy drifted; regenerate it from modes.md"
    assert b"## Evaluation Lens" in actual and b"Worth & Horizon" in actual
    assert b"## Definition of Done" not in actual
    assert len(actual) > 500, "the extraction must not be an empty section"


def test_delegated_mode_and_the_sub_advisor_are_gone_from_the_shipped_agents():
    pattern = re.compile(r"\bsub-advisor\b|delegated mode", re.I)
    assert pattern.search("a sub-advisor follows delegated mode"), "the absence scan must see the old wording"
    hits = []
    for path in sorted((ROOT / "template/agents").rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if pattern.search(line):
                hits.append(f"{path.relative_to(ROOT).as_posix()}:{number}: {line.strip()[:100]}")
    assert not hits, "\n".join(hits)


def test_the_advisor_skill_and_spawning_reference_drop_delegation():
    skill = read(ADVISOR + "SKILL.md")
    assert "sub-advisor" not in skill and "delegated mode" not in skill
    spawning = read(ADVISOR + "references/spawning.md")
    assert "## Delegated mode" not in spawning and "sub-advisor" not in spawning
    assert "Only advisor-partner and [an advisor for one topic](topic-advisor-role.md) may spawn an orchestrator." in spawning
    assert "## Second opinion" in spawning
    has(spawning, r"Start one fresh session per group per model, in parallel")
    has(spawning, r"Phase 1 gives each session its group's open question, neutral facts and relevant excerpt of the advisor plan")
    has(spawning, r"with no candidates, concerns or leanings")
    has(spawning, r"Phase 2 resumes the same session with the options and asks for a verdict per option and what changed from phase 1")
    has(spawning, r"On request, ask it to diverge with up to ten ideas, default six, and at least two unconventional ideas")
    has(spawning, r"advice you weigh, not a decision")
    has(spawning, r"Weigh shared objections, and leave matters of taste to the user")


def test_both_model_tables_put_the_advisor_and_second_opinion_at_high():
    project = read("template/agents/models.md")
    advisor = next(line for line in project.splitlines() if line.startswith("| advisor-partner |"))
    has(advisor, r"strongest generally available model.*at least high")
    row = next(line for line in project.splitlines() if line.startswith("| second-opinion |"))
    has(row, r"at least high.*fresh session that runs the second-opinion skill")
    orchestrator = next(line for line in project.splitlines() if line.startswith("| orchestrator |"))
    has(orchestrator, r"at least medium-high")
    reference = read(ADVISOR + "references/models.md")
    assert "| advisor-partner, second-opinion | high |" in reference
    assert "| orchestrator | medium-high |" in reference
    assert "| advisor-associate | At least medium-high |" in project
    assert "| advisor, orchestrator, second-opinion | medium-high |" not in reference
    assert "sub-advisor" not in project + reference


def test_the_advisor_charter_lists_the_skill_and_stops_without_a_parent():
    charter = read("template/agents/roles/advisor/ROLE.md")
    listed = re.search(r"^skills: \[(.*)\]$", charter, re.M)
    assert listed, "the advisor charter has no skills list"
    names = [name.strip() for name in listed.group(1).split(",")]
    assert "second-opinion" in names
    escalate = next(line for line in charter.splitlines() if line.startswith("escalate_when:"))
    assert "sub-advisor" not in escalate and "parent" not in escalate


def test_adr_0030_records_the_decision_and_is_indexed():
    adrs = sorted((ROOT / "docs/decisions/superseded").glob("0030-*.md"))
    assert len(adrs) == 1, adrs
    text = adrs[0].read_text(encoding="utf-8")
    front = text.split("---", 2)[1]
    for key in ("title", "type: decision", "status: superseded", 'superseded_by: ["0037"]', "summary",
                "date: 2026-12-07", "decision_makers: human", "supersedes: []", "replaces: []"):
        assert key in front, key
    for heading in ("Context and problem statement", "Decision drivers", "Considered options", "Decision outcome",
                    "Consequences", "More information"):
        assert re.search(rf"^#+ {heading}", text, re.M), heading
    has(text, r"`second-opinion` skill")
    has(text, r"delegated mode.*remove|remove.*delegated mode")
    has(text, r"different vendor.*same vendor and a different model.*report")
    has(text, r"byte.*identical|byte-identical")
    index = read("docs/decisions/README.md")
    row = next(line for line in index.splitlines() if line.startswith("| [0030]"))
    title = re.search(r"^title: (.*)$", front, re.M).group(1)
    assert row.startswith(f"| [0030](superseded/{adrs[0].name}) | {title} |"), row
    assert "[0075](0075-advisor-method.md)" in row, "the superseded table names the record that holds the decision"
