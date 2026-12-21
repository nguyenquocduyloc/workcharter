"""Read the three fixture formats into one representation and check plan structure."""

import json
from pathlib import Path
import re
import sys


PLAN_FILES = {"A": ("plan.md", "state.json"), "B": ("plan.json",), "C": ("plan.md",)}
STATE = "resume format_version status open_questions todo in_flight"
NARRATIVE = "title decisions cases answers"
RESUME = "phase next_action blocker"
ROWS = {
    "decisions": ("id choice reason", r"D[0-9]+"),
    "cases": ("id scenario handling", r"C[0-9]+"),
    "answers": ("id question text", r"Q[0-9]+"),
    "open_questions": ("id question", r"Q[0-9]+"),
    "todo": ("id weight task done evidence", r"T[0-9]+"),
    "in_flight": ("id title status", r"[1-9][0-9]*"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_file(path):
    require(not path.is_symlink() and path.is_file(), f"Expected a regular file: {path}")
    return path.read_bytes()


def json_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(read_file(path).decode("utf-8"), object_pairs_hook=json_object)


def exact_keys(record, names, label):
    require(isinstance(record, dict) and record.keys() == set(names.split()),
            f"Wrong fields for {label}: expected {names}")


def match_line(pattern, line):
    match = re.fullmatch(pattern, line)
    require(match is not None, f"Unexpected Markdown line: {line}")
    return match.groups()


def markdown_rows(body, pattern, fields):
    return [dict(zip(fields.split(), match_line(pattern, line)))
            for line in body.strip("\n").split("\n") if line]


def split_heading(source, heading):
    before, separator, after = source.partition(f"\n## {heading}\n")
    require(bool(separator), f"Missing Markdown section: {heading}")
    return before, after


ANSWER = re.compile(r"\n*### (Q[0-9]+) ([^\n]+)\n~~~~text\n(.*?)\n~~~~\n", re.DOTALL)


def markdown_story(source):
    opening, source = split_heading(source, "Decisions")
    decisions, source = split_heading(source, "Cases")
    cases, source = split_heading(source, "Answers")
    answers = []
    cursor = 0
    while match := ANSWER.match(source, cursor):
        answers.append(dict(zip(("id", "question", "text"), match.groups())))
        cursor = match.end()
    return (
        opening.strip("\n"),
        {
            "decisions": markdown_rows(decisions, r"- (D[0-9]+) (.+?) — (.+)", "id choice reason"),
            "cases": markdown_rows(cases, r"- (C[0-9]+) (.+?) — (.+)", "id scenario handling"),
            "answers": answers,
        },
        source[cursor:],
    )


def read_markdown(source, arm):
    opening, plan, tail = markdown_story(source)
    if arm == "A":
        require(not tail.strip("\n"), "Unexpected text after Answers")
        plan["title"], = match_line(r"# (.+)", opening)
        return plan

    version, title, status, phase, action, blocker = match_line(
        r"---\nformat_version: ([0-9]+)\ntitle: (.+)\nstatus: (.+)\n---\n\n"
        r"## Resume\n- Phase: (.+)\n- Next action: (.+)\n- Blocker: (.+)", opening)
    extra, tail = split_heading(tail, "Open questions")
    require(not extra.strip("\n"), "Unexpected text after Answers")
    questions, tail = split_heading(tail, "Todo")
    todo, prs = split_heading(tail, "In flight")
    todos = markdown_rows(todo, r"- \[([x ])\] ([0-9]+)% (T[0-9]+) (.+?) — evidence: (.+)",
                         "done weight id task evidence")
    for row in todos:
        row["done"] = row["done"] == "x"
        row["weight"] = int(row["weight"])
        if row["evidence"] == "—":
            row["evidence"] = ""
    plan.update(
        title=title, format_version=int(version), status=status,
        resume={"phase": phase, "next_action": action, "blocker": blocker},
        open_questions=markdown_rows(questions, r"- (Q[0-9]+) (.+)", "id question"),
        todo=todos,
        in_flight=markdown_rows(prs, r"- #([1-9][0-9]*) (.+?) — (.+)", "id title status"),
    )
    return plan


def check_text(value, label, *, multiline=False, empty=False):
    require(isinstance(value, str) and (bool(value.strip()) or (empty and value == "")),
            f"Expected text for {label}")
    value.encode("utf-8")
    require(multiline or value.splitlines() == [value] or (empty and value == ""),
            f"Expected single-line text for {label}")


def validate(plan):
    exact_keys(plan, f"{STATE} {NARRATIVE}", "plan")
    require(type(plan["format_version"]) is int and plan["format_version"] == 1,
            "Expected format version 1")
    check_text(plan["title"], "title")
    require(plan["status"] in ("draft", "confirmed", "done"), "Unknown plan status")
    exact_keys(plan["resume"], RESUME, "Resume")
    for field, value in plan["resume"].items():
        check_text(value, f"Resume {field}")

    ids = set()
    for section, (fields, id_pattern) in ROWS.items():
        require(isinstance(plan[section], list), f"Expected a list for {section}")
        for row in plan[section]:
            exact_keys(row, fields, section)
            key = row["id"]
            require(isinstance(key, str) and re.fullmatch(id_pattern, key) and key not in ids,
                    f"Invalid or duplicate id in {section}: {key}")
            ids.add(key)
            for field, value in row.items():
                if field not in ("weight", "done"):
                    check_text(value, f"{key} {field}", multiline=field == "text",
                               empty=field == "evidence" and row.get("done") is False)
            if section == "todo":
                require(type(row["done"]) is bool, f"Invalid checkbox for {key}")
                require(type(row["weight"]) is int and 1 <= row["weight"] <= 100,
                        f"Invalid weight for {key}")
            if section == "in_flight":
                require(row["status"] in ("draft", "review"), f"Invalid PR status for {key}")
    require(sum(row["weight"] for row in plan["todo"]) == 100, "Todo weights must sum to 100")


def load_plan(directory, arm):
    require(not directory.is_symlink() and directory.is_dir(), "Expected a plan directory")
    require({path.name for path in directory.iterdir()} == set(PLAN_FILES[arm]),
            f"Expected only {', '.join(PLAN_FILES[arm])} inside the plan directory")
    if arm == "B":
        plan = read_json(directory / "plan.json")
        require(isinstance(plan, dict) and next(iter(plan), None) == "resume",
                "Resume must be the first field")
    else:
        plan = read_markdown(read_file(directory / "plan.md").decode("utf-8"), arm)
        if arm == "A":
            state = read_json(directory / "state.json")
            require(isinstance(state, dict) and next(iter(state), None) == "resume",
                    "Resume must be the first state field")
            exact_keys(state, STATE, "state")
            plan.update(state)
    validate(plan)
    return plan


def check(arm):
    if len(sys.argv) != 2:
        sys.exit(f"Usage: {Path(sys.argv[0]).name} PLAN_DIRECTORY")
    try:
        load_plan(Path(sys.argv[1]), arm)
    except (OSError, ValueError, RecursionError) as error:
        sys.exit(str(error))
    print("Plan valid")
