"""Post-replay regression cases for the frozen plan-format scorer."""

import json
from pathlib import Path
import runpy
import subprocess
import sys

import pytest


REPLAY = Path(__file__).resolve().parents[1] / "work/research/2026-12-22-plan-format"


@pytest.mark.parametrize(("change", "metric"), [
    ("answer_order", "t2_closed"),
    ("completed_weight", "t3_todo_updated"),
])
def test_frozen_scorer_checks_narrow_comparisons(tmp_path, monkeypatch, change, metric):
    monkeypatch.syspath_prepend(str(REPLAY))
    fixture_tools = runpy.run_path(str(REPLAY / "test_score.py"))
    fixture_tools["successful_workspace"](tmp_path, "B")

    path = tmp_path / "plan/plan.json"
    plan = json.loads(path.read_bytes())
    if change == "answer_order":
        answer = plan["answers"].pop()
        assert answer["id"] == "Q07"
        plan["answers"].insert(0, answer)
    else:
        done = next(row for row in plan["todo"] if row["done"])
        assert done["id"] == "T01"
        done["done"] = False
    fixture_tools["write_json"](path, plan)

    result = subprocess.run([sys.executable, "-B", str(REPLAY / "score.py"), str(tmp_path), "B"],
                            check=True, capture_output=True)
    metrics = json.loads(result.stdout)["metrics"]
    assert metrics["t5_checker_valid"]
    assert not metrics[metric]
