"""Decision history, retired policy and tool-neutral fix instructions."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ADR_0055 = "docs/decisions/0055-asking-and-authority.md"
ADR_0049_OLD = "docs/decisions/0049-asking-and-authority.md"
ADR_0049_SUPERSEDED = "docs/decisions/superseded/0049-asking-and-authority.md"
ADR_0044_OLD = "docs/decisions/0044-asking-and-authority.md"
ADR_0044_SUPERSEDED = "docs/decisions/superseded/0044-asking-and-authority.md"
DECISIONS_INDEX = "docs/decisions/README.md"

ORCHESTRATOR_SKILL = "template/agents/skills/orchestrate-work/SKILL.md"
BRIEFS = "template/agents/skills/orchestrate-work/references/briefs.md"
REVIEWER_BRIEF = "template/agents/skills/orchestrate-work/assets/reviewer-brief.md"
REVIEW_WORK = "template/agents/skills/review-work/SKILL.md"
GRANT_AUTHORITY_SKILL = "template/agents/skills/grant-authority/SKILL.md"
GRANT_AUTHORITY_RULES = "template/agents/skills/grant-authority/references/rules.md"
GRANT_RULES = "template/agents/skills/grant/references/rules.md"

TOOL_TOKENS = (
    "anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
    "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini",
    "nguyenquocduyloc", "/users/", "/home/",
)
ADR_CITATION = re.compile(r"\bADR[- ]?0\d{3}\b|decisions/(?:superseded/)?\d{4}")
SHARED_RESERVE_SENTENCE = (
    "The invoker may set, at the grill, a reserve of extra fix rounds (per run, not per pull request), usable only for "
    "non-safety findings and never used for safety or security findings; the grant holder draws it down one round at a "
    "time, extending only the pull-request round budget in force (set at Confirm, default 4), and every other cap and "
    "stop rule still applies: the per-thread cap (3), the grader, fixture and golden-task sub-cap (2), early stop, and "
    "the end time."
)
def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def has(text: str, pattern: str) -> None:
    assert re.search(pattern, flat(text), re.I), pattern


def pins(text: str, *fragments: str) -> None:
    """Each fragment is in the text exactly (whitespace-normalized, case-insensitive), so an edit to it is caught."""
    body = flat(text).lower()
    for fragment in fragments:
        assert flat(fragment).lower() in body, fragment


def section(text: str, heading: str) -> str:
    marker = f"## {heading}\n"
    assert marker in text, f"missing heading: {marker!r}"
    rest = text.split(marker, 1)[1]
    return re.split(r"\n## ", rest, maxsplit=1)[0]


def test_adr_0055_restates_0049_whole_and_points_reserve_to_0048():
    assert not (ROOT / ADR_0044_OLD).exists(), "ADR 0044 must move to docs/decisions/superseded/"
    assert (ROOT / ADR_0044_SUPERSEDED).is_file(), ADR_0044_SUPERSEDED
    assert not (ROOT / ADR_0049_OLD).exists(), "ADR 0049 must move to docs/decisions/superseded/"
    assert (ROOT / ADR_0049_SUPERSEDED).is_file(), ADR_0049_SUPERSEDED
    assert (ROOT / ADR_0055).is_file(), ADR_0055

    adr44 = read(ADR_0044_SUPERSEDED)
    fm44 = adr44.split("---\n", 2)[1]
    assert "status: superseded" in fm44
    assert 'superseded_by: ["0049"]' in fm44
    assert "date: 2026-12-17" in fm44

    adr49 = read(ADR_0049_SUPERSEDED)
    fm49 = adr49.split("---\n", 2)[1]
    assert "status: superseded" in fm49
    assert 'superseded_by: ["0055"]' in fm49
    assert "date: 2026-12-18" in fm49

    adr55 = read(ADR_0055)
    fm55 = adr55.split("---\n", 2)[1]
    assert "status: accepted" in fm55
    assert "decision_makers: human" in fm55
    assert "date: 2026-12-20" in fm55
    assert '"0044"' in fm55 and '"0049"' in fm55 and "supersedes:" in fm55
    assert "# 0055: Asking the human and authority" in adr55
    assert "## What changed and why" in adr55
    has(adr55, r"ADR 0048|0048-fix-loops\.md")
    pins(
        section(adr55, "What changed and why"),
        "It also names deceiving people, content meant to make readers believe something false such as fabricated news "
        "or misleading claims presented as fact, as harm beyond the project, refused whatever the grant, while clearly "
        "labelled fiction, satire and opinion stay allowed and sensational but true content is outside the rule.",
    )

    old_question_sentence = (
        "Open questions carry no marker and no label. "
        "The marker list is closed and used at the start of a line only."
    )
    new_question_sentence = (
        "The closed marker list has five markers, used at the start of a line only, with no other emoji anywhere: "
        "`❓` a clarifying question, `✅` the recommended option, `❌` a \"do not do this\" verdict, `⚠️` followed by "
        "`Risk:` or `UNCONFIRMED:`, and `⭐` only the advisor's two open outcome questions; every other role keeps the "
        "four existing markers. The advisor's open outcome questions carry reserved ids `O1` (purpose) and `O2` "
        "(picture), a short label in the user's language after the id, not bold (`Purpose:`, `Picture:`; "
        "`Mục đích:`, `Hình dung:`), and the marker at line start with the id right after it "
        "(`⭐ O1. Purpose: <question>`); the user answers `O1: <text>`, a `---` line before them sets them apart from "
        "the closed questions, the id and the label carry the meaning, never the glyph alone, and topic letters never "
        "use `O`."
    )
    old_harm_sentence = "Harm beyond the project (third parties, the law, a secret) is never done, whatever the grant."
    new_harm_sentence = (
        "Harm beyond the project (third parties, the law, a secret, deceiving people) is never done, whatever the "
        "grant; deceiving people is content meant to make readers believe something false (fabricated news, "
        "misleading claims presented as fact), refused whatever the grant, while clearly labelled fiction, satire and "
        "opinion stay allowed and sensational but true content is outside this rule."
    )

    def normalize(text: str, *, is_49: bool) -> str:
        body = text.split("---\n", 2)[2]
        body = "## Context" + body.split("## Context", 1)[1]
        if is_49:
            body = body.replace("(../../../template/", "(../../template/")
            body = body.replace("(../0048-fix-loops.md)", "(0048-fix-loops.md)")
            assert old_question_sentence in body
            assert old_harm_sentence in body
            return (body.replace(old_question_sentence, "<QUESTION_SENTENCE>")
                        .replace(old_harm_sentence, "<HARM_SENTENCE>"))
        assert new_question_sentence in body, "missing question format in ADR 0055"
        assert new_harm_sentence in body, "missing harm rule in ADR 0055"
        body = body.replace(new_question_sentence, "<QUESTION_SENTENCE>")
        body = body.replace(new_harm_sentence, "<HARM_SENTENCE>")
        assert "Under [ADR 0048](0048-fix-loops.md): " + SHARED_RESERVE_SENTENCE in body, \
            "missing reserve sentence in ADR 0055"
        return body

    reserve = "Under [ADR 0048](0048-fix-loops.md): " + SHARED_RESERVE_SENTENCE
    assert normalize(adr55, is_49=False).replace(reserve, "<RESERVE_SENTENCE>") == \
           normalize(adr49, is_49=True).replace(reserve, "<RESERVE_SENTENCE>")

    reserve_line = next(
        line for line in adr55.splitlines() if line.startswith("- **Delegation and review findings.**")
    )
    has(reserve_line, r"0048|ADR 0048")
    assert SHARED_RESERVE_SENTENCE in flat(reserve_line)
    assert "6 fix loops" not in reserve_line
    assert "past 6" not in reserve_line


def test_asking_and_authority_index_and_live_links():
    index = read(DECISIONS_INDEX)
    current = index.split("## Current", 1)[1].split("## Superseded", 1)[0]
    superseded = index.split("## Superseded", 1)[1]

    assert "[0055](0055-asking-and-authority.md)" in current
    assert "0044-asking-and-authority.md" not in current
    assert "0049-asking-and-authority.md" not in current

    assert "| [0044](superseded/0044-asking-and-authority.md) | Asking the human and authority | [0055](0055-asking-and-authority.md) |" in superseded
    assert "| [0049](superseded/0049-asking-and-authority.md) | Asking the human and authority | [0055](0055-asking-and-authority.md) |" in superseded
    for num in ("0016", "0023", "0028", "0029", "0036", "0041", "0042"):
        row = next(line for line in superseded.splitlines() if line.startswith(f"| [{num}]"))
        assert "[0055](0055-asking-and-authority.md)" in row, row
        assert "(0044-asking-and-authority.md)" not in row, row

    for folder in ("docs", "template"):
        for path in sorted((ROOT / folder).rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(ROOT).as_posix()
            if rel.startswith(("docs/decisions/superseded/", "docs/maintainers/release-notes/")):
                continue
            for match in re.finditer(r"[^\s()]*0044-asking-and-authority\.md", text):
                target = match.group(0)
                assert "superseded/0044-asking-and-authority.md" in target, (path, target)
            for match in re.finditer(r"[^\s()]*0049-asking-and-authority\.md", text):
                target = match.group(0)
                assert "superseded/0049-asking-and-authority.md" in target, (path, target)


def test_modified_template_files_stay_tool_neutral_and_cite_no_adrs():
    for rel in (
        ORCHESTRATOR_SKILL,
        BRIEFS,
        REVIEWER_BRIEF,
        REVIEW_WORK,
        GRANT_AUTHORITY_SKILL,
        GRANT_AUTHORITY_RULES,
        GRANT_RULES,
    ):
        text = read(rel)
        lowered = text.lower()
        for token in TOOL_TOKENS:
            assert token not in lowered, (rel, token)
        assert not ADR_CITATION.search(text), f"{rel} must not cite a root ADR"
