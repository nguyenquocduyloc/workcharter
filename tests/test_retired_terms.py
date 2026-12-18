"""Deterministic grep for retired terms across template/ and docs/ (CB-03).

Add future retired terms to ``RETIRED_TERMS`` as ``(slug, pattern, samples)`` tuples.
Superseded ADRs, release notes, and immutable accepted ADRs that still record
historical wording belong in the explicit allowlist below.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCAN_DIRS = ("template", "docs", ".github")

ALLOWLIST_PREFIXES = (
    "docs/decisions/superseded/",
    "docs/maintainers/release-notes/",
)

ALLOWLIST_PATHS = frozenset({
    # Immutable accepted ADR 0046 keeps historical pack wording until restated.
    "docs/decisions/0046-advisor-method.md",
})

RETIRED_TERMS: tuple[tuple[str, re.Pattern[str], tuple[str, ...]], ...] = (
    (
        "pack-vocabulary",
        re.compile(r"\bpacks?\b|pack-[a-z0-9-]+", re.I),
        (
            "sweep every pack's observable trigger",
            "applicable packs",
            "references/pack-rules.md",
        ),
    ),
    (
        "unbounded-self-review-loop",
        re.compile(r"\brepeat until (?:a pass finds )?nothing\b", re.I),
        (
            "repeat until a pass finds nothing",
            "repeat until nothing",
        ),
    ),
)


def _is_allowlisted(rel: str) -> bool:
    return rel in ALLOWLIST_PATHS or rel.startswith(ALLOWLIST_PREFIXES)


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def _scan_files(root: Path = ROOT) -> list[tuple[str, str]]:
    """Collect root-level instructional/config files and SCAN_DIRS without descending into caches."""
    candidates = [p for p in sorted(root.iterdir()) if p.is_file()]
    for folder in SCAN_DIRS:
        base = root / folder
        if not base.is_dir():
            continue
        candidates.extend(
            p for p in sorted(base.rglob("*")) if p.is_file() and "__pycache__" not in p.parts
        )
    files: list[tuple[str, str]] = []
    for path in candidates:
        text = _read_text(path)
        if text is not None:
            files.append((path.relative_to(root).as_posix(), text))
    return files


def test_scan_covers_root_and_github_files():
    scanned = {rel for rel, _ in _scan_files(ROOT)}
    for required in ("README.md", "AGENTS.md", "copier.yml"):
        assert required in scanned, f"root file missing from scan: {required}"
    assert any(rel.startswith(".github/") for rel in scanned), ".github files missing from scan"


def test_retired_term_patterns_match_their_samples():
    for slug, pattern, samples in RETIRED_TERMS:
        assert samples, f"{slug} must declare at least one positive sample"
        for sample in samples:
            assert pattern.search(sample), f"{slug} did not match sample {sample!r}"


def test_allowlist_entries_exist():
    for prefix in ALLOWLIST_PREFIXES:
        assert (ROOT / prefix).is_dir(), f"missing allowlist dir: {prefix}"
    for rel in sorted(ALLOWLIST_PATHS):
        assert (ROOT / rel).is_file(), f"missing allowlist file: {rel}"


def test_no_retired_terms_outside_allowlist():
    files = _scan_files(ROOT)
    assert len(files) > 50, f"expected >50 files in scan, saw {len(files)}"
    hits: list[str] = []
    for rel, text in files:
        if _is_allowlisted(rel):
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for slug, pattern, _ in RETIRED_TERMS:
                match = pattern.search(line)
                if match:
                    hits.append(f"{rel}:{lineno}: [{slug}] {match.group(0)!r} -> {line.strip()[:80]}")
    assert not hits, "retired terms found outside allowlist:\n" + "\n".join(hits)
