"""Shared text-normalization and affirmative-oracle helpers for skill and rule tests."""

import re

SENTENCE_NEGATION_RE = re.compile(
    r"^\s*(?:[-*]|\d+\.)?\s*(?:skip\b(?:\s+and\b|\s+this\b|\s*:)?|do\s+not\b|don't\b|never\b|omit\b|ignore\b|avoid\b|need\s+not\b|may\s+skip\b|stop\s+following\b)",
    re.I,
)


def without_integration_names(text: str) -> str:
    """Drop the portability checker's annotations, so a rule pin reads the rule. The annotations and the
    fallbacks they call for are pinned in tests/test_orchestrate_standalone.py."""
    return re.sub(r" \(optional integration: [a-z0-9-]+\)", "", text)


def flat(text: str) -> str:
    """Collapse arbitrary whitespace runs to single spaces."""
    return " ".join(text.split())


def assert_affirmative_clause(raw_text: str, pattern: str) -> None:
    """Require a complete Markdown paragraph or list item with its original indentation."""
    for clause in re.split(r"\n[ \t]*\n|\n(?=[ \t]*(?:[-*+]|\d+\.)[ \t])", raw_text):
        clause = clause.strip("\n")
        body = clause.lstrip(" \t")
        indent = clause[: len(clause) - len(body)]
        if re.fullmatch(pattern, indent + flat(body), re.I):
            return
    raise AssertionError(f"no affirmative Markdown clause matches {pattern!r}")


def _line_norm(text: str) -> str:
    return "\n".join(" ".join(line.split()) for line in text.splitlines())


def assert_not_negated(raw_text: str, pattern: str) -> None:
    """Fail if the sentence or line containing `pattern` begins with a negation prefix."""
    ln_text = _line_norm(raw_text)
    m = re.search(pattern.replace(" ", r"\s+"), ln_text, re.I)
    if m is None:
        return
    line_start = ln_text.rfind("\n", 0, m.start()) + 1
    dot_pos = ln_text.rfind(". ", line_start, m.start())
    sent_start = dot_pos + 2 if dot_pos >= line_start else line_start
    seg = ln_text[sent_start : m.start()]
    assert not SENTENCE_NEGATION_RE.match(seg), (
        f"pattern {pattern!r} matched inside negated sentence prefix {seg!r}"
    )


def assert_affirmative_match(raw_text: str, pattern: str) -> None:
    """Assert `pattern` matches whitespace-normalized `raw_text` and is not sentence-negated."""
    flattened = flat(raw_text)
    m = re.search(pattern, flattened, re.I)
    assert m is not None, pattern
    assert_not_negated(raw_text, pattern)


def markdown_clauses(text: str) -> tuple[str, ...]:
    """Normalize whitespace within paragraphs and list items, retaining list indentation."""
    parts = re.split(r"\n[ \t]*\n|\n(?=[ \t]*(?:[-*+]|\d+\.)[ \t])", text)
    return tuple(
        part[:len(part) - len(part.lstrip(" \t"))] + flat(part)
        for part in parts if part.strip()
    )


def assert_ordered_clauses(text: str, expected: tuple[str, ...]) -> None:
    """Require each complete clause once, in order."""
    matches = tuple(clause for clause in markdown_clauses(text) if clause in expected)
    assert matches == expected, f"expected clauses {expected!r} in order, found {matches!r}"


def markdown_section(text: str, heading: str) -> str:
    """Read the body under an exact level-two heading."""
    _, found, body = ("\n" + text).partition(f"\n## {heading}\n")
    assert found, f"missing section: {heading}"
    return body.split("\n## ", 1)[0]
