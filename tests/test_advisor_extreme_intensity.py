"""The `extreme` advisor intensity and its on-demand reference.

Pins PR4d (D-01 through D-22): tool/vendor neutrality, hardcore continuity and mandatory
case-breakdown, co-deciding agents/models with no new authority, missing/empty mapping handling,
2-4 library candidates with five fields, algorithm complexity/worked examples/prototype offer, no
restated confidence rubric or marker literals, design vs grant questions, four-level intensity pins,
universal domain checklists with practitioner depth, load-only-at-extreme scope and 40-60 line size,
privacy, and partial delegation ("you pick"). Reuses vendor and owner-quote validators from
`tests/test_advisor_hardcore.py`, with in-memory mutation checks proving every validator can fail.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from test_advisor_hardcore import (
    TOOL_TOKENS,
    check_no_owner_quotes_or_non_latin,
    check_no_tool_vendor_or_model_names,
    hardcore_bullet,
)

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "template/agents/skills/advisor-partner"
TOUCHED_FILES = (
    "SKILL.md",
    "references/modes.md",
    "references/extreme.md",
    "references/question-families.md",
    "assets/plan.md",
)
EXTREME_BULLET_CLAUSES = (
    "- **extreme**: `hardcore` plus four co-decided areas and deeper domain dialogue: ",
    "with every rule of `hardcore` kept (",
    "the owner-decision filter through criterion 3, ",
    "the nine question families, ",
    'practitioner-level dialogue while the domain checklists in "Before you recommend" apply at every intensity, ',
    "the frontier rule, the 18-question ceiling and Confirm below), ",
    "the user also co-decides (a) the agent or model per role, (b) the plan structure, (c) libraries and (d) algorithm design, ",
    "and the practitioner-level dialogue deepens to the domain itself — not only technical choices — ",
    "as [extreme](extreme.md) sets out, which you load only in `extreme`. ",
    "Only the user picks `extreme`; you never choose it.",
)


def read(rel: str) -> str:
    return (SKILL_DIR / rel).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def has(text: str, pattern: str) -> None:
    assert re.search(pattern, flat(text), re.I), pattern


def has_exact(text: str, clause: str) -> None:
    """Assert that `clause` appears verbatim after whitespace normalization."""
    assert clause in flat(text), f"missing exact clause: {clause}"


def extreme_bullet(modes: str) -> str:
    lines = [line for line in modes.splitlines() if line.startswith("- **extreme**:")]
    assert len(lines) == 1, "expected exactly one extreme bullet in modes.md"
    return lines[0]


def check_extreme_bullet_clauses(modes: str) -> str:
    """Pin every clause of the `extreme` intensity bullet in modes.md in exact order."""
    bullet = flat(extreme_bullet(modes))
    for clause in EXTREME_BULLET_CLAUSES:
        assert clause in bullet, f"missing extreme bullet clause: {clause}"
    assert bullet == "".join(EXTREME_BULLET_CLAUSES), bullet
    return bullet


def check_d02_hardcore_continuity(modes: str, extreme: str, families: str) -> None:
    check_extreme_bullet_clauses(modes)
    has_exact(
        hardcore_bullet(modes),
        "Second, walk the nine families of [question-families](question-families.md), "
        "which you load only in `hardcore` or `extreme`.",
    )
    has_exact(modes, "it is mandatory at every intensity above `long` before Confirm")
    has_exact(
        families,
        "Load this file only when the intensity is `hardcore` or `extreme`; in `normal` and `long` it stays unread.",
    )
    has_exact(families, "Walk the nine families in this order, as frontier rounds ([modes](modes.md)).")
    has_exact(
        extreme,
        "Load this file only when the intensity is `extreme`; in `normal`, `long` and `hardcore` it stays unread. "
        "Only the user picks `extreme`; you never choose it.",
    )
    has_exact(
        extreme,
        "- **Hardcore base**: `extreme` keeps every rule of `hardcore` unchanged — "
        "the [owner-decision filter](questions.md#which-choices-to-ask-about) through criterion 3, "
        "the nine [question-families](question-families.md), the frontier rule, the 18-question ceiling, "
        "the two open outcome questions, and Confirm with mandatory `case-breakdown` ([modes](modes.md)).",
    )


def check_d03_d04_d14_agents_models_and_authority(modes: str, extreme: str, plan: str) -> None:
    check_extreme_bullet_clauses(modes)
    has_exact(
        extreme,
        "- **Co-decide each role**: present the agent or model for each needed role slot ([models](models.md)) "
        "as a decision question with a marked recommendation and confidence, so the user co-decides; "
        "record the chosen agent or model per role in the plan's `## Implementation` section.",
    )
    has_exact(
        extreme,
        "- **Allowed sources**: take options only from the user's own model mapping "
        "(`~/.agents/models.md` or the project's `agents/models.md`) and the live catalog of what the user "
        "has installed or can reach, keeping non-reviewer slots at or above their minimum tiers in [models](models.md). "
        "For reviewers, follow [models](models.md) and its recorded user-choice rule.",
    )
    # D-14: missing or empty mapping
    has_exact(
        extreme,
        "- **Missing or empty mapping**: if the user's model mapping is missing or empty and the live catalog "
        "does not settle the slot, ask the user which installed agent or model to use, record any unverified "
        "choice as `UNCONFIRMED`, and never invent model ids (`<provider>/<model>`).",
    )
    # D-04: no new authority applies across the whole file (## Scope and rules kept, not tucked inside Agents/models).
    scope_section = extreme.split("## Scope and rules kept\n", 1)[1].split("\n## ", 1)[0]
    agents_section = extreme.split("## Agents and models per role\n", 1)[1].split("\n## ", 1)[0]
    has_exact(
        scope_section,
        "- **No new authority**: `extreme` grants no new authority across any co-decided area — "
        "agent or model choices come from the user's existing mapping and catalog, and spending, "
        "account changes or other grants stay the user's (`agents/protocols/escalation.md`).",
    )
    assert "No new authority" not in agents_section
    # EX3 / D-01: plan.md Implementation placeholder
    impl = plan.split("## Implementation\n", 1)[1].split("\n## ", 1)[0]
    has_exact(impl, "- Agent or model per role: <slot>: <agent or model (tier); or UNCONFIRMED>")


def check_d05_d06_libraries(extreme: str) -> None:
    has_exact(
        extreme,
        "- **Candidate count and version rule**: for each library choice, research 2 to 4 candidates (never 1 or 5) "
        "following the version rule in [modes](modes.md); the user picks, and you recommend one with confidence ([modes](modes.md)).",
    )
    has_exact(
        extreme,
        "- **Required comparison fields**: present every candidate with all five fields before the decision question:",
    )
    table_header = next((line for line in extreme.splitlines() if line.startswith("| Candidate |")), "")
    assert table_header == "| Candidate | Source | Version | Licence | Maintenance | Security risk |", table_header


def check_d07_algorithms(extreme: str) -> None:
    has_exact(
        extreme,
        "- **Options and worked examples**: present algorithm and data-structure choices as decision questions "
        "where each option states its time and space complexity, its trade-offs, and a worked example on "
        "representative input, with a marked recommendation and confidence.",
    )
    has_exact(
        extreme,
        "- **Prototype when uncertain**: if the choice stays uncertain after comparing options, "
        "offer a small prototype to settle it before committing.",
    )


def check_d08_d09_confidence_and_design_questions(extreme: str) -> None:
    # D-09 / EX6: design questions, not grant questions
    has_exact(
        extreme,
        "- **Design questions, not grant questions**: every co-decided point uses the decision-question format of "
        "[modes](modes.md) with a marked recommendation and confidence (follow the marker and evidence rubric in [modes](modes.md)).",
    )
    # D-08: no marker literals and no restated confidence rubric or level words in extreme.md
    for marker in ("✅", "❓", "❌", "⚠️"):
        assert marker not in extreme, f"forbidden marker literal in extreme.md: {marker}"
    assert not re.search(r"\(recommended\b", extreme, re.I), "forbidden marker text '(Recommended' in extreme.md"
    for forbidden in (
        "high",
        "medium",
        "low",
        "partly grounded",
        "judgment only",
        "hard ceiling",
        "deciding fact",
        "settles if",
        "corroborate",
    ):
        assert not re.search(rf"\b{re.escape(forbidden)}\b", extreme, re.I), forbidden


def check_d10_intensity_pins(skill: str, modes: str, plan: str) -> None:
    front = plan.split("---", 2)[1]
    assert re.search(r"^intensity: <normal\|long\|hardcore\|extreme>$", front, re.M), front
    has(
        skill,
        r"`extreme`, which only the user picks, is `hardcore` plus co-deciding agents or models per role, "
        r"plan structure, libraries and algorithm design with deep domain dialogue "
        r"\(\[extreme\]\(references/extreme\.md\), loaded only then\)",
    )
    body = skill.split("---", 2)[2]
    assert len(body.strip().splitlines()) <= 40, "SKILL.md body must stay <= 40 lines"
    intensity_section = modes.split("## Intensity\n", 1)[1].split("\n## ", 1)[0]
    for level in ("normal", "long", "hardcore", "extreme"):
        assert re.search(rf"^- \*\*{level}\*\*", intensity_section, re.M), level
    has(intensity_section, r"All four use the same rounds")


def check_d11_domain_dialogue(modes: str, extreme: str) -> None:
    check_extreme_bullet_clauses(modes)
    has_exact(
        extreme,
        '- **Domain checklists stay universal**: the domain checklists in [modes](modes.md) ("Before you recommend") '
        "apply at every intensity, not only `extreme`.",
    )
    has_exact(
        extreme,
        "- **Practitioner depth on the domain**: where `hardcore` adds practitioner-level dialogue on technical choices, "
        "`extreme` deepens that dialogue to the domain itself — probe domain invariants, edge cases, failure consequences "
        "and competing criteria directly with the user using the same clarifying and decision questions.",
    )


def check_d12_load_scope_and_line_cap(extreme: str, modes: str, skill: str) -> None:
    assert (SKILL_DIR / "references/extreme.md").is_file()
    lines = extreme.splitlines()
    assert 40 <= len(lines) <= 60, f"extreme.md has {len(lines)} lines (expected 40-60)"
    has_exact(extreme, "Load this file only when the intensity is `extreme`; in `normal`, `long` and `hardcore` it stays unread.")
    has_exact(extreme_bullet(modes), "which you load only in `extreme`.")
    assert skill.count("extreme.md") == 1
    assert "extreme.md" not in modes.replace(extreme_bullet(modes), "")


def check_d15_declining_to_co_decide(extreme: str, plan: str) -> None:
    has_exact(
        extreme,
        "- **Declining a point**: if the user declines to co-decide a point, decide it yourself and record it under "
        "`## Advisor-decided` in the advisor plan, naming the user's delegation; the intensity stays `extreme` and "
        "later points are still offered. A grant question is never delegated this way: it stays the user's decision "
        "with no recommendation ([permission questions](questions.md#question-markers)).",
    )
    advisor_decided = plan.split("## Advisor-decided\n", 1)[1].split("\n## ", 1)[0]
    has_exact(
        advisor_decided,
        "Choices the advisor made because they failed the owner-decision filter, or points the user declined to "
        "co-decide and delegated at `extreme` (naming the user's delegation); the user may veto any at Confirm.",
    )


def test_d01_no_tool_vendor_or_model_names_and_negative_fixtures():
    for rel in TOUCHED_FILES:
        check_no_tool_vendor_or_model_names(read(rel), rel)
    extreme = read("references/extreme.md")
    plan = read("assets/plan.md")
    for token in ("DeepSeek", "Claude", "Gemini", "OpenAI"):
        with pytest.raises(AssertionError):
            check_no_tool_vendor_or_model_names(extreme + f"\nUse {token}.\n", "extreme.md")
        with pytest.raises(AssertionError):
            check_no_tool_vendor_or_model_names(plan + f"\n- builder: {token}\n", "plan.md")
    for token in TOOL_TOKENS:
        with pytest.raises(AssertionError):
            check_no_tool_vendor_or_model_names(f"Pick {token}.", token)


def test_d02_extreme_keeps_hardcore_rules_and_mandatory_case_breakdown():
    check_d02_hardcore_continuity(
        read("references/modes.md"),
        read("references/extreme.md"),
        read("references/question-families.md"),
    )


def test_d03_d04_d14_agents_models_authority_and_missing_mapping():
    check_d03_d04_d14_agents_models_and_authority(
        read("references/modes.md"),
        read("references/extreme.md"),
        read("assets/plan.md"),
    )


def test_d05_d06_libraries_have_two_to_four_candidates_and_five_fields():
    check_d05_d06_libraries(read("references/extreme.md"))


def test_d07_algorithms_require_complexity_tradeoffs_example_and_prototype_offer():
    check_d07_algorithms(read("references/extreme.md"))


def test_d08_d09_confidence_links_modes_and_keeps_design_recommendations():
    check_d08_d09_confidence_and_design_questions(read("references/extreme.md"))


def test_d10_intensity_pins_cover_all_four_levels():
    check_d10_intensity_pins(read("SKILL.md"), read("references/modes.md"), read("assets/plan.md"))


def test_d11_domain_checklists_apply_everywhere_and_extreme_deepens_dialogue():
    check_d11_domain_dialogue(read("references/modes.md"), read("references/extreme.md"))


def test_d12_extreme_reference_loads_only_at_extreme_and_stays_in_line_budget():
    check_d12_load_scope_and_line_cap(read("references/extreme.md"), read("references/modes.md"), read("SKILL.md"))


def test_d13_no_attributed_owner_quotes_or_non_latin_and_negative_fixtures():
    for rel in TOUCHED_FILES:
        check_no_owner_quotes_or_non_latin(read(rel), rel)
    extreme = read("references/extreme.md")
    for sample in ('Owner said "Use X."', '"Use X," the user said.', "日本語テスト"):
        with pytest.raises(AssertionError):
            check_no_owner_quotes_or_non_latin(extreme + f"\n{sample}\n", "extreme.md")


def test_d15_declining_a_point_keeps_extreme_and_records_delegation():
    check_d15_declining_to_co_decide(read("references/extreme.md"), read("assets/plan.md"))


def test_plan_structure_is_co_decided():
    plan_section = read("references/extreme.md").split("## Plan structure\n", 1)[1].split("\n## ", 1)[0]
    has_exact(
        plan_section,
        "- **Co-decide the shape**: present work breakdown, phase order, batch or pull-request boundaries, "
        "and verification milestones as decision questions with researched trade-offs and a marked recommendation with confidence.",
    )
    has_exact(
        plan_section,
        "- **Dependencies and checks**: make explicit how each batch depends on earlier ones and what check closes it before the next starts.",
    )


def test_extreme_validators_reject_mutations():
    skill = read("SKILL.md")
    modes = read("references/modes.md")
    extreme = read("references/extreme.md")
    families = read("references/question-families.md")
    plan = read("assets/plan.md")

    check_d02_hardcore_continuity(modes, extreme, families)
    check_d15_declining_to_co_decide(extreme, plan)

    # D-02 mutations (including gate mutations: skip nine families; nine families only at hardcore)
    with pytest.raises(AssertionError):
        check_d02_hardcore_continuity(modes.replace("`hardcore` plus", "`long` plus", 1), extreme, families)
    with pytest.raises(AssertionError):
        check_d02_hardcore_continuity(modes.replace("Only the user picks `extreme`; you never choose it.", "", 1), extreme, families)
    with pytest.raises(AssertionError):
        check_d02_hardcore_continuity(modes.replace("walk the nine families", "skip the nine families", 1), extreme, families)
    with pytest.raises(AssertionError):
        check_d02_hardcore_continuity(
            modes.replace("the nine question families", "the nine question families only at `hardcore`", 1),
            extreme,
            families,
        )
    with pytest.raises(AssertionError):
        check_d02_hardcore_continuity(
            modes,
            extreme,
            families.replace("intensity is `hardcore` or `extreme`", "intensity is `hardcore`", 1),
        )

    # D-03 / D-04 / D-14 mutations (including gate mutations: without recommendation/confidence; advisor-only model selection)
    with pytest.raises(AssertionError):
        check_d03_d04_d14_agents_models_and_authority(
            modes,
            extreme.replace(
                "as a decision question with a marked recommendation and confidence, so the user co-decides",
                "as a decision question without a recommendation or confidence, so the user co-decides",
                1,
            ),
            plan,
        )
    with pytest.raises(AssertionError):
        check_d03_d04_d14_agents_models_and_authority(
            modes.replace("the user also co-decides (a) the agent or model per role", "the advisor picks (a) the agent or model per role while the user co-decides", 1),
            extreme,
            plan,
        )
    with pytest.raises(AssertionError):
        check_d03_d04_d14_agents_models_and_authority(
            modes,
            extreme.replace("spending, account changes or other grants stay the user's", "the advisor may change accounts", 1),
            plan,
        )
    with pytest.raises(AssertionError):
        check_d03_d04_d14_agents_models_and_authority(
            modes,
            extreme.replace("across any co-decided area", "for models only", 1),
            plan,
        )
    authority_line = next(line for line in extreme.splitlines() if line.startswith("- **No new authority**:"))
    with pytest.raises(AssertionError):
        check_d03_d04_d14_agents_models_and_authority(
            modes,
            extreme.replace(authority_line + "\n", "", 1) + "\n" + authority_line + "\n",
            plan,
        )
    with pytest.raises(AssertionError):
        check_d03_d04_d14_agents_models_and_authority(
            modes,
            extreme.replace("record any unverified choice as `UNCONFIRMED`, and never invent model ids (`<provider>/<model>`)", "pick one", 1),
            plan,
        )
    with pytest.raises(AssertionError):
        check_d03_d04_d14_agents_models_and_authority(
            modes,
            extreme,
            plan.replace("- Agent or model per role: <slot>: <agent or model (tier); or UNCONFIRMED>\n", "", 1),
        )
    with pytest.raises(AssertionError):
        check_d05_d06_libraries(extreme.replace("| Licence |", "| Notes |", 1))
    with pytest.raises(AssertionError):
        check_d05_d06_libraries(extreme.replace("2 to 4 candidates", "1 to 5 candidates", 1))
    with pytest.raises(AssertionError):
        check_d07_algorithms(extreme.replace("and a worked example on representative input", "", 1))
    with pytest.raises(AssertionError):
        check_d07_algorithms(extreme.replace("offer a small prototype to settle it", "", 1))
    # D-08 / D-09 mutations (including gate mutation: marker literal + confidence-level word list)
    with pytest.raises(AssertionError):
        check_d08_d09_confidence_and_design_questions(
            extreme.replace("## Plan structure", "Use the marker `✅ a) (Recommended, high)` for every design choice.\n\n## Plan structure", 1)
        )
    with pytest.raises(AssertionError):
        check_d08_d09_confidence_and_design_questions(
            extreme.replace("## Plan structure", "Confidence levels: high, medium, low.\n\n## Plan structure", 1)
        )
    with pytest.raises(AssertionError):
        check_d08_d09_confidence_and_design_questions(extreme + "\n- `high`: grounded in sources.\n")
    with pytest.raises(AssertionError):
        check_d08_d09_confidence_and_design_questions(extreme.replace("Design questions, not grant questions", "Grant questions", 1))
    with pytest.raises(AssertionError):
        check_d08_d09_confidence_and_design_questions(
            extreme.replace("follow the marker and evidence rubric in [modes](modes.md)", "use your own rubric", 1)
        )
    with pytest.raises(AssertionError):
        check_d10_intensity_pins(skill, modes.replace("All four use the same rounds", "All three use the same rounds", 1), plan)
    with pytest.raises(AssertionError):
        check_d10_intensity_pins(skill, modes, plan.replace("intensity: <normal|long|hardcore|extreme>", "intensity: <normal|long|hardcore>", 1))
    with pytest.raises(AssertionError):
        check_d11_domain_dialogue(modes, extreme.replace("apply at every intensity, not only `extreme`", "apply only in `extreme`", 1))
    with pytest.raises(AssertionError):
        check_d12_load_scope_and_line_cap(extreme.replace("in `normal`, `long` and `hardcore` it stays unread", "load anytime", 1), modes, skill)
    with pytest.raises(AssertionError):
        check_d12_load_scope_and_line_cap(extreme, modes, skill + "\nSee [extreme](references/extreme.md).\n")
    with pytest.raises(AssertionError):
        check_d12_load_scope_and_line_cap(extreme + ("\n- extra" * 30), modes, skill)
    with pytest.raises(AssertionError):
        check_d15_declining_to_co_decide(
            extreme.replace("the intensity stays `extreme` and later points are still offered", "drop to `hardcore`", 1),
            plan,
        )
    with pytest.raises(AssertionError):
        check_d15_declining_to_co_decide(
            extreme.replace(
                "A grant question is never delegated this way: it stays the user's decision with no recommendation ([permission questions](questions.md#question-markers)).",
                "A grant question may be delegated too.",
                1,
            ),
            plan,
        )
    with pytest.raises(AssertionError):
        check_d15_declining_to_co_decide(
            extreme,
            plan.replace(
                ", or points the user declined to co-decide and delegated at `extreme` (naming the user's delegation)",
                "",
                1,
            ),
        )
