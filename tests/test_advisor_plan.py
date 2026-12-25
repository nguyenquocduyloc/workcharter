"""The advisor plan in a generated project and an installed skill: what runs, not how a page words it.

Generates nothing itself; it copies the shared read-only `full` project.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = "template/agents/skills/advisor-partner/"
COMPONENTS = "template/agents/components/"


def py(project, *args):
    return subprocess.run([sys.executable, "-B", *args], cwd=project, capture_output=True, text=True,
                          timeout=300, env={**os.environ, "REPO_ROOT": str(project)})


def test_check_skips_work_plans_and_would_not_skip_anything_else(full, tmp_path):
    p = shutil.copytree(full, tmp_path / "p")
    plan = (ROOT / SKILL / "assets/plan.md").read_text(encoding="utf-8")
    # The unfilled template has placeholder front matter and a dangling link: a scanned file would fail.
    sample = plan + "\nSee [a missing page](no-such-page.md).\n"
    stray = p / "work" / "research" / "2026-12-05-not-a-plan.md"
    stray.write_text(sample, encoding="utf-8")
    r = py(p, "tools/check.py", "--strict")
    assert r.returncode != 0, "the sample must be rejected outside work/plans/, or this test proves nothing"
    stray.unlink()
    (p / "work" / "plans").mkdir()
    (p / "work" / "plans" / "2026-12-05-example.md").write_text(sample, encoding="utf-8")
    r = py(p, "tools/check.py", "--strict")
    assert r.returncode == 0, r.stdout + r.stderr


def test_a_generated_project_git_ignores_work_plans(full, tmp_path):
    p = shutil.copytree(full, tmp_path / "p")
    subprocess.run(["git", "-C", str(p), "init", "-q"], check=True)
    (p / "work" / "plans").mkdir()
    (p / "work" / "plans" / "2026-12-05-example.md").write_text("# plan\n", encoding="utf-8")
    ignored = subprocess.run(["git", "-C", str(p), "check-ignore", "-q", "work/plans/2026-12-05-example.md"])
    assert ignored.returncode == 0, "work/plans/ must be git-ignored"
    assert "work/plans/" in (p / ".gitignore").read_text(encoding="utf-8")


def test_the_advisor_installed_alone_brings_its_plan_and_user_choice_pages(tmp_path):
    for name in ("advisor-associate", "advisor-partner"):
        project = tmp_path / name
        project.mkdir()
        result = subprocess.run(
            [sys.executable, "-B", str(ROOT / "template/tools/install_skills.py"), "--target", "agents",
             "--root", str(ROOT / "template"), "--skill", name, "--project", str(project)],
            cwd=ROOT, capture_output=True, text=True, timeout=45,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        installed = project / ".agents/skills" / name
        assert list(installed.parent.iterdir()) == [installed]
        for component in (COMPONENTS + "advisor-plan.md", COMPONENTS + "advisor-user-choices.md"):
            assert (installed / "references/components" / Path(component).name).read_bytes() == (ROOT / component).read_bytes()
        assert not (project / "agents").exists()
        assert not (project / "work").exists()


def test_bulk_install_includes_portable_research_question(tmp_path):
    result = subprocess.run(
        [sys.executable, "-B", str(ROOT / "template/tools/install_skills.py"), "--target", "agents",
         "--root", str(ROOT / "template"), "--all", "--project", str(tmp_path)],
        cwd=ROOT, capture_output=True, text=True, timeout=45,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / ".agents/skills/research-question/SKILL.md").is_file()
    assert not (tmp_path / "agents").exists()
    assert not (tmp_path / "work").exists()


def test_writes_files_may_name_the_plans_folder_and_the_roster_and_adapter_show_it(full):
    roster = (full / "agents" / "ROSTER.md").read_text(encoding="utf-8")
    row = next(line for line in roster.splitlines() if line.startswith("| [`advisor`]"))
    assert "`work/plans/`" in row, row
    adapter = (full / ".claude" / "agents" / "advisor.md").read_text(encoding="utf-8")
    assert "work/plans/" in adapter


def test_the_generated_roster_states_the_precedence_and_gives_the_advisor_the_plans_folder(full):
    roster = (full / "agents" / "ROSTER.md").read_text(encoding="utf-8")
    assert "`writes_files` claim takes precedence over an inherited folder owner" in " ".join(roster.split())
    # The folder is inherited from the orchestrator's `work/`: only the explicit claim makes the advisor its writer.
    work = (full / "work" / "README.md").read_text(encoding="utf-8")
    assert re.search(r"^owner_role: orchestrator$", work, re.M)
    orchestrator = (full / "agents/roles/orchestrator/ROLE.md").read_text(encoding="utf-8")
    assert "work/plans" not in orchestrator
