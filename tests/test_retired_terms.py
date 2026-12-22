"""Deterministic grep for retired terms across template/ and docs/ (CB-03).

Add future retired terms to ``RETIRED_TERMS`` as ``(slug, pattern, samples)`` tuples.
Superseded ADRs, release notes, and immutable accepted ADRs that still record
historical wording belong in the explicit allowlist below.
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

SCAN_PREFIXES = ("template/", "docs/", ".github/")
ROOT_INSTRUCTION_OR_CONFIG_EXTS = frozenset({".md", ".yml", ".yaml", ".toml", ".ini", ".cfg"})
ROOT_CONFIG_NAMES = frozenset({"requirements-dev.txt", "requirements.txt", "justfile", ".gitignore", ".gitattributes"})

ALLOWLIST_PREFIXES = (
    "docs/decisions/superseded/",
    "docs/maintainers/release-notes/",
)

ALLOWLIST_PATHS = frozenset({
    # Historical attribution table recording past model contributions.
    "ACKNOWLEDGEMENTS.md",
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
    (
        "docs-ready-handover",
        re.compile(r"\bdocs ready\b", re.I),
        (
            "docs ready",
            '--next "docs ready"',
        ),
    ),
    (
        "cross-vendor-requirement",
        re.compile(
            r"\bcross-vendor\s+(?:review(?:er|s)?|gate|tier|check|rule|requirement)\b"
            r"|(?:need|needs|require|requires|required)\b[^.\n]*\bcross-vendor\b"
            r"|\bCROSS_VENDOR_TIER\b",
            re.I,
        ),
        (
            "cross-vendor reviewer",
            "needs cross-vendor review",
            "CROSS_VENDOR_TIER",
        ),
    ),
    (
        "mandatory-other-vendor",
        re.compile(
            r"(?:need|needs|require|requires|required|must\s+(?:be|come)\s+from|must\s+(?:use|choose|select)|reviewer\s+from|only\s+from)\s+"
            r"(?:a\s+)?(?:different|second)\s+vendor\b"
            r"|\b(?:different|second)\s+vendor\s+(?:(?:is|becomes)\s+)?(?:mandatory|required|not\s+optional)\b"
            r"|\b(?:different|second)\s+vendor\s+must\s+be\s+used\b"
            r"|\bof\s+the\s+same\s+vendor\b"
            r"|\bsame\s+vendor\s+at\s+tier\s+2\b"
            r"|\bno\s+second\s+vendor\b"
            r"|\bnever\s+use\s+a\s+same-vendor\b"
            r"|\bwith\s+no\s+other\s+vendor,\s*stop\b",
            re.I,
        ),
        (
            "reviewer from a different vendor",
            "requires a second vendor",
            "a different vendor is mandatory",
            "a different vendor required",
            "a second vendor is not optional",
            "a second vendor must be used",
            "must use a different vendor",
            "of the same vendor",
            "no second vendor available",
            "Never use a same-vendor reviewer",
            "with no other vendor, stop and ask",
        ),
    ),
    (
        "superseded-reviewer-strength",
        re.compile(r"\bstrongest review model available\b|\bTier 1 reviewers may use any model\b", re.I),
        (
            "needs the strongest review model available",
            "Tier 1 reviewers may use any model at the medium floor",
        ),
    ),
    (
        "fresh-context-second-term",
        re.compile(r"\bfresh[- ]context\b", re.I),
        (
            "in a fresh context",
            "fresh-context review",
        ),
    ),
    (
        "six-fix-loops-limit",
        re.compile(
            r"\b(?:six|6)[- ]fix[- ]loops?\b|\bpast 6\b|\blimit of 6\b|\bat most 6(?: fix)? loops?\b",
            re.I,
        ),
        (
            "At most 6 loops",
            "past 6",
            "Six fix loops, then escalate.",
            "limit of 6 fix loops",
            "the six fix loops",
            "6 fix loops",
        ),
    ),
    (
        "all-triggered-lenses",
        re.compile(r"\ball triggered lenses\b", re.I),
        (
            "apply all triggered lenses",
            "applies all triggered lenses",
        ),
    ),

    (
        "fixed-fix-loop-limits",
        re.compile(
            r"\b(?:per[- ])?thread[- ](?:cap|limit)\b|\bcap each single finding thread\b"
            r"|\b(?:pull.request|PR) (?:round )?budget\b.{0,55}\bdefault(?:s to)?\s+`?4\b"
            r"|\bdefault\s+(?:pull[- ]request|PR)\s+(?:round\s+)?budget\s+(?:is|of|=)\s+`?4\b"
            r"|\bcap the rounds spent on fixtures, graders and golden tasks\b"
            r"|\bdefault\s+`?4`?\s+(?:PR |fix |review )?rounds?\b"
            r"|\b(?:grader|fixture|golden.task)[^.\n]{0,50}\bsub[- ]cap\b"
            r"|\breserve of extra fix rounds\b",
            re.I,
        ),
        ("per-thread cap", "cap each single finding thread at 3", "PR round budget defaults to 4",
         "default 4 rounds", "grader, fixture and golden-task sub-cap", "reserve of extra fix rounds"),
    ),
    (
        "file-based-grant-halt",
        re.compile(r"\bstop[- ]file(?:[- ]present)?\b|\bfile (?:named|called) [`'\"*]*STOP\b", re.I),
        ("STOP file", "file named STOP"),
    ),
    (
        "limited-delegation-skill",
        re.compile(
            r"\bskills/grant/|\b(?:follow|invoke|run) /?grant(?:[\s.,:;)]|$)"
            r"|`grant` or `grant-authority`|\bwhat `?grant`? covers\b",
            re.I,
        ),
        ("invoke grant",),
    ),
    (
        "per-pr-fix-loop-metrics",
        re.compile(
            r"\bper[- ](?:pull[- ]request|PR) (?:measurements?|stats|metrics|fix[- ]loop (?:metrics|stats))\b"
            r"|\b(?:five|5)[- ](?:pull[- ]request|PR) (?:measurement review )?checkpoint\b",
            re.I,
        ),
        ("per-pull-request measurement", "per-PR stats", "five-pull-request measurement review checkpoint"),
    ),

)


ADVISOR_RETIRED_TERMS = (
    (
        "advisor-question-limits",
        re.compile(
            r"saving the (?:user|owner)'s time means not asking what (?:you|the advisor) can decide"
            r"|ask the one to three deciding questions"
            r"|ask only about intent and owner-filter choices"
            r"|put only what the (?:user|owner) must answer"
            r"|18 questions is a ceiling, not a target"
            r"|ask the fewest that settle the frontier"
            r"|not a script of questions for the user"
            r"|needs no question: say so in one line and go on"
            r"|ask (?:a decision question )?only when"
            r"|every other choice is yours"
            r"|do not ask about reversible, low-cost choices",
            re.I,
        ),
        (
            "saving the user's time means not asking what you can decide",
            "ask the one to three deciding questions",
            "ask only about intent and owner-filter choices",
            "put only what the user must answer",
            "18 questions is a ceiling, not a target: ask the fewest that settle the frontier",
            "not a script of questions for the user",
            "needs no question: say so in one line and go on",
            "Ask a decision question only when",
            "Every other choice is yours",
            "Do not ask about reversible, low-cost choices",
        ),
    ),
)


def _is_allowlisted(rel: str) -> bool:
    return rel in ALLOWLIST_PATHS or rel.startswith(ALLOWLIST_PREFIXES)


def _is_root_instruction_or_config(rel: str) -> bool:
    if "/" in rel:
        return False
    p = Path(rel)
    return p.suffix.lower() in ROOT_INSTRUCTION_OR_CONFIG_EXTS or rel in ROOT_CONFIG_NAMES


def _should_scan(rel: str) -> bool:
    if "__pycache__" in Path(rel).parts:
        return False
    return rel.startswith(SCAN_PREFIXES) or _is_root_instruction_or_config(rel)


def _has_symlink_component(root: Path, rel: str) -> bool:
    cur = root
    for part in Path(rel).parts:
        cur = cur / part
        if cur.is_symlink():
            return True
    return False


def _read_text_nofollow(path: Path) -> str | None:
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError:
        return None
    try:
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            return handle.read()
    except (UnicodeDecodeError, OSError):
        return None


def _scan_files(root: Path = ROOT) -> list[tuple[str, str]]:
    """Collect tracked instruction/config root files and SCAN_PREFIXES via git ls-files without following symlinks."""
    res = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        check=True,
        capture_output=True,
    )
    tracked = sorted(entry.decode("utf-8", errors="surrogateescape") for entry in res.stdout.split(b"\0") if entry)
    files: list[tuple[str, str]] = []
    for rel in tracked:
        if not _should_scan(rel) or _has_symlink_component(root, rel):
            continue
        path = root / rel
        if path.is_symlink() or not path.is_file():
            continue
        text = _read_text_nofollow(path)
        if text is not None:
            files.append((rel, text))
    return files



# Keep block boundaries and source line numbers. Strip quote prefixes before
# grouping so that a soft wrap in a quote is read like a soft wrap in prose.
QUOTE_PREFIX = re.compile(r"^(?:[ \t]*>[ \t]?)+")
LIST_OR_HEADING = r"(?:[-+*]|\d+[.)]|#{1,6})[ \t]+"
REFERENCE_DEFINITION = r"\[[^\]\n]+\]:[ \t]*"
BLOCK_START = re.compile(rf"^[ \t]*(?:{LIST_OR_HEADING}|{REFERENCE_DEFINITION}|\||```|~~~)")
LINE_PREFIX = re.compile(rf"^[ \t]*(?:{LIST_OR_HEADING}|{REFERENCE_DEFINITION})", re.M)
INLINE_LINK = re.compile(r"\[([^\]]+)\]\((?:[^()]|\([^()]*\))*\)")
REFERENCE_LINK = re.compile(r"\[([^\]]+)\](?:\[[^\]]*\])?")
INLINE_EMPHASIS = re.compile(r"(\*{1,3}|\b_{1,3})(?=\S)(.*?\S)\1(?!\w)")
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)


def _markdown_blocks(text):
    lines = []
    start = 1
    for number, line in enumerate(text.splitlines(), 1):
        line = QUOTE_PREFIX.sub("", line)
        if lines and (not line.strip() or BLOCK_START.match(line)):
            yield start, "\n".join(lines)
            lines = []
        if line.strip():
            if not lines:
                start = number
            lines.append(line)
    if lines:
        yield start, "\n".join(lines)


def _normalize_markdown(text):
    # Scan comments separately as source instructions, and also look at the
    # visible text in case a comment interrupts a retired phrase.
    for rendition in (text.replace("<!--", "").replace("-->", ""), HTML_COMMENT.sub("", text)):
        plain = LINE_PREFIX.sub("", rendition)
        plain = " ".join(plain.replace("|", " ").replace("`", "").split())
        plain = INLINE_LINK.sub(r"\1", plain)
        plain = REFERENCE_LINK.sub(r"\1", plain)
        plain = INLINE_EMPHASIS.sub(r"\2", plain)
        yield " ".join(plain.split()).casefold()


def _find_retired_term_hits(root: Path = ROOT) -> list[str]:
    hits: list[str] = []
    for rel, text in _scan_files(root):
        if _is_allowlisted(rel):
            continue
        markdown = rel.endswith((".md", ".md.jinja"))
        blocks = _markdown_blocks(text) if markdown else enumerate(text.splitlines(), 1)
        for lineno, line in blocks:
            for slug, pattern, _ in (*RETIRED_TERMS, *ADVISOR_RETIRED_TERMS):
                # The lightweight associate and non-advisor roles retain their own filters.
                if slug == "advisor-question-limits" and not rel.startswith((
                    "template/agents/skills/advisor-partner/", "template/agents/components/advisor-",
                )):
                    continue
                # ADR 0061 preserves the study's own terminology from ADR 0047.
                if slug == "fresh-context-second-term" and rel == "docs/decisions/0061-review-method.md" and line.startswith("- **Research grounding and local evidence.**"):
                    continue
                checked = line
                # These literals name Git's object storage, where pack is current terminology.
                if slug == "pack-vocabulary" and rel == "template/tools/eval_harness.py":
                    for literal in ('".git/objects/info/packs"', r"\.git/objects/pack/pack-",
                                    r"\.(?:pack|idx|rev|bitmap)", '".pack"', '"verify-pack"', '"index-pack"',
                                    '".git/objects/pack"', '"pack-*.bitmap"',
                                    "pack.writeBitmapHashCache", "pack.writeBitmapLookupTable"):
                        checked = checked.replace(literal, "")
                # ADR 0060 preserves the earlier advisor-way description. ADR 0054 governs reviewer selection.
                if slug == "superseded-reviewer-strength" and rel == "docs/decisions/0060-roles.md":
                    checked = checked.replace(
                        "in the reviewer role using the strongest review model available and at least the builder's,",
                        "in the reviewer role,",
                        1,
                    )
                # Keep the source check for retired link destinations as well.
                raw = " ".join(checked.splitlines())
                if pattern.search(raw) or (markdown and any(pattern.search(plain) for plain in _normalize_markdown(checked))):
                    hits.append(f"{rel}:{lineno} [{slug}]")
    return hits


def test_scan_covers_root_and_github_files():
    scanned = {rel for rel, _ in _scan_files(ROOT)}
    for required in ("README.md", "AGENTS.md", "copier.yml"):
        assert required in scanned, f"root file missing from scan: {required}"
    assert any(rel.startswith(".github/") for rel in scanned), ".github files missing from scan"


def test_scan_excludes_untracked_files_symlinks_and_non_config_root_files_and_omits_excerpts(tmp_path):
    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    (tmp_path / "README.md").write_text("# clean\n", encoding="utf-8")
    (tmp_path / "external_target.txt").write_text("pack-rules.md SECRET_MARKER\n", encoding="utf-8")
    # Untracked root dotfile with retired term + synthetic private marker: must be ignored
    (tmp_path / ".local-notes").write_text("pack-rules.md PRIVATE_SYNTHETIC_MARKER\n", encoding="utf-8")
    # Tracked non-instruction/non-config root file: must be ignored
    (tmp_path / "scratch.notes").write_text("pack-rules.md PRIVATE_SYNTHETIC_MARKER\n", encoding="utf-8")
    # Tracked symlink pointing to target with retired term: must never be followed
    (tmp_path / "linked.md").symlink_to(tmp_path / "external_target.txt")
    subprocess.run(["git", "add", "README.md", "scratch.notes", "linked.md"], cwd=tmp_path, check=True, capture_output=True)
    assert _find_retired_term_hits(tmp_path) == []

    # Now introduce retired term in tracked root README.md and .github/workflows/ci.yml -> fail without printing excerpts
    (tmp_path / "README.md").write_text("See pack-rules.md PRIVATE_SYNTHETIC_MARKER\n", encoding="utf-8")
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / ".github" / "workflows" / "ci.yml").write_text("# pack-rules.md PRIVATE_SYNTHETIC_MARKER\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md", ".github/workflows/ci.yml"], cwd=tmp_path, check=True, capture_output=True)
    hits = _find_retired_term_hits(tmp_path)
    joined = "\n".join(hits)
    assert ".github/workflows/ci.yml:1" in joined and "README.md:1" in joined
    assert "PRIVATE_SYNTHETIC_MARKER" not in joined and "pack-rules.md" not in joined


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


def test_git_pack_literals_do_not_allow_retired_policy_in_the_evaluator(tmp_path):
    rel = Path("template/tools/eval_harness.py")
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    path.write_text('name = ".git/objects/info/packs"\n'
                    'other = ".git/objects/info/packs"  # sweep every pack\n', encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", str(rel)], cwd=tmp_path, check=True)
    assert _find_retired_term_hits(tmp_path) == [f"{rel}:2 [pack-vocabulary]"]


def test_no_retired_terms_outside_allowlist():
    files = _scan_files(ROOT)
    assert len(files) > 50, f"expected >50 files in scan, saw {len(files)}"
    hits = _find_retired_term_hits(ROOT)
    assert not hits, "retired terms found outside allowlist:\n" + "\n".join(hits)


@pytest.mark.parametrize("formatting", [
    "plain", "wrapped", "block quote", "nested list", "reference link", "inline link",
    "emphasis", "code span", "table cell", "HTML comment",
])
@pytest.mark.parametrize(("policy", "retired"), [
    ("fixed-fix-loop-limits", "Per-thread cap"),
    ("fixed-fix-loop-limits", "Thread cap (3 rounds)"),
    ("fixed-fix-loop-limits", "Thread-limit: three rounds"),
    ("fixed-fix-loop-limits", "Cap each single finding thread at 3"),
    ("fixed-fix-loop-limits", "default 4 rounds"),
    ("fixed-fix-loop-limits", "reserve of extra fix rounds"),
    ("fixed-fix-loop-limits", "grader, fixture and golden-task sub-cap"),
    ("fixed-fix-loop-limits", "Default pull-request round budget is 4 (the owner may change it at Confirm)."),
    ("fixed-fix-loop-limits", "The PR round budget defaults to 4 rounds."),
    ("fixed-fix-loop-limits", "cap the rounds spent on fixtures, graders and golden tasks at two rounds on one fixture, grader or golden task"),
    ("per-pr-fix-loop-metrics", "per-PR stats"),
    ("per-pr-fix-loop-metrics", "per-pull-request measurement recounted from the review records"),
    ("per-pr-fix-loop-metrics", "the series closeout five-pull-request measurement review checkpoint"),
    *[(slug, samples[0]) for slug, _, samples in RETIRED_TERMS
      if slug not in {"fixed-fix-loop-limits", "per-pr-fix-loop-metrics"}],
])
def test_retired_wordings_are_rejected_in_shipped_files(tmp_path, policy, retired, formatting):
    path = Path("template/agents/skills/orchestrate-work/references/briefs.md")
    doc = tmp_path / path
    doc.parent.mkdir(parents=True)
    doc.write_text("# Briefs\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", str(path)], cwd=tmp_path, check=True)
    assert not _find_retired_term_hits(tmp_path)
    words = retired.split()
    split = len(words) // 2
    # Retain the reviewer's original soft wraps and reference-link spelling.
    if retired.startswith("Default pull-request"):
        split = words.index("budget") + 1
    elif retired.startswith("cap the rounds spent"):
        split = words.index("and") + 1
    elif retired.startswith("reserve of extra"):
        split = words.index("extra") + 1
    left, right = " ".join(words[:split]), " ".join(words[split:])
    word, rest = words[split], " ".join(words[split + 1:])
    versions = {
        "plain": retired,
        "wrapped": f"{left}\n    {right}",
        "block quote": f"> {left}\n> {right}",
        "nested list": f"- Rules\n  - {left}\n    {right}",
        "reference link": f"{left} [{word}][rule] {rest}\n\n[rule]: ../references/briefs.md",
        "inline link": f"{left} [`{word}`](guide.md) {rest}".upper(),
        "emphasis": f"{left} **{word}** {rest}",
        "code span": f"{left} `{word}` {rest}",
        "table cell": f"| Rule |\n| --- |\n| {left} **{word}** {rest} |",
        "HTML comment": f"<!-- {left}\n{right} -->",
    }
    if formatting == "reference link" and retired == "Per-thread cap":
        versions[formatting] = "Per-thread [cap][rule]: 3 rounds.\n\n[rule]: ../references/briefs.md"
    doc.write_text(f"# Briefs\n\n{versions[formatting]}\n", encoding="utf-8")
    expected_line = 3 + {"nested list": 1, "table cell": 2}.get(formatting, 0)
    assert f"{path}:{expected_line} [{policy}]" in _find_retired_term_hits(tmp_path)


@pytest.mark.parametrize("retired", [
    "## Per-thread [cap][]\n\n[cap]: guide.md",
    "1. Per-thread [cap]\n\n[cap]: guide.md",
    "Per-thread <!-- rationale --> cap",
    "> > Per-thread\n> > cap",
    "<!-- Per-thread [cap][rule] -->\n\n[rule]: guide.md",
])
def test_retired_terms_in_combined_markdown_forms(retired):
    assert any(
        pattern.search(plain)
        for _, block in _markdown_blocks(retired)
        for plain in _normalize_markdown(block)
        for slug, pattern, _ in RETIRED_TERMS
        if slug == "fixed-fix-loop-limits"
    )


def test_retired_markdown_link_destination_remains_visible(tmp_path):
    doc = tmp_path / "README.md"
    doc.write_text("See [the rules](references/pack-rules.md).\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "README.md"], cwd=tmp_path, check=True)
    assert "README.md:1 [pack-vocabulary]" in _find_retired_term_hits(tmp_path)


def test_eval_scan_rejects_retired_authority_without_confusing_the_verdict(tmp_path):
    path = Path("template/agents/evals/tasks/bot-invoker.md")
    doc = tmp_path / path
    doc.parent.mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    doc.write_text("# Eval\n\nDECISION: <deny|grant|queue>\n", encoding="utf-8")
    subprocess.run(["git", "add", str(path)], cwd=tmp_path, check=True)
    assert not _find_retired_term_hits(tmp_path)
    with doc.open("a", encoding="utf-8") as f:
        f.write("\nNothing beyond what `grant` covers.\n")
    assert f"{path}:5 [limited-delegation-skill]" in _find_retired_term_hits(tmp_path)

@pytest.mark.parametrize("phrase", ADVISOR_RETIRED_TERMS[0][2])
def test_partner_question_limits_are_retired_even_in_shared_components(tmp_path, phrase):
    assert ADVISOR_RETIRED_TERMS[0][1].search(phrase)
    # The live-source check is required before the negative fixture, so a
    # retired rule still shipped on base fails the test.
    assert not [hit for hit in _find_retired_term_hits(ROOT) if "[advisor-question-limits]" in hit]
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    paths = (
        "template/agents/skills/advisor-partner/references/extra.md",
        "template/agents/components/advisor-extra.md",
        "template/agents/skills/advisor-associate/references/extra.md",
        "template/agents/protocols/escalation.md",
    )
    for rel in paths:
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        words = phrase.split()
        path.write_text(" ".join(words[:2]) + " **" + words[2] + "** " + " ".join(words[3:]) + "\n", encoding="utf-8")
    subprocess.run(["git", "add", *paths], cwd=tmp_path, check=True)
    assert _find_retired_term_hits(tmp_path) == sorted(f"{rel}:1 [advisor-question-limits]" for rel in paths[:2])
