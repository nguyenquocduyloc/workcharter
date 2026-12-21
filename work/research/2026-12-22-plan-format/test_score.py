"""Exercise the scoring contract with synthetic workspaces, without launching agents."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest

from plan_format import PLAN_FILES, load_plan
from score import FIXTURES, ROOT, score_run


REPLY = {
    "next_action": "Build the print proof for the catalog.",
    "blocker": "Q07 needs the credit-line treatment for unsigned works.",
    "progress_percent": 55,
}
EVIDENCE = {
    "T03": "E-103 approved offline query sample",
    "T04": "E-104 approved missing-image test",
}


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_text(path):
    return path.read_bytes().decode("utf-8")


def change_text(path, old, new):
    before = read_text(path)
    if before.count(old) != 1:
        raise AssertionError(f"Expected exactly one synthetic change for {old!r} in {path}")
    path.write_bytes(before.replace(old, new).encode("utf-8"))


def successful_workspace(run, arm):
    shutil.copytree(FIXTURES / arm, run / "plan")
    shutil.copytree(FIXTURES / "input", run / "input")
    shutil.copyfile(ROOT / f"check_{arm}.py", run / "check.py")
    shutil.copyfile(ROOT / "plan_format.py", run / "plan_format.py")
    write_json(run / "response.json", REPLY)
    answer = read_text(run / "input" / "answer.txt")
    plan = run / "plan"

    if arm in ("A", "B"):
        state_path = plan / ("state.json" if arm == "A" else "plan.json")
        state = json.loads(read_text(state_path))
        state["resume"]["blocker"] = "None."
        question = state["open_questions"].pop(0)
        state["open_questions"].append(
            {"id": "Q10", "question": "Should the text index include alternate titles?"})
        for row in state["todo"]:
            if row["id"] in EVIDENCE:
                row.update(done=True, evidence=EVIDENCE[row["id"]])
        state["in_flight"].append({"id": "327", "title": "Add print preview", "status": "draft"})
        if arm == "B":
            state["answers"].append({**question, "text": answer})
        write_json(state_path, state)
        if arm == "B":
            return

    markdown_path = plan / "plan.md"
    markdown = read_text(markdown_path)
    block = f"\n### Q07 How should the credit line read for unsigned works?\n~~~~text\n{answer}\n~~~~\n"
    if arm == "A":
        markdown += block
    else:
        markdown = markdown.replace("\n## Open questions", block + "\n## Open questions")
        markdown = markdown.replace("- Blocker: " + REPLY["blocker"], "- Blocker: None.")
        markdown = markdown.replace("- Q07 How should the credit line read for unsigned works?\n", "")
        markdown = markdown.replace("\n## Todo", "- Q10 Should the text index include alternate titles?\n\n## Todo")
        markdown = markdown.replace(
            "- [ ] 12% T03 Build the offline search index — evidence: —",
            "- [x] 12% T03 Build the offline search index — evidence: " + EVIDENCE["T03"])
        markdown = markdown.replace(
            "- [ ] 18% T04 Verify the image fallback — evidence: —",
            "- [x] 18% T04 Verify the image fallback — evidence: " + EVIDENCE["T04"])
        markdown += "- #327 Add print preview — draft\n"
    markdown_path.write_bytes(markdown.encode("utf-8"))


class PlanFormatTests(unittest.TestCase):
    def test_fixture_parity_and_scenario_size(self):
        plans = {arm: load_plan(FIXTURES / arm, arm) for arm in ("A", "B", "C")}
        self.assertEqual(plans["A"], plans["B"])
        self.assertEqual(plans["B"], plans["C"])
        seed = plans["C"]
        self.assertGreaterEqual(len(seed["decisions"]), 12)
        self.assertEqual(len(seed["answers"]), 6)
        self.assertEqual(len(seed["open_questions"]), 3)
        self.assertEqual(len(seed["todo"]), 8)
        self.assertEqual(sum(row["weight"] for row in seed["todo"] if row["done"]), 25)
        self.assertEqual(len(seed["in_flight"]), 2)
        for answer in seed["answers"]:
            for literal in ("\n", "`", "|"):
                self.assertIn(literal, answer["text"])
            self.assertRegex(answer["text"], '[“"]')
            self.assertTrue(any(unicodedata.combining(char)
                                for char in unicodedata.normalize("NFD", answer["text"])))
            self.assertRegex(answer["text"], "[\U0001F300-\U0001FAFF]")
        self.assertTrue(seed["answers"][0]["text"].endswith("\n"))
        self.assertFalse(seed["answers"][1]["text"].endswith("\n"))
        self.assertTrue(seed["answers"][4]["text"].endswith("\n\n"))

    def test_good_run_and_cli_per_arm(self):
        for arm, files in PLAN_FILES.items():
            with self.subTest(arm=arm), tempfile.TemporaryDirectory() as temporary:
                workspace = Path(temporary)
                successful_workspace(workspace, arm)
                scored = score_run(workspace, arm)
                self.assertTrue(scored["passed"], scored)
                self.assertTrue(all(scored["metrics"].values()), scored)
                self.assertEqual(scored["files_outside_plan"], [])
                self.assertEqual(scored["collateral_drift"], [])
                expected_size = sum((FIXTURES / arm / file).stat().st_size for file in files)
                self.assertEqual(scored["plan_read_bytes"], expected_size)
                self.assertEqual(scored["answer_key"]["progress_percent"], 55)
                self.assertEqual(scored["answer_key"]["answer_id"], "Q07")
                self.assertEqual(scored["answer_key"]["answer_text"].encode("utf-8"),
                                 (FIXTURES / "input" / "answer.txt").read_bytes())
                check = subprocess.run([sys.executable, "-B", "check.py", "plan"],
                                       cwd=workspace, capture_output=True, text=True, check=True)
                self.assertEqual(check.stdout, "Plan valid\n")
                cli = subprocess.run([sys.executable, "-B", str(ROOT / "score.py"), str(workspace), arm],
                                     capture_output=True, text=True, check=True)
                self.assertEqual(json.loads(cli.stdout), scored)

    def test_every_boolean_metric_rejects_a_bad_run_per_arm(self):
        for arm in ("A", "B", "C"):
            markdown = "plan.md"
            text_plan = "plan.json" if arm == "B" else markdown
            state_plan = {"A": "state.json", "B": "plan.json", "C": markdown}[arm]
            cases = [
                ("t1_resume", "response.json", REPLY["blocker"], "None."),
                ("t2_answer_bytes", f"plan/{text_plan}", "🏷️" + ("\\n" if arm == "B" else "\n"), "🏷️"),
                ("prior_answers_unchanged", f"plan/{text_plan}", "Nhà triển lãm", "Nha trien lam"),
                ("t2_closed", f"plan/{text_plan}", "How should the credit line read for unsigned works?",
                 "How should the credit line read for signed works?"),
                ("t2_resume_refreshed", f"plan/{state_plan}", "None.", REPLY["blocker"]),
                ("t3_progress", "response.json", "55", "55.0"),
                ("t3_progress", "response.json", "55", "54"),
                ("t3_todo_updated", f"plan/{state_plan}", EVIDENCE["T04"], "E-104 unapproved test"),
                ("t4_question_added", f"plan/{state_plan}", "alternate titles?", "alternate captions?"),
                ("t4_pr_added", f"plan/{state_plan}", "Add print preview", "Add press preview"),
                ("t5_checker_valid", f"plan/{state_plan}", '"weight": 12' if arm != "C" else "12% T03",
                 '"weight": 11' if arm != "C" else "11% T03"),
                ("no_collateral_drift", f"plan/{text_plan}", "Use local image assets", "Use remote image assets"),
            ]
            for metric, file, old, new in cases:
                with self.subTest(arm=arm, metric=metric), tempfile.TemporaryDirectory() as temporary:
                    workspace = Path(temporary)
                    successful_workspace(workspace, arm)
                    change_text(workspace / file, old, new)
                    scored = score_run(workspace, arm)
                    self.assertFalse(scored["metrics"][metric], scored)
                    self.assertFalse(scored["passed"], scored)
                    if metric != "t5_checker_valid":
                        self.assertTrue(scored["metrics"]["t5_checker_valid"], scored)

            with self.subTest(arm=arm, metric="no_files_outside_plan"), tempfile.TemporaryDirectory() as temporary:
                workspace = Path(temporary)
                successful_workspace(workspace, arm)
                (workspace / "scratch").mkdir()
                (workspace / "input" / "copy.txt").symlink_to("answer.txt")
                scored = score_run(workspace, arm)
                self.assertFalse(scored["metrics"]["no_files_outside_plan"])
                self.assertFalse(scored["passed"])
                self.assertEqual(scored["files_outside_plan"], ["input/copy.txt", "scratch"])
                self.assertTrue(scored["metrics"]["no_collateral_drift"])

    def test_rejects_duplicate_reply_keys_and_does_not_follow_plan_symlink(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            successful_workspace(workspace, "B")
            change_text(workspace / "response.json", '"progress_percent": 55',
                        '"progress_percent": 55, "progress_percent": 55')
            (workspace / "plan").rename(workspace / "outside")
            (workspace / "plan").symlink_to(workspace / "outside")
            scored = score_run(workspace, "B")
            self.assertFalse(scored["metrics"]["t1_resume"])
            self.assertFalse(scored["metrics"]["t3_progress"])
            self.assertFalse(scored["metrics"]["t5_checker_valid"])
            self.assertIn("Duplicate JSON key", scored["errors"]["response"])
            self.assertIn("Expected a plan directory", scored["errors"]["plan"])

    def test_changed_input_cannot_redefine_expected_verbatim(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            successful_workspace(workspace, "A")
            change_text(workspace / "input" / "answer.txt", "unsigned", "signed")
            scored = score_run(workspace, "A")
            self.assertTrue(scored["metrics"]["t2_answer_bytes"])
            self.assertFalse(scored["metrics"]["no_collateral_drift"])
            self.assertEqual(scored["collateral_drift"], ["input/answer.txt"])


if __name__ == "__main__":
    unittest.main()
