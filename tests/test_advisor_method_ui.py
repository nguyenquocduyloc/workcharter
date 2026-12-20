"""The advisor method UI: the model banner, the closing reminder, the open-question form, delegated research, the second-opinion fan-out and the honest description.

Reads the template and decision records directly; generates nothing. See ADR 0056.
"""
import re
from pathlib import Path

from _text_oracles import assert_affirmative_match

ROOT = Path(__file__).resolve().parents[1]
ADVISOR = ROOT / "template/agents/skills/advisor-partner"
SKILL = ADVISOR / "SKILL.md"
MODES = ADVISOR / "references/modes.md"
MODELS = ADVISOR / "references/models.md"
SPAWNING = ADVISOR / "references/spawning.md"
SECOND = ROOT / "template/agents/skills/second-opinion/SKILL.md"
RESEARCH = ROOT / "template/agents/skills/research-question/SKILL.md"
EVAL = ROOT / "template/agents/evals/tasks/shared-research.md"
ADR = ROOT / "docs/decisions/0056-advisor-method.md"
OLD_ADR = ROOT / "docs/decisions/superseded/0052-advisor-method.md"
INDEX = ROOT / "docs/decisions/README.md"
README = ROOT / "README.md"
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")
BANNER_START = "This is advisor-partner"
REMINDER_START = "Please check your own ideas"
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


def quoted(path: Path, start: str) -> str:
    """The shipped quotation that begins with `start`, taken from the file itself."""
    text = flat(path)
    assert start in text, f"{path.name} carries {start!r}"
    begin = text.index(start)
    return text[begin:text.index('"', begin)]


def first_menu_paragraph() -> str:
    """The first Menu paragraph, complete: through the blank line that ends it."""
    lines = read(SKILL).splitlines()
    heading = next(i for i, line in enumerate(lines) if line.startswith("## Menu"))
    start = next(i for i in range(heading + 1, len(lines)) if lines[i].strip())
    end = next((i for i in range(start, len(lines)) if not lines[i].strip()), len(lines))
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
    has(SKILL, r"Start every session with the plain model banner and check: \[models\]\(references/models\.md\)")
    has(SKILL, r"Banner first, then state mode and intensity or ask if unclear\.")
    models = flat(MODELS)
    has(models, r"At session start, open your first message with the plain banner, translated into the user's language, "
                r"with no glyph or decoration: \"This is advisor-partner, built for high-tier models\. "
                r"Please check your model before continuing\.\"")
    has(models, r"Please check your model before continuing\.\" Name your model from your context and compare it with "
                r"the model mapping; if it is not in the mapping, add one short warning to the banner")
    assert not EMOJI.search(quoted(MODELS, BANNER_START))
    assert "small subagent" not in models and "compare it with the model mapping" in models
    assert ("look up its tier" not in models and "release date" not in models
            and "Name your model from your context" in models)


def test_the_banner_and_check_fit_the_token_budget():
    # CB-05: added minus removed words in the complete Menu paragraph and the complete first "Using it" bullet.
    menu = first_menu_paragraph()
    bullet = first_using_it_bullet()
    added = len(menu.split()) + len(bullet.split()) - BASE_SKILL_LINE_WORDS - BASE_FIRST_BULLET_WORDS
    assert "plain model banner" in menu and "plain banner" in bullet and added * 1.35 <= 30, (
        f"{added} words added ({added * 1.35:.1f} tokens): ship the banner only"
    )


def test_every_recommendation_message_ends_with_the_plain_reminder():
    has(SKILL, r"End every message that carries a recommendation with the plain reminder in "
               r"\[modes\]\(references/modes\.md\) \(\"Before you recommend\"\); "
               r"a progress-only message carries none\.")
    has(section(MODES, "Before you recommend"),
        r"End every message that carries a recommendation — a decision question with `✅`, the Advise conclusion, "
        r"Confirm, or a Critique recommendation — with this plain reminder, translated into the user's language, "
        r"with no glyph: \"Please check your own ideas and decisions before you accept the advisor's "
        r"recommendations blindly\.\" A progress-only message carries none\.")
    assert not EMOJI.search(quoted(MODES, REMINDER_START))


def test_open_outcome_questions_use_the_star_form_without_a_topic_letter():
    rounds = section(MODES, "Questions and rounds")
    has(rounds, r"the advisor's two open outcome questions use the protocol's `⭐` open-question form")
    has(rounds, r"\*\*Open\*\* \(the advisor only, not a third kind for every role\).*"
                r"two fixed questions about the outcome.*no readings and no recommendation, in the protocol's `⭐` form:.*"
                r"reserved ids `O1` \(purpose\) and `O2` \(picture\), a short label in the user's language after the id, "
                r"not bold, and a `---` line before them; record the user's answers verbatim, and the user answers `O1: <text>`")
    has(rounds, r"in Explain, `O1` then `O2`, before the Explain phase")
    has(rounds, r"Every mode asks both, Explain included\. Topic letters never use `O`\.")


def test_research_is_delegated_only_when_broad_and_returns_evidence_rows():
    grounding = flat(section(MODES, "Before you recommend"))
    has(grounding, r"When the research is broad — at least 3 independent research questions, at least 5 primary documents "
                   r"to compare, or a location you do not know and must discover iteratively — delegate it to a research "
                   r"subagent; otherwise research directly")
    has(grounding, r"A research subagent follows the research method, whatever its harness: with the `research-question` "
                   r"skill when it is installed, otherwise the same method")
    has(grounding, r"evidence rows: claim \| short verbatim quote \| path:line or URL \+ date \+ version \| gaps")
    has(grounding, r"Reread the evidence that decides the recommendation before you recommend")
    has(grounding, r"A research subagent is allowed in Brief mode; Brief's no-spawn rule is about builders")
    has(grounding, r"With no tool to spawn a subagent, research directly and say so")
    modes_text = flat(MODES)
    assert "researcher" not in modes_text and "research subagent" in modes_text, "no removed role name under template/"
    assert "at most five lines" not in modes_text and "evidence rows" in modes_text
    assert "no builder spawning" in flat(SKILL), "Brief's no-spawn rule names builders"
    assert "Spawn no builder" in flat(MODES), "the Brief phase spawns no builder"


def test_research_replies_carry_evidence_rows_not_a_five_line_cap():
    research = flat(RESEARCH)
    assert "five lines" not in research
    has(research, r"A subagent replies to its caller with the path of `research\.md` when it wrote one, the answer in "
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
    assert (read(MODES).count("five lines") == 1 and "about five lines" in read(MODES)
            and "one evidence row per claim" in research)


def test_second_opinions_fan_out_one_session_per_group_per_model():
    second = flat(SECOND)
    has(second, r"The main advisor may run several second-opinion sessions at once, one per group of close or dependent "
                r"questions and per model")
    has(second, r"Answer only your group's question; phase 2 resumes this same session with only your group's options")
    spawning = flat(SPAWNING)
    has(spawning, r"When the user asks, or before a recommendation on a one-way or costly decision, spawn a fresh "
                  r"session per group of close or dependent questions and per model, all in parallel, each running "
                  r"`second-opinion`")
    has(spawning, r"There is no cap on groups or sessions, and the user is not asked")
    has(spawning, r"Phase 2: resume each same session with only that group's options and any candidates the user named "
                  r"for it")
    has(spawning, r"Report the session count")
    has(section(MODES, "Before you recommend"),
        r"Before a recommendation on a one-way or costly decision, fan out second opinions by question group and model")


def test_the_skill_is_described_honestly():
    skill = flat(SKILL)
    has(skill, r"The skill helps the user clarify intent, split it into small pieces and brainstorm\. "
               r"The user decides goal-level and owner-filter choices; the choices the advisor decides itself are listed "
               r"for the user to veto\. The advisor can be wrong\.")
    assert "never decides" not in skill.lower() and "The user decides goal-level" in skill
    assert "proven by research" not in skill.lower() and "The advisor can be wrong." in skill
    readme = flat(README)
    assert "workcharter manages the workflow between you and your agents." in readme
    assert "It is built from modules and components, so agents load only what is relevant." in readme
    assert "workflow manager" not in readme.lower() and "workcharter manages the workflow" in readme
    assert ("The advisor is built for strong models and warns when it runs on a weaker one." in readme
            and "Below `high`, the advisor says so plainly" in flat(ADR))
    assert "proven by research" not in readme.lower() and "It is built from modules and components" in readme


def test_the_model_warning_stays_and_no_removed_lookup_is_described():
    readme = flat(README)
    adr = flat(ADR)
    assert ("The advisor is built for strong models and warns when it runs on a weaker one." in readme
            and "Below `high`, the advisor says so plainly" in adr)
    assert "There is no tier or release-date lookup." in adr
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
    assert "[0056](0056-advisor-method.md)" in current
    assert "| [0052](superseded/0052-advisor-method.md) | Advisor method | [0056](0056-advisor-method.md) |" in index
    assert [path.name for path in sorted((ROOT / "docs/decisions").glob("*-advisor-method.md"))] == [
        "0056-advisor-method.md"
    ]
    for path in sorted((ROOT / "docs").rglob("*.md")):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(("docs/decisions/superseded/", "docs/maintainers/release-notes/")):
            continue
        text = read(path)
        for match in re.finditer(r"\]\(([^)]*0052-advisor-method\.md)\)", text):
            assert "superseded/0052-advisor-method.md" in match.group(1), (rel, match.group(1))
        assert "docs/decisions/0052-advisor-method.md" not in text, rel
