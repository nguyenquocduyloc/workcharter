"""Whether a skill works when it is installed alone: no link and no path that leaves its folder.

Only the template publishes skills that people install one by one, so this check lives here. A project may name its own
folders in its skills, and `tools/check.py` does not look for that. `findings(root)` looks at every skill of a
generated project that does not declare `requires: work-tracker`.
"""
import re
import sys
from pathlib import Path
from typing import Iterator

TOOLS = Path(__file__).resolve().parents[1] / "template" / "tools"
sys.path.insert(0, str(TOOLS))
# The template ships as it is on disk: importing its tools must leave no bytecode there.
BYTECODE, sys.dont_write_bytecode = sys.dont_write_bytecode, True
import check  # noqa: E402
from _lib import markdown_prose, md_links, read_skill_fm, resolve_link, skill_folders  # noqa: E402
sys.dont_write_bytecode = BYTECODE

SKILL_CODE_SPAN = re.compile(r"(?<!`)(`+)([^`\n]+)\1(?!`)")
# Applied to prose lines that already have code and links masked. A web URL is consumed whole so that a
# path in its query never counts. Each alternative starts only where its lookbehind allows a token to begin.
SKILL_PROSE_TOKEN = re.compile(
    r"(?<![\w+.-])(?:[a-zA-Z][\w+.-]*://|www\.|//)[^\s<>`\0]*"
    r"|(?<![\w./~%-])(?P<path>/?(?:[\w.-]+/)+[\w.-]*)(?![\w/-])"
)
SKILL_PATH_SUFFIX = re.compile(r"(?:/|\.[\w-]+)$")
SKILL_PATH_EMPHASIS = re.compile(r"^(_{1,3})(?!_)")
SKILL_OPTIONAL_INTEGRATION = re.compile(r" \(optional integration: [a-z0-9]+(?:-[a-z0-9]+)*\)")


def outside_skill_path(root: Path, folder: Path, source: Path, value: str) -> bool:
    path = re.split(r"[#?]", value.strip(), maxsplit=1)[0].replace("\\", "/")
    if path.startswith("file://"):
        return True
    if path.startswith("//"):
        return False  # a network-path web URL, as in prose and links
    if path.startswith(("/", "~/", "$HOME/", "${HOME}/")) or re.match(r"^[A-Za-z]:/", path):
        return True
    if not path or re.search(r"[<>{}|*]", path) or re.match(r"^[\w+.-]+://", path):
        return False
    if "/" not in path and not (root / path).is_file():
        return False
    boundary = folder.resolve()
    relative = (source.parent / path).resolve()
    if path.startswith(("./", "../")):
        return not relative.is_relative_to(boundary)
    # Bare paths can be file-relative or skill-relative. A known repo prefix
    # also makes a bare path repo-relative, even if its final target is missing.
    for base in (source.parent, folder):
        candidate = base / path
        if candidate.exists() or candidate.is_symlink():
            return not candidate.resolve().is_relative_to(boundary)
    if (root / path.split("/", 1)[0]).exists():
        return not (root / path).resolve().is_relative_to(boundary)
    if any(char.isspace() for char in path):
        return False
    return not relative.is_relative_to(boundary)


def check_skill_paths(root: Path, folder: Path, sources: dict[Path, str], rep: check.Report) -> None:
    for path, text in sources.items():
        for number, line in enumerate(text.splitlines(), 1):
            for span in SKILL_CODE_SPAN.finditer(line):
                if SKILL_OPTIONAL_INTEGRATION.match(line, span.end()):
                    continue
                value = span[2].strip()
                if outside_skill_path(root, folder, path, value):
                    rep.error("skill-outside-path", f"{check.rel(root, path)}:{number}",
                             f"backticked path leaves the skill: {value}; use a local file or name the optional integration")
        for number, value in bare_skill_paths(root, folder, path, text):
            rep.error("skill-bare-path", f"{check.rel(root, path)}:{number}",
                     f"write this path as a Markdown link or in backticks: {value}")


def is_bare_repository_path(root: Path, folder: Path, source: Path, value: str) -> bool:
    if "/" not in value or not SKILL_PATH_SUFFIX.search(value):
        return False
    prefix = value.lstrip("/").split("/", 1)[0]
    if prefix in (".", ".."):
        return (source.parent / value).resolve().is_relative_to(root.resolve())
    bases = (root,) if value.startswith("/") else (source.parent, folder, root)
    return any((base / prefix).is_dir() for base in bases)


def bare_skill_paths(root: Path, folder: Path, source: Path, text: str) -> Iterator[tuple[int, str]]:
    """Yield unmarked slash paths with an extension or trailing slash and a known base."""
    for number, line in markdown_prose(text):
        for match in SKILL_PROSE_TOKEN.finditer(line):
            value = match["path"]
            if value is None:
                continue
            value = value.rstrip(".")
            if is_bare_repository_path(root, folder, source, value):
                yield number, value
                continue
            # Prefer literal underscores in repository paths. When only the
            # emphasized form names a known location, remove its paired markers.
            emphasis = SKILL_PATH_EMPHASIS.match(value)
            if emphasis and value.endswith(emphasis[1]):
                path = value[len(emphasis[1]):-len(emphasis[1])]
                if is_bare_repository_path(root, folder, source, path):
                    yield number, path


def check_skill_links(root: Path, folder: Path, sources: dict[Path, str], rep: check.Report) -> None:
    for path, text in sources.items():
        if path.suffix.lower() != ".md":
            continue
        for line, target in md_links(text):
            dest = resolve_link(path, target, root, placeholders=False)
            # A link from the repository root breaks once the skill is installed alone, wherever it points.
            written = target.strip().removeprefix("<").lstrip()
            if dest is not None and (written.startswith("/") or not dest.is_relative_to(folder.resolve())):
                rep.error("skill-portable", f"{check.rel(root, path)}:{line}",
                          f"links outside its own folder or from the repository root: {target}; it must work when installed alone")


def findings(root: Path) -> list[check.Finding]:
    rep = check.Report()
    for folder in skill_folders(root):
        entry = folder / "SKILL.md"
        meta = read_skill_fm(entry).get("metadata") if entry.is_file() else None
        if isinstance(meta, dict) and meta.get("requires") == "work-tracker":
            continue
        sources = check.skill_sources(root, folder)
        check_skill_links(root, folder, sources, rep)
        check_skill_paths(root, folder, sources, rep)
    return rep.items
