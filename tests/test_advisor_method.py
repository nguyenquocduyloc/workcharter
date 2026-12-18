"""Pins PR4a-2 advisor method changes: ADR 0046 (restating ADR 0045), intensity ladder, case-breakdown before Confirm, quality levels, and review-work check.

Reads template, decision, and repo files directly; generates nothing. See ADR 0052.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MODES = ROOT / "template/agents/skills/advisor-partner/references/modes.md"
PLAN = ROOT / "template/agents/skills/advisor-partner/assets/plan.md"
REVIEW_WORK = ROOT / "template/agents/skills/review-work/SKILL.md"
ADR_0052 = ROOT / "docs/decisions/0052-advisor-method.md"
ADR_0046 = ROOT / "docs/decisions/superseded/0046-advisor-method.md"
ADR_0045 = ROOT / "docs/decisions/superseded/0045-advisor-method.md"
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
    """A2-01 (settled by ADR 0047): case-breakdown preloads only in advisor; builder/reviewer load selection.md by path."""
    assert not (ROOT / "template/agents/roles/builder/light.md").exists()
    assert "case-breakdown" not in read(ROOT / "template/agents/skills/orchestrate-work/references/briefs.md")
    for rel in (
        "template/agents/roles/builder/ROLE.md",
        "template/agents/skills/orchestrate-work/assets/builder-brief.md",
        "template/agents/skills/orchestrate-work/assets/reviewer-brief.md",
    ):
        assert "agents/skills/case-breakdown/references/selection.md" in read(ROOT / rel), rel

    def charter_skills(rel: str) -> list[str]:
        m = re.search(r"^skills:\s*\[(.*)\]$", read(ROOT / rel), re.M)
        assert m, rel
        return [s.strip() for s in m.group(1).split(",") if s.strip()]

    assert "case-breakdown" in charter_skills("template/agents/roles/advisor/ROLE.md")
    for role in ("builder/ROLE.md", "reviewer/ROLE.md", "orchestrator/ROLE.md.jinja"):
        assert "case-breakdown" not in charter_skills(f"template/agents/roles/{role}"), role

    review_text = read(REVIEW_WORK)
    assert "agents/skills/case-breakdown/references/selection.md" in review_text


def test_a2_02_a2_03_intensity_ladder_and_case_breakdown_gate():
    """A2-02 & A2-03: not required at normal, offered on high-risk trigger at long, mandatory above long; modes.md defines all four intensities."""
    modes_text = read(MODES)
    confirm = confirm_section(modes_text)
    adr_text = read(ADR_0052)

    assert "not required at `normal`" in confirm
    assert "mandatory at every intensity above `long`" in confirm
    assert not re.search(r"\boptional\b", modes_text, re.I)
    assert not re.search(r"\bmandatory\b[^.,;\n]*at\s+`?(?:normal|long)`?", confirm, re.I)

    # A2-03: modes.md defines normal, long, hardcore, and extreme in ## Intensity (and nowhere outside ## Intensity).
    intensity_section = modes_text.split("## Intensity\n", 1)[1].split("\n## ", 1)[0]
    for intensity in ("normal", "long", "hardcore", "extreme"):
        assert re.search(rf"^- \*\*{intensity}\*\*(?: \(grill\))?:", intensity_section, re.M), intensity
    assert (MODES.parent / "extreme.md").is_file()
    modes_outside_intensity = modes_text.replace(intensity_section, "", 1).replace(
        "intensity `long` or above (`long`, `hardcore` or `extreme`), also needs current primary sources from outside",
        "",
        1,
    )
    assert not re.search(r"\bextreme\b", modes_outside_intensity, re.I)

    # ADR 0052 records all four intensities and the same rule.
    for intensity in ("`normal`", "`long`", "`hardcore`", "`extreme`"):
        assert intensity in adr_text, intensity
    assert "not required at `normal`" in adr_text
    assert "mandatory at `hardcore` and `extreme`" in adr_text
    assert not re.search(r"\boptional\b", adr_text, re.I)


def extract_rounds_intensity(adr_text: str) -> str:
    m = re.search(
        r"^- \*\*Rounds\.\*\* .*?(Four intensities set how far rounds go: [^\n]*?(?:until those intensities land\.|\(`extreme` only\)\.))",
        adr_text,
        re.M,
    )
    assert m, "Rounds intensity sentence missing in the ADR"
    return m.group(1)


def test_a2_04_adr_0045_preserves_0037_word_for_word():
    """A2-04: programmatic comparison of ADR 0045 against ADR 0037 allowing only listed changes."""
    adr_0045 = read(ADR_0045)
    adr_0037 = read(ADR_0037_SUPERSEDED)

    parts_45 = adr_0045.split("---\n", 2)
    parts_37 = adr_0037.split("---\n", 2)
    assert len(parts_45) == 3 and parts_45[0] == ""
    assert len(parts_37) == 3 and parts_37[0] == ""

    fm_45, body_45 = parts_45[1], parts_45[2]
    fm_37, body_37 = parts_37[1], parts_37[2]

    # 1. Front matter checks
    assert "title: Advisor method" in fm_45
    assert "type: decision" in fm_45
    assert "status: superseded" in fm_45
    assert 'supersedes: ["0028", "0029", "0030", "0037"]' in fm_45
    assert "decision_makers: human" in fm_45
    assert 'superseded_by: ["0046"]' in fm_45
    assert "status: superseded" in fm_37 and 'superseded_by: ["0045"]' in fm_37

    # 2. H1 number
    assert body_45.startswith("# 0045: Advisor method\n\n")
    assert body_37.startswith("# 0037: Advisor method\n\n")
    body_45 = body_45.replace("# 0045: Advisor method\n\n", "# <NUM>: Advisor method\n\n", 1)
    body_37 = body_37.replace("# 0037: Advisor method\n\n", "# <NUM>: Advisor method\n\n", 1)

    # 3. "What changed and why" section (0045 only, before ## Context)
    assert "## What changed and why" not in body_37
    what_changed = re.search(
        r"^## What changed and why\n\n[^\n]+\n\n(?=## Context\n)",
        body_45,
        re.M,
    )
    assert what_changed, "Missing or malformed ## What changed and why section in ADR 0045"
    assert "ADR 0037" in what_changed.group(0)
    body_45 = body_45[:what_changed.start()] + body_45[what_changed.end():]

    # 4. Rounds intensity sentence
    old_rounds_sentence = (
        "`normal` stops when the must-haves of the objective are settled; "
        "`long` goes on until every branch is closed, edge cases included."
    )
    assert body_37.count(old_rounds_sentence) == 1
    body_37 = body_37.replace(old_rounds_sentence, "<ROUNDS_INTENSITY>", 1)

    new_rounds_sentence = extract_rounds_intensity(body_45)
    assert body_45.count(new_rounds_sentence) == 1
    body_45 = body_45.replace(new_rounds_sentence, "<ROUNDS_INTENSITY>", 1)

    # 5. New case-breakdown and quality bullets in ## Decision
    assert "- **Case-breakdown before Confirm.**" not in body_37
    assert "- **Quality levels and deadline.**" not in body_37
    for bullet in ("Case-breakdown before Confirm", "Quality levels and deadline"):
        matches = list(re.finditer(rf"^- \*\*{re.escape(bullet)}\.\*\* [^\n]+\n", body_45, re.M))
        assert len(matches) == 1, f"Expected exactly one {bullet} bullet in ADR 0045"
        m = matches[0]
        decision_pos = body_45.index("## Decision\n")
        considered_pos = body_45.index("## Considered and rejected\n")
        assert decision_pos < m.start() < considered_pos, bullet
        body_45 = body_45[:m.start()] + body_45[m.end():]

    # 6. Added "Considered and rejected" lines (at the end of that section)
    cr_added = re.search(
        r"(^## Considered and rejected\n\n.*?)(\n- A two-pack cap [^\n]+\n- Time budgets [^\n]+)(\n\n## Consequences)",
        body_45,
        re.M | re.S,
    )
    assert cr_added, "Expected the two added Considered and rejected lines at end of section"
    body_45 = body_45[:cr_added.start(2)] + body_45[cr_added.end(2):]

    # 7. Link paths and "Where it runs" additions
    # Both records now live in superseded/, one folder deeper than ADR 0045 was written for.
    body_45 = body_45.replace("(../../../template/", "(../../template/").replace("(../../../tests/", "(../../tests/")
    body_37 = body_37.replace("(../../../template/", "(../../template/").replace("(../../../tests/", "(../../tests/")

    cb_where = re.search(
        r"^- \[Case-breakdown skill\]\(\.\./\.\./template/agents/skills/case-breakdown/SKILL\.md\)[^\n]+\n",
        body_45,
        re.M,
    )
    assert cb_where and body_45.index("## Where it runs\n") < cb_where.start()
    body_45 = body_45[:cb_where.start()] + body_45[cb_where.end():]

    tests_suffix = ", [case breakdown](../../tests/test_case_breakdown.py), [advisor method](../../tests/test_advisor_method.py)"
    assert body_45.count(tests_suffix) == 1
    body_45 = body_45.replace(tests_suffix, "", 1)

    assert body_45 == body_37


def test_a2_05_a2_06_quality_levels_deadline_and_red_lines():
    """A2-05 & A2-06: four quality levels, never waive red lines or gates, asked at every Confirm."""
    modes_text = read(MODES)
    confirm = confirm_section(modes_text)
    quality = quality_section(modes_text)
    plan_text = read(PLAN)
    adr_text = read(ADR_0052)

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


def test_a2_08_reviewer_decides_lenses_from_change_first():
    """A2-08: review-work defers any case table and its dispositions until lenses are decided from the change."""
    review_text = read(REVIEW_WORK)
    step1 = re.search(r"^1\. ([^\n]+)$", review_text, re.M)
    step5 = re.search(r"^5\. ([^\n]+)$", review_text, re.M)
    assert step1 and step5, "Steps 1 and 5 required in review-work/SKILL.md"
    assert re.search(
        r"deferring reading any case table and its lens disposition lines until step 5",
        step1.group(1),
    )
    assert re.search(
        r"builder's self-review[^.\n]*does not read them for this purpose",
        step1.group(1),
    )
    line = step5.group(1)
    assert re.search(
        r"compare the lenses you decided apply from the change in step 1 with the recorded lens dispositions",
        line,
        re.I,
    )
    assert not re.search(
        r"(?:read|check|review|inspect)\b[^.\n]*\b(?:dispositions?|case table)\b[^.\n]*(?:\bfirst\b|\bbefore decid|\bthen\s+decide)",
        review_text,
        re.I,
    )
    assert not re.search(
        r"\b(?:first|before decid\w*)\b[^.\n]*\b(?:read|check|review|inspect)\b[^.\n]*\b(?:dispositions?|case table)",
        review_text,
        re.I,
    )
    assert "check every row marked covered against the source" in line.lower()
    assert "each `high` row has both an enforcing rule and an independent check" in line
    assert re.search(r"a missed lens or wrongly covered `high` row is a finding ranked by", line, re.I)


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
    assert "| Working with the owner | [0052](0052-advisor-method.md) |" in index
    assert "| [0037](superseded/0037-advisor-method.md) | Advisor method | [0052](0052-advisor-method.md) |" in index
    assert "| [0045](superseded/0045-advisor-method.md) | Advisor method | [0052](0052-advisor-method.md) |" in index

    for folder in (ROOT / "docs", ROOT / "template", ROOT / "tests", ROOT / "work/research"):
        for path in sorted(folder.rglob("*")):
            if not path.is_file() or "superseded" in path.parts or path.name == "test_advisor_method.py":
                continue
            if path.suffix in {".md", ".py", ".jinja", ".yml", ".yaml"}:
                assert "docs/decisions/0037-advisor-method.md" not in read(path), path


def test_a2_11_a2_12_no_non_english_quotes_or_vendor_names():
    """A2-11 & A2-12: no non-Latin script or verbatim owner quotes in ADR/template; no vendor/model tokens under template."""
    for path in (ADR_0052, MODES, PLAN, REVIEW_WORK):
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
    adr_text = read(ADR_0052)
    assert "whenever it runs and the skill is not installed, list the material cases in the plan's `## Cases` section by hand" in confirm
    assert "whenever it runs and the skill is not installed, list material cases here by hand" in plan_text
    assert "whenever it runs and the skill is not installed, the advisor lists material cases in the plan's `Cases` section by hand" in adr_text


def test_a2_15_quality_level_skipped_defaults_to_solid():
    """A2-15 (ON9): unanswered quality level at Confirm asks once more, then defaults to solid ('default, not chosen')."""
    modes_text = read(MODES)
    confirm = confirm_section(modes_text)
    adr_text = read(ADR_0052)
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
    adr_text = read(ADR_0052)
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
    adr_text = read(ADR_0052)
    plan_text = read(PLAN)
    cases_text = read(ROOT / "template/agents/skills/case-breakdown/references/cases.md")

    assert (
        "at `long`, offer it when the change has a `high`-risk trigger in "
        "`agents/skills/case-breakdown/references/cases.md` — the user may decline, and the decline is "
        "recorded in the plan's `## Cases` section; it is mandatory at every intensity above `long` before Confirm"
    ) in confirm
    assert len(re.findall(r"`high`-risk trigger", modes_text)) == 1

    assert (
        "at `long`, the advisor offers `case-breakdown` when the change has a `high`-risk trigger in "
        "`case-breakdown`'s `references/cases.md`, where the owner may decline and the decline is recorded "
        "in the plan; it is mandatory at `hardcore` and `extreme` before Confirm"
    ) in adr_text
    assert len(re.findall(r"`high`-risk trigger", adr_text)) == 1

    assert (
        "high`: irreversible, security, privacy or secrets, authority, money, legal, safety, "
        "or material third-party harm."
    ) in cases_text
    assert "record a declined `long` offer" in plan_text


def test_a2_18_case_breakdown_not_required_at_normal():
    """A2-18: case-breakdown ladder in modes.md, plan.md, and ADR 0052 states it is not required at normal."""
    confirm = confirm_section(read(MODES))
    plan_cases = read(PLAN).split("## Cases\n", 1)[1].split("\n## ", 1)[0]
    adr_cb = re.search(r"^- \*\*Case-breakdown before Confirm\.\*\* ([^\n]+)$", read(ADR_0052), re.M).group(1)

    assert "Before Confirm, `case-breakdown` is not required at `normal`; at `long`, offer it" in confirm
    assert "Not required at `normal`; at `long`, offer `case-breakdown`" in plan_cases
    assert "Case-breakdown is not required at `normal`; at `long`, the advisor offers `case-breakdown`" in adr_cb

    for text in (confirm, plan_cases, adr_cb):
        assert not re.search(r"run\s+`?case-breakdown`?\s+before Confirm\s+when", text, re.I)
        assert not re.search(r"(?<!not\s)(?:required|mandatory)[^.;\n]*at\s+`?normal`?", text, re.I)


def test_a2_19_quality_level_and_deadline_not_in_decision_format():
    """A2-19: quality level and deadline are stated/asked in plain words at Confirm, not as lettered decision questions."""
    confirm = confirm_section(read(MODES))
    adr_quality = re.search(r"^- \*\*Quality levels and deadline\.\*\* ([^\n]+)$", read(ADR_0052), re.M).group(1)

    # modes.md: Implementation decision-format list keeps quality and deadline separate from lettered decisions.
    impl_sentence = re.search(r'Its last section, "Implementation",[^\n]+?with the rest of the Confirm statement\.', confirm)
    assert impl_sentence
    sentence = impl_sentence.group(0)
    decision_part, quality_part = sentence.split("and states the proposed quality level", 1)
    assert "quality level" not in decision_part and "deadline" not in decision_part
    assert "not as decision questions with lettered options" in quality_part
    assert "states the proposed quality level and the deadline (or asks for them in plain words" in sentence
    assert "accepts or corrects with the rest of the Confirm statement" in sentence

    # ADR 0052 mirrors this beside the Implementation questions.
    assert "placed in the Confirm statement's Implementation section beside the Implementation questions" in adr_quality
    assert "by stating the proposed quality level and the deadline (or asking for them in plain words, not as decision questions with lettered options)" in adr_quality
    assert "for the owner to accept or correct with the rest of the Confirm statement" in adr_quality


def test_a2_20_adr_0052_intensity_ladder_points():
    """A2-20: pin every substance clause of the ADR 0052 intensity ladder."""
    rounds_intensity = extract_rounds_intensity(read(ADR_0052))
    expected_clauses = (
        "Four intensities set how far rounds go: ",
        "`normal` stops when the must-haves of the objective are settled; ",
        "`long` goes on until every branch is closed, edge cases included; ",
        "`hardcore` is `long` plus co-deciding technique, flow and architecture with the user "
        "through nine question families, plus practitioner-level domain dialogue, with the advisor "
        "picking the agents and models from the user's own model mapping (only the user picks `hardcore`); ",
        "`extreme` is `hardcore` plus the user co-deciding the agent or model per role, the plan structure, "
        "libraries (2-4 researched candidates, each with source, version, licence, maintenance and security risk; "
        "the user picks and the advisor recommends with a confidence) and algorithm design "
        "(options with complexity, trade-offs and worked examples, and a prototype offer when uncertain), "
        "with deep domain dialogue (domain checklists apply at every intensity, and `extreme` adds practitioner dialogue; "
        "agent and model choices come from the user's own model mapping and the live catalog and are recorded in the plan's "
        "Implementation section, with no model or vendor names under `template/`; recommendations with confidence stay because "
        "these are design questions, not grant questions). ",
        "The skill text for all four intensities is in the advisor skill: `SKILL.md`, `references/modes.md`, "
        "`references/question-families.md` (`hardcore` and `extreme`) and `references/extreme.md` (`extreme` only).",
    )
    for clause in expected_clauses:
        assert clause in rounds_intensity, f"Missing ladder clause: {clause}"
    assert rounds_intensity == "".join(expected_clauses)


def test_a2_22_adr_0046_restates_0045_with_one_sentence_changed():
    """A2-22: ADR 0046 equals ADR 0045 except the front matter, the H1, "What changed and why", the stale Rounds sentence and the superseded copy's link depth."""
    assert not (ROOT / "docs/decisions/0045-advisor-method.md").exists()
    old = read(ADR_0045)
    new = read(ADR_0046)
    assert old.startswith("---\n") and new.startswith("---\n")
    prefix_old, fm_old, body_old = old.split("---\n", 2)
    prefix_new, fm_new, body_new = new.split("---\n", 2)
    assert prefix_old == "" and prefix_new == ""
    assert "status: superseded" in fm_old and 'superseded_by: ["0046"]' in fm_old
    assert 'status: superseded\nsuperseded_by: ["0052"]' in fm_new
    fm_new = fm_new.replace('status: superseded\nsuperseded_by: ["0052"]\n', "status: accepted\n", 1)
    assert 'supersedes: ["0028", "0029", "0030", "0037", "0045"]' in fm_new
    # The whole front matter matches once the permitted changes are applied to the old copy.
    expected_fm = (
        fm_old.replace("status: superseded\n", "status: accepted\n", 1)
        .replace('superseded_by: ["0046"]\n', "", 1)
        .replace("date: 2026-12-17\n", "date: 2026-12-18\n", 1)
        .replace('supersedes: ["0028", "0029", "0030", "0037"]\n', 'supersedes: ["0028", "0029", "0030", "0037", "0045"]\n', 1)
    )
    assert fm_new == expected_fm

    stale = (
        "The skill text for `hardcore` and `extreme` lands in later pull requests; "
        '`modes.md` describes `normal` and `long` only and writes "above `long`" until those intensities land.'
    )
    fixed = (
        "The skill text for all four intensities is in the advisor skill: `SKILL.md`, `references/modes.md`, "
        "`references/question-families.md` (`hardcore` and `extreme`) and `references/extreme.md` (`extreme` only)."
    )
    assert body_old.count(stale) == 1 and stale not in body_new
    assert body_new.count(fixed) == 1
    for name in ("SKILL.md", "references/modes.md", "references/question-families.md", "references/extreme.md"):
        assert (ROOT / "template/agents/skills/advisor-partner" / name).is_file(), name

    section = re.compile(r"^## What changed and why\n\n[^\n]+\n\n(?=## Context\n)", re.M)
    what_new = section.search(body_new)
    assert what_new and "ADR 0045" in what_new.group(0) and "ADR 0031" in what_new.group(0)
    # The superseded copy's relative links gain one ../ for its deeper folder; nothing else differs.
    assert "](../../template/" not in body_old and "](../../tests/" not in body_old
    body_old = body_old.replace("](../../../template/", "](../../template/").replace("](../../../tests/", "](../../tests/")
    norm_old = section.sub("", body_old, count=1).replace("# 0045: Advisor method", "# <NUM>: Advisor method", 1)
    norm_new = section.sub("", body_new, count=1).replace("# 0046: Advisor method", "# <NUM>: Advisor method", 1)
    assert norm_new.replace(fixed, stale, 1) == norm_old

    for folder in (ROOT / "docs", ROOT / "template", ROOT / "tests"):
        for path in sorted(folder.rglob("*")):
            if not path.is_file() or "superseded" in path.parts or path.name == "test_advisor_method.py":
                continue
            if path.suffix in {".md", ".py", ".jinja", ".yml", ".yaml"}:
                text = read(path)
                assert "](0045-advisor-method.md)" not in text, path
                # The v0.11.0 notes pin the old path to their own tag, where it still resolves.
                for m in re.finditer(r"[^\s()]*docs/decisions/0045-advisor-method\.md", text):
                    assert "/blob/v0.11.0/" in m.group(0), (path, m.group(0))
