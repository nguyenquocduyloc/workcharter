"""The intent signal: a guess about what the human wants is noticed by its meaning.

The owner confirmed one definition for every role: a sentence in an agent's own reasoning that
gives the human a want, a meaning or a requirement they did not state is the signal to stop that
part and ask, in any language. Nothing conditions the signal: not a phrase list, not a wording
test. The protocol carries the details. The rules template (`template/AGENTS.md.jinja`, the
source file, not a generated project) carries the same signal in one line. Pinned below: that
line's length, the template source's line count (52), and the sentence in the same section that
lets the clear parts continue.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = "template/AGENTS.md.jinja"
PROTOCOL = "template/agents/protocols/escalation.md"
SECTION = "Ambiguous directives: always ask"
RULES_SECTION = "Ask, don't assume"
BASE_LINES = 52

LANGUAGE = r"in any language"
EXAMPLE = r'"[^"()]+"'
# The only thing that may sit between "they did not state" and "is the signal": a parenthetical
# of quoted examples and "in any language", in any order, each example free to read as it likes.
# A clause such as "and that contains one of these phrases" fits nowhere in this shape.
EXAMPLES = (rf"\((?=[^()]*{LANGUAGE})(?:{EXAMPLE}|{LANGUAGE})"
            rf"(?:(?:, | or )(?:{EXAMPLE}|{LANGUAGE}))*\)")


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


def test_the_protocol_signal_is_the_meaning_and_nothing_conditions_it():
    # One contiguous pattern, from the start of the sentence to the end of the stop-and-ask clause:
    # an inserted condition anywhere in it, or in front of it, breaks the match.
    has(section(PROTOCOL, SECTION),
        r"[.!?] Any sentence in your own reasoning that gives the human a want, a meaning or a requirement "
        rf"they did not state {EXAMPLES} is the signal: stop working on that part at that sentence, "
        r"with no plan or draft for it, make the one lookup, then ask unless exactly one reading is left")


def test_the_protocol_keeps_the_clear_parts_and_the_two_unchanged_sentences():
    text = section(PROTOCOL, SECTION)
    has(text, r"keep working on the clear parts")
    has(text, r'A guess marked "assumed" in the pull request description is still a guess')
    has(text, r"An assumption about the environment or the code is not this: check it yourself")


def test_the_protocol_no_longer_defines_the_signal_as_the_old_phrases():
    # An absence assertion: it passes on any text without the old sentence, and fails on the base.
    old = ('Writing "I assume", "probably means" or "I interpreted" in your own reasoning about what the '
           "human wants means the same")
    assert old not in flat(section(PROTOCOL, SECTION))


def test_the_rules_file_carries_the_same_signal_on_one_line_and_nothing_conditions_it():
    line = signal_line()
    assert re.fullmatch(
        r"- Reasoning that gives the human a want, a meaning or a requirement they did not state"
        rf",? {LANGUAGE},? is the signal: stop that part and ask\.", line), line
    # The owner confirmed this line stays "about the same length" as the old 114-character line,
    # because every session loads the file. 150 is a generous ceiling that still catches a doubled
    # line; the shortened line is 143.
    assert len(line) <= 150, len(line)


def test_the_rules_file_lets_the_clear_parts_continue_in_the_same_section():
    # The signal line stops only the ambiguous part. The sentence that lets the rest continue
    # lives in a sibling bullet of the same section, so the signal line does not have to grow.
    text = section(RULES, RULES_SECTION)
    assert signal_line() in text
    assert "Keep working on the clear parts." in flat(text)


def test_the_rules_file_stays_at_52_lines():
    # The owner confirmed the file must not grow: the signal line is rewritten in place. The base
    # commit 30c5d31 has 52 lines, so an added line needs a deleted one elsewhere.
    assert len(read(RULES).splitlines()) == BASE_LINES
