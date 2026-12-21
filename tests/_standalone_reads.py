"""Combined syntax and inventory checks for standalone bundle references."""

import posixpath
import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
from urllib.parse import unquote

# Tokenize Markdown for inventory lookup, and identify explicit reads
# independently so a missing inventory entry cannot hide a required file.
MARKED = re.compile(r'`([^`]+)`|\*\*(.+?)\*\*|"([^"]+)"')
TOKEN = re.compile(r"[^\s`*\[\]()<>|,;\"“”‘’]+")
URL = re.compile(r"\b(?:https?://|mailto:)[^\s<>\[\]`]+")
LINK = re.compile(r"\[[^\]\n]*\]\(\s*(?:<([^>]+)>|([^\s)]+))(?:\s+\"[^\"]*\")?\s*\)")
LINK_DEFINITION = re.compile(r"^\s*\[[^\]\n]+\]:\s*(?:<([^>]+)>|(\S+))")

FILE_TOKEN = re.compile(
    r"(?<![\w/@./-])(?:(?:[A-Za-z]:)?(?:~?/|\.\.?/)?(?:[\w.*-]+/)*"
    r"(?:[\w*-][\w.*-]*\.[A-Za-z0-9*_-]+|\.[A-Za-z][\w.-]*)"
    r"|(?:[\w.-]+/)+(?=[\s`>*]|$)"
    r"|(?:[A-Za-z]:/|~?/|\.\.?/|(?:references|assets|agents|docs|tools|work)/)"
    r"(?:[\w.*-]+/)*[\w*-]+(?=\.(?!\w)|[!?,:#\s`]|$)"
    r"|(?:README|LICENSE|Makefile|Dockerfile))(?![\w/-])"
)
LOCATION_OPERAND = re.compile(
    r"\b(?:read|open|load|consult|follow|include)\s+(?:(?:the\s+)?(?:file|folder|directory)\s+)?"
    r"(?:(?:[\w-]+\s+)*at\s+)?[`*'\"]*"
    r"((?:[\w.*-]+/)+[\w.*-]+)(?=[!?,:#\s`'\"]|$)", re.I
)
NAMED_FILE_OPERAND = re.compile(
    r"\b(?:read|open|load|consult|follow|include)\s+(?:the\s+)?(?:file|folder|directory)\s+"
    r"[`*'\"]*([\w.-]+)(?=[.!?,:#\s`*'\"]|$)", re.I
)
LENS_LABEL = re.compile(r"`(?:rules|tests|trust|evidence|use|engineering|operations)\.[a-z_]+`:")
MARKED_PATH = re.compile(r"(?:[\w.*-]+/)+[\w.*-]+/?")


@dataclass(frozen=True)
class Inventory:
    paths: set[str]
    files_by_name: set[str]
    directories_by_name: set[str]

    @classmethod
    def from_trees(cls, *trees: Path) -> "Inventory":
        paths, files, directories = set(), set(), set()
        for tree in trees:
            for path in tree.rglob("*"):
                paths.add(path.relative_to(tree).as_posix())
                if path.is_dir():
                    directories.add(path.name)
                else:
                    files.add(path.name)
        return cls(paths, files, directories)

    def contains(self, value: str, skill_file: Path, *, directory_name: bool) -> bool:
        if "/" not in value:
            return value in self.files_by_name or (directory_name and value in self.directories_by_name)
        skill_root = Path("agents/skills") / skill_file.parts[0]
        prefixes = (Path("."), skill_root, Path("agents/skills") / skill_file.parent)
        candidates = [posixpath.normpath(str(prefix / value)) for prefix in prefixes]
        if "*" in value:
            return any(fnmatchcase(path, pattern) for pattern in candidates for path in self.paths)
        return any(path in self.paths for path in candidates)


# These directory names double as ordinary prose or role/skill names in the
# bundles. A link, path separator or explicit file operand still counts.
PROSE_NAMES = frozenset("""
    advisor advisor-partner agents builder case-breakdown data decisions docs
    environments explanation grant-authority how-to items memory model-domain
    operations orchestrate-work orchestrator product progress-report protocols
    record-decision reference references research research-question results
    reviewer review-security roles second-opinion security skills tasks tests
    tools user work workflows write-doc
""".split())


def path_value(token: str) -> str:
    value = unquote(token.rstrip(".!?:").strip("'")).replace("\\", "/")
    return re.split(r"#|:\d+(?:$|:)", value, maxsplit=1)[0].rstrip("/")


def references(line: str) -> Iterator[tuple[str, bool, bool]]:
    """Yield a token and its link and path syntax flags."""
    for match in LINK.finditer(line):
        yield match[1] or match[2], True, True
    definition = LINK_DEFINITION.match(line)
    if definition:
        yield definition[1] or definition[2], True, True
    prose = URL.sub("", LINK_DEFINITION.sub("", LINK.sub("", line)))
    # Lens labels such as `trust.authority` are identifiers, not reads.
    prose = LENS_LABEL.sub("", prose).replace("\\", "/")
    plain = prose.replace("**", "")
    for value in FILE_TOKEN.findall(plain) + LOCATION_OPERAND.findall(plain):
        yield value, False, True
    for value in NAMED_FILE_OPERAND.findall(plain):
        if value.lower() != "at":
            yield value, False, True
    for span in MARKED.finditer(prose):
        value = span[1] or span[2] or span[3]
        marked_path = bool(MARKED_PATH.fullmatch(value))
        if " " in value or "*" in value or marked_path:
            yield value, False, marked_path or bool(FILE_TOKEN.fullmatch(value))
    for token in TOKEN.finditer(prose):
        yield token[0], False, False


def resolves_in_bundle(value: str, folder: Path, source: Path, local: Inventory, *, link: bool) -> bool:
    if link:
        target = (source.parent / value).resolve()
        return target.is_relative_to(folder) and target.exists()
    if value in local.files_by_name or value in local.directories_by_name:
        return True
    for base in (source.parent, folder):
        candidate = (base / value).resolve()
        if candidate.is_relative_to(folder) and (candidate.exists() or (
            "*" in value and any(p.resolve().is_relative_to(folder) for p in base.glob(value))
        )):
            return True
    return False


def missing_reads(
    folder: Path,
    project: Inventory,
    approved: Mapping[tuple[str, str], tuple[str, ...]] | None = None,
) -> list[str]:
    """Check explicit reads and inventory matches against an isolated bundle."""
    approved = approved or {}
    folder = folder.resolve()
    local = Inventory.from_trees(folder)
    missing = []
    for source in sorted(folder.rglob("*.md")):
        relative = source.relative_to(folder)
        skill_file = Path(folder.name) / relative
        for number, line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1):
            proven = {path_value(value) for value in approved.get((skill_file.as_posix(), line), ())}
            candidates = {}
            for token, link, explicit in references(line):
                value = path_value(token)
                if not value or URL.fullmatch(token) or value in proven:
                    continue
                bare_directory = "/" in token or value not in PROSE_NAMES
                known = project.contains(value, skill_file, directory_name=bare_directory)
                if explicit or known:
                    candidates[value] = candidates.get(value, False) or link
            for value, link in candidates.items():
                if not resolves_in_bundle(value, folder, source, local, link=link):
                    missing.append(f"{relative.as_posix()}:{number}: {value}")
    return missing
