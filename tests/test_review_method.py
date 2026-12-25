"""Review method record (ADR 0053 restating ADR 0047), the reviewer's security pass and evidence bar, and
tool-neutral review pages, without invoking live agents.
"""
import os
import re
import stat
import subprocess
from pathlib import Path

from _text_oracles import assert_affirmative_clause, assert_affirmative_match, flat, without_integration_names

ROOT = Path(__file__).resolve().parents[1]
ADR_0053 = ROOT / "docs/decisions/superseded/0053-review-method.md"
ADR_0047_OLD = ROOT / "docs/decisions/0047-review-method.md"
ADR_0047_SUPERSEDED = ROOT / "docs/decisions/superseded/0047-review-method.md"
ADR_README = ROOT / "docs/decisions/README.md"
REVIEW_WORK = ROOT / "template/agents/skills/review-work/SKILL.md"
REVIEW_SECURITY = ROOT / "template/agents/skills/review-security/SKILL.md"
REVIEWER_BRIEF = ROOT / "template/agents/skills/orchestrate-work/assets/reviewer-brief.md"
BUILDER_BRIEF = ROOT / "template/agents/skills/orchestrate-work/assets/builder-brief.md"
BUILDER_ROLE = ROOT / "template/agents/roles/builder/ROLE.md"

PR_TEMPLATE_FILES = (REVIEW_WORK, REVIEW_SECURITY, BUILDER_ROLE, BUILDER_BRIEF, REVIEWER_BRIEF)

FORBIDDEN_VENDOR_OR_MODEL_TOKENS = (
    "anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
    "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini",
)


def read(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    return without_integration_names(text) if "orchestrate-work" in path.parts else text


def _has_symlink_component(root: Path, rel: str) -> bool:
    cur = root
    for part in Path(rel).parts:
        cur = cur / part
        if cur.is_symlink():
            return True
    return False


def _tracked_markdown_files(root: Path, prefixes: tuple[str, ...]) -> list[tuple[str, str]]:
    """Return tracked regular Markdown files under prefixes without following symlinks."""
    res = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--", *prefixes],
        check=True,
        capture_output=True,
    )
    tracked = sorted(entry.decode("utf-8", errors="surrogateescape") for entry in res.stdout.split(b"\0") if entry)
    files: list[tuple[str, str]] = []
    for rel in tracked:
        if not rel.endswith(".md") or _has_symlink_component(root, rel):
            continue
        path = root / rel
        if path.is_symlink():
            continue
        try:
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        except OSError:
            continue
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                os.close(fd)
                continue
        except OSError:
            os.close(fd)
            continue
        try:
            with os.fdopen(fd, "r", encoding="utf-8") as handle:
                files.append((rel, handle.read()))
        except (UnicodeDecodeError, OSError):
            continue
    return files


def test_adr_0053_exists_restates_0047_whole_indexed_and_cites_sources():
    """CB-12 & ADR 0031: ADR 0053 restates 0047 whole with owner lens removal; 0047 lives in superseded/."""
    assert not ADR_0047_OLD.exists(), "ADR 0047 must move to docs/decisions/superseded/"
    assert ADR_0047_SUPERSEDED.is_file()
    assert ADR_0053.is_file()

    adr47 = read(ADR_0047_SUPERSEDED)
    fm47 = adr47.split("---\n", 2)[1]
    assert "status: superseded" in fm47
    assert 'superseded_by: ["0053"]' in fm47
    assert "date: 2026-12-18" in fm47
    assert (
        "summary: Canonical lens catalog and trigger-gated method modules in case-breakdown, "
        "three ordered review passes in one session, evidence bar with refute-or-promote, "
        "explicit security pass, cold reader, and bounded builder self-review."
    ) in fm47

    adr = read(ADR_0053)
    fm53 = adr.split("---\n", 2)[1]
    adr_flat = flat(adr)
    assert "status: superseded" in fm53 and 'superseded_by: ["0061"]' in fm53
    assert "date: 2026-12-19" in fm53
    assert 'supersedes: ["0047"]' in fm53
    expected_0053_summary = (
        "Canonical lens catalog and trigger-gated method modules in case-breakdown "
        "(with owner-only lens removal by recorded risk acceptance), three ordered review passes in "
        "one session, evidence bar with refute-or-promote, explicit security pass, cold reader, "
        "and bounded builder self-review."
    )
    assert f"summary: {expected_0053_summary}" in fm53
    assert "# 0053: Review method" in adr
    assert "## What changed and why" in adr

    index = read(ADR_README)
    current = index.split("## Current", 1)[1].split("## Superseded", 1)[0]
    superseded = index.split("## Superseded", 1)[1]
    expected_current_row = (
        "| Review method | [0061](0061-review-method.md) | Canonical lens catalog and trigger-gated method "
        "modules in `case-breakdown` (with owner-only lens removal by recorded risk acceptance), three "
        "ordered review passes in one session, evidence bar with `refute-or-promote`, explicit security "
        "pass, cold reader, and bounded builder self-review. |"
    )
    assert expected_current_row in current
    assert "0047-review-method.md" not in current
    assert "| [0047](superseded/0047-review-method.md) | Review method | [0061](0061-review-method.md) |" in superseded

    for rel, content in _tracked_markdown_files(ROOT, ("docs", "template")):
        if rel.startswith(("docs/decisions/superseded/", "docs/maintainers/release-notes/")):
            continue
        for match in re.finditer(r"[^\s()]*0047-review-method\.md", content):
            assert "superseded/0047-review-method.md" in match.group(0), (rel, match.group(0))

    # Whole-record restatement check: ADR 0053 equals ADR 0047 outside front matter, H1,
    # What changed and why, the lens-removal clauses, and the superseded link depth.
    def normalize_restatement(text: str, *, is_47: bool) -> str:
        body = "## Context" + text.split("---\n", 2)[2].split("## Context", 1)[1]
        if is_47:
            body = (
                body.replace("(../00", "(00")
                .replace("(../../maintainers/", "(../maintainers/")
                .replace("(../../../", "(../../")
            )
            body = body.replace(
                "apply all triggered lenses and their methods",
                "<PASS2_LENSES>",
            ).replace(
                "using the triggered lenses' builder checks plus trigger-gated",
                "<BUILDER_LENSES> plus trigger-gated",
            )
            return body
        body = (body.replace("(../00", "(00")
                    .replace("(../../maintainers/", "(../maintainers/")
                    .replace("(../../../", "(../../"))
        removal_bullet = (
            "  - Every triggered lens applies unless removed by the owner at planning (Confirm) with a risk "
            "acceptance recorded in the plan naming the lens, the risk accepted, and the date "
            "(`references/selection.md`). The five core areas (core lenses) can never be removed by risk "
            "acceptance and are never skipped for any reason, and at Tier 2 or when the brief's Security "
            "review line is `required`, the security pass (`review-security`) and the `trust` lens can "
            "never be removed by risk acceptance and are never skipped for any reason. Only the owner "
            "removes a lens, and only through the plan; an agent never removes or skips a triggered lens, "
            "for budget or any other reason. A removal takes effect prospectively from that Confirm "
            "decision onward and covers only the change the risk acceptance describes: if pre-Confirm "
            "investigation has already run, reconcile the table before freezing by replacing only the "
            "affected disposition and repeating the cross-lens interaction check across the remaining "
            "lenses while keeping already-discovered cases and all blocking and split gates; if later "
            "work triggers the lens on code the acceptance does not cover, the lens applies unless the "
            "owner extends the acceptance in the plan. Subsequent case-breakdown runs, builder "
            "self-review, and review skip a permitted removed lens and record it in their per-lens "
            "dispositions as `removed by owner risk acceptance (<plan reference>)`, not as not triggered "
            "or not applicable. A brief carries the removed lenses and the reference to the risk "
            "acceptance. A lens the owner adds in the plan applies like a triggered lens (carried in "
            "briefs and loaded across case-breakdown, builder self-review, and review), with its own "
            "disposition recorded as `added by owner (<plan reference>)`.\n"
        )
        assert removal_bullet in body
        assert_affirmative_clause(body, re.escape("  " + flat(removal_bullet.lstrip())))
        what_changed = adr.split("## What changed and why\n", 1)[1].split("\n## Context", 1)[0]
        expected_what_changed = (
            "ADR 0047 required every triggered lens to apply and stated that an applicable lens is never "
            "skipped. On 2026-12-19 the owner decided that an owner may remove a triggered lens at planning "
            "(the advisor's Confirm), but only with a risk acceptance recorded in the plan naming the lens, "
            "the risk accepted, and the date. The five core areas (core lenses) can never be removed by risk "
            "acceptance and are never skipped for any reason, and at Tier 2 or when the brief's Security "
            "review line is `required`, the security pass (`review-security`) and the `trust` lens can "
            "never be removed by risk acceptance and are never skipped for any reason. Only the owner "
            "removes a lens, and only through the plan; an agent never removes or skips a triggered lens, "
            "for budget or any other reason. A removal takes effect prospectively from that Confirm "
            "decision onward and covers only the change the risk acceptance describes: if pre-Confirm "
            "investigation has already run, reconcile the table before freezing by replacing only the "
            "affected disposition and repeating the cross-lens interaction check across the remaining "
            "lenses while keeping already-discovered cases and all blocking and split gates; if later "
            "work triggers the lens on code the acceptance does not cover, the lens applies unless the "
            "owner extends the acceptance in the plan. Subsequent case-breakdown runs, builder "
            "self-review, and review skip a permitted removed lens and record it in their per-lens "
            "dispositions as `removed by owner risk acceptance (<plan reference>)`, not as not triggered "
            "or not applicable, and a brief carries the removed lenses and the reference to the risk "
            "acceptance. A lens the owner adds in the plan applies like a triggered lens (carried in "
            "briefs and loaded across case-breakdown, builder self-review, and review), with its own "
            "disposition recorded as `added by owner (<plan reference>)`. Everything else from ADR 0047 "
            "stands unchanged and is restated here whole per ADR 0031."
        )
        assert_affirmative_clause(what_changed, re.escape(expected_what_changed))
        expected_pass2 = (
            "  2. **Pass 2 — PR logic and triggered lenses:** Verify acceptance criteria with "
            "runnable evidence and apply triggered lenses not removed by owner risk acceptance "
            "(`references/selection.md`) and their methods (`fail-on-base`, `mutation`, "
            "`adversarial-inputs`, `scenario-tracing`, `decision-table-bva`, `fault-injection-io`, "
            "`diff-base-vs-head`)."
        )
        assert_affirmative_clause(body, re.escape(expected_pass2))
        expected_self_review = (
            "- **Bounded builder self-review.** Before handing over for docs or review, the builder "
            "self-reviews using the triggered lenses' builder checks (skipping and recording any lens "
            "removed by owner risk acceptance per `references/selection.md`) plus trigger-gated "
            "mechanical checks (every check runs when its method's trigger fires: tests, `fail-on-base`, "
            "`mutation` whenever the change adds a rule, check, or test that a test can pin — not loaded "
            "for docs-only changes or projects without a test suite — retired-term grep, and rereading "
            "every sentence written). The builder fixes blockers and majors and stops when none remain, "
            "after at most 2 self-passes, reporting per lens with remaining minors listed; if a blocker "
            "or major still remains after the second pass, the builder stops and reports it as open "
            "(what, where, what was tried) instead of handing over as clean (replacing unbounded "
            "self-review loops)."
        )
        assert_affirmative_clause(body, re.escape(expected_self_review))
        body = body.replace(removal_bullet, "")
        body = body.replace(
            "apply triggered lenses not removed by owner risk acceptance (`references/selection.md`) and their methods",
            "<PASS2_LENSES>",
        ).replace(
            "using the triggered lenses' builder checks (skipping and recording any lens removed by owner risk acceptance per `references/selection.md`) plus trigger-gated",
            "<BUILDER_LENSES> plus trigger-gated",
        )
        return body.replace("(superseded/0043-", "(0043-").replace("(superseded/0046-", "(0046-")

    assert normalize_restatement(adr, is_47=False) == normalize_restatement(adr47, is_47=True)

    assert "work/research/" not in adr, "ADRs must not carry relative links to work/research/"

    # Scope separation (finding 2) and minors: method only; tier/vendor eligibility stays in ADR 0043
    assert "for single-model and multi-model projects alike" not in adr_flat
    assert "Single-vendor projects gain" not in adr_flat
    assert "deferred wiring `case-breakdown` into builder self-review" in adr_flat
    assert "Song et al." not in adr and "Farrag et al." not in adr
    assert re.search(
        r"defines how a review is carried out.*who is eligible to review at each tier remains governed by \[ADR 0043\]",
        adr_flat,
        re.I,
    )
    assert re.search(r"tier and vendor eligibility remain governed by \[ADR 0043\]", adr_flat, re.I)

    # Minor clarifications (finding 8)
    assert "when the owner selects them while confirming the plan" in adr_flat
    assert re.search(r"one combined lens file `lens-engineering\.md` today, splitting.*only when it passes about 35 lines", adr_flat)

    for arxiv_id in ("2610.01471", "2511.16708", "2611.32668", "2202.04586", "2102.11378"):
        assert arxiv_id in adr, f"missing primary source arXiv:{arxiv_id}"

    for match in re.finditer(r"arXiv:(26\d{2}\.\d{5})([^)]*)\)", adr):
        assert "2026 preprint" in match.group(2), f"2026 paper {match.group(1)} must be marked as a 2026 preprint"

    assert re.search(r"local measurement.*deciding evidence", adr_flat, re.I)


def test_review_security_and_reviewer_brief_wire_the_security_pass_and_evidence_bar():
    """E4, D3, CB-07, CB-15, round 3 Finding 1: security pass tier gate, reviewer-brief ## What to check section."""
    # Round 3 Finding 1: formal security pass only at Tier 2 or when brief marks security required;
    # at lower tiers when not required, triggered trust lens runs mechanical checks without the formal pass
    reviewer_role = flat(read(ROOT / "template/agents/roles/reviewer/ROLE.md"))
    assert re.search(r"Below Tier 2, `not needed`.*Carry on\. Do not apply the lens to be safe", reviewer_role, re.I)
    # Round 3 Finding 2: pin every operative check inside reviewer-brief ## What to check
    raw_brief = read(REVIEWER_BRIEF)
    what_to_check_raw = raw_brief.split("## What to check\n", 1)[1].split("\n## ", 1)[0].split("\n[ONLY AT TIER 2]", 1)[0]
    for pat in (
        r"Read the brief first, then the diff, not the builder's summary\. Run the project's checks and tests yourself",
        r"Record evidence for each criterion: a command and its output, or a file path",
        r"Check what the criteria leave out: files the brief did not mention, unintended deletions, secrets, leftover placeholders, and the `Docs to update:` line, where the project uses one, against the diff",
        r"Check that the new or changed tests fail when run against the base commit",
        r"Run `refute-or-promote` before reporting: every blocker or major carries a concrete reproduction \(input, failing mutation, or scenario\) "
        r"or static proof when execution is unsafe, after checking no other guard closes it; "
        r"an unresolved credible safety or data-loss concern is never retracted or downgraded and is routed by the quality-level decision table",
        r"Report material gaps and minor findings\. In round 1 add the situations that are missing from the change's list, then close it \(“What is enough” in the quality-level decision table\)\. Rank each finding and give the verdict by \"Severity and verdict\" in `<orchestrate-work>/references/findings\.md`",
    ):
        assert_affirmative_match(what_to_check_raw, pat)

    assert "agents/skills/review-security/SKILL.md" in flat(raw_brief)


def test_changed_template_files_respect_privacy_and_tool_neutrality():
    """CB-11 & ADR 0033: no personal paths, no quota figures, and no model/vendor/harness names in template edits."""
    for path in PR_TEMPLATE_FILES:
        text = read(path)
        assert not re.search(r"/Users/|/home/|[A-Za-z]:\\", text), f"personal path in {path}"
        assert not re.search(r"weekly\s+quota|rate[- ]limit\s+%", text, re.I), f"quota leak in {path}"
        lower = text.lower()
        for token in FORBIDDEN_VENDOR_OR_MODEL_TOKENS:
            assert token not in lower, f"forbidden vendor/model token {token!r} in {path}"


def test_tracked_markdown_scan_ignores_untracked_and_symlinked_files(tmp_path):
    """Minor: historical-reference scan uses tracked regular files and never follows symlinks."""
    repo = tmp_path / "repo"
    outside = tmp_path / "outside.md"
    outside.write_text("stale [ADR 0047](0047-review-method.md)\n", encoding="utf-8")
    (repo / "docs").mkdir(parents=True)
    tracked_ok = repo / "docs/ok.md"
    tracked_ok.write_text("clean\n", encoding="utf-8")
    untracked = repo / "docs/untracked.md"
    untracked.write_text("stale [ADR 0047](0047-review-method.md)\n", encoding="utf-8")
    untracked_link = repo / "docs/untracked-link.md"
    untracked_link.symlink_to(outside)
    tracked_link = repo / "docs/tracked-link.md"
    tracked_link.symlink_to(outside)

    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(repo), "add", "docs/ok.md", "docs/tracked-link.md"], check=True)

    found = dict(_tracked_markdown_files(repo, ("docs", "template")))
    assert found == {"docs/ok.md": "clean\n"}
