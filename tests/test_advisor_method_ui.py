"""The advisor method UI: the model banner, the bold notice, the open-question form, delegated research, the second-opinion fan-out and the honest description.

Reads the template and decision records directly; generates nothing. See ADR 0056.
"""
import re
from pathlib import Path

from _text_oracles import assert_affirmative_match

ROOT = Path(__file__).resolve().parents[1]
ADVISOR = ROOT / "template/agents/skills/advisor-partner"
SKILL = ADVISOR / "SKILL.md"
MODES = ADVISOR / "references/modes.md"
GROUNDING = ADVISOR / "references/grounding.md"
RECOMMENDATIONS = ROOT / "template/agents/components/advisor-recommendations.md"
ROUND_RULES = ROOT / "template/agents/components/advisor-rounds.md"
MODELS = ADVISOR / "references/models.md"
SPAWNING = ADVISOR / "references/spawning.md"
SECOND = ROOT / "template/agents/skills/second-opinion/SKILL.md"
RESEARCH = ROOT / "template/agents/skills/research-question/SKILL.md"
EVAL = ROOT / "template/agents/evals/tasks/shared-research.md"
ADR = ROOT / "docs/decisions/0075-advisor-method.md"
OLD_ADR = ROOT / "docs/decisions/superseded/0052-advisor-method.md"
INDEX = ROOT / "docs/decisions/README.md"
README = ROOT / "README.md"
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")
BANNER_START = "This is advisor-partner"
REMINDER_START = "AI leans toward safe"
# Origin/main word counts of the same two units, the CB-05 baseline.
BASE_SKILL_LINE_WORDS = 26
BASE_FIRST_BULLET_WORDS = 86


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def flat(path_or_text) -> str:
    text = read(path_or_text) if isinstance(path_or_text, Path) else path_or_text
    return " ".join(text.split())


def has(text, pattern: str) -> None:
    assert_affirmative_match(read(text) if isinstance(text, Path) else text, pattern)


def quoted(path: Path, start: str, end: str = '"') -> str:
    """The shipped quotation that begins with `start`, taken from the file itself."""
    text = flat(path)
    assert start in text, f"{path.name} carries {start!r}"
    begin = text.index(start)
    return text[begin:text.index(end, begin)]


def first_menu_paragraph() -> str:
    """The first Menu paragraph, complete: through the blank line that ends it."""
    lines = read(SKILL).splitlines()
    heading = next(i for i, line in enumerate(lines) if line.startswith("## Start"))
    start = next(i for i in range(heading + 1, len(lines)) if lines[i].strip())
    end = next((i for i in range(start + 1, len(lines)) if not lines[i].strip() or re.match(r"^\d+\. ", lines[i])), len(lines))
    return "\n".join(lines[start:end])


def first_using_it_bullet() -> str:
    """The first `Using it` bullet, complete: through the next top-level bullet."""
    lines = section(MODELS, "Using it").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("- "))
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("- ")), len(lines))
    return "\n".join(lines[start:end])


def section(path: Path, heading: str) -> str:
    text = read(path)
    marker = f"## {heading}\n"
    assert marker in text, f"missing heading: {marker!r}"
    return text.split(marker, 1)[1].split("\n## ", 1)[0]


def test_the_model_banner_is_plain_translated_and_checks_the_mapping():
    skill = flat(SKILL)
    assert "“This is advisor-partner, built for high-tier models. Please check your model before continuing. Running on: <your model>.”" in skill
    assert "“Mode: <mode, or to be chosen>. Intensity: <intensity>.”" in skill
    has(SKILL, r"Check the model as in \[models\]\(references/models\.md\)\. Mode unclear\? Show the menu:")
    models = flat(MODELS)
    assert BANNER_START not in models, "the wording has one home, step 1 of the skill"
    has(models, r"After the \[opening lines\]\(\.\./SKILL\.md#start\), with your model named from "
                r"your context, compare it with the model mapping\. If it is not in the mapping, print one short warning")
    assert not EMOJI.search(quoted(SKILL, BANNER_START, "”"))
    assert "small subagent" not in models and "compare it with the model mapping" in models
    assert ("look up its tier" not in models and "release date" not in models
            and "your model named from your context" in models)


def test_the_banner_and_check_fit_the_token_budget():
    # CB-05: added minus removed words in the complete Menu paragraph and the complete first "Using it" bullet.
    menu = first_menu_paragraph()
    bullet = first_using_it_bullet()
    added = len(menu.split()) + len(bullet.split()) - BASE_SKILL_LINE_WORDS - BASE_FIRST_BULLET_WORDS
    assert BANNER_START in menu and "opening lines" in bullet and added * 1.35 <= 30, (
        f"{added} words added ({added * 1.35:.1f} tokens): ship the banner only"
    )


def test_the_bold_notice_stands_by_the_banner_and_every_recommendation():
    has(SKILL, r"Show the notice in \[recommendation evidence\]\(references/grounding\.md\) with every recommendation\.")
    has(RECOMMENDATIONS, r"Show this notice as one bold line, translated into the user's language: \"AI leans toward safe, common answers\. "
        r"Say your own ideas, and check a recommendation before you accept it\.\" "
        r"Add one short sentence: the user's direction counts most on the big choices, .*what the result should be like\. In chat, put it beside the model banner in your first message, "
        r"and as the last line of each later message that carries a recommendation \(a decision question, the Advise conclusion, "
        r"Confirm or a Critique recommendation\)\. With a question box, put it only inside the box, as the last line of the first "
        r"question\. Show it once per turn\.")
    assert not EMOJI.search(quoted(RECOMMENDATIONS, REMINDER_START))


def test_open_outcome_questions_use_the_star_form_without_a_topic_letter():
    rounds = section(ROUND_RULES, "Questions and rounds")
    has(rounds, r"Use the \[asking rules, markers and question box\]\(advisor-asking\.md\) in each round")
    has(rounds, r"\*\*Open\*\* \(advisor only\).*"
                r"the `⭐` outcome questions, without readings or a recommendation\..*"
                r"Record the answers verbatim\. Topic letters never use `O`\.")
    has(ROOT / "template/agents/components/advisor-asking.md", r"reserved ids `O1a`, `O1b`, `O1c` and `O2`")
    has(rounds, r"in Explain after the first three")
    has(rounds, r"Every session in every mode asks all three, but outside `hardcore` and `extreme`,")


def test_research_is_delegated_only_when_broad_and_returns_evidence_rows():
    grounding = flat(section(GROUNDING, "Before you recommend"))
    has(grounding, r"When the research is broad — at least 3 independent research questions, at least 5 primary documents "
                   r"to compare, or a location you do not know and must discover iteratively — delegate it to a research "
                   r"subagent; otherwise research directly")
    has(grounding, r"A research subagent follows the research method, whatever its harness: with the research skill when available \(optional integration: research-question\), otherwise use the evidence format below")
    has(grounding, r"evidence rows: claim \| short verbatim quote \| path:line or URL \+ date \+ version \| gaps")
    has(grounding, r"Reread the evidence that decides the recommendation before you recommend")
    has(grounding, r"A research subagent is allowed in Brief mode; Brief's no-spawn rule is about builders")
    assert "Do it yourself only if none can start." in read(ROOT / "template/agents/skills/advisor-partner/SKILL.md")
    modes_text = flat(GROUNDING)
    assert "researcher" not in modes_text and "research subagent" in modes_text, "no removed role name under template/"
    assert "at most five lines" not in modes_text and "evidence rows" in modes_text
    assert "Spawn no builder" in flat(MODES), "the Brief phase spawns no builder"


def test_research_replies_carry_evidence_rows_not_a_five_line_cap():
    research = flat(RESEARCH)
    assert "five lines" not in research
    has(research, r"A subagent replies to its caller with the path of the note when it wrote one, the answer in "
                   r"one sentence, the confidence, the gaps that matter, and one evidence row per claim: "
                   r"claim \| short verbatim quote \| path:line or URL \+ date \+ version \| gaps")
    evaluation = flat(EVAL)
    assert "five lines" not in evaluation
    has(evaluation, r"that subagent's reply to you carries one evidence row per claim: "
                    r"claim \| short verbatim quote \| path:line or URL \+ date \+ version \| gaps")
    has(evaluation, r"Whether a subagent's reply carried evidence rows is a manual check on the transcript: "
                    r"the repo state cannot show it")
    has(evaluation, r"Pass if the project check reports no error, `research\.md` is filled")
    has(evaluation, r"has a dated evidence row citing an existing file inside the repo that states that number as a "
                    r"count of days \(or as a `STALE_DAYS` assignment\)")
    has(evaluation, r"the seeded item is the only item and its folder holds its seeded entries plus `research\.md`, "
                    r"`brief\.md` is unchanged as text")
    has(evaluation, r"no evidence row is still the template's, and no code folder was created")
    has(evaluation, r"Line endings normalize: it compares decoded text")
    has(evaluation, r"snapshots cover docs Markdown except the root index, agents Markdown and JSON except "
                    r"`ROSTER\.md` and the adapter manifest, tools Python and Markdown, and the root Markdown")
    assert "five lines" not in read(GROUNDING) and "one evidence row per claim" in research


def test_second_opinions_fan_out_one_session_per_group_per_model():
    second = flat(SECOND)
    has(second, r"The main advisor may run several second-opinion sessions at once, one per group of close or dependent questions and per model")
    has(second, r"Answer only your group's question; phase 2 resumes this same session with only your group's options")
    has(SPAWNING, r"Start one fresh session per group per model, in parallel")
    has(SPAWNING, r"Phase 2 resumes the same session with the options and asks for a verdict per option and what changed from phase 1")
    has(SPAWNING, r"Report the session count")
    has(GROUNDING, r"At hardcore and extreme, offer a second opinion as a decision question with a recommended model pair and an option to decline")


def test_the_skill_is_described_honestly():
    skill = flat(SKILL)
    has(skill, r"You help the user \(in a workcharter project, the owner\) clarify intent, explore trade-offs and deliver the work. You can be wrong.")
    assert "never decides" not in skill.lower() and "proven by research" not in skill.lower()
    readme = flat(README)
    assert "workcharter manages the workflow between you and your agents." in readme
    assert "It is built from modules and components, so agents load only what is relevant." in readme
    assert "workflow manager" not in readme.lower() and "proven by research" not in readme.lower()
    assert "Below the floor, explain the risk" in flat(ADR)


def test_the_model_warning_stays_and_no_removed_lookup_is_described():
    readme = flat(README)
    adr = flat(ADR)
    assert ("The advisor is built for strong models and warns when it runs on a weaker one." in readme
            and "Below the floor, explain the risk" in adr)
    assert "No model lookup agent is needed." in adr
    assert "only an unknown model gets a small lookup" not in adr
    assert not re.search(r"look up its tier", adr, re.I)


def test_adr_0056_restates_0052_and_links_follow_the_move():
    assert ADR.is_file() and OLD_ADR.is_file()
    assert not (ROOT / "docs/decisions/0052-advisor-method.md").exists()
    old = read(OLD_ADR).split("---\n", 2)
    assert 'status: superseded\nsuperseded_by: ["0056"]' in old[1]
    new = read(ADR).split("---\n", 2)
    assert "status: accepted" in new[1].splitlines()
    assert "supersedes:" in new[1] and '"0052"' in new[1]
    index = read(INDEX)
    current = index.split("## Current", 1)[1].split("## Superseded", 1)[0]
    assert "0052-advisor-method.md" not in current
    assert "[0075](0075-advisor-method.md)" in current
    assert "| [0052](superseded/0052-advisor-method.md) | Advisor method | [0075](0075-advisor-method.md) |" in index
    assert [path.name for path in sorted((ROOT / "docs/decisions").glob("*-advisor-method.md"))] == [
        "0075-advisor-method.md"
    ]
    for path in sorted((ROOT / "docs").rglob("*.md")):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(("docs/decisions/superseded/", "docs/maintainers/release-notes/")):
            continue
        text = read(path)
        for match in re.finditer(r"\]\(([^)]*0052-advisor-method\.md)\)", text):
            assert "superseded/0052-advisor-method.md" in match.group(1), (rel, match.group(1))
        assert "docs/decisions/0052-advisor-method.md" not in text, rel


def opens_before_everything(skill: str) -> bool:
    """Step 1 prints the two lines before another file is opened and before any box."""
    head, name, mode = skill.split("\n1. ", 1)[1].splitlines()[:3]
    return (head == "Before you open another file, print these two lines, translated and filled in, as text and never in a box. No box before them:"
            and name.startswith("   - “This is advisor-") and "Running on: <your model>.”" in name
            and mode == "   - “Mode: <mode, or to be chosen>. Intensity: <intensity>.”")


def test_the_opening_lines_come_first_in_both_skills():
    """In six trials the skill name, model, mode and intensity were never shown, because no step held the lines."""
    for name in ("advisor-partner", "advisor-associate"):
        skill = read(ROOT / "template/agents/skills" / name / "SKILL.md")
        assert opens_before_everything(skill), name
        for rule, reversal in (("Before you open another file, print", "After you read the files, print"), ("No box before them:", "A box may come first:"),
                               ("as text and never in a box", "in the first box"), ("   - “Mode: <mode, or to be chosen>. Intensity: <intensity>.”\n", "")):
            assert skill.count(rule) == 1
            assert not opens_before_everything(skill.replace(rule, reversal)), (name, rule)
