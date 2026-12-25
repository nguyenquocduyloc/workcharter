"""Format-1 advisor plans and byte-exact recording, through the shipped CLI."""

import hashlib
from pathlib import Path
import re
import runpy
import subprocess
import sys

import pytest


COMPONENTS = Path(__file__).resolve().parents[1] / "template/agents/components"
TOOL = COMPONENTS / "scripts/advisor-plan-tool.py"
TEMPLATE = COMPONENTS / "assets/plan.md"
OPEN = b"## Open questions\n"
DECISIONS = b"## Decisions\n"
ANSWERS = b"## Answers\n"
TODO = "- [ ] 100% T1 <deliver or verify the outcome> — evidence: pending".encode()
QUESTION = b"- Q1 What belongs in the catalog?\n"


def run(*args, input=None):
    return subprocess.run([sys.executable, "-B", str(TOOL), *map(str, args)],
                          input=input, capture_output=True)

CASES = b"## Cases and evidence\n"
LOOKED_UP = b"- Research: Which files hold the names? \xe2\x80\x94 skipped: internal\n"


@pytest.fixture
def plan(tmp_path):
    path = tmp_path / "plan.md"
    path.write_bytes(TEMPLATE.read_bytes().replace(OPEN, OPEN + QUESTION).replace(CASES, CASES + LOOKED_UP))
    return path


def test_template_checks_as_shipped():
    result = run("check", TEMPLATE)
    assert result.returncode == 0, result.stderr.decode()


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


@pytest.mark.parametrize("old,new,diagnostic", [
    (b"format: 1", b"format: 2", b"front matter"),
    (b"intensity: normal", b"intensity: extreme", b"selected advisor"),
    (b"## Resume", b"## Preface\n\n## Resume", b"Resume first"),
    (b"## Resume", b"Preface\n\n## Resume", b"Resume first"),
    (b"- Blocker:", b"- State:", b"five labeled lines"),
    (b"## Terms\n", b"## Glossary\n", b"fixed sections"),
    (DECISIONS, DECISIONS + b"- D1 Start\n- D1 Stop\n", b"Duplicate record id"),
    (DECISIONS, DECISIONS + b"- No id\n", b"Invalid record in Decisions"),
    (DECISIONS, DECISIONS + "- D1 \u3000\n".encode(), b"Invalid record in Decisions"),
    (DECISIONS, DECISIONS + "- D１ Publish\n".encode(), b"Invalid record in Decisions"),
    (b"## Advisor-decided\n", b"## Advisor-decided\n- No id\n", b"Invalid record in Advisor-decided"),
    (b"## Advisor-decided\n", b"- D1 Start\n\n## Advisor-decided\n- D1 Stop\n", b"Duplicate record id"),
    (OPEN, OPEN + b"- Who verifies?\n", b"Invalid record in Open questions"),
    (b"## In flight\n", b"## In flight\n- No PR id\n", b"Invalid record in In flight"),
    (TODO, b"", b"weights must total 100"),
    (b"100% T1", b"99% T1", b"weights must total 100"),
    (b"100% T1", b"100.0% T1", b"Invalid record in Todo"),
    (b"100% T1", "１００% T1".encode(), b"Invalid record in Todo"),
    (b"100% T1", b"0% T1", b"Invalid record in Todo"),
    (b"100% T1", b"T1", b"Invalid record in Todo"),
    (b"- [ ] 100%", b"- [x] 100%", b"needs evidence"),
    (TODO, "- [x] 100% T1 Deliver — evidence: —".encode(), b"needs evidence"),
    (TODO, "- [x] 100% T1 Deliver — evidence: \u00a0".encode(), b"needs evidence"),
    (TODO, "- [x] 100% T1 Deliver — evidence: \u3000None\u00a0".encode(), b"needs evidence"),
    (TODO, "- [ ] 100% T1 \u3000 — evidence: pending".encode(), b"Invalid record in Todo"),
    (TODO, "- [x] 100% T1 Deliver — evidence: <file>".encode(), b"needs evidence"),
    (b"## Terms\n", b"```text\n## Terms\n", b"intact fenced blocks"),
    (ANSWERS, ANSWERS + b"### Q2 Sample\n~~~~text\nunfinished\n", b"intact fenced blocks"),
    (ANSWERS, ANSWERS + b"| Q2 | answer |\n", b"intact fenced blocks"),
    (ANSWERS, ANSWERS + b"### Q1 Sample\n~~~~text\nexact\n~~~~\n", b"Duplicate record id"),
    (ANSWERS, ANSWERS + b"### Q2 Sample\n~~~~text\nfirst\n~~~~\n"
     b"### Q2 Again\n~~~~text\nsecond\n~~~~\n", b"Duplicate record id"),
    (ANSWERS, ANSWERS + b"### Q2 Sample\n~~~~text\n\n~~~~\n", b"payload is empty"),
    (ANSWERS, ANSWERS + "### Q2 \u3000\n~~~~text\nAnswer\n~~~~\n".encode(), b"Answer question must contain text"),
    (ANSWERS, ANSWERS + b"### Q2 Sample\n~~~~text\ncontains ~~~~\n~~~~\n", b"fence also occurs"),
    (DECISIONS, DECISIONS + b"### Q2 Sample\n~~~~text\nmisplaced\n~~~~\n", b"intact fenced blocks"),
    (b"## Todo\n", b"## Todo\r\n", b"Use LF"),
    (b"## Todo\n", b"## Todo\n\x00", b"NUL in plan"),
])
def test_checker_rejects_structural_faults(plan, old, new, diagnostic):
    original = plan.read_bytes()
    assert original.count(old) == 1
    plan.write_bytes(original.replace(old, new))
    result = run("check", plan)
    assert result.returncode == 1
    assert diagnostic in result.stderr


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
    checked = run("check", plan)
    assert checked.returncode == 0, checked.stderr.decode()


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


@pytest.mark.parametrize("name", ["advisor-associate", "advisor-partner"])
def test_advisor_section_references_match_the_template_and_checker(name):
    skill = COMPONENTS.parent / "skills" / name
    checker = runpy.run_path(str(skill / "scripts/advisor-plan-tool.py"))
    template = (skill / "assets/plan.md").read_text(encoding="utf-8")
    sections = tuple(re.findall(r"^## (.+)$", template, re.M))
    assert sections == checker["SECTIONS"]
    referenced = set()
    for path in skill.rglob("*.md"):
        for section in re.findall(r"(?:advisor )?plan's [`“\"]?([^`“”\".\n]+?)[`”\"]?(?: section|, and)",
                                  path.read_text(encoding="utf-8")):
            assert section in sections, (path, section)
            referenced.add(section)
    required = {"Answers", "Resume"}
    if name == "advisor-partner":
        required |= {"Terms", "In flight", "Todo", "Implementation", "Advisor-decided", "Cases and evidence"}
    assert required <= referenced


def test_partner_model_risk_records_the_answer_and_cites_it(plan):
    question = b"Q1 Continue with a model below the quality floor?"
    contents = plan.read_bytes().replace(QUESTION, b"- " + question + b"\n")
    contents = contents.replace(b"advisor-associate", b"advisor-partner").replace(
        b"intensity: normal", b"intensity: long")
    plan.write_bytes(contents)
    answer = "Yes. I accept the quality risk.\r\n".encode()
    result = run("record", plan, "Q1", input=answer)
    assert result.returncode == 0, result.stderr.decode()
    updated = plan.read_bytes()
    assert b"### " + question + b"\n~~~~text\n" + answer + b"\n~~~~\n" in updated
    assert b"- " + question not in updated
    plan.write_bytes(updated.replace(b"## Cases and evidence\n", b"## Cases and evidence\n"
                                     b"- Model below quality floor. The user's decision is Q1.\n"))
    assert run("check", plan).returncode == 0


def test_partner_extreme_is_valid(plan):
    plan.write_bytes(plan.read_bytes().replace(b"advisor-associate", b"advisor-partner")
                     .replace(b"intensity: normal", b"intensity: extreme"))
    assert run("check", plan).returncode == 0


def test_completed_todo_and_distinct_decision_ids_are_valid(plan):
    updated = plan.read_bytes().replace(
        TODO, "- [x] 100% T1 Deliver — evidence: result.md".encode())
    updated = updated.replace(DECISIONS, DECISIONS + b"- D1 Publish\n")
    updated = updated.replace(b"## Advisor-decided\n", "## Advisor-decided\n- D2 Use plain text — touches: nothing\n".encode())
    plan.write_bytes(updated)
    assert run("check", plan).returncode == 0


@pytest.mark.parametrize(("line", "status", "accepted"), [
    ("- D2 Use plain text — touches: nothing — shown: box 8", "done", True),
    ("- D2 Use plain text — touches: nothing — shown: final report", "done", True),
    ("- D2 Use plain text — touches: nothing — shown: not yet", "confirmed", True),
    ("- D2 Use plain text — touches: nothing", "confirmed", True),
    ("- D2 Use plain text — touches: nothing", "done", False),
    ("- D2 Use plain text — touches: nothing — shown: not yet", "done", False),
    ("- D2 Use plain text — touches: nothing — shown: Not yet.", "done", False),
    ("- D2 Use plain text — touches: nothing — shown: not yet, comes with the report", "done", False),
    ("- D2 Use plain text — touches: nothing — shown: later", "done", False),
    ("- D2 Use plain text — touches: nothing — shown: note under the 📌 list, box 8", "done", False),
    ("- D2 Use plain text — touches: nothing — shown: unsent message", "done", False),
    ("- D2 Use plain text — touches: nothing — shown: unsent message", "confirmed", False),
    ("- D2 Use plain text — touches: nothing — shown: ", "confirmed", False),
    ("- D2 Use plain text — touches: nothing — shown: box", "done", False),
    ("- D2 Use plain text — touches: nothing — shown: 3", "done", False),
    ("- D2 Use plain text — touches: nothing — shown: box 3 items 2-5, boxes K1 and 7, question Q1", "done", True),
    ("- D2 Use plain text — touches: nothing — shown: box 3, question Q9", "done", False),
    ("- D2 Use plain text — Touches: nothing — Shown: Box 8", "done", True),
    ("- D2 Use plain text — touches: nothing — shown: ", "done", False),
    ("- D2 Use plain text — touches: nothing — shown: —", "done", False),
    ("- D2 Use plain text — touches: nothing — shown: <box or message>", "done", False),
])
def test_a_done_plan_says_where_the_user_saw_each_choice(plan, line, status, accepted):
    text = plan.read_text(encoding="utf-8").replace("status: draft", f"status: {status}")
    assert text.count("## Advisor-decided\n") == 1
    plan.write_text(text.replace("## Advisor-decided\n", f"## Advisor-decided\n- D1 First — touches: nothing — shown: box 2\n{line}\n"), encoding="utf-8")
    result = run("check", plan)
    assert (result.returncode == 0) is accepted, result.stderr.decode()
    if not accepted:
        assert b"where the user saw it" in result.stderr


@pytest.mark.parametrize(("shown", "mode", "accepted"), [
    ("final report", "brief", False),
    ("the final report.", "brief", False),
    ("In the final message", "brief", False),
    ("delivery message", "brief", False),
    ("with the brief", "brief", False),
    ("nowhere", "brief", False),
    ("nowhere", "implement", False),
    ("message with the 📌 list", "brief", False),
    ("message before the brief", "brief", False),
    ("message 2", "brief", True),
    ("box no. 3", "brief", True),
    ("question H3", "brief", True),
    ("never shown", "brief", False),
    ("never shown", "implement", False),
    ("box 3, not yet", "brief", False),
    ("box 3 — shown: box 4", "brief", False),
    ("somewhere", "implement", False),
    ("plan.md", "brief", False),
    ("in the plan", "brief", False),
    ("Plan box 3", "brief", False),
    ("the plan", "implement", False),
    ("box 9, final report", "brief", True),
    ("final report", "implement", True),
])
def test_a_brief_shows_no_choice_first_in_the_final_report(plan, shown, mode, accepted):
    """An associate noted "shown: final report" for limits it told only with the finished brief."""
    text = re.sub(r"^mode: .*$", f"mode: {mode}", plan.read_text(encoding="utf-8"), count=1, flags=re.M)
    text = text.replace("status: draft", "status: done").replace("## Cases and evidence\n", "## Cases and evidence\n- Fresh reader: small model, no finding\n")
    plan.write_text(text.replace("## Advisor-decided\n", f"## Advisor-decided\n- D1 First — touches: nothing — shown: {shown}\n"), encoding="utf-8")
    result = run("check", plan)
    assert (result.returncode == 0) is accepted, result.stderr.decode()
    if not accepted:
        assert any(words in result.stderr for words in (b"where the user saw it", b"before the brief was delivered", b"says once"))


@pytest.mark.parametrize(("line", "mode", "status", "accepted"), [
    ("- Fresh reader: small model, 2 findings, asked in Q9 and Q10", "brief", "done", True),
    ("- Fresh reader: none ran, no agent could start; I compared myself", "implement", "done", True),
    ("- Fresh reader: not yet", "brief", "done", False),
    ("- Fresh reader: Not yet", "implement", "done", False),
    ("- Fresh reader: finished work, not yet", "implement", "done", False),
    ("- Fresh reader: <model, each finding and what became of it>", "brief", "done", False),
    ("- Fresh reader:", "implement", "done", False),
    ("The fresh reader found nothing.", "brief", "done", False),
    ("", "implement", "done", False),
    ("", "brief", "confirmed", True),
    ("", "advise", "done", True),
    ("", "explain", "done", True),
])
def test_a_done_plan_says_what_the_fresh_reader_found(plan, line, mode, status, accepted):
    """The author recorded a wider question than it had asked; only a reader who took no part saw it."""
    text = re.sub(r"^mode: .*$", f"mode: {mode}", plan.read_text(encoding="utf-8"), count=1, flags=re.M)
    plan.write_text(text.replace("status: draft", f"status: {status}").replace("## Cases and evidence\n", f"## Cases and evidence\n{line}\n"), encoding="utf-8")
    result = run("check", plan)
    assert (result.returncode == 0) is accepted, result.stderr.decode()
    if not accepted:
        assert b"what the fresh reader found" in result.stderr


@pytest.mark.parametrize("status", ["draft", "confirmed", "done"])
@pytest.mark.parametrize(("line", "accepted"), [
    ("- D1 Go — touches: nothing — shown: box 2", True),
    ("- D1 Go — touches: Nothing — shown: box 2", True),
    ("- D1 Go — shown: box 2", False),
    ("- D1 Computers cannot delete old backups — touches: access — shown: box 2", False),
    ("- D1 Versions go after 92 days — touches: loss — shown: box 2", False),
    ("- D1 No file names in the email — touches: nothing, personal — shown: box 2", False),
    ("- D1 Go — touches: <name> — shown: box 2", False),
    ("- D1 Go — touches: access — touches: nothing — shown: box 2", False),
    ("- D1 Allow restore—touches: access — touches: nothing — shown: box 2", False),
    ("- D1 Go–shown: not yet — touches: nothing — shown: box 2", False),
    ("- D1 Go — touches: nothing — touches: loss — shown: box 2", False),
    ("- D1 Go — touches:  — shown: box 2", False),
    ("- D1 Go — touches: nothing — Touches: loss — shown: box 2", False),
    ("- D1 Go — Touches: loss - touches: nothing — shown: box 2", False),
    ("- D1 Go — touches: nothing — shown: box 2 — TOUCHES: nothing", False),
])
def test_the_list_holds_no_user_only_choice_in_any_status(plan, line, accepted, status):
    """Two sessions put "computers cannot delete" and "never file names" in the list the user accepts as a whole."""
    text = plan.read_text(encoding="utf-8").replace("status: draft", f"status: {status}")
    plan.write_text(text.replace("## Advisor-decided\n", f"## Advisor-decided\n{line}\n"), encoding="utf-8")
    result = run("check", plan)
    assert (result.returncode == 0) is accepted, result.stderr.decode()
    if not accepted:
        assert b"touches: nothing" in result.stderr


SOURCED = "- Research: Does the tool resume a copy? — source: rsync manual 3.4.1 — changed: nothing"
COUNTED = "- Research: 2 questions, 1 documents -> not broad"


@pytest.mark.parametrize(("lines", "accepted"), [
    ([SOURCED], True),
    ([COUNTED, SOURCED], True),
    (["- Research: Does it resume? — source: https://example.org/docs, 2026-01-02 (read by a cheaper model) — changed: way 2 dropped"], True),
    (["- Research: Which names stay? — skipped: internal"], True),
    (["- Research: Does it resume? — skipped: covered (the line above)"], True),
    (["- Research: Does it resume? — skipped: unreachable"], True),
    ([], False),
    ([COUNTED], False),
    (["- Research:"], False),
    (["- Research: yes"], False),
    (["- Research: <question> — source: <what you opened, with version or date> — changed: <what, or nothing>"], False),
    (["- Research: <question> — skipped: internal"], False),
    (["- Research: Does it resume? — source: rsync manual — changed: nothing"], False),
    (["- Research: Does it resume? — source: rsync manual 3.4.1"], False),
    (["- Research: Does it resume? — source: rsync manual 3.4.1 — changed: "], False),
    (["- Research: Does it resume? — skipped: well known"], False),
    (["- Research: Does it resume? — skipped: from memory (internal)"], False),
    (["- Research: Does it resume? — skipped: "], False),
    ([SOURCED, "- Research: Does it keep links? — skipped: no time"], False),
])
@pytest.mark.parametrize("mode", ["explain", "advise", "brief", "implement"])
def test_a_done_plan_says_what_was_looked_up(plan, lines, accepted, mode):
    """The tool checks that each line is there and gives a listed reason, never that it is true. A draft may still lack it."""
    text = re.sub(r"^mode: .*$", f"mode: {mode}", plan.read_text(encoding="utf-8"), count=1, flags=re.M)
    text = text.replace(CASES.decode() + LOOKED_UP.decode(), CASES.decode() + "\n".join(["- Fresh reader: small model, no finding", *lines]) + "\n")
    assert LOOKED_UP.decode() not in text
    plan.write_text(text, encoding="utf-8")
    assert run("check", plan).returncode == 0
    plan.write_text(text.replace("status: draft", "status: done"), encoding="utf-8")
    result = run("check", plan)
    assert (result.returncode == 0) is accepted, result.stderr.decode()
    if not accepted:
        assert b"what was looked up" in result.stderr


def test_the_rule_the_template_and_the_tool_name_the_same_reasons():
    rule = (COMPONENTS / "advisor-recommendations.md").read_text(encoding="utf-8").split("## Look first\n", 1)[1].split("\n## ", 1)[0]
    tool = (COMPONENTS / "scripts/advisor-plan-tool.py").read_text(encoding="utf-8")
    listed = re.search(r'^SKIPPED = \((.*)\)$', tool, re.M)[1].replace('"', "").split(", ")
    assert re.findall(r"`(\w+)` \(", rule) == listed == ["internal", "covered", "unreachable"]
    assert all(reason in TEMPLATE.read_text(encoding="utf-8") for reason in listed)


PLACES = {
    "lines": "- Server, administrator password: where Q1, who Q1, lost Q2\n- Mail service, login (only needed): where Q2, who open, lost open\n- Limit, 200 changed files stop the erasing: Q1",
    "table": "| Place, password, key, login or limit | Named or needed | Answers |\n|---|---|---|\n| Backup provider, login | needed | Q1, Q2 |",
}


@pytest.mark.parametrize("places", PLACES.values(), ids=PLACES)
@pytest.mark.parametrize(("mode", "status"), [("brief", "draft"), ("implement", "confirmed"), ("brief", "done"), ("advise", "done")])
def test_a_plan_holds_the_list_of_places_and_logins(plan, places, mode, status):
    """The advisor went only by the logins its own text named; the rule sends the list to this section."""
    assert "write a list into the plan's `Cases and evidence`" in (COMPONENTS / "advisor-answers-together.md").read_text(encoding="utf-8")
    text = re.sub(r"^mode: .*$", f"mode: {mode}", plan.read_text(encoding="utf-8"), count=1, flags=re.M).replace("status: draft", f"status: {status}")
    assert text.count("## Cases and evidence\n") == 1
    text = text.replace("## Cases and evidence\n", f"## Cases and evidence\n- Fresh reader: small model, no finding\n{places}\n")
    plan.write_text(text, encoding="utf-8")
    result = run("check", plan)
    assert result.returncode == 0, result.stderr.decode()
    result = run("record", plan, "Q1", input=b"In the password manager")
    assert result.returncode == 0 and places in plan.read_text(encoding="utf-8"), result.stderr.decode()


NOTE = b"Note: before you send the final report, start the fresh reader"
HELD = "- [x] 80% T1 the tool — evidence: 11 tests pass\n- [ ] 20% T2 the weekly copy — evidence: pending, held for the user (Q1)"
OPEN_TODO = "- [ ] 80% T1 the tool — evidence: pending\n- [ ] 20% T2 the weekly copy — evidence: pending"
FINISHED = "- [x] 100% T1 the tool — evidence: 11 tests pass"
READ = "- Fresh reader: finished work, small model, 1 finding: the <1 MB limit was added to the report"


@pytest.mark.parametrize(("todo", "line", "mode", "status", "noted"), [
    (HELD, "", "implement", "confirmed", True),
    (FINISHED, "", "implement", "confirmed", True),
    (OPEN_TODO, "", "implement", "confirmed", False),
    (HELD, READ, "implement", "confirmed", False),
    (HELD, "- Fresh reader: finished work, none ran, no agent could start; I compared myself", "implement", "confirmed", False),
    (HELD, "- Fresh reader: small model on the plan, no finding", "implement", "confirmed", True),
    (HELD, "- Fresh reader: finished work, Haiku 5.5, no findings", "implement", "confirmed", False),
    (HELD, "- Fresh reader: finished work, Haiku 5.5: some limits were added to the report", "implement", "confirmed", True),
    (HELD, "- Fresh reader: finished work, not yet", "implement", "confirmed", True),
    (HELD, "- Fresh reader: finished work, <model>, <number> findings: <what became of each>", "implement", "confirmed", True),
    (HELD, "", "brief", "confirmed", False),
    (FINISHED, "- Fresh reader: small model, no finding", "brief", "done", False),
    (FINISHED, READ, "implement", "done", False),
    (FINISHED, "- Fresh reader: small model on the plan, no finding", "implement", "done", True),
])
def test_the_helper_reminds_of_the_reader_of_finished_work(plan, monkeypatch, todo, line, mode, status, noted):
    """A run under a grant held one item, never set its plan to `done`, and sent its report without the reader."""
    monkeypatch.chdir(plan.parent)
    monkeypatch.setenv("HOME", str(plan.parent / "home"))
    text = plan.read_text(encoding="utf-8")
    assert TODO.decode() in text
    text = re.sub(r"^mode: .*$", f"mode: {mode}", text, count=1, flags=re.M).replace("status: draft", f"status: {status}")
    text = text.replace(TODO.decode(), todo).replace("## Cases and evidence\n", f"## Cases and evidence\n{line}\n")
    plan.write_text(text, encoding="utf-8")
    digest = hashlib.sha256(plan.read_bytes()).hexdigest()
    for args, sent in ((("check", plan), None), (("save", "photo-index", plan, digest), plan.read_bytes()), (("record", plan, "Q1"), b"Yes")):
        result = run(*args, input=sent)
        assert result.returncode == 0, result.stderr.decode()
        assert result.stderr.count(NOTE) == noted and result.stderr.count(b"\n") == noted, (args[0], result.stderr)
        assert NOTE not in result.stdout


def test_a_done_implement_plan_without_any_reader_is_still_refused(plan):
    text = plan.read_text(encoding="utf-8").replace(TODO.decode(), FINISHED).replace("status: draft", "status: done")
    plan.write_text(re.sub(r"^mode: .*$", "mode: implement", text, count=1, flags=re.M), encoding="utf-8")
    result = run("check", plan)
    assert result.returncode == 1 and b"what the fresh reader found" in result.stderr and NOTE not in result.stderr


def decided(plan, line, **front):
    text = plan.read_text(encoding="utf-8")
    for key, value in front.items():
        text = re.sub(rf"^{key}: .*$", f"{key}: {value}", text, count=1, flags=re.M)
    text = text.replace("## Cases and evidence\n", "## Cases and evidence\n- Fresh reader: small model, no finding\n")
    plan.write_text(text.replace("## Advisor-decided\n", f"## Advisor-decided\n{line}\n"), encoding="utf-8")


@pytest.mark.parametrize("line", ["- D1  — touches: nothing — shown: box 2", "- D1 — touches: nothing — shown: box 2",
                                  "- D1 <choice and reason> — touches: nothing — shown: box 2", "- D1 … — touches: nothing — shown: box 2"])
@pytest.mark.parametrize("status", ["draft", "done"])
def test_a_line_without_a_choice_is_refused(plan, line, status):
    decided(plan, line, status=status)
    result = run("check", plan)
    assert result.returncode == 1 and (b"names its choice in words" in result.stderr or b"Invalid record in Advisor-decided" in result.stderr)


@pytest.mark.parametrize("line", [
    "- D1 Go — touches: nothing — shown: unsent message", "- D1 — touches: nothing — shown: box 2",
    "- D1 Go — touches: nothing — Touches: loss — shown: box 2",
])
def test_record_refuses_what_check_refuses(plan, line):
    decided(plan, line)
    before = plan.read_bytes()
    result = run("record", plan, "Q1", input=b"Answer")
    assert result.returncode == 1 and b"Each Advisor-decided line" in result.stderr
    assert plan.read_bytes() == before


def test_plans_that_stay_valid(plan):
    """An older plan takes the two fields and goes on; a resumed Explain plan and one under a grant keep their places."""
    fresh = plan.read_bytes()
    decided(plan, "- D1 Use plain text")
    old = run("check", plan)
    assert old.returncode == 1 and "— touches: nothing".encode() in old.stderr
    plan.write_bytes(plan.read_bytes().replace(b"- D1 Use plain text\n", "- D1 Use plain text — touches: nothing\n".encode()))
    assert run("check", plan).returncode == 0
    assert run("record", plan, "Q1", input=b"Yes").returncode == 0
    for mode, line in (("explain", "- D1 Start with the picture — touches: nothing — shown: box 1, message 4"),
                       ("implement", "- D1 Plain lines in the log — touches: nothing — shown: final report")):
        for status in ("confirmed", "done"):
            plan.write_bytes(fresh)
            decided(plan, line, mode=mode, status=status)
            result = run("check", plan)
            assert result.returncode == 0, result.stderr.decode()


def test_recorder_handles_question_immediately_before_next_heading(plan):
    contents = plan.read_bytes()
    heading = b"## Todo\n"
    start = contents.index(QUESTION) + len(QUESTION)
    end = contents.index(heading)
    plan.write_bytes(contents[:start] + contents[end:])
    result = run("record", plan, "Q1", input=b"Answer\r\n")
    assert result.returncode == 0, result.stderr.decode()
    assert QUESTION not in plan.read_bytes()
    assert b"~~~~text\nAnswer\r\n\n~~~~\n" in plan.read_bytes()
