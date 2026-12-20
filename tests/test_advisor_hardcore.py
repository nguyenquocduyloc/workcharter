"""The `hardcore` advisor intensity and its question-family reference.

Pins the intensity line, the nine families in order, the load-only-in-hardcore-or-extreme scope, the
18-question ceiling and frontier rule, the filter-on rule for technical design, practitioner-level
domain dialogue, the advisor picking agents and models from the user's own mapping with no new
authority, and no unallowed `extreme` intensity references outside the defined `extreme` clauses. A
small in-memory mutation test proves the validators fail when any rule or scope is removed.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = "template/agents/skills/advisor-partner/"
TOUCHED_FILES = (
    "SKILL.md",
    "references/modes.md",
    "references/question-families.md",
    "assets/plan.md",
)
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
TOOL_TOKENS = (
    "openai",
    "gpt",
    "chatgpt",
    "codex",
    "o1",
    "o3",
    "o4",
    "anthropic",
    "claude",
    "opus",
    "sonnet",
    "haiku",
    "google",
    "gemini",
    "deepmind",
    "meta",
    "llama",
    "mistral",
    "mixtral",
    "deepseek",
    "qwen",
    "alibaba",
    "kimi",
    "moonshot",
    "glm",
    "zhipu",
    "grok",
    "xai",
    "cohere",
    "command-r",
    "perplexity",
    "copilot",
    "cursor",
    "opencode",
    "windsurf",
    "antigravity",
)
NON_LATIN_RE = re.compile(
    r"[\u0400-\u04ff\u0590-\u05ff\u0600-\u06ff\u0900-\u097f\u0e00-\u0e7f"
    r"\u1100-\u11ff\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]"
)
ATTRIBUTED_QUOTE_PATTERNS = (
    re.compile(
        r'\b(?:said|wrote)\s*[:,]?\s*(?:["\u201c][^"\u201d\n]+["\u201d]|(?<!\w)[\'\u2018][^\'\u2019\n]{2,}[\'\u2019])',
        re.I,
    ),
    re.compile(
        r"\b(?:(?:the\s+)?(?:owner|user|human)\s+(?:said|wrote|told|asked|replied)"
        r"|in\s+(?:their|the\s+(?:owner|user)'s)\s+(?:own\s+)?words)\b[^.!?\n]*"
        r'(?:["\u201c][^"\u201d\n]+["\u201d]|(?<!\w)[\'\u2018][^\'\u2019\n]{2,}[\'\u2019])',
        re.I,
    ),
    re.compile(
        r'(?:["\u201c][^"\u201d\n]+["\u201d]|(?<!\w)[\'\u2018][^\'\u2019\n]{2,}[\'\u2019])'
        r"[^.!?\n]*\b(?:the\s+)?(?:owner|user|human)\s+(?:said|wrote)\b",
        re.I,
    ),
)


def read(path: str) -> str:
    return (ROOT / SKILL_DIR / path).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def has(text: str, pattern: str) -> None:
    assert re.search(pattern, flat(text), re.I), pattern


def hardcore_bullet(modes: str) -> str:
    lines = [line for line in modes.splitlines() if line.startswith("- **hardcore**")]
    assert len(lines) == 1, "expected exactly one hardcore bullet in modes.md"
    return lines[0]


def check_intensity_line(skill: str) -> None:
    has(
        skill,
        r"`normal` stops when the must-haves .* settled.*`long`.*every branch is closed, edge cases included"
        r"; `hardcore`, which only the user picks, is `long` with technical-design choices \(technique, flow and architecture\) "
        r"passing the owner-decision filter \(the user wants to decide them\), practitioner-level domain dialogue, "
        r"and the nine question families walked \(\[families\]\(references/question-families\.md\), loaded only in `hardcore` or `extreme`\), "
        r"while the advisor picks the agents and models from the user's own model mapping",
    )


def check_families(reference: str) -> None:
    has(reference, r"^# Question families \(only in `hardcore` and `extreme`\)")
    headings = re.findall(r"(?m)^(\d)\. \*\*(.+?)\.\*\*", reference)
    assert [(int(n), name) for n, name in headings] == list(enumerate(FAMILIES, 1)), headings
    for number in range(1, 10):
        block = re.search(rf"(?ms)^{number}\. \*\*.*?(?=^\d\. \*\*|\Z)", reference).group(0)
        assert "Purpose:" in block, f"family {number} has no purpose"
        examples = [line for line in block.splitlines() if line.startswith("   - ")]
        assert 2 <= len(examples) <= 4, f"family {number} has {len(examples)} examples"
    assert (
        "Walk the nine families in this order, as frontier rounds ([modes](modes.md))."
    ) in flat(reference)
    has(reference, r"The families steer what you research and check; they are not a script of questions for the user")
    has(reference, r"The examples below prompt your own research and are not text to send")
    has(
        reference,
        r"Every question a family produces is written in the usual format of \[modes\]\(modes\.md\): a clarifying "
        r"question with lettered readings and no recommendation, or a decision question with researched options and a marked recommendation\. "
        r"The two open outcome questions of \[modes\]\(modes\.md\) are asked as usual",
    )
    has(
        reference,
        r"Technical design, which the `hardcore` rule of \[modes\]\(modes\.md\) covers, is technique, flow and architecture — how the result is built or arranged: "
        r"in software, its structure, data, interfaces and tooling; elsewhere, its structure, method, materials or format\. "
        r"What the result is for, what it says and who it serves are not technical design: they follow the owner-decision filter as usual",
    )
    for number in (5, 6, 8):
        block = re.search(rf"(?ms)^{number}\. \*\*.*?(?=^\d\. \*\*|\Z)", reference).group(0)
        assert re.search(r"Purpose: [^\n]*(research|attack|work out)", block), f"family {number} does not start with research"
        examples = [line for line in block.splitlines() if line.startswith("   - ")]
        assert all(
            line.rstrip().endswith((
                "(clarifying)",
                "question)",
                "question, with a recommendation)",
                "question, the failure modes as options)",
            ))
            for line in examples
        ), f"family {number} has an example that is neither a clarifying nor a decision question"
    assert "bet is the first thing to go wrong" not in reference
    has(reference, r"fit a house renovation, a course or a policy as well as a program")


def check_research_floor(modes: str) -> None:
    has(
        modes,
        r"Anything outside the repo, or intensity `long` or above \(`long`, `hardcore` or `extreme`\), "
        r"also needs current primary sources from outside",
    )


def check_load_scope(reference: str, modes: str, skill: str) -> None:
    assert (
        "Load this file only when the intensity is `hardcore` or `extreme`; "
        "in `normal` and `long` it stays unread."
    ) in flat(reference)
    assert (
        "Second, walk the nine families of [question-families](question-families.md), "
        "which you load only in `hardcore` or `extreme`."
    ) in flat(hardcore_bullet(modes))
    # Neither always-loaded file links the reference outside the single `hardcore`-or-`extreme` clause in SKILL.md and modes.md.
    assert skill.count("question-families.md") == 1
    assert "question-families" not in modes.replace(hardcore_bullet(modes), "")


def check_ceiling_and_filter(modes: str) -> None:
    bullet = hardcore_bullet(modes)
    has(bullet, r"Rounds still keep the frontier rule and hold at most 18 questions, and Confirm runs as below")
    has(
        bullet,
        r"the owner-decision filter \(`agents/protocols/escalation\.md`\) stays on, and every technical-design choice — technique, flow and architecture, "
        r"meaning how the result is built or arranged \(in software its structure, data, interfaces and tooling; elsewhere its structure, "
        r"method, materials or format; what the result is for, what it says and who it serves are not technical design\) — passes it through criterion 3 \(facts only the human has\), because "
        r"by picking `hardcore` the user says they want to decide those choices and that preference is a fact only they have",
    )
    assert "is off for" not in bullet
    has(bullet, r"Advisor-decided becomes a decision question with researched options, in the usual format")
    has(bullet, r"choices outside technical design follow the filter as usual")
    has(bullet, r"Only the user picks `hardcore`; you never choose it")
    has(
        bullet,
        r"Picking it is the user speaking about technical design: they ask to decide those choices themselves, "
        r"so asking them does not break the protocol's \"Other decisions\", which covers choices nobody spoke about",
    )
    has(modes, r"3 topics x 6 questions = 18")


def check_domain_dialogue_and_model_mapping(modes: str, skill: str) -> None:
    bullet = hardcore_bullet(modes)
    has(
        bullet,
        r"add practitioner-level domain dialogue because the technical choices need it "
        r"\(the domain checklists in \"Before you recommend\" still apply\)",
    )
    has(
        bullet,
        r"The advisor still picks the agents and models from the user's own model mapping \(\[models\]\(models\.md\)\) "
        r"and records them as usual in the plan's `## Implementation` section; "
        r"choosing from the mapping grants no new authority to spend or change accounts",
    )
    has(skill, r"practitioner-level domain dialogue")
    has(skill, r"advisor picks the agents and models from the user's own model mapping")


def check_step5(skill: str) -> None:
    has(
        skill,
        r"ask only about intent and owner-filter choices \(in `hardcore` and `extreme`, technical design included, "
        r"and in `extreme` its four co-decided areas too, see \[modes\]\(references/modes\.md\)\)",
    )


def check_no_extreme_left(skill: str, modes: str, reference: str, plan: str) -> None:
    intensity_line = next(line for line in skill.splitlines() if line.startswith("- **Intensity**:"))
    skill_before_extreme = intensity_line.split("; `extreme`", 1)[0].replace(
        "loaded only in `hardcore` or `extreme`",
        "loaded only in `hardcore`",
        1,
    )
    skill_outside_intensity = skill.replace(intensity_line, "", 1).replace(
        "in `hardcore` and `extreme`, technical design included, and in `extreme` its four co-decided areas too",
        "",
        1,
    )
    intensity_section = modes.split("## Intensity\n", 1)[1].split("\n## ", 1)[0]
    modes_outside_intensity = modes.replace(intensity_section, "", 1).replace(
        "intensity `long` or above (`long`, `hardcore` or `extreme`)",
        "intensity `long` or `hardcore`",
        1,
    )
    hardcore_line = hardcore_bullet(modes).replace(
        "which you load only in `hardcore` or `extreme`",
        "which you load only in `hardcore`",
        1,
    )
    reference_outside = (
        reference.replace("# Question families (only in `hardcore` and `extreme`)", "# Question families (only in `hardcore`)", 1)
        .replace("intensity is `hardcore` or `extreme`", "intensity is `hardcore`", 1)
    )
    plan_outside_intensity = re.sub(r"^intensity: <normal\|long\|hardcore\|extreme>$", "", plan, count=1, flags=re.M).replace(
        "delegated at `extreme` (naming the user's delegation)",
        "",
        1,
    )
    for name, text in (
        ("SKILL.md (hardcore clause)", skill_before_extreme),
        ("SKILL.md (outside intensity line)", skill_outside_intensity),
        ("modes.md (hardcore bullet)", hardcore_line),
        ("modes.md (outside ## Intensity)", modes_outside_intensity),
        ("question-families.md", reference_outside),
        ("plan.md (outside intensity field)", plan_outside_intensity),
    ):
        assert not re.search(r"\bextreme\b", text, re.I), f"`extreme` left in {name}"


RESERVED_ID_PHRASES = (
    "reserved ids `O1` (purpose) and `O2` (picture)",
    "the user answers `O1: <text>`",
    "in Explain, `O1` then `O2`, before the Explain phase",
)
RESERVED_ID_SPAN = re.compile(r"`O[12](?:: <text>)?`")


def check_no_tool_vendor_or_model_names(text: str, name: str = "text") -> None:
    """Fail if any vendor or model token appears as a case-insensitive whole word.

    `O1` is a model token; `O2` is not in the token list. The advisor's reserved question ids
    may appear only in the three exact phrases in references/modes.md, so those phrases, once
    each, are the only exemption: a bare, inline or embedded O1 anywhere else still fails.
    """
    if name == "references/modes.md":
        for phrase in RESERVED_ID_PHRASES:
            text = text.replace(phrase, RESERVED_ID_SPAN.sub("", phrase), 1)
    for token in TOOL_TOKENS:
        assert not re.search(rf"\b{re.escape(token)}\b", text, re.I), (name, token)


def check_no_owner_quotes_or_non_latin(text: str, name: str = "text") -> None:
    """Fail on non-Latin script or attributed owner/user quotations."""
    assert not NON_LATIN_RE.search(text), f"non-Latin text in {name}"
    for pattern in ATTRIBUTED_QUOTE_PATTERNS:
        match = pattern.search(text)
        assert not match, f"attributed quotation in {name}: {match.group(0)}"


def test_the_intensity_line_names_hardcore_and_links_the_reference():
    check_intensity_line(read("SKILL.md"))
    assert (ROOT / SKILL_DIR / "references/question-families.md").is_file()


def test_the_nine_families_are_in_order_with_purposes_and_examples():
    check_families(read("references/question-families.md"))


def test_the_reference_loads_only_in_hardcore_or_extreme():
    check_load_scope(read("references/question-families.md"), read("references/modes.md"), read("SKILL.md"))


def test_the_ceiling_frontier_and_filter_rule_are_scoped():
    check_ceiling_and_filter(read("references/modes.md"))


def test_domain_dialogue_and_agent_model_mapping_with_no_new_authority():
    check_domain_dialogue_and_model_mapping(read("references/modes.md"), read("SKILL.md"))


def test_step_5_points_to_modes_for_hardcore():
    check_step5(read("SKILL.md"))


def test_the_plan_template_lists_hardcore_and_no_extreme_remains():
    plan = read("assets/plan.md")
    has(plan, r"intensity: <normal\|long\|hardcore\|extreme>")
    check_no_extreme_left(read("SKILL.md"), read("references/modes.md"), read("references/question-families.md"), plan)


def test_no_tool_vendor_or_model_names_in_touched_files():
    for rel in TOUCHED_FILES:
        check_no_tool_vendor_or_model_names(read(rel), rel)


def test_vendor_check_rejects_negative_fixtures():
    reference = read("references/question-families.md")
    with pytest.raises(AssertionError):
        check_no_tool_vendor_or_model_names(reference + "\nUse DeepSeek.\n", "question-families.md")
    for token in TOOL_TOKENS:
        with pytest.raises(AssertionError):
            check_no_tool_vendor_or_model_names(f"Use {token.upper()} here.", token)
    check_no_tool_vendor_or_model_names("metadata:\n  invocation: user\nCheck: `<command>`.\n", "safe-words")


def test_vendor_check_exempts_only_the_modes_reserved_id_phrases():
    modes = read("references/modes.md")
    for phrase in RESERVED_ID_PHRASES:
        assert phrase in modes, phrase
    check_no_tool_vendor_or_model_names(modes, "references/modes.md")
    for bad in (
        "Use O1 as the builder model.",
        "Use `O1` as the builder model.",
        "model: `O1`",
        "`model:\nO1`",
        "`O1` then `O1`",
    ):
        with pytest.raises(AssertionError):
            check_no_tool_vendor_or_model_names(modes + "\n" + bad, "references/modes.md")
    with pytest.raises(AssertionError):
        check_no_tool_vendor_or_model_names(RESERVED_ID_PHRASES[0], "SKILL.md")


def test_no_attributed_owner_quotes_or_non_latin_in_touched_files():
    for rel in TOUCHED_FILES:
        check_no_owner_quotes_or_non_latin(read(rel), rel)


def test_privacy_check_rejects_negative_fixtures():
    reference = read("references/question-families.md")
    samples = (
        'Owner said "Use the blue folder."',
        'The user said: "Use the blue folder."',
        'User wrote "Use the blue folder."',
        'In their words, "Use the blue folder."',
        'She said "Use the blue folder."',
        'He wrote "Use the blue folder."',
        "Owner said 'Use the blue folder.'",
        '"Use the blue folder," the owner said.',
        "日本語のメモ",
    )
    for sample in samples:
        with pytest.raises(AssertionError):
            check_no_owner_quotes_or_non_latin(reference + f"\n{sample}\n", "question-families.md")
    check_no_owner_quotes_or_non_latin(reference, "question-families.md")
    check_no_owner_quotes_or_non_latin(read("references/modes.md"), "modes.md")


def test_hardcore_keeps_the_research_floor_and_the_outcome_questions():
    check_research_floor(read("references/modes.md"))


def test_the_validators_reject_mutations():
    skill, modes, reference, plan = (
        read("SKILL.md"),
        read("references/modes.md"),
        read("references/question-families.md"),
        read("assets/plan.md"),
    )

    dropped = reference.replace("9. **Proof of done.**", "9. **Done.**", 1)
    assert dropped != reference
    with pytest.raises(AssertionError):
        check_families(dropped)

    swapped = reference.replace("3. **Quality scenarios and red lines.**", "3. **Core flows.**", 1)
    with pytest.raises(AssertionError):
        check_families(swapped)

    for old, new in (
        ("Load this file only when the intensity is `hardcore` or `extreme`; in `normal` and `long` it stays unread",
         "Load this file in any intensity"),
        ("Load this file only when the intensity is `hardcore` or `extreme`; in `normal` and `long` it stays unread",
         "Load this file only when the intensity is `extreme`; in `normal` and `long` it stays unread"),
    ):
        assert old in reference
        with pytest.raises(AssertionError):
            check_load_scope(reference.replace(old, new, 1), modes, skill)

    with pytest.raises(AssertionError):
        check_families(reference.replace("# Question families (only in `hardcore` and `extreme`)", "# Question families (only in `extreme`)", 1))
    with pytest.raises(AssertionError):
        check_load_scope(reference, modes, skill + "\nSee [families](references/question-families.md).")
    with pytest.raises(AssertionError):
        check_load_scope(reference, modes.replace("which you load only in `hardcore` or `extreme`", "which you load always", 1), skill)
    with pytest.raises(AssertionError):
        check_load_scope(reference, modes.replace("which you load only in `hardcore` or `extreme`", "which you load only in `extreme`", 1), skill)
    with pytest.raises(AssertionError):
        check_load_scope(reference, modes.replace("walk the nine families", "skip the nine families", 1), skill)
    with pytest.raises(AssertionError):
        check_families(reference.replace("Walk the nine families in this order", "Skip the nine families in this order", 1))
    with pytest.raises(AssertionError):
        check_intensity_line(skill.replace("loaded only in `hardcore` or `extreme`", "loaded only in `extreme`", 1))

    boundary = "(in software its structure, data, interfaces and tooling; elsewhere its structure, method, materials or format; what the result is for, what it says and who it serves are not technical design)"
    assert boundary in modes
    with pytest.raises(AssertionError):
        check_ceiling_and_filter(modes.replace(boundary, "", 1))
    unscoped = modes.replace(
        "every technical-design choice — technique, flow and architecture, meaning how the result is built or arranged "
        + boundary + " — passes it",
        "every choice passes it",
        1,
    )
    assert unscoped != modes
    with pytest.raises(AssertionError):
        check_ceiling_and_filter(unscoped)
    with pytest.raises(AssertionError):
        check_ceiling_and_filter(modes.replace("at most 18 questions", "at most 36 questions", 1))
    with pytest.raises(AssertionError):
        check_ceiling_and_filter(modes.replace("keep the frontier rule and ", "", 1))
    with pytest.raises(AssertionError):
        check_intensity_line(skill.replace("is `long` with technical-design choices", "is `normal` with technical-design choices", 1))

    with pytest.raises(AssertionError):
        check_ceiling_and_filter(modes.replace("passes it through criterion 3 (facts only the human has)", "passes it", 1))
    with pytest.raises(AssertionError):
        check_ceiling_and_filter(modes.replace("stays on, and every", "is off, and every", 1))
    with pytest.raises(AssertionError):
        check_step5(skill.replace("technical design included, ", "", 1))
    with pytest.raises(AssertionError):
        check_step5(skill.replace("in `hardcore` and `extreme`, technical design included, and in `extreme` its four co-decided areas too", "in `hardcore`, technical design included", 1))
    with pytest.raises(AssertionError):
        check_intensity_line(skill.replace("which only the user picks, ", "", 1))
    with pytest.raises(AssertionError):
        check_ceiling_and_filter(modes.replace("Only the user picks `hardcore`; you never choose it.", "", 1))
    with pytest.raises(AssertionError):
        check_ceiling_and_filter(modes.replace("which covers choices nobody spoke about", "which covers other choices", 1))
    with pytest.raises(AssertionError):
        check_domain_dialogue_and_model_mapping(modes.replace("practitioner-level domain dialogue", "general dialogue", 1), skill)
    with pytest.raises(AssertionError):
        check_domain_dialogue_and_model_mapping(
            modes.replace("picks the agents and models from the user's own model mapping", "asks the user", 1),
            skill,
        )
    with pytest.raises(AssertionError):
        check_domain_dialogue_and_model_mapping(
            modes.replace("choosing from the mapping grants no new authority to spend or change accounts", "no new rule", 1),
            skill,
        )
    with pytest.raises(AssertionError):
        check_no_extreme_left(skill, modes + "\nextreme\n", reference, plan)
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
        check_research_floor(modes.replace("intensity `long` or above (`long`, `hardcore` or `extreme`), also", "intensity `long`, also", 1))
    with pytest.raises(AssertionError):
        check_research_floor(modes.replace("intensity `long` or above (`long`, `hardcore` or `extreme`), also", "intensity `long` or `hardcore`, also", 1))
    with pytest.raises(AssertionError):
        check_families(reference.replace("The two open outcome questions of [modes](modes.md) are asked as usual.", "", 1))
    with pytest.raises(AssertionError):
        check_families(reference.replace("Every question a family produces", "Every question that reaches the user", 1))
    with pytest.raises(AssertionError):
        check_families(reference.replace("research the real alternatives", "ask the owner for the alternatives", 1))
