"""The intent signal: a guess about what the human wants is noticed by its meaning.

The owner confirmed one definition for every role: a sentence in an agent's own reasoning that
gives the human a want, a meaning or a requirement they did not state is the signal to stop that
part and ask, in any language. The protocol carries the details; the generated rules file carries
the same signal in one line, and its line count and length are pinned below.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = "template/AGENTS.md.jinja"
PROTOCOL = "template/agents/protocols/escalation.md"
SECTION = "Ambiguous directives: always ask"
BASE_LINES = 52


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def flat(text):
    return " ".join(text.split())


def has(text, pattern):
    assert re.search(pattern, flat(text), re.I), pattern


def section(path, heading):
    text = read(path)
    start = text.index(f"## {heading}\n")
    end = text.find("\n## ", start + 1)
    return text[start:end if end != -1 else None]


def signal_line():
    lines = [line for line in read(RULES).splitlines() if line.startswith("- ") and "is the signal" in line]
    assert len(lines) == 1, lines
    return lines[0]


def test_the_protocol_defines_the_signal_by_meaning_and_any_language():
    text = section(PROTOCOL, SECTION)
    has(text, r"Any sentence in your own reasoning that gives the human a want, a meaning or a requirement "
              r"they did not state")
    has(text, r"in any language\) is the signal: stop working on that part at that sentence, with no plan or "
              r"draft for it")
    has(text, r"make the one lookup, then ask unless exactly one reading is left")
    has(text, r"keep working on the clear parts")
    has(text, r'A guess marked "assumed" in the pull request description is still a guess')
    has(text, r"An assumption about the environment or the code is not this: check it yourself")


def test_the_protocol_no_longer_defines_the_signal_as_the_old_phrases():
    old = ('Writing "I assume", "probably means" or "I interpreted" in your own reasoning about what the '
           "human wants means the same")
    assert old not in flat(section(PROTOCOL, SECTION))


def test_the_rules_file_carries_the_same_signal_on_one_line():
    line = signal_line()
    for element in ("Reasoning that gives the human a want, a meaning or a requirement they did not state",
                    "in any language",
                    "is the signal: stop that part and ask"):
        assert element in line, element
    # The owner confirmed this line stays "about the same length" as the old 114-character line,
    # because every session loads the file. 150 is a generous ceiling that still catches a doubled
    # line; the shortened line is 143.
    assert len(line) <= 150, len(line)


def test_the_rules_file_stays_at_52_lines():
    # The owner confirmed the file must not grow: the signal line is rewritten in place. The base
    # commit 30c5d31 has 52 lines, so an added line needs a deleted one elsewhere.
    assert len(read(RULES).splitlines()) == BASE_LINES
