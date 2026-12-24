"""Tests for confidence inside the advisor recommendation marker and the evidence rubric.

Reads repository files directly; generates nothing. Covers ADR 0044 (restating ADR 0042, now in superseded/ and restated whole by ADR 0055),
the advisor modes reference, the escalation protocol, and the root template.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADR_0044 = "docs/decisions/superseded/0044-asking-and-authority.md"
ADR_0066 = "docs/decisions/0066-asking-and-authority.md"
ADR_0042_SUPERSEDED = "docs/decisions/superseded/0042-asking-and-authority.md"
MODES = "template/agents/components/advisor-rounds.md"
CHAT = "template/agents/components/advisor-chat-questions.md"
RECOMMENDATIONS = "template/agents/components/advisor-recommendations.md"
PROTOCOL = "template/agents/protocols/escalation.md"
ROOT_TEMPLATE = "template/AGENTS.md.jinja"
DECISIONS_INDEX = "docs/decisions/README.md"

TOOL_TOKENS = (
    "anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
    "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini",
)


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def test_a1_01_confidence_scoped_to_recommended_decision_options_only():
    modes = read(MODES)
    decision_bullet = next(line for line in modes.splitlines() if line.startswith("- **Decision**"))
    assert re.search(r"Judge each recommended option .* and put \"\(Recommended, high\)\" .* on its label", decision_bullet)
    recommendations = read(ROOT / "template/agents/components/advisor-recommendations.md")
    assert (
        "- **Confidence.** Give it only on recommended decision options, never on readings, outcome questions, "
        "permissions or acceptance questions."
    ) in recommendations
    clarifying = next(line for line in modes.splitlines() if line.startswith("- **Clarifying**"))
    assert "Give no recommendation." in clarifying
    clarify_block = read(CHAT).split("❓ A1. Clarify:** Which draft", 1)[1].split("**B1. Decide:** Where should", 1)[0]
    for forbidden in ("Recommended", "high", "medium", "low", "settles if", "✅"):
        assert forbidden not in clarify_block, (forbidden, clarify_block)

    adr44 = flat(read(ADR_0066))
    assert re.search(
        r"adds confidence only to recommended options",
        adr44,
    )


def test_confidence_format_lives_with_the_advisor():
    modes = flat(read(MODES))
    assert re.search(r"Judge each recommended option through the Evaluation Lens and its future impact, and put \"\(Recommended, high\)\"", modes)
    for path in (ROOT_TEMPLATE, PROTOCOL):
        text = flat(read(path))
        assert "(Recommended, high)" not in text
        assert "adds confidence inside" not in text
    assert "[asking rules, markers and question box](advisor-asking.md)" in modes


def test_a1_03_adr_0044_is_byte_identical_to_0042_outside_front_matter_change_section_and_marker_sentence():
    adr44 = read(ADR_0044)
    adr42 = read(ADR_0042_SUPERSEDED)

    def normalize(text: str, *, is_42: bool) -> str:
        body = text.split("---\n", 2)[2]
        # Drop the heading line and the "What changed and why" section; keep from "## Context" onward.
        body = "## Context" + body.split("## Context", 1)[1]
        if is_42:
            body = body.replace("(../../../template/", "(../../template/")
            body = body.replace(
                'The recommended option reads `✅ a) (Recommended) ...`; a "do not do this" verdict reads '
                '`❌ Advise against: ...` and is never an option line.',
                "<MARKER_SENTENCE>",
            )
        else:
            body = body.replace("(../../../template/", "(../../template/")
            body = body.replace(
                'The recommended option reads `✅ a) (Recommended) ...`, while the advisor puts its confidence '
                'inside the marker (`✅ a) (Recommended, high)`) only on recommended decision options (never on '
                'clarifying readings or grant questions, stating what would settle a `medium` or `low` '
                'recommendation on the same option, and with each recommended option in a multi-select carrying '
                'its own); a "do not do this" verdict reads `❌ Advise against: ...` and is never an option line.',
                "<MARKER_SENTENCE>",
            )
        return body

    assert "<MARKER_SENTENCE>" in normalize(adr42, is_42=True)
    assert "<MARKER_SENTENCE>" in normalize(adr44, is_42=False)
    assert normalize(adr44, is_42=False) == normalize(adr42, is_42=True)


def test_a1_04_settling_check_required_for_medium_and_low_and_shown_in_example():
    modes = read(MODES)
    flat_modes = flat(modes)
    assert re.search(
        r"`medium` or `low` recommendation also says in plain words what would settle it \(\"surer once …\"\) on the same option",
        flat_modes,
    )
    assert re.search(r"for `medium` or `low`, what would settle it:", flat(read(RECOMMENDATIONS)))
    medium_lines = [line for line in read(CHAT).splitlines() if "(Recommended, medium)" in line]
    assert medium_lines, "expected a medium recommendation example in the chat form"
    for line in medium_lines:
        assert "surer once" in line.lower(), line


def test_a1_05_evidence_rubric_and_hard_ceiling():
    modes = read(MODES)
    confidence_section = read(RECOMMENDATIONS).split("- **Confidence.**", 1)[1]
    flat_conf = flat(confidence_section)
    assert "from the evidence behind it—not how sure you feel, nor how good the idea is" in flat_conf
    assert "`high`: grounded in sources checked directly in this session" in flat_conf
    assert "`medium`: partly grounded" in flat_conf
    assert "`low`: judgment only" in flat_conf
    assert re.search(
        r"Hard ceiling: a recommendation whose deciding fact was not checked directly in this session .* is never `high`",
        flat_conf,
    )


def test_a1_06_multi_select_example_carries_confidence_on_every_recommended_option():
    b2_block = read(CHAT).split("B2. Decide (pick any):** Which checks", 1)[1].split("❌", 1)[0]
    rec_lines = [line for line in b2_block.splitlines() if line.startswith("- ✅ ")]
    assert len(rec_lines) >= 2, rec_lines
    for line in rec_lines:
        assert re.match(r"^- ✅ \*\*[a-z]\) \(Recommended, (?:high|medium|low)\) ", line), line
        if "(Recommended, medium)" in line or "(Recommended, low)" in line:
            assert "surer once" in line.lower(), line


def test_a1_07_no_live_link_points_to_0042_and_index_points_to_0055():
    index = read(DECISIONS_INDEX)
    current = index.split("## Current", 1)[1].split("## Superseded", 1)[0]
    superseded = index.split("## Superseded", 1)[1]
    assert "[0066](0066-asking-and-authority.md)" in current
    assert "0042-asking-and-authority.md" not in current
    assert "0049-asking-and-authority.md" not in current
    for num in ("0016", "0023", "0028", "0029", "0036", "0041", "0042", "0044", "0049"):
        row = next(line for line in superseded.splitlines() if line.startswith(f"| [{num}]"))
        assert "[0066](0066-asking-and-authority.md)" in row, row

    for folder in ("docs", "template"):
        for path in sorted((ROOT / folder).rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            for match in re.finditer(r"[^\s()]*0042-asking-and-authority\.md", text):
                target = match.group(0)
                assert "superseded/0042-asking-and-authority.md" in target, (path, target)


def test_a1_10_no_vendor_or_model_names_in_touched_template_files():
    ask_section = read(ROOT_TEMPLATE).split("## Ask, don't assume", 1)[1].split("## Hard rules", 1)[0]
    for label, text in ((MODES, read(MODES)), (CHAT, read(CHAT)), (PROTOCOL, read(PROTOCOL)), (ROOT_TEMPLATE + " Ask", ask_section)):
        lower = text.lower()
        for token in TOOL_TOKENS:
            assert token not in lower, (label, token)


def test_a1_11_marker_stays_one_line_at_option_start_in_users_language():
    chat = read(CHAT)
    questions = flat(read("template/agents/components/advisor-asking.md"))
    assert "Put `✅` and the confidence at the start of the recommended option, on one line." in chat
    assert "in the user's language" in questions and "Localize every label" in questions
    for line in chat.splitlines():
        if "✅" in line and "`✅" not in line:
            assert line.startswith("- ✅ **"), line
