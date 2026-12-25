"""`copier update` from v0.16.0 or earlier keeps the questions that wait in work/HUMAN.md (migrations/keep_questions.py).

Each case is a real update of a small sample project. Its template takes the migrations, the script, .gitignore and the
question tool from this repository; without the migration Copier deletes the file.
"""
import os
import shutil
from pathlib import Path

import pytest
import yaml

from test_template import TEMPLATE, copier, git, py

QUEUE = "work/HUMAN.md"
EMPTY = "---\ntitle: Human decision queue\n---\n# Human decision queue\n\n## Open\n\n_None._\n\n## Answered\n"
OPEN = EMPTY.replace("_None._", "### Q-0001: Delete the old backups?\n- asked_by: orchestrator\n- recommended: keep them")
IGNORED = f"{QUEUE}\n"


def commit(root: Path, message: str) -> None:
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)


@pytest.fixture(scope="module")
def template(tmp_path_factory) -> Path:
    """v0.16.0 has the tracked file. v0.17.0 has neither the file nor the migration, as released. v0.17.1 has the migration."""
    root = tmp_path_factory.mktemp("tpl")
    for rel in ("template/tools/_lib.py", "template/tools/question.py"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(TEMPLATE / rel, root / rel)
    config = {"_subdirectory": "template", "_templates_suffix": ".jinja", "_answers_file": ".copier-answers.yml"}
    (root / "template/.copier-answers.yml.jinja").write_text("{{ _copier_answers|to_nice_yaml }}")
    (root / "template/notes.md").write_text("old line\n")
    (root / "template/work").mkdir()
    (root / "template" / QUEUE).write_text(EMPTY)
    (root / "template/.gitignore").write_text("work/plans/\nwork/.locks/\n")
    (root / "copier.yml").write_text(yaml.safe_dump(config))
    git(root, "init", "-q")
    commit(root, "old")
    git(root, "tag", "v0.16.0")

    (root / "template" / QUEUE).unlink()
    shutil.copyfile(TEMPLATE / "template/.gitignore", root / "template/.gitignore")
    (root / "template/notes.md").write_text("new line\n")
    commit(root, "private queue")
    git(root, "tag", "v0.17.0")

    # The sample has no tools, so leave out the step that syncs the adapters after every update.
    config["_migrations"] = [entry for entry in yaml.safe_load((TEMPLATE / "copier.yml").read_text(encoding="utf-8"))["_migrations"]
                             if "keep_questions" in str(entry)]
    assert len(config["_migrations"]) == 1
    (root / "copier.yml").write_text(yaml.safe_dump(config))
    shutil.copytree(TEMPLATE / "migrations", root / "migrations", ignore=shutil.ignore_patterns("__pycache__"))
    commit(root, "migration")
    git(root, "tag", "v0.17.1")
    return root


def project(template: Path, repo: Path, sub: str = ".", version: str = "v0.16.0", queue: str = OPEN, tracked: bool = True) -> Path:
    root = repo / sub
    r = copier("copy", "--defaults", "--trust", "-q", "--vcs-ref", version, str(template), str(root))
    assert r.returncode == 0, r.stderr
    git(repo, "init", "-q")
    (root / QUEUE).parent.mkdir(exist_ok=True)
    if not tracked:
        with (root / ".gitignore").open("a") as ignore:
            ignore.write(IGNORED)
    (root / QUEUE).write_text(queue)
    commit(repo, "init")
    return root


def update(root: Path, version: str = "v0.17.1") -> str:
    r = copier("update", "--defaults", "--trust", "-q", "--vcs-ref", version, cwd=root)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Delete the old backups" not in r.stdout + r.stderr, "the output may be public"
    return r.stderr


def copies(root: Path) -> list[Path]:
    folder = Path(git(root, "rev-parse", "--absolute-git-dir").strip()) / "workcharter"
    return sorted(p for p in folder.rglob("*.md")) if folder.exists() else []


def assert_kept(root: Path, text: str = OPEN) -> None:
    assert (root / QUEUE).read_text() == text
    assert git(root, "ls-files", "--", QUEUE) == ""
    git(root, "check-ignore", "-q", QUEUE)
    listed = py(root, "tools/question.py", "list")
    assert listed.returncode == 0 and "Delete the old backups?" in listed.stdout, listed.stdout + listed.stderr
    assert not copies(root), "the copy goes away once the file is back"


@pytest.mark.parametrize("sub", [".", "apps/one two"], ids=["root", "subfolder"])
@pytest.mark.parametrize("tracked", [True, False], ids=["tracked", "untracked"])
def test_an_open_question_survives_the_update(template, tmp_path, sub, tracked):
    root = project(template, tmp_path, sub, tracked=tracked)
    head = git(root, "rev-parse", "HEAD")
    out = update(root)
    assert_kept(root)
    assert git(root, "rev-parse", "HEAD") == head, "never commit"
    # `u`: without the conflict that Copier marks in .gitignore, where the project and the template added the same line
    staged = git(root, "diff", "--cached", "--name-status", "--relative", "--diff-filter=u").split()
    assert staged == (["D", QUEUE] if tracked else [])
    assert ("is staged" in out) is tracked


def test_without_the_migration_the_question_is_gone(template, tmp_path):
    root = project(template, tmp_path, tracked=False)
    update(root, "v0.17.0")
    assert not (root / QUEUE).exists(), "Copier keeps the file by itself now: the migration may go"


def test_an_update_from_the_version_without_the_file_changes_nothing(template, tmp_path):
    root = project(template, tmp_path, version="v0.17.0")
    assert QUEUE not in update(root)
    assert_kept(root)


def test_a_linked_worktree_and_a_conflict_elsewhere(template, tmp_path):
    main = project(template, tmp_path / "main")
    (main / "notes.md").write_text("my line\n")
    commit(main, "local edit")
    git(main, "worktree", "add", "-q", str(tmp_path / "wt"), "-b", "wt")
    root = tmp_path / "wt"
    update(root)
    assert "<<<<<<<" in (root / "notes.md").read_text()
    assert_kept(root)
    assert (main / QUEUE).read_text() == OPEN and git(main, "status", "--porcelain") == ""


@pytest.mark.parametrize("tracked", [True, False], ids=["tracked", "untracked"])
def test_a_file_without_an_open_question_does_not_come_back(template, tmp_path, tracked):
    text = EMPTY + "\n### Q-0002: Old\n- answer: yes\n"
    root = project(template, tmp_path, queue=text, tracked=tracked)
    update(root)
    assert not (root / QUEUE).exists()
    kept = [p.read_text() for p in copies(root)] or [git(root, "show", f"HEAD:{QUEUE}")]
    assert kept == [text], "in Git, or in a copy when Git never had it"


def test_a_symlink_stays_a_symlink(template, tmp_path):
    root = project(template, tmp_path / "proj")
    target = tmp_path / "mine.md"
    target.write_text(OPEN)
    (root / QUEUE).unlink()
    (root / QUEUE).symlink_to("../../mine.md")
    commit(root, "link")
    update(root)
    assert os.readlink(root / QUEUE) == "../../mine.md"
    assert_kept(root)


def run(root: Path, stage: str) -> str:
    r = py(root, str(TEMPLATE / "migrations/keep_questions.py"), stage)
    assert r.returncode == 0, r.stderr
    return r.stderr


def test_what_cannot_come_back_stays_in_the_copy(template, tmp_path):
    root = project(template, tmp_path)
    path, ignore = root / QUEUE, root / ".gitignore"
    run(root, "before")
    path.unlink()

    assert "does not ignore" in run(root, "after")  # an ignore file that lost the line: private text stays out
    assert not path.exists() and git(root, "ls-files", "--", QUEUE), "nothing is touched"

    ignore.write_text(IGNORED)
    path.write_text("newer\n")
    assert "taken the place" in run(root, "after")
    assert path.read_text() == "newer\n"

    path.unlink()
    lock = root / ".git/index.lock"  # a step that fails: Git cannot write its index
    lock.touch()
    assert "not back" in run(root, "after")
    assert [p.read_text() for p in copies(root)] == [OPEN]
    lock.unlink()

    run(root, "before")  # the update is started again: the copy is still the only one, and it comes back
    run(root, "after")
    assert_kept(root)


def test_an_older_copy_is_neither_overwritten_nor_brought_back(template, tmp_path):
    root = project(template, tmp_path, tracked=False)
    run(root, "before")
    (root / QUEUE).write_text(EMPTY)  # answered since then
    assert "earlier update" in run(root, "before")
    (root / QUEUE).unlink()
    run(root, "after")
    assert not (root / QUEUE).exists()
    assert sorted(p.read_text() for p in copies(root)) == sorted([OPEN, EMPTY])


def test_a_copy_that_cannot_be_made_stops_the_update_before_it_changes_anything(template, tmp_path):
    root = project(template, tmp_path, tracked=False)
    (root / ".git/workcharter").write_text("in the way")
    r = copier("update", "--defaults", "--trust", "-q", "--vcs-ref", "v0.17.1", cwd=root)
    assert r.returncode != 0
    assert (root / QUEUE).read_text() == OPEN and git(root, "status", "--porcelain") == ""


def test_open_questions_come_back_before_the_adapter_sync():
    """The sync can fail on a conflict and end the update, so the step that restores the questions runs first."""
    steps = [str(entry) for entry in yaml.safe_load((TEMPLATE / "copier.yml").read_text(encoding="utf-8"))["_migrations"]]
    keep = [i for i, step in enumerate(steps) if "keep_questions" in step]
    sync = [i for i, step in enumerate(steps) if "sync_agents" in step]
    assert len(keep) == len(sync) == 1 and keep < sync


def test_the_update_guide_says_not_to_repeat_an_applied_update():
    """The sync error comes after the update itself, so a second run would only add trouble."""
    guide = (TEMPLATE / "template/docs/dev/how-to/update-from-template.md").read_text(encoding="utf-8")
    assert "the update itself is already applied and your open questions are kept: do not run it again." in guide
