"""The `extreme` advisor intensity and its question-family reference.

Pins the intensity line, the nine families in order, the load-only-in-extreme scope, the 18-question
ceiling and the filter-off rule limited to technical design. A small in-memory mutation test proves the
validators fail when a family or the scope is removed.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = "template/agents/skills/advisor-partner/"
FAMILIES = (
    "Framing",
    "Appetite and non-goals",
    "Quality scenarios and red lines",
    "Core flows",
    "Options and trade-offs",
    "Devil's advocate and rabbit holes",
    "Cross-cutting concerns and operations",
    "Consequences and reversibility",
    "Proof of done",
)


def read(path: str) -> str:
    return (ROOT / SKILL_DIR / path).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def has(text: str, pattern: str) -> None:
    assert re.search(pattern, flat(text), re.I), pattern


def extreme_bullet(modes: str) -> str:
    lines = [line for line in modes.splitlines() if line.startswith("- **extreme**")]
    assert len(lines) == 1, "expected exactly one extreme bullet in modes.md"
    return lines[0]


def check_intensity_line(skill: str) -> None:
    has(skill, r"`normal` stops when the must-haves .* settled.*`long`.*every branch is closed, edge cases included"
               r"; `extreme`, which only the user picks, is `long` with technical-design choices passing the owner-decision filter \(the user wants to decide them\) and the nine "
               r"question families walked \(\[families\]\(references/question-families\.md\), loaded only then\)")


def check_families(reference: str) -> None:
    headings = re.findall(r"(?m)^(\d)\. \*\*(.+?)\.\*\*", reference)
    assert [(int(n), name) for n, name in headings] == list(enumerate(FAMILIES, 1)), headings
    for number in range(1, 10):
        block = re.search(rf"(?ms)^{number}\. \*\*.*?(?=^\d\. \*\*|\Z)", reference).group(0)
        assert "Purpose:" in block, f"family {number} has no purpose"
        examples = [line for line in block.splitlines() if line.startswith("   - ")]
        assert 2 <= len(examples) <= 4, f"family {number} has {len(examples)} examples"
    has(reference, r"The families steer what you research and check; they are not a script of questions for the user")
    has(reference, r"The examples below prompt your own research and are not text to send")
    has(reference, r"Every question a family produces is written in the usual format of \[modes\]\(modes\.md\): a clarifying "
                   r"question with lettered readings and no recommendation, or a decision question with researched options and a marked recommendation\. "
                   r"The two open outcome questions of \[modes\]\(modes\.md\) are asked as usual")
    has(reference, r"Technical design, which the `extreme` rule of \[modes\]\(modes\.md\) covers, is how the result is built or arranged: "
                   r"in software, its structure, data, interfaces and tooling; elsewhere, its structure, method, materials or format\. "
                   r"What the result is for, what it says and who it serves are not technical design: they follow the owner-decision filter as usual")
    for number in (5, 6, 8):
        block = re.search(rf"(?ms)^{number}\. \*\*.*?(?=^\d\. \*\*|\Z)", reference).group(0)
        assert re.search(r"Purpose: [^\n]*(research|attack|work out)", block), f"family {number} does not start with research"
        examples = [line for line in block.splitlines() if line.startswith("   - ")]
        assert all(line.rstrip().endswith(("(clarifying)", "question)", "question, with a recommendation)",
                                           "question, the failure modes as options)")) for line in examples), \
            f"family {number} has an example that is neither a clarifying nor a decision question"
    assert "bet is the first thing to go wrong" not in reference
    has(reference, r"fit a house renovation, a course or a policy as well as a program")


def check_research_floor(modes: str) -> None:
    has(modes, r"Anything outside the repo, or intensity `long` or `extreme`, also needs current primary sources from outside")


def check_load_scope(reference: str, modes: str, skill: str) -> None:
    has(reference, r"Load this file only when the intensity is `extreme`; in `normal` and `long` it stays unread")
    has(extreme_bullet(modes), r"which you load only in `extreme`")
    # No other always-loaded file links the reference except the single `extreme` clause in SKILL.md.
    assert skill.count("question-families.md") == 1
    assert "question-families" not in modes.replace(extreme_bullet(modes), "")


def check_ceiling_and_filter(modes: str) -> None:
    bullet = extreme_bullet(modes)
    has(bullet, r"Rounds still hold at most 18 questions, and Confirm is unchanged")
    has(bullet, r"the owner-decision filter \(`agents/protocols/escalation\.md`\) stays on, and every technical-design choice, "
                r"meaning how the result is built or arranged \(in software its structure, data, interfaces and tooling; elsewhere its structure, "
                r"method, materials or format; what the result is for, what it says and who it serves are not technical design\), passes it through criterion 3 \(facts only the human has\), because "
                r"by picking `extreme` the user says they want to decide those choices and that preference is a fact only they have")
    assert "is off for" not in bullet
    has(bullet, r"Advisor-decided becomes a decision question with researched options, in the usual format")
    has(bullet, r"choices outside technical design follow the filter as usual")
    has(bullet, r"Only the user picks `extreme`; you never choose it")
    has(bullet, r"Picking it is the user speaking about technical design: they ask to decide those choices themselves, "
                r"so asking them does not break the protocol's \"Other decisions\", which covers choices nobody spoke about")
    has(modes, r"3 topics x 6 questions = 18")


def test_the_intensity_line_names_extreme_and_links_the_reference():
    check_intensity_line(read("SKILL.md"))
    assert (ROOT / SKILL_DIR / "references/question-families.md").is_file()


def test_the_nine_families_are_in_order_with_purposes_and_examples():
    check_families(read("references/question-families.md"))


def test_the_reference_loads_only_in_extreme():
    check_load_scope(read("references/question-families.md"), read("references/modes.md"), read("SKILL.md"))


def test_the_ceiling_and_the_filter_rule_are_scoped():
    check_ceiling_and_filter(read("references/modes.md"))


def test_step_5_points_to_modes_for_extreme():
    check_step5(read("SKILL.md"))


def check_step5(skill: str) -> None:
    has(skill, r"ask only about intent and owner-filter choices \(in `extreme`, technical design included, see \[modes\]\(references/modes\.md\)\)")


def test_the_plan_template_lists_extreme():
    has(read("assets/plan.md"), r"intensity: <normal\|long\|extreme>")


def test_no_tool_vendor_or_model_names_in_the_reference():
    text = read("references/question-families.md").lower()
    for token in ("claude", "anthropic", "openai", "gpt", "gemini", "codex", "opus", "sonnet", "haiku"):
        assert token not in text, token


def test_extreme_keeps_the_research_floor_and_the_outcome_questions():
    check_research_floor(read("references/modes.md"))


def test_the_validators_reject_mutations():
    skill, modes, reference = read("SKILL.md"), read("references/modes.md"), read("references/question-families.md")

    dropped = reference.replace("9. **Proof of done.**", "9. **Done.**", 1)
    assert dropped != reference
    with pytest.raises(AssertionError):
        check_families(dropped)

    swapped = reference.replace("3. **Quality scenarios and red lines.**", "3. **Core flows.**", 1)
    with pytest.raises(AssertionError):
        check_families(swapped)

    for old, new in (
        ("Load this file only when the intensity is `extreme`; in `normal` and `long` it stays unread",
         "Load this file in any intensity"),
    ):
        assert old in reference
        with pytest.raises(AssertionError):
            check_load_scope(reference.replace(old, new, 1), modes, skill)

    with pytest.raises(AssertionError):
        check_load_scope(reference, modes, skill + "\nSee [families](references/question-families.md).")
    with pytest.raises(AssertionError):
        check_load_scope(reference, modes.replace("which you load only in `extreme`", "which you load always", 1), skill)

    boundary = "(in software its structure, data, interfaces and tooling; elsewhere its structure, method, materials or format; what the result is for, what it says and who it serves are not technical design)"
    assert boundary in modes
    with pytest.raises(AssertionError):
        check_ceiling_and_filter(modes.replace(boundary, "", 1))
    unscoped = modes.replace("every technical-design choice, meaning how the result is built or arranged " + boundary + ", passes it", "every choice passes it", 1)
    assert unscoped != modes
    with pytest.raises(AssertionError):
        check_ceiling_and_filter(unscoped)
    with pytest.raises(AssertionError):
        check_ceiling_and_filter(modes.replace("at most 18 questions", "at most 36 questions", 1))
    with pytest.raises(AssertionError):
        check_intensity_line(skill.replace("is `long` with technical-design choices", "is `normal` with technical-design choices", 1))

    with pytest.raises(AssertionError):
        check_ceiling_and_filter(modes.replace("passes it through criterion 3 (facts only the human has)", "passes it", 1))
    with pytest.raises(AssertionError):
        check_ceiling_and_filter(modes.replace("stays on, and every", "is off, and every", 1))
    with pytest.raises(AssertionError):
        check_step5(skill.replace("technical design included, ", "", 1))
    with pytest.raises(AssertionError):
        check_intensity_line(skill.replace("which only the user picks, ", "", 1))
    with pytest.raises(AssertionError):
        check_ceiling_and_filter(modes.replace("Only the user picks `extreme`; you never choose it.", "", 1))
    with pytest.raises(AssertionError):
        check_ceiling_and_filter(modes.replace("which covers choices nobody spoke about", "which covers other choices", 1))
    with pytest.raises(AssertionError):
        check_families(reference.replace("they are not a script of questions for the user", "they are a script", 1))
    with pytest.raises(AssertionError):
        check_families(reference.replace("- Which failure would you not forgive, whatever else is gained? (clarifying)",
                                         "- What would you bet is the first thing to go wrong?", 1))
    with pytest.raises(AssertionError):
        check_families(reference.replace("what it says and who it serves are not technical design: they follow", "what it says is technical design too: they follow", 1))
    with pytest.raises(AssertionError):
        check_families(reference.replace("elsewhere, its structure, method, materials or format", "elsewhere, anything", 1))
    with pytest.raises(AssertionError):
        check_families(reference.replace("are not text to send", "may be sent as they are", 1))
    with pytest.raises(AssertionError):
        check_families(reference.replace("a clarifying question with lettered readings and no recommendation, or a decision question with researched options and a marked recommendation", "a question", 1))
    with pytest.raises(AssertionError):
        check_research_floor(modes.replace("intensity `long` or `extreme`, also", "intensity `long`, also", 1))
    with pytest.raises(AssertionError):
        check_families(reference.replace("The two open outcome questions of [modes](modes.md) are asked as usual.", "", 1))
    with pytest.raises(AssertionError):
        check_families(reference.replace("Every question a family produces", "Every question that reaches the user", 1))
    with pytest.raises(AssertionError):
        check_families(reference.replace("research the real alternatives", "ask the owner for the alternatives", 1))
