"""Review method rules, ADR 0047 provenance, CB-07/11/12/15/16, and standalone lens install.

Tests rules introduced for single-model/single-vendor review quality without invoking live agents.
"""
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADR_0047 = ROOT / "docs/decisions/0047-review-method.md"
ADR_README = ROOT / "docs/decisions/README.md"
REVIEW_WORK = ROOT / "template/agents/skills/review-work/SKILL.md"
REVIEW_SECURITY = ROOT / "template/agents/skills/review-security/SKILL.md"
REVIEWER_BRIEF = ROOT / "template/agents/skills/orchestrate-work/assets/reviewer-brief.md"
CASE_BREAKDOWN = ROOT / "template/agents/skills/case-breakdown"
SELECTION = CASE_BREAKDOWN / "references/selection.md"

PR_TEMPLATE_FILES = (
    sorted((CASE_BREAKDOWN).rglob("*.md"))
    + [
        REVIEW_WORK,
        REVIEW_SECURITY,
        ROOT / "template/agents/roles/builder/ROLE.md",
        ROOT / "template/agents/skills/orchestrate-work/assets/builder-brief.md",
        REVIEWER_BRIEF,
    ]
)

FORBIDDEN_VENDOR_OR_MODEL_TOKENS = (
    "anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
    "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini",
)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def test_adr_0047_exists_indexed_and_cites_sources_with_2026_preprints():
    """CB-12: ADR 0047 exists, appears in README, avoids work/research links, marks 2026 preprints, names local evidence."""
    assert ADR_0047.is_file()
    adr = read(ADR_0047)
    assert "status: accepted" in adr
    assert "0047-review-method.md" in read(ADR_README)
    assert "work/research/" not in adr, "ADRs must not carry relative links to work/research/"

    for arxiv_id in ("2610.01471", "2511.16708", "2611.32668", "2202.04586", "2102.11378"):
        assert arxiv_id in adr, f"missing primary source arXiv:{arxiv_id}"

    for match in re.finditer(r"arXiv:(26\d{2}\.\d{5})([^)]*)\)", adr):
        assert "2026 preprint" in match.group(2), f"2026 paper {match.group(1)} must be marked as a 2026 preprint"

    assert re.search(r"local measurement.*deciding evidence", flat(adr), re.I)


def _numbered_steps(text: str) -> dict[str, str]:
    found = re.findall(r"(?ms)^(\d+)\. (.*?)(?=^\d+\. |^## |\Z)", text)
    return {num: flat(body) for num, body in found}


def test_review_work_ordered_passes_security_focus_cold_reader_and_evidence_bar():
    """D3, D5, D6, E4, CB-07: three ordered passes, cold-reader pre-step, security pass, refute-or-promote."""
    raw = read(REVIEW_WORK)
    steps = _numbered_steps(raw)
    assert re.search(r"\*\*Pre-step and setup:\*\*.*`cold-reader`.*once before review.*fresh session.*only the changed files.*no brief", steps["1"], re.I)
    assert re.search(r"\*\*Explicit security pass:\*\*.*`review-security`.*`stride-trust-boundary`.*`adversarial-inputs`", steps["2"], re.I)
    assert re.search(r"Pass 1 — Task slice and repo-wide consistency:.*orchestrator's task coverage map.*when there is one.*full plan-vs-all-PRs check on the final PR or a closeout sweep", steps["3"], re.I)
    assert re.search(r"Pass 2 — PR logic and triggered lenses:.*mutation and property tests never block docs-only changes or projects without a test suite", steps["4"], re.I)
    assert re.search(r"Pass 3 — Claim tracing and case-table audit:.*Trace every factual claim, citation, path, symbol, and output back to primary source", steps["5"], re.I)
    assert re.search(
        r"Evidence bar \(`refute-or-promote`\):.*verify exact head lines.*confirm no other guard already closes it.*"
        r"concrete reproduction.*static proof when execution is unsafe.*"
        r"unresolved credible safety or data-loss concern still holds approval",
        steps["6"],
        re.I,
    )


def test_review_security_and_reviewer_brief_wire_lenses_and_evidence_bar():
    """E4, D3, CB-07, CB-15: review-security links lens-trust; reviewer-brief names selection.md and refute-or-promote."""
    sec = flat(read(REVIEW_SECURITY))
    assert "agents/skills/case-breakdown/references/lens-trust.md" in sec
    assert "stride-trust-boundary" in sec and "adversarial-inputs" in sec
    assert re.search(r"static proof or unresolved credible safety concern still holds approval", sec, re.I)

    brief = flat(read(REVIEWER_BRIEF))
    assert "agents/skills/case-breakdown/references/selection.md" in brief
    assert re.search(r"three ordered passes.*cold-reader teach-back", brief, re.I)
    assert re.search(
        r"refute-or-promote.*concrete reproduction.*static proof when execution is unsafe.*"
        r"no other guard closes it.*unresolved credible safety or data-loss concern still holds approval",
        brief,
        re.I,
    )


def test_changed_template_files_respect_privacy_and_tool_neutrality():
    """CB-11 & ADR 0033: no personal paths, no quota figures, and no model/vendor/harness names in template edits."""
    for path in PR_TEMPLATE_FILES:
        text = read(path)
        assert not re.search(r"/Users/|/home/|[A-Za-z]:\\", text), f"personal path in {path}"
        assert not re.search(r"weekly\s+quota|rate[- ]limit\s+%", text, re.I), f"quota leak in {path}"
        lower = text.lower()
        for token in FORBIDDEN_VENDOR_OR_MODEL_TOKENS:
            assert token not in lower, f"forbidden vendor/model token {token!r} in {path}"


def test_standalone_case_breakdown_install_resolves_every_link(tmp_path):
    """CB-16 & Success Criterion 4: copying only case-breakdown to an isolated dir resolves every link inside it."""
    dest = tmp_path / "standalone-skills" / "case-breakdown"
    shutil.copytree(CASE_BREAKDOWN, dest)
    assert not any(p.is_dir() for p in (dest / "references").iterdir())
    for md in sorted(dest.rglob("*.md")):
        content = md.read_text(encoding="utf-8")
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", content):
            target_path = target.split("#", 1)[0]
            resolved = (md.parent / target_path).resolve()
            assert resolved.is_relative_to(dest.resolve()) and resolved.exists(), (md.name, target)
    assert "no test suite" in flat(read(dest / "references/selection.md")).lower()
    assert "no weak-reviewer cascade" not in flat(read(REVIEW_WORK)).lower()
