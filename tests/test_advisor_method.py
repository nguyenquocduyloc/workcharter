"""Pins PR4a-2 advisor method changes: ADR 0045, intensity ladder, case-breakdown before Confirm, quality levels, and review-work check.

Reads template, decision, and repo files directly; generates nothing. See ADR 0045.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MODES = ROOT / "template/agents/skills/advisor-partner/references/modes.md"
PLAN = ROOT / "template/agents/skills/advisor-partner/assets/plan.md"
REVIEW_WORK = ROOT / "template/agents/skills/review-work/SKILL.md"
ADR_0045 = ROOT / "docs/decisions/0045-advisor-method.md"
ADR_0037_SUPERSEDED = ROOT / "docs/decisions/superseded/0037-advisor-method.md"
ADR_INDEX = ROOT / "docs/decisions/README.md"

STATUS_TOKENS = ("ask-owner", "coverage gap", "planned", "covered", "excluded")
TOOL_TOKENS = (
    "claude",
    "codex",
    "copilot",
    "cursor",
    "opencode",
    "antigravity",
    "windsurf",
    "gemini",
    "anthropic",
    "openai",
    "sonnet",
    "opus",
    "haiku",
    "gpt-",
    "o1-",
    "o3-",
    "o4-",
)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def confirm_section(modes_text: str) -> str:
    m = re.search(r"^\*\*Confirm\.\*\*(.*?)(?=^\*\*|\n## )", modes_text, re.M | re.S)
    assert m, "Confirm paragraph missing in modes.md"
    return m.group(1)


def quality_section(modes_text: str) -> str:
    m = re.search(r"^## Quality levels\n(.*?)(?=\n## )", modes_text, re.M | re.S)
    assert m, "## Quality levels missing in modes.md"
    return m.group(1)


def test_a2_01_no_builder_wiring_for_case_breakdown():
    """A2-01: case-breakdown stays out of builder role, briefs, light.md, and steps 1..6."""
    assert not (ROOT / "template/agents/roles/builder/light.md").exists()
    for rel in (
        "template/agents/roles/builder/ROLE.md",
        "template/agents/skills/orchestrate-work/assets/builder-brief.md",
        "template/agents/skills/orchestrate-work/assets/reviewer-brief.md",
        "template/agents/skills/orchestrate-work/references/briefs.md",
    ):
        assert "case-breakdown" not in read(ROOT / rel), rel

    def charter_skills(rel: str) -> list[str]:
        m = re.search(r"^skills:\s*\[(.*)\]$", read(ROOT / rel), re.M)
        assert m, rel
        return [s.strip() for s in m.group(1).split(",") if s.strip()]

    assert "case-breakdown" in charter_skills("template/agents/roles/advisor/ROLE.md")
    for role in ("builder/ROLE.md", "reviewer/ROLE.md", "orchestrator/ROLE.md.jinja"):
        assert "case-breakdown" not in charter_skills(f"template/agents/roles/{role}"), role

    # Builder runs review-work steps 1 and 3-6; reviewer check lives after step 6.
    review_text = read(REVIEW_WORK)
    steps_1_to_6 = re.search(r"\n1\..*?\n6\. [^\n]+", review_text, re.S)
    assert steps_1_to_6 and "case-breakdown" not in steps_1_to_6.group(0)


def test_a2_02_a2_03_intensity_ladder_and_case_breakdown_gate():
    """A2-02 & A2-03: offered on high-risk trigger at long, mandatory above long; modes.md never names hardcore or extreme."""
    modes_text = read(MODES)
    confirm = confirm_section(modes_text)
    adr_text = read(ADR_0045)

    assert "mandatory at every intensity above `long`" in confirm
    assert not re.search(r"\boptional\b", modes_text, re.I)
    assert not re.search(r"\bmandatory\b[^.,;\n]*at\s+`?long`?", confirm, re.I)

    # A2-03: modes.md describes normal and long only; must not name hardcore or extreme yet.
    assert "normal" in modes_text and "long" in modes_text
    assert not re.search(r"\b(hardcore|extreme)\b", modes_text, re.I)

    # ADR 0045 records all four intensities and the same rule.
    for intensity in ("`normal`", "`long`", "`hardcore`", "`extreme`"):
        assert intensity in adr_text, intensity
    assert "mandatory at `hardcore` and `extreme`" in adr_text
    assert not re.search(r"\boptional\b", adr_text, re.I)


def test_a2_04_adr_0045_preserves_0037_word_for_word():
    """A2-04: ADR 0045 keeps ADR 0037 sentences word for word outside the listed changes."""
    adr_0045 = read(ADR_0045)
    adr_0037 = read(ADR_0037_SUPERSEDED)

    assert 'supersedes: ["0028", "0029", "0030", "0037"]' in adr_0045
    assert "## What changed and why" in adr_0045

    preserved_sentences = [
        # Context
        "A costly or one-way recommendation benefits from an independent check, which the advisor's own conviction cannot give.",
        # Decision: Rounds (remaining text), Rounds and Confirm, Outcome, Plan, Research, Version, Lens, Second opinion, Vendor, No delegated, Lens copy, Model tiers
        "A round holds at most 3 topics x 6 questions = 18, clarifying questions included; 18 is a ceiling, not a target.",
        "Confirm is the one point where the owner checks that the advisor understood.",
        "They are advisor-only, a third form beside the two kinds of question, and every mode asks them.",
        "Status moves `draft`, `confirmed`, `done`; a `draft` plan is not a grant.",
        "When unsure, research or ask first; uncertainty that cannot be removed is stated with a high, medium or low confidence and what would settle it.",
        "Docs follow the version the code runs against: the pinned version; with a minimum-version constraint, the newest that meets it; for a new dependency, the newest stable.",
        "The Lens has four criteria: Collaboration & Efficiency; Architecture & Cleanliness; Quality & Standards; and Worth & Horizon",
        "Its answer is advice the advisor weighs, not a decision; when several opinions disagree on a pick, their agreement on what to reject weighs more than any pick, and a matter of taste goes to the owner.",
        "A second opinion comes from a model of a different vendor than the main advisor when one is available; otherwise from the same vendor and a different model, and the report says which.",
        "The advisor has no sub-advisor: design decisions stay with the owner and the advisor, and the orchestrator coordinates a batch and escalates.",
        "The second-opinion skill carries a byte-identical copy of the Evaluation Lens section of the advisor's modes reference, because a skill installed alone can link only inside its own folder.",
        "Below `high`, the advisor says so plainly, asks whether to continue and records the answer in the plan; it never stops on its own.",
        # Considered and rejected (original lines)
        "Folding the second opinion into the advisor skill: the advisor would judge its own conclusion.",
        "Requiring a different vendor with no fallback: a one-vendor project would lose the second opinion entirely.",
        # Consequences
        "Adapters that preload the advisor's listed skills also load the second-opinion skill at advisor startup.",
        # Where it runs (original description)
        '(rounds, "Before you recommend", the plan, phases, "Evaluation Lens")',
    ]
    for sentence in preserved_sentences:
        assert sentence in adr_0037, f"Missing from 0037: {sentence}"
        assert sentence in adr_0045, f"Changed unexpectedly in 0045: {sentence}"


def test_a2_05_a2_06_quality_levels_deadline_and_red_lines():
    """A2-05 & A2-06: four quality levels, never waive red lines or gates, asked at every Confirm."""
    modes_text = read(MODES)
    confirm = confirm_section(modes_text)
    quality = quality_section(modes_text)
    plan_text = read(PLAN)
    adr_text = read(ADR_0045)

    for level in ("`prototype`", "`usable`", "`solid`", "`polished`"):
        assert level in quality and level in adr_text, level

    # A2-05: red lines and review/CI gates never waived
    for text in (quality, adr_text):
        assert re.search(
            r"red lines \(security, data loss, the hard rules\) and the review and CI gates are never waived",
            text,
            re.I,
        )
        assert not re.search(r"\b(may|can|are)\s+waived?\b", text, re.I)
    assert "Red lines and the review and CI gates are never waived at any quality level." in plan_text

    # A2-06: quality level and deadline asked at every Confirm and placed in Implementation
    assert "the quality level and the deadline" in confirm
    assert "ask the quality level and the deadline at every Confirm" in confirm
    assert "asked with the deadline at every Confirm" in quality
    assert "asks the quality level and the deadline at every Confirm" in adr_text
    assert re.search(r"## Implementation\n.*Quality:.*deadline:", plan_text, re.S)


def test_a2_07_accepted_defects_fields_and_verbatim_risks_preserved():
    """A2-07: Accepted defects table has all 5 fields; Risks accepted keeps verbatim-words rule."""
    plan_text = read(PLAN)
    modes_text = read(MODES)

    m = re.search(r"^## Accepted defects\n(.*)", plan_text, re.M | re.S)
    assert m, "## Accepted defects missing in plan.md"
    section = m.group(1)
    assert "| What | Severity | Why accepted | Workaround | Paydown |" in section
    for field in ("what it is", "its severity", "why it is accepted", "the workaround", "the paydown"):
        assert field in modes_text

    risks = re.search(r"^## Risks accepted and disagreements\n(.*?)(?=\n## )", plan_text, re.M | re.S)
    assert risks and "Each risk the user accepted, or verdict they overrode, in their words." in risks.group(1)
    assert "| Id | Risk or disagreement | The user's words (verbatim) |" in risks.group(1)


def test_a2_08_reviewer_decides_packs_from_change_first():
    """A2-08: review-work decides applicable packs from the change before reading recorded dispositions."""
    review_text = read(REVIEW_WORK)
    step = re.search(r"^7\. ([^\n]+)$", review_text, re.M)
    assert step, "Step 7 case-breakdown review check missing in review-work/SKILL.md"
    line = step.group(1)
    assert re.search(
        r"first decide from the change which packs apply .*then compare with the recorded dispositions",
        line,
    )
    assert "Check every row marked covered against the source" in line
    assert "each `high` row has both an enforcing rule and an independent check" in line
    assert "A missed pack or a wrongly covered `high` row is a finding ranked by the severity scale" in line


def test_a2_09_no_status_tokens_or_restated_contract_outside_case_breakdown():
    """A2-09: no backticked status tokens or 'blocks Confirm' restatement outside case-breakdown."""
    for path in (MODES, PLAN, REVIEW_WORK):
        text = read(path)
        for token in STATUS_TOKENS:
            assert f"`{token}`" not in text, (path.name, token)
        assert "blocks Confirm" not in text, path.name
        assert "agents/skills/case-breakdown/references/cases.md" in text, path.name


def test_a2_10_no_live_links_to_0037():
    """A2-10: 0037 lives in superseded/ and no live doc/template/test link points to docs/decisions/0037-advisor-method.md."""
    assert not (ROOT / "docs/decisions/0037-advisor-method.md").exists()
    adr37 = read(ADR_0037_SUPERSEDED)
    assert "status: superseded" in adr37 and 'superseded_by: ["0045"]' in adr37

    index = read(ADR_INDEX)
    assert "| Working with the owner | [0045](0045-advisor-method.md) |" in index
    assert "| [0037](superseded/0037-advisor-method.md) | Advisor method | [0045](0045-advisor-method.md) |" in index

    for folder in (ROOT / "docs", ROOT / "template", ROOT / "tests", ROOT / "work/research"):
        for path in sorted(folder.rglob("*")):
            if not path.is_file() or "superseded" in path.parts or path.name == "test_advisor_method.py":
                continue
            if path.suffix in {".md", ".py", ".jinja", ".yml", ".yaml"}:
                assert "docs/decisions/0037-advisor-method.md" not in read(path), path


def test_a2_11_a2_12_no_non_english_quotes_or_vendor_names():
    """A2-11 & A2-12: no non-Latin script or verbatim owner quotes in ADR/template; no vendor/model tokens under template."""
    for path in (ADR_0045, MODES, PLAN, REVIEW_WORK):
        text = read(path)
        assert not re.search(r"[\u3040-\u30ff\u4e00-\u9fff\u0400-\u04ff\u0600-\u06ff]", text), path.name
        assert not re.search(r'owner\s+said\s*["\u201c]', text, re.I), path.name

    for path in (MODES, PLAN, REVIEW_WORK):
        lower = read(path).lower()
        for token in TOOL_TOKENS:
            assert token not in lower, (path.name, token)


def test_a2_13_standalone_fallback_when_case_breakdown_absent():
    """A2-13: modes.md and plan.md state the fallback when case-breakdown is not installed."""
    confirm = confirm_section(read(MODES))
    plan_text = read(PLAN)
    assert re.search(r"run `case-breakdown` when it is installed.*otherwise list the material cases", confirm)
    assert re.search(r"Run `case-breakdown` before Confirm when installed \(otherwise list material cases by hand\)", plan_text)


def test_a2_15_quality_level_skipped_defaults_to_solid():
    """A2-15 (ON9): unanswered quality level at Confirm asks once more, then defaults to solid ('default, not chosen')."""
    modes_text = read(MODES)
    confirm = confirm_section(modes_text)
    adr_text = read(ADR_0045)
    plan_text = read(PLAN)

    assert (
        'If the user does not answer the quality level at Confirm, ask once more; if it is still unanswered, '
        'the level defaults to `solid`, recorded in the plan as "default, not chosen".'
    ) in confirm
    assert not re.search(r"defaults?\s+to\s+`?(prototype|usable|polished)`?", modes_text, re.I)
    assert modes_text.count('"default, not chosen"') == 1

    assert (
        'if the owner does not answer the quality level, the advisor asks once more and, if still unanswered, '
        'the level defaults to `solid`, recorded in the plan as "default, not chosen"'
    ) in adr_text
    assert adr_text.count('"default, not chosen"') == 1
    assert 'solid (or "default, not chosen")' in plan_text


def test_a2_16_no_deadline_recorded_explicitly_without_blocking():
    """A2-16 (ON10): with no deadline, record 'no deadline' explicitly; Confirm is not blocked."""
    modes_text = read(MODES)
    confirm = confirm_section(modes_text)
    adr_text = read(ADR_0045)
    plan_text = read(PLAN)

    assert 'With no deadline, record "no deadline" explicitly in the plan; Confirm is not blocked.' in confirm
    assert not re.search(r"no deadline[^.\n]*\bblocks?\s+Confirm\b", modes_text, re.I)
    assert modes_text.count('"no deadline"') == 1

    assert 'with no deadline, the advisor records "no deadline" explicitly and Confirm is not blocked' in adr_text
    assert adr_text.count('"no deadline"') == 1
    assert 'deadline: <YYYY-MM-DD or "no deadline">' in plan_text
    assert "deadline: <YYYY-MM-DD or none>" not in plan_text


def test_a2_17_case_breakdown_at_long_offered_on_high_risk_trigger():
    """A2-17 (ON11): at long, offer case-breakdown on a high-risk trigger; user may decline and record it."""
    modes_text = read(MODES)
    confirm = confirm_section(modes_text)
    adr_text = read(ADR_0045)
    plan_text = read(PLAN)
    cases_text = read(ROOT / "template/agents/skills/case-breakdown/references/cases.md")

    assert (
        "at `long`, offer it when the change has a `high`-risk trigger in "
        "`agents/skills/case-breakdown/references/cases.md` — the user may decline, and the decline is "
        "recorded in the plan's `## Cases` section; mandatory at every intensity above `long`"
    ) in confirm
    assert len(re.findall(r"`high`-risk trigger", modes_text)) == 1

    assert (
        "at `long`, offered when the change has a `high`-risk trigger in `case-breakdown`'s "
        "`references/cases.md`, where the owner may decline and the decline is recorded in the plan; "
        "mandatory at `hardcore` and `extreme`"
    ) in adr_text
    assert len(re.findall(r"`high`-risk trigger", adr_text)) == 1

    assert (
        "high`: irreversible, security, privacy or secrets, authority, money, legal, safety, "
        "or material third-party harm."
    ) in cases_text
    assert "or record a declined `long` offer" in plan_text
