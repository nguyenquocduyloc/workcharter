"""`copier update` keeps an edited generated copy that Git ignores, also when its source is gone (migrations/keep_edited.py).

Each case is a real update of a small sample project with the real sync tool.
"""
import json
import os
import shutil
from pathlib import Path

import pytest
import yaml

from test_template import TEMPLATE, copier, git, py

GONE, STAYS, UNTOUCHED = (f".claude/skills/{name}/SKILL.md" for name in ("gone", "stays", "untouched"))
MINE = "\nmy own words\n"


def commit(root: Path, message: str) -> None:
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)


@pytest.fixture(scope="module")
def template(tmp_path_factory) -> Path:
    """v2.0.0 has no skill `gone` and `untouched` any more. In v1.9.0 the migration is missing."""
    root = tmp_path_factory.mktemp("tpl")
    for name in ("_lib", "_generated", "sync_agents", "sync_components"):
        (root / "template/tools").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(TEMPLATE / f"template/tools/{name}.py", root / f"template/tools/{name}.py")
    for name in ("gone", "stays", "untouched"):
        (root / f"template/agents/skills/{name}").mkdir(parents=True)
        (root / f"template/agents/skills/{name}/SKILL.md").write_text(f"---\nname: {name}\ndescription: Does it.\n---\nDo it.\n")
    (root / "template/agents/adapters").mkdir()
    (root / "template/agents/adapters/targets.json").write_text('{"claude": {"enabled": true}}\n')
    (root / "template/AGENTS.md").write_text("# Rules\n")
    (root / "template/.gitignore").write_text(".claude/\nwork/.locks/\n__pycache__/\n")
    (root / "template/.copier-answers.yml.jinja").write_text("{{ _copier_answers|to_nice_yaml }}")
    config = yaml.safe_load((TEMPLATE / "copier.yml").read_text(encoding="utf-8"))
    sample = {"_subdirectory": "template", "_templates_suffix": ".jinja", "_answers_file": ".copier-answers.yml",
              "_tasks": [task for task in config["_tasks"] if "sync_agents" in str(task)]}
    (root / "copier.yml").write_text(yaml.safe_dump(sample))
    git(root, "init", "-q")
    commit(root, "old")
    git(root, "tag", "v1.0.0")

    for name in ("gone", "untouched"):
        shutil.rmtree(root / f"template/agents/skills/{name}")
    commit(root, "without the migration")
    git(root, "tag", "v1.9.0")

    sample["_migrations"] = [entry for entry in config["_migrations"] if "keep_edited" in str(entry) or "sync_agents" in str(entry)]
    assert len(sample["_migrations"]) == 2
    (root / "copier.yml").write_text(yaml.safe_dump(sample))
    shutil.copytree(TEMPLATE / "migrations", root / "migrations", ignore=shutil.ignore_patterns("__pycache__"))
    commit(root, "migration")
    git(root, "tag", "v2.0.0")
    return root


def updated(template: Path, repo: Path, sub: str, version: str) -> tuple[Path, str]:
    root = repo / sub
    r = copier("copy", "--defaults", "--trust", "-q", "--vcs-ref", "v1.0.0", str(template), str(root))
    assert r.returncode == 0, r.stderr
    git(repo, "init", "-q")
    commit(repo, "init")
    for rel in (GONE, STAYS):
        (root / rel).write_text((root / rel).read_text() + MINE)
    r = copier("update", "--defaults", "--trust", "-q", "--vcs-ref", version, cwd=root)
    assert r.returncode == 0, r.stdout + r.stderr
    return root, r.stdout + r.stderr


@pytest.mark.parametrize("sub", [".", "apps/one two"], ids=["root", "subfolder"])
def test_an_edited_copy_without_a_source_is_still_there_and_is_named(template, tmp_path, sub):
    root, said = updated(template, tmp_path, sub, "v2.0.0")
    for rel in (GONE, STAYS):
        assert MINE in (root / rel).read_text(), said
    assert f"{GONE}: this version has no source for it, and it stays" in said
    assert not (root / UNTOUCHED).exists(), "nobody edited it, so it goes"
    assert not list((tmp_path / ".git").rglob("SKILL.md")), "the copy goes away once the file is back"
    for _ in range(2):
        assert f"kept {GONE}: no longer generated" in py(root, "tools/sync_agents.py").stdout


def test_without_the_migration_the_edit_is_gone(template, tmp_path):
    root, _ = updated(template, tmp_path, ".", "v1.9.0")
    assert not (root / GONE).exists(), "Copier keeps the file by itself now: the migration may go"


@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0, reason="needs file permissions")
def test_a_copy_that_cannot_be_read_stops_the_update_with_its_name(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / "agents/adapters").mkdir(parents=True)
    (tmp_path / "agents/adapters/manifest.json").write_text(json.dumps({"files": {GONE: "0" * 64}}))
    (tmp_path / GONE).parent.mkdir(parents=True)
    (tmp_path / GONE).write_text(MINE)
    (tmp_path / GONE).chmod(0)
    r = py(tmp_path, str(TEMPLATE / "migrations/keep_edited.py"), "before")
    assert r.returncode == 1 and GONE in r.stderr and "Traceback" not in r.stderr, r.stderr


def test_a_copy_that_cannot_go_back_stays_beside_and_is_named(tmp_path, monkeypatch, capsys):
    monkeypatch.syspath_prepend(str(TEMPLATE / "migrations"))
    import keep_edited

    git(tmp_path, "init", "-q")
    monkeypatch.chdir(tmp_path)
    aside = keep_edited.folder() / GONE
    aside.parent.mkdir(parents=True)
    aside.write_text(MINE)
    (tmp_path / GONE).parent.mkdir(parents=True)
    (tmp_path / GONE).write_text("another\n")
    keep_edited.after()
    assert f"{GONE}: your edited copy is not back. It is at {aside}" in capsys.readouterr().err
    assert aside.read_text() == MINE
    keep_edited.before()  # the next update does not write over it
    assert "an earlier update left copies" in capsys.readouterr().err
    assert [p.read_text() for p in (tmp_path / ".git").rglob("SKILL.md")] == [MINE]
