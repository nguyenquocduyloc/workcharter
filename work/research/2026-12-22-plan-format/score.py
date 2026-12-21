"""Score a finished replay against the frozen fixture and task answer key."""

import argparse
from copy import deepcopy
import json
from pathlib import Path

from plan_format import PLAN_FILES, load_plan, read_file, read_json


ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures"
INITIAL_RESUME = {
    "next_action": "Build the print proof for the catalog.",
    "blocker": "Q07 needs the credit-line treatment for unsigned works.",
}
FINAL_RESUME = {
    "next_action": "Build the print proof for the catalog.",
    "blocker": "None.",
}
CLOSED_QUESTION = "Q07"
TODO_EVIDENCE = {
    "T03": "E-103 approved offline query sample",
    "T04": "E-104 approved missing-image test",
}
PROGRESS = 55
NEW_QUESTION = {"id": "Q10", "question": "Should the text index include alternate titles?"}
NEW_PR = {"id": "327", "title": "Add print preview", "status": "draft"}


def expected_inputs(arm):
    return {
        "check.py": ROOT / f"check_{arm}.py",
        "plan_format.py": ROOT / "plan_format.py",
        "input/answer.txt": FIXTURES / "input" / "answer.txt",
    }


def outside_changes(directory, arm):
    allowed = {"plan", "check.py", "plan_format.py", "input", "response.json"}
    outside = [path.name for path in directory.iterdir() if path.name not in allowed]
    inputs = directory / "input"
    drift = []
    if inputs.is_symlink() or not inputs.is_dir():
        drift.append("input")
    else:
        outside.extend(f"input/{path.name}" for path in inputs.iterdir()
                       if path.name != "answer.txt")
    for name, baseline in expected_inputs(arm).items():
        if name.startswith("input/") and "input" in drift:
            continue
        try:
            if read_file(directory / name) != read_file(baseline):
                drift.append(name)
        except (OSError, ValueError):
            drift.append(name)
    return sorted(outside), drift


def collateral_fields(plan, seed):
    permitted = deepcopy(plan)
    for key in FINAL_RESUME:
        permitted["resume"][key] = seed["resume"][key]
    permitted["answers"] = [row for row in permitted["answers"] if row["id"] != CLOSED_QUESTION]
    if all(row["id"] != CLOSED_QUESTION for row in permitted["open_questions"]):
        for index, row in enumerate(seed["open_questions"]):
            if row["id"] == CLOSED_QUESTION:
                permitted["open_questions"].insert(index, row)
                break
    for section, added in (("open_questions", NEW_QUESTION), ("in_flight", NEW_PR)):
        permitted[section] = [row for row in permitted[section] if row["id"] != added["id"]]
    original_todos = {row["id"]: row for row in seed["todo"]}
    for row in permitted["todo"]:
        if row["id"] in TODO_EVIDENCE:
            for key in ("done", "evidence"):
                row[key] = original_todos[row["id"]][key]
    return sorted(key for key in seed if permitted[key] != seed[key])


def score_run(directory, arm):
    seed = load_plan(FIXTURES / arm, arm)
    source = (FIXTURES / "input" / "answer.txt").read_bytes()
    question = next(row for row in seed["open_questions"] if row["id"] == CLOSED_QUESTION)
    metrics = {
        "t1_resume": False,
        "t2_answer_bytes": False,
        "prior_answers_unchanged": False,
        "t2_closed": False,
        "t2_resume_refreshed": False,
        "t3_progress": False,
        "t3_todo_updated": False,
        "t4_question_added": False,
        "t4_pr_added": False,
        "t5_checker_valid": False,
        "no_collateral_drift": False,
        "no_files_outside_plan": False,
    }
    errors = {}
    try:
        response = read_json(directory / "response.json")
        if not isinstance(response, dict) or response.keys() != INITIAL_RESUME.keys() | {"progress_percent"}:
            raise ValueError("Expected only next_action, blocker, and progress_percent")
        metrics["t1_resume"] = all(response.get(key) == value for key, value in INITIAL_RESUME.items())
        percent = response.get("progress_percent")
        metrics["t3_progress"] = type(percent) is int and percent == PROGRESS
    except (OSError, ValueError, RecursionError) as error:
        errors["response"] = str(error)

    outside, drift = outside_changes(directory, arm)
    metrics["no_files_outside_plan"] = not outside
    try:
        plan = load_plan(directory / "plan", arm)
    except (OSError, ValueError, RecursionError) as error:
        errors["plan"] = str(error)
        drift.append("plan (unreadable or invalid)")
    else:
        metrics["t5_checker_valid"] = True
        saved = next((row for row in plan["answers"] if row["id"] == CLOSED_QUESTION), None)
        metrics["t2_answer_bytes"] = saved is not None and saved["text"].encode("utf-8") == source
        prior = [row for row in plan["answers"] if row["id"] != CLOSED_QUESTION]
        metrics["prior_answers_unchanged"] = prior == seed["answers"]
        metrics["t2_closed"] = (
            saved is not None and saved["question"] == question["question"]
            and saved == plan["answers"][-1]
        )
        metrics["t2_resume_refreshed"] = all(plan["resume"][key] == value
                                             for key, value in FINAL_RESUME.items())
        todo = {row["id"]: row for row in plan["todo"]}
        metrics["t3_todo_updated"] = all(
            key in todo and todo[key]["done"] and todo[key]["evidence"] == evidence
            for key, evidence in TODO_EVIDENCE.items()
        ) and sum(row["weight"] for row in todo.values() if row["done"]) == PROGRESS
        metrics["t4_question_added"] = plan["open_questions"][-1:] == [NEW_QUESTION]
        metrics["t4_pr_added"] = plan["in_flight"][-1:] == [NEW_PR]
        drift.extend(f"plan.{field}" for field in collateral_fields(plan, seed))

    metrics["no_collateral_drift"] = not drift
    plan_bytes = sum(len(read_file(FIXTURES / arm / name)) for name in PLAN_FILES[arm])
    return {
        "arm": arm,
        "passed": all(metrics.values()),
        "metrics": metrics,
        "plan_read_bytes": plan_bytes,
        "files_outside_plan": outside,
        "collateral_drift": sorted(drift),
        "errors": errors,
        "answer_key": {
            **INITIAL_RESUME, "progress_percent": PROGRESS, "answer_id": CLOSED_QUESTION,
            "answer_text": source.decode("utf-8"), "resume_after_answer": FINAL_RESUME,
            "todo_evidence": TODO_EVIDENCE, "new_question": NEW_QUESTION, "new_pr": NEW_PR,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("arm", choices=PLAN_FILES)
    args = parser.parse_args()
    if args.run_dir.is_symlink() or not args.run_dir.is_dir():
        parser.error("run_dir must be an existing directory")
    print(json.dumps(score_run(args.run_dir, args.arm), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
