"""Synthetic cases for the standalone reference checker."""

import pytest

from _standalone_reads import Inventory, missing_reads


@pytest.mark.parametrize("seeded", (False, True), ids=("absent", "outside-inventory"))
@pytest.mark.parametrize("markup, name", [
    ("Read `references/handbook.pdf` before drafting.", "references/handbook.pdf"),
    ("Read **missing.md** before drafting.", "missing.md"),
    ("Read handbook.docx before drafting.", "handbook.docx"),
    ("Read [the handbook](<reference files/handbook.pdf>) first.", "reference files/handbook.pdf"),
    ("[handbook]: references/handbook.pdf", "references/handbook.pdf"),
    ("Read `missing.md` (optional integration: docs-tooling) before drafting.", "missing.md"),
    ("Read **references/handbook** before drafting.", "references/handbook"),
    ("Read the file **.projectrules** before drafting.", ".projectrules"),
    ("Read the file at references/handbook.", "references/handbook"),
    ("The handbook is at **round-notes.pdf**.", "round-notes.pdf"),
    ("Read the file at `training/handbook`.", "training/handbook"),
    ("Read tools/check.py: this is required.", "tools/check.py"),
    ("Read `tools/check.py`: this is required.", "tools/check.py"),
    ("Read the file **references/.projectrules** before drafting.", "references/.projectrules"),
])
def test_missing_reference_forms_and_colocated_fallbacks(tmp_path, markup, name, seeded):
    folder = tmp_path / "write-doc"
    (folder / "references").mkdir(parents=True)
    (folder / "references/available.pdf").touch()
    entry = folder / "SKILL.md"
    entry.write_text(f"Read **references/available.pdf** first.\n{markup}\n", encoding="utf-8")
    full_tree = tmp_path / "template"
    full_tree.mkdir()
    if seeded:
        (full_tree / name).parent.mkdir(parents=True, exist_ok=True)
        (full_tree / name).touch()
    assert missing_reads(folder, Inventory.from_trees(full_tree)) == [f"SKILL.md:2: {name}"]


@pytest.mark.parametrize("seeded", (False, True), ids=("absent", "outside-inventory"))
@pytest.mark.parametrize("nested_dotfile", (True, False), ids=("dotfiles", "extensionless"))
def test_numbered_review_corpus(tmp_path, nested_dotfile, seeded):
    folder = tmp_path / "installed/write-doc"
    full_tree = tmp_path / "full"
    paths = [
        f"references/.projectrules{i:03d}" if nested_dotfile else f"training/handbook{i:03d}"
        for i in range(100)
    ]
    full_tree.mkdir()
    for path in (paths if seeded else []) + ["references/local.pdf"]:
        destination = full_tree / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.touch()
    (folder / "references").mkdir(parents=True)
    (folder / "references/local.pdf").touch()
    lines = ["Read the file **references/local.pdf** before drafting."]
    for index, path in enumerate(paths):
        if nested_dotfile:
            mark = "`" if index % 2 == 0 else "**"
            lines.append(f"Read the file {mark}{path}{mark} before drafting.")
        else:
            lines.append(f"Read the handbook at {path} before drafting.")
    (folder / "SKILL.md").write_text("\n".join(lines), encoding="utf-8")
    assert missing_reads(folder, Inventory.from_trees(full_tree)) == [
        f"SKILL.md:{number}: {path}" for number, path in enumerate(paths, 2)
    ]


def test_approved_fallback_applies_only_to_its_own_reference(tmp_path):
    folder = tmp_path / "write-doc"
    folder.mkdir()
    optional = (
        "Read `docs/guide.md` if available (optional integration: docs-tooling). "
        "Otherwise use the supplied material."
    )
    (folder / "SKILL.md").write_text(
        f"{optional}\nRead `docs/guide.md` before drafting.\n", encoding="utf-8",
    )
    approved = {("write-doc/SKILL.md", optional): ("docs/guide.md",)}
    inventory = Inventory.from_trees(tmp_path / "project")
    assert missing_reads(folder, inventory, approved) == ["SKILL.md:2: docs/guide.md"]


def test_marked_and_located_extensionless_reads_without_inventory(tmp_path):
    folder = tmp_path / "write-doc"
    folder.mkdir()
    (folder / "SKILL.md").write_text(
        "`training/handbook` is required before drafting.\n"
        "Read the updated handbook at training/replacement before drafting.\n",
        encoding="utf-8",
    )
    assert missing_reads(folder, Inventory.from_trees()) == [
        "SKILL.md:1: training/handbook",
        "SKILL.md:2: training/replacement",
    ]


def test_inventory_checks_each_scope_and_keeps_markdown_links_relative(tmp_path):
    folder = tmp_path / "installed/write-doc"
    full_tree = tmp_path / "full"
    for path in (
        "policy/notes", "policy/samples/example", "agents/skills/write-doc/assets/private/readme",
        "agents/skills/write-doc/terms/lexicon", "agents/skills/other/SKILL.md",
    ):
        target = full_tree / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.touch()
    (folder / "references").mkdir(parents=True)
    (folder / "references/local").touch()
    (folder / "references/reading.md").write_text(
        "Open policy/notes.\nInspect policy/samples.\nRead assets/private/readme.\n"
        "Consult lexicon.\nRead ../../other/SKILL.md.\n"
        "Read [the local file](local).\nRead [the missing local file](../local).\n"
        "Read `assets/private/read*`.\nOpen the file handbook before drafting.\n",
        encoding="utf-8",
    )
    assert missing_reads(folder, Inventory.from_trees(full_tree)) == [
        f"references/reading.md:{line}: {path}"
        for line, path in (
            (1, "policy/notes"), (2, "policy/samples"), (3, "assets/private/readme"),
            (4, "lexicon"), (5, "../../other/SKILL.md"), (7, "../local"), (8, "assets/private/read*"),
            (9, "handbook"),
        )
    ]
