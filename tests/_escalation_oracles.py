"""Canonical clauses for the escalation and advisor asking contracts."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "tests/fixtures/escalation-clauses.txt"
PROTOCOL = "template/agents/protocols/escalation.md"
QUESTIONS = "template/agents/skills/advisor-partner/references/questions.md"
MODES = "template/agents/skills/advisor-partner/references/modes.md"


def sections(text: str) -> dict[str, list[str]]:
    """Normalize prose wrapping, retaining the scope and order of each clause.

    Keep Markdown headings, list entries, table rows and fenced example lines
    distinct. Unlisted text, including an added override, changes the contract.
    """
    result = {"Opening": []}
    heading = "Opening"
    fenced = False
    paragraph = []

    def flush():
        if paragraph:
            first = paragraph[0]
            indent = first[:len(first) - len(first.lstrip(" \t"))]
            prose = indent + " ".join(" ".join(paragraph).split())
            result[heading].extend(re.split(r"(?<=[.!?])\s+", prose))
            paragraph.clear()

    for line in text.splitlines():
        if line.startswith("```"):
            flush()
            fenced = not fenced
            result[heading].append(line)
        elif fenced:
            result[heading].append(line)
        elif line.startswith("## "):
            flush()
            heading = line[3:]
            assert heading not in result, f"duplicate heading: {heading}"
            result[heading] = []
        elif not line.strip():
            flush()
        elif line.startswith("|"):
            flush()
            result[heading].append(line.strip())
        else:
            if re.match(r"^(?:[-*] |\d+\. |#+ )", line):
                flush()
            paragraph.append(line)
    flush()
    assert not fenced, "unclosed example fence"
    return result


def expected_sections(path: str) -> dict[str, list[str]]:
    expected = {}
    prefix = f"{path} / "
    for block in CONTRACT.read_text(encoding="utf-8").split("\n## ")[1:]:
        name, *lines = block.splitlines()
        if name.startswith(prefix):
            heading = name.removeprefix(prefix)
            assert heading not in expected
            # A number identifies each clause, including an empty example line.
            expected[heading] = [line.split(" |", 1)[1].removeprefix(" ") for line in lines if line]
    assert expected, f"no canonical clauses for {path}"
    return expected


def assert_section(text: str, path: str, heading: str) -> None:
    assert sections(text)[heading] == expected_sections(path)[heading], (
        f"{path} / {heading}: changed, missing or unapproved clause"
    )


def assert_document(text: str, path: str) -> None:
    actual = sections(text)
    expected = expected_sections(path)
    assert list(actual) == list(expected), f"{path}: changed or unapproved heading"
    for heading, clauses in expected.items():
        assert actual[heading] == clauses, f"{path} / {heading}: changed, missing or unapproved clause"
