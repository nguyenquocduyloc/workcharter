"""Links to the escalation protocol resolve, and the scan for them follows no link and reads no pipe."""
import os
import re
import stat
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "template/agents/protocols/escalation.md"


def read_regular_markdown(root, path):
    """Read a regular file through directory descriptors, refusing symlink components."""
    parts = path.relative_to(root).parts
    assert parts and ".." not in parts, path
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = child
        if not stat.S_ISREG(os.stat(parts[-1], dir_fd=directory, follow_symlinks=False).st_mode):
            return None
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                return None
            return handle.read()
    finally:
        os.close(directory)


def markdown_sources(root):
    for folder in ("template", "docs"):
        start = root / folder
        if start.is_symlink() or not start.is_dir():
            continue
        for directory, subdirs, names in os.walk(start, followlinks=False):
            parent = Path(directory)
            subdirs[:] = sorted(name for name in subdirs if name != "release-notes"
                                and not (parent / name).is_symlink())
            for name in sorted(names):
                if not name.endswith((".md", ".md.jinja")):
                    continue
                source = parent / name
                content = read_regular_markdown(root, source)
                if content is not None:
                    yield source, content


def check_escalation_links(root):
    path = root / PROTOCOL
    text = read_regular_markdown(root, path)
    assert text is not None, path
    headings = re.findall(r"^## (.+)$", text, re.M)
    anchors = {re.sub(r"[^a-z0-9 -]", "", heading.lower()).replace(" ", "-") for heading in headings}
    for source, content in markdown_sources(root):
        for target, anchor in re.findall(r"\]\(([^):]*escalation\.md)(?:#([^)]*))?\)", content):
            assert (source.parent / target).resolve() == path, (source, target)
            assert not anchor or anchor in anchors, (source, anchor)
        if "superseded" not in source.parts:
            for heading in re.findall(r'escalation\.md`[ ,]*\(?"([^"]+)"', content):
                assert any(h.startswith(heading) for h in headings), (source, heading)


def test_escalation_references_resolve():
    check_escalation_links(ROOT)


def test_escalation_scan_reads_regular_files_without_following_symlinks(tmp_path):
    root = tmp_path / "checkout"
    protocol = root / PROTOCOL
    protocol.parent.mkdir(parents=True)
    protocol.write_text("## Recording an answer\n", encoding="utf-8")
    docs = root / "docs"
    docs.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    bad = outside / "external.md.jinja"
    bad.write_text("[bad](escalation.md#no-such-heading)", encoding="utf-8")
    (docs / "outside.md.jinja").symlink_to(bad)
    (docs / "external").symlink_to(outside, target_is_directory=True)
    os.mkfifo(docs / "pipe.md")
    valid = docs / "regular.md"
    valid.write_text("[valid](../template/agents/protocols/escalation.md#recording-an-answer)", encoding="utf-8")
    assert {path for path, _ in markdown_sources(root)} == {protocol, valid}
    check_escalation_links(root)
    valid.write_text("[invalid](../template/agents/protocols/escalation.md#ghost)", encoding="utf-8")
    with pytest.raises(AssertionError, match="ghost"):
        check_escalation_links(root)
    with pytest.raises(OSError):
        read_regular_markdown(root, docs / "external" / bad.name)
