"""Advisor plans in any layout: notes, refusals and byte-exact recording, through the shipped CLI."""

import hashlib
from pathlib import Path
import subprocess
import sys

import pytest


COMPONENTS = Path(__file__).resolve().parents[1] / "template/agents/components"
TOOL = COMPONENTS / "scripts/advisor-plan-tool.py"
TEMPLATE = COMPONENTS / "assets/plan.md"
OPEN = b"## Open questions\n"
ANSWERS = b"## Answers\n"
QUESTION = b"- Q1 What belongs in the catalog?\n"
FILLED = b"""---
title: Sort the catalog
status: draft
skill: advisor-partner
mode: implement
intensity: normal
---

## Next step
Build the list, after the answer to A1.

## Goal
The two organisers; they will see that it worked when the lists match.

## Answers

## Open questions
- A1 Which names stay?, for now: all of them
"""
# The layout that the tool wrote before: fixed sections, ids, weights.
OLD = """---
format: 1
title: Catalog
status: confirmed
mode: implement
skill: advisor-associate
intensity: long
---

## Resume

- Phase and round: round 2
- Topic letters used: Q
- Next question or step: build the list
- Blocker: none
- If/then: none

## Objective and outcome

The organisers see one list.

## Answers

### Q0 Earlier question
~~~~text
earlier
~~~~

## Open questions
- Q1 What belongs in the catalog?

## Todo
- [ ] 100% T1 the list \u2014 evidence: pending
""".encode()


def run(*args, input=None):
    return subprocess.run([sys.executable, "-B", str(TOOL), *map(str, args)],
                          input=input, capture_output=True)


def checked(path):
    result = run("check", path)
    assert result.returncode == 0, result.stderr.decode()
    return result.stderr.decode().splitlines()


@pytest.fixture
def plan(tmp_path):
    path = tmp_path / "plan.md"
    path.write_bytes(TEMPLATE.read_bytes().replace(OPEN, OPEN + QUESTION))
    return path


@pytest.fixture
def filled(tmp_path):
    path = tmp_path / "plan.md"
    path.write_bytes(FILLED)
    return path


def change(path, old, new):
    data = path.read_bytes()
    assert data.count(old) == 1, old
    path.write_bytes(data.replace(old, new))


def test_the_empty_template_gives_notes():
    assert checked(TEMPLATE) == ["note: no goal", 'note: no "done" with a way to see it', "note: no next step"]


def test_the_filled_template_passes_without_notes(tmp_path):
    text = TEMPLATE.read_text(encoding="utf-8")
    for old, new in (("<goal in one line>", "Sort the catalog"), ("<advisor-partner or advisor-associate>", "advisor-partner"),
                     ("<advise, explain, brief or implement>", "implement"),
                     ("<associate has normal or thorough, partner has normal, guided, hardcore or extreme>", "guided"),
                     ("<what happens next, and what it waits for>", "Build the list."),
                     ("How they will see that it worked. What is in, what is out.", "How they will see that it worked. What is in, what is out."),
                     ("<choice>: <main reason>", "One list: one place to edit"), ("<part>: <evidence when done>", "the list: both totals match"),
                     ("<question>, for now: <what holds>", "Which names stay?, for now: all")):
        text = text.replace(old, new)
    text = text.replace("## Goal\n", "## Goal\nThe two organisers will see one list that they worked from.\n")
    path = tmp_path / "plan.md"
    path.write_text(text, encoding="utf-8")
    assert checked(path) == []


@pytest.mark.parametrize(("old", "new", "note"), [
    (b"The two organisers; they will see that it worked when the lists match.", b"<for whom>\n\n## Work\n- [ ] the list: both totals match", "no goal"),
    (b"; they will see that it worked when the lists match.", b".", 'no "done" with a way to see it'),
    (b"Build the list, after the answer to A1.", b"<what happens next>", "no next step"),
    (ANSWERS, ANSWERS + b"~~~~text\nyes\n~~~~\n", "an answer without its question"),
    (ANSWERS, ANSWERS + b"### A2\n~~~~text\nyes\n~~~~\n", "an answer without its question"),
    (ANSWERS, ANSWERS + b"- yes, all of them\n", "an answer without its question"),
    (b"intensity: normal", b"intensity: long", "level `long` is old and no longer offered"),
    (b"intensity: normal", b"intensity: thorough", "advisor-partner has no level `thorough`"),
])
def test_each_missing_part_is_one_note(filled, old, new, note):
    assert checked(filled) == []
    change(filled, old, new)
    notes = checked(filled)
    assert any(line.startswith(f"note: {note}") for line in notes), notes
    assert len(notes) == 1, notes


@pytest.mark.parametrize(("skill", "levels"), [("advisor-partner", ("normal", "guided", "hardcore", "extreme")),
                                               ("advisor-associate", ("normal", "thorough"))])
def test_the_offered_levels_give_no_note(filled, skill, levels):
    change(filled, b"advisor-partner", skill.encode())
    for level in levels:
        filled.write_bytes(filled.read_bytes().split(b"intensity: ")[0] + f"intensity: {level}\n".encode()
                           + FILLED.split(b"intensity: normal\n")[1])
        assert checked(filled) == []


@pytest.mark.parametrize(("topic", "settled"), [
    ("outward steps", "Publish nothing."), ("costs", "It costs nothing."),
    ("deletions", "Delete the old export."), ("merging", "I merge it myself."),
])
def test_no_more_questions_notes_what_the_plan_leaves_open(filled, topic, settled):
    change(filled, b"## Goal\n", b"## Goal\nNo more questions until it is finished.\n")
    notes = checked(filled)
    assert len(notes) == 4
    wanted = f"note: no more questions wanted, but the plan leaves {topic} open"
    assert wanted in notes
    change(filled, b"## Answers\n", f"## Decisions\n- {settled}\n\n## Answers\n".encode())
    assert wanted not in checked(filled) and len(checked(filled)) == 3
    change(filled, OPEN, OPEN + f"- May we? {settled}\n".encode())
    assert wanted in checked(filled)


@pytest.mark.parametrize("data", [b"", b"# Notes\n\n## Anything\n```\nunfinished\n", OLD,
                                  FILLED.replace(b"\n", b"\r\n"), FILLED.split(b"---\n\n", 1)[1]],
                         ids=["empty", "free", "old", "crlf", "no-front-matter"])
def test_any_layout_is_accepted(tmp_path, data):
    path = tmp_path / "plan.md"
    path.write_bytes(data)
    checked(path)


def test_an_old_plan_stays_readable_and_recordable(tmp_path):
    path = tmp_path / "plan.md"
    path.write_bytes(OLD)
    assert checked(path) == ["note: level `long` is old and no longer offered"]
    result = run("record", path, "Q1", input=b"Every name")
    assert result.returncode == 0, result.stderr.decode()
    block = b"\n### Q1 What belongs in the catalog?\n~~~~text\nEvery name\n~~~~\n"
    assert path.read_bytes() == OLD.replace(QUESTION, b"").replace(b"## Open questions\n", block + b"## Open questions\n")


@pytest.mark.parametrize("asked", ["A1", "Which names stay?", "names stay"])
def test_record_finds_a_question_by_id_or_wording_and_keeps_its_options(filled, asked):
    change(filled, b"all of them\n", b"all of them\n  - a) all\n  - b) current ones\n- A10 Another?\n")
    result = run("record", filled, asked, input=b"b")
    assert result.returncode == 0, result.stderr.decode()
    saved = filled.read_bytes()
    assert (b"### A1 Which names stay?, for now: all of them\n  - a) all\n  - b) current ones\n~~~~text\nb\n~~~~\n"
            b"## Open questions\n- A10 Another?\n") in saved
    assert checked(filled) == []


def test_record_takes_a_question_at_the_end_of_a_file_without_a_last_line_break(filled):
    filled.write_bytes(filled.read_bytes().rstrip(b"\n") + b"\n\n## Open questions\n- A7 Which colour?\n  - a) red\n  - b) blue")
    result = run("record", filled, "A7", input=b"b")
    assert result.returncode == 0, result.stderr.decode()
    assert b"### A7 Which colour?\n  - a) red\n  - b) blue\n~~~~text\nb\n~~~~\n" in filled.read_bytes()
    assert checked(filled) == []


def test_record_adds_an_answers_section_when_the_plan_has_none(filled):
    change(filled, b"## Answers\n\n", b"")
    result = run("record", filled, "A1", input=b"All")
    assert result.returncode == 0, result.stderr.decode()
    assert b"## Answers\n\n### A1 Which names stay?, for now: all of them\n~~~~text\nAll\n~~~~\n" in filled.read_bytes()


@pytest.mark.parametrize("asked", ["A9", "nothing like it", "", "Which"])
def test_record_says_when_it_finds_no_single_place(filled, asked):
    change(filled, b"all of them\n", b"all of them\n- A2 Which order?\n")
    before = filled.read_bytes()
    result = run("record", filled, asked, input=b"answer")
    assert result.returncode == 1 and b"Nothing was changed" in result.stderr, result.stderr
    assert filled.read_bytes() == before


@pytest.mark.parametrize(("tail", "message"), [
    (b"\x00", b"NUL in plan"),
    (b"### Q2 Sample\n~~~~text\nunfinished\n", b"cannot be read safely"),
    (b"\xff\n", b"utf-8"),
])
def test_unreadable_plans_are_refused_in_any_layout(filled, tail, message):
    filled.write_bytes(filled.read_bytes() + tail)
    before = filled.read_bytes()
    for args in (("check", filled), ("record", filled, "A1")):
        result = run(*args, input=b"answer")
        assert result.returncode == 1 and message in result.stderr, result.stderr
    result = run("save", "catalog", filled, hashlib.sha256(before).hexdigest(), input=before)
    assert result.returncode == 1 and message in result.stderr and not result.stdout
    assert filled.read_bytes() == before


@pytest.mark.parametrize("lose", [
    (b"~~~~text\nb\n", b"~~~~text\na\n"),
    (b"### A1 Which names stay?", b"### A1 Something else?"),
    (b"~~~~text\nb\n~~~~\n", b""),
])
def test_an_update_that_loses_a_recorded_answer_is_refused(filled, lose):
    assert run("record", filled, "A1", input=b"b").returncode == 0
    before = filled.read_bytes()
    digest = hashlib.sha256(before).hexdigest()
    assert before.count(lose[0]) == 1
    result = run("save", "catalog", filled, digest, input=before.replace(*lose))
    assert result.returncode == 1 and b"recorded answer" in result.stderr and not result.stdout, result.stderr
    assert filled.read_bytes() == before
    update = before.replace(b"Build the list", b"Ship the list")
    result = run("save", "catalog", filled, digest, input=update)
    assert result.returncode == 0, result.stderr.decode()
    assert filled.read_bytes() == update


@pytest.mark.parametrize("name", [".advisor-plan-write", ".ADVISOR-PLAN-WRITE"])
def test_reserved_attachment_rejected_by_check_and_record(plan, name):
    original = plan.read_bytes()
    attachment = plan.with_name(name)
    attachment.write_bytes(b"Keep the attachment and plan intact.\n")
    for args in [("check", plan), ("record", plan, "Q1")]:
        result = run(*args, input=b"An answer")
        assert result.returncode == 1 and b"Reserved attachment name" in result.stderr, result.stderr
        assert name.encode() in result.stderr
    assert plan.read_bytes() == original
    assert attachment.read_bytes() == b"Keep the attachment and plan intact.\n"


def test_save_refuses_a_destination_with_a_reserved_attachment(plan, monkeypatch):
    monkeypatch.chdir(plan.parent)
    monkeypatch.setenv("HOME", str(plan.parent / "home"))
    destination = plan.parent / "requested"
    destination.mkdir()
    attachment = destination / ".advisor-plan-write"
    attachment.write_bytes(b"Original attachment\n")
    result = run("save", "reserved", destination, input=plan.read_bytes())
    assert result.returncode == 0, result.stderr
    assert b"Reserved attachment name: .advisor-plan-write" in result.stderr
    assert not (destination / "plan.md").exists()
    assert Path(result.stdout.decode().strip()).read_bytes() == plan.read_bytes()
    assert attachment.read_bytes() == b"Original attachment\n"


def test_migration_preflight_rejects_reserved_attachment(plan):
    notes = COMPONENTS.parents[2] / "docs/maintainers/release-notes/v0.14.0.md"
    start = "python3 -B - \"$plan_dir\" \"$old_plan\" \"$@\" <<'PY'\n"
    snippet = notes.read_text(encoding="utf-8").split(start, 1)[1].split("\nPY\n", 1)[0]
    destination = plan.parent / "migrated"
    attachment = plan.with_name(".advisor-plan-write")
    attachment.write_bytes(b"Original attachment\n")
    result = subprocess.run([sys.executable, "-B", "-", str(destination), str(plan), str(attachment)],
                            input=snippet, capture_output=True, text=True)
    assert result.returncode == 1 and "Reserved or duplicate destination name: .advisor-plan-write" in result.stderr
    assert not destination.exists()
    assert attachment.read_bytes() == b"Original attachment\n"


@pytest.mark.parametrize("payload", [
    b"First\rsecond\r",
    b"First\r\nsecond\r\n",
    'Café, “Chưa rõ” | `ink` 🏷️'.encode(),
    b"\n## Open questions\n- Q99 Text only\n~~~~~~~\r\n```\n\n",
])
def test_recorder_preserves_payload_and_other_bytes(plan, payload):
    original = plan.read_bytes()
    result = run("record", plan, "Q1", input=payload)
    assert result.returncode == 0, result.stderr.decode()
    saved = plan.read_bytes()
    prefix, block = saved.split(b"\n### Q1 What belongs in the catalog?\n", 1)
    opening, body = block.split(b"\n", 1)
    fence = opening.removesuffix(b"text")
    assert opening == fence + b"text"
    assert set(fence) == {ord("~")} and len(fence) >= 4
    recorded, suffix = body.split(b"\n" + fence + b"\n", 1)
    assert recorded == payload
    assert prefix + suffix == original.replace(QUESTION, b"")
    checked(plan)


def test_recorder_rejects_unknown_question_or_nul_without_writing(plan):
    original = plan.read_bytes()
    for question, payload in (("Q99", b"no"), ("Q1", b"\x00"), ("Q1", b"")):
        assert run("record", plan, question, input=payload).returncode == 1
        assert plan.read_bytes() == original


def test_recorder_preserves_earlier_answer_and_rejects_unignored_plan(plan):
    assert run("record", plan, "Q1", input=b"prior\r\n").returncode == 0
    initial = plan.read_bytes().replace(OPEN, OPEN + b"- Q2 Another question?\n")
    plan.write_bytes(initial)
    subprocess.run(["git", "init", "-q", str(plan.parent)], check=True)
    result = run("record", plan, "Q2", input=b"second")
    assert result.returncode == 1 and b"plan path is not ignored and untracked" in result.stderr
    assert plan.read_bytes() == initial
    (plan.parent / ".gitignore").write_text("*.md\n")
    assert run("record", plan, "Q2", input=b"second").returncode == 0
    assert b"~~~~text\nprior\r\n\n~~~~\n" in plan.read_bytes()


def test_recorder_rejects_indexed_plan_even_when_temporary_path_is_ignored(plan):
    original = plan.read_bytes()
    subprocess.run(["git", "init", "-q", str(plan.parent)], check=True)
    (plan.parent / ".gitignore").write_text("*.md\n")
    subprocess.run(["git", "-C", str(plan.parent), "add", "-f", "plan.md"], check=True)
    result = run("record", plan, "Q1", input=b"private answer")
    assert result.returncode == 1 and b"plan path is not ignored and untracked" in result.stderr
    assert plan.read_bytes() == original


def test_existing_loose_plan_can_still_be_updated(tmp_path):
    path = tmp_path / "earlier-plan.md"
    original = b"# Earlier plan\r\n"
    path.write_bytes(original)
    update = original + b"New progress\n"
    result = run("save", "earlier-plan", path, hashlib.sha256(original).hexdigest(), input=update)
    assert result.returncode == 0, result.stderr.decode()
    assert path.read_bytes() == update


def test_concurrent_writer_guard_preserves_plan(plan):
    original = plan.read_bytes()
    (plan.parent / ".advisor-plan-write").mkdir()
    result = run("record", plan, "Q1", input=b"answer")
    assert result.returncode == 1 and b"active write guard" in result.stderr
    assert plan.read_bytes() == original


def test_save_stops_on_active_guard_before_using_fallback(plan, monkeypatch):
    original = plan.read_bytes()
    monkeypatch.chdir(plan.parent)
    monkeypatch.setenv("HOME", str(plan.parent / "home"))
    (plan.parent / ".advisor-plan-write").mkdir()
    result = run("save", "catalog", plan, hashlib.sha256(original).hexdigest(), input=b"updated")
    assert result.returncode == 1 and b"active write guard" in result.stderr
    assert not result.stdout and not (plan.parent / "home").exists()
    assert plan.read_bytes() == original


def test_a_path_through_a_symlink_is_refused_with_the_link_and_the_real_path(plan):
    """The refusal stays; the message says what is wrong and which path works."""
    original = plan.read_bytes()
    real = plan.parent / "real"
    real.mkdir()
    (real / "plan.md").write_bytes(original)
    link = plan.parent / "link"
    link.symlink_to(real, target_is_directory=True)
    message = f"{link} is a symlink; use the real path {(real / 'plan.md').resolve()}".encode()
    for args in (("check", link / "plan.md"), ("record", link / "plan.md", "Q1")):
        result = run(*args, input=b"An answer")
        assert result.returncode == 1 and message in result.stderr, result.stderr
    assert (real / "plan.md").read_bytes() == original
    assert run("check", (real / "plan.md").resolve()).returncode == 0


def test_check_rejects_non_plan_basename(plan):
    renamed = plan.rename(plan.with_name("other.md"))
    result = run("check", renamed)
    assert result.returncode == 1 and b"containing plan.md" in result.stderr


def test_check_rejects_hardlinked_plan(plan):
    plan.with_name("alias.md").hardlink_to(plan)
    result = run("check", plan)
    assert result.returncode == 1 and b"without aliases" in result.stderr


def test_recorder_handles_question_immediately_before_next_heading(plan):
    contents = plan.read_bytes()
    heading = b"## Work\n"
    start = contents.index(QUESTION) + len(QUESTION)
    end = contents.index(heading)
    plan.write_bytes(contents[:start] + contents[end:])
    result = run("record", plan, "Q1", input=b"Answer\r\n")
    assert result.returncode == 0, result.stderr.decode()
    assert QUESTION not in plan.read_bytes()
    assert b"~~~~text\nAnswer\r\n\n~~~~\n" in plan.read_bytes()
