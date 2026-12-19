"""Review method rules, ADR 0053 (restating ADR 0047), CB-07/11/12/15/16, and cold-reader alignments.

Tests rules introduced for single-model/single-vendor review quality without invoking live agents.
"""
import re
import shutil
from pathlib import Path

import pytest

from _text_oracles import assert_affirmative_clause, assert_affirmative_match, flat

ROOT = Path(__file__).resolve().parents[1]
ADR_0053 = ROOT / "docs/decisions/0053-review-method.md"
ADR_0047_OLD = ROOT / "docs/decisions/0047-review-method.md"
ADR_0047_SUPERSEDED = ROOT / "docs/decisions/superseded/0047-review-method.md"
ADR_README = ROOT / "docs/decisions/README.md"
REVIEW_WORK = ROOT / "template/agents/skills/review-work/SKILL.md"
REVIEW_SECURITY = ROOT / "template/agents/skills/review-security/SKILL.md"
REVIEWER_BRIEF = ROOT / "template/agents/skills/orchestrate-work/assets/reviewer-brief.md"
BUILDER_BRIEF = ROOT / "template/agents/skills/orchestrate-work/assets/builder-brief.md"
BUILDER_ROLE = ROOT / "template/agents/roles/builder/ROLE.md"
CASE_BREAKDOWN = ROOT / "template/agents/skills/case-breakdown"
REFS = CASE_BREAKDOWN / "references"
SELECTION = REFS / "selection.md"

PR_TEMPLATE_FILES = (
    sorted(CASE_BREAKDOWN.rglob("*.md"))
    + [REVIEW_WORK, REVIEW_SECURITY, BUILDER_ROLE, BUILDER_BRIEF, REVIEWER_BRIEF]
)

FORBIDDEN_VENDOR_OR_MODEL_TOKENS = (
    "anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
    "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini",
)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _numbered_steps(text: str) -> dict[str, str]:
    found = re.findall(r"(?ms)^(\d+)\. (.*?)(?=^\d+\. |^## |\Z)", text)
    numbers = [num for num, _ in found]
    expected = [str(i) for i in range(1, len(found) + 1)]
    assert numbers == expected, f"non-contiguous or duplicate step numbers: {numbers}"
    return {num: flat(body) for num, body in found}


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

    adr = read(ADR_0053)
    fm53 = adr.split("---\n", 2)[1]
    adr_flat = flat(adr)
    assert "status: accepted" in fm53
    assert "date: 2026-12-19" in fm53
    assert 'supersedes: ["0047"]' in fm53
    assert "# 0053: Review method" in adr
    assert "## What changed and why" in adr

    index = read(ADR_README)
    current = index.split("## Current", 1)[1].split("## Superseded", 1)[0]
    superseded = index.split("## Superseded", 1)[1]
    assert "[0053](0053-review-method.md)" in current
    assert "0047-review-method.md" not in current
    assert "| [0047](superseded/0047-review-method.md) | Review method | [0053](0053-review-method.md) |" in superseded

    for folder in ("docs", "template"):
        for path in sorted((ROOT / folder).rglob("*.md")):
            rel = path.relative_to(ROOT).as_posix()
            if rel.startswith(("docs/decisions/superseded/", "docs/maintainers/release-notes/")):
                continue
            for match in re.finditer(r"[^\s()]*0047-review-method\.md", path.read_text(encoding="utf-8")):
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
        removal_bullet = (
            "  - Every triggered lens applies unless removed by the owner at planning (Confirm) with a risk "
            "acceptance recorded in the plan naming the lens, the risk accepted, and the date "
            "(`references/selection.md`). The five core areas (core lenses) can never be removed by risk "
            "acceptance and are never skipped for any reason, and at Tier 2 or when the brief's Security "
            "review line is `required`, the security pass (`review-security`) and the `trust` lens can "
            "never be removed by risk acceptance and are never skipped for any reason. Only the owner "
            "removes a lens, and only through the plan; an agent never removes or skips a triggered lens, "
            "for budget or any other reason. A removal covers only the change the risk acceptance "
            "describes: if later work triggers the lens on code the acceptance does not cover, the lens "
            "applies unless the owner extends the acceptance in the plan. Case-breakdown, builder "
            "self-review, and review skip a permitted removed lens and record it in their per-lens "
            "dispositions as `removed by owner risk acceptance (<plan reference>)`, not as not triggered "
            "or not applicable. A brief carries the removed lenses and the reference to the risk "
            "acceptance.\n"
        )
        assert removal_bullet in body
        what_changed = adr.split("## What changed and why\n", 1)[1].split("\n## Context", 1)[0]
        assert "The five core areas (core lenses) can never be removed by risk acceptance and are never skipped for any reason" in flat(what_changed)
        assert "Only the owner removes a lens, and only through the plan; an agent never removes or skips a triggered lens, for budget or any other reason." in flat(what_changed)
        assert "A removal covers only the change the risk acceptance describes:" in flat(what_changed)
        body = body.replace(removal_bullet, "")
        body = body.replace(
            "apply triggered lenses not removed by owner risk acceptance (`references/selection.md`) and their methods",
            "<PASS2_LENSES>",
        ).replace(
            "using the triggered lenses' builder checks (skipping and recording any lens removed by owner risk acceptance per `references/selection.md`) plus trigger-gated",
            "<BUILDER_LENSES> plus trigger-gated",
        )
        return body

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


def test_review_work_ordered_passes_security_focus_cold_reader_and_evidence_bar():
    """D3, D5, D6, E4, CB-07: three ordered passes, cold-reader cadence, single security home, refute-or-promote."""
    raw = read(REVIEW_WORK)
    steps = _numbered_steps(raw)
    assert re.search(
        r"\*\*Pre-step and setup:\*\*.*`cold-reader` method \(`agents/skills/case-breakdown/references/method-cold-reader\.md`, which also covers Tier 0\) "
        r"runs once per pull request, before the first review \(reusing its recorded comparison on fixes; never repeated\).*"
        r"sweep `agents/skills/case-breakdown/references/selection\.md` once before your passes",
        steps["1"],
        re.I,
    )
    assert re.search(
        r"\*\*Explicit security pass:\*\*.*`review-security`.*alongside the `trust` lens and the methods triggered in `agents/skills/case-breakdown/references/lens-trust\.md`",
        steps["2"],
        re.I,
    )
    assert re.search(
        r"Pass 1 — Task slice and repo-wide consistency:.*orchestrator's task coverage map.*when there is one.*full plan-vs-all-PRs check on the final PR or a closeout sweep",
        steps["3"],
        re.I,
    )
    assert re.search(
        r"Pass 2 — PR logic and triggered lenses:.*for docs-only changes and projects without a test suite, mutation and property tests are not loaded, so they can never block one",
        steps["4"],
        re.I,
    )
    assert re.search(r"Pass 3 — Claim tracing and case-table audit:.*Trace every factual claim, citation, path, symbol, and output back to primary source", steps["5"], re.I)
    assert re.search(
        r"Evidence bar \(`refute-or-promote`\):.*verify exact head lines.*confirm no other guard already closes it.*"
        r"concrete reproduction.*static proof when execution is unsafe.*"
        r"unresolved credible safety or data-loss concern is never retracted or downgraded and still holds approval",
        steps["6"],
        re.I,
    )


def test_mutation_gating_cold_reader_cadence_safety_hold_and_security_single_homes():
    """Findings 1, 3, 4, 5, 6: consistent 'not loaded' verb, open-blocker stop, cold-reader once per PR, safety carve-out, lens-trust single home."""
    # Finding 1: consistent 'not loaded' verb across all method/index/role/ADR docs
    for p in (
        REFS / "method-mutation.md",
        REFS / "method-property-based-testing.md",
        SELECTION,
        REVIEW_WORK,
        BUILDER_BRIEF,
        ADR_0053,
    ):
        txt = flat(read(p))
        assert "not loaded" in txt.lower(), p.name
        assert not re.search(r"\bnever triggers?\b|\bnever triggered\b|\bskipped only when\b", txt, re.I), p.name
    assert re.search(r"triggered lenses and their triggered methods", flat(read(REVIEW_WORK)), re.I)
    assert re.search(r"trigger-gated mechanical checks", flat(read(ADR_0053)), re.I)
    assert re.search(r"not loaded for docs-only changes or projects without a test suite", flat(read(REFS / "lens-tests.md")), re.I)

    # Finding 3: open blocker after second pass
    assert re.search(
        r"if a blocker or major still remains after the second pass, the builder stops and reports it as open \(what, where, what was tried\) instead of handing over as clean",
        flat(read(ADR_0053)),
        re.I,
    )

    # Finding 4 & round 2b Finding 1: cold-reader cadence across Tiers 0, 1, and 2 in one home
    cr = flat(read(REFS / "method-cold-reader.md"))
    assert re.search(
        r"once per pull request at every tier \(never repeated on fix rounds\).*"
        r"at Tier 0 \(no independent reviewer\) the builder or orchestrator runs it before finishing; "
        r"at Tiers 1 and 2 it runs once before the first review and reuses its recorded comparison on fixes",
        cr,
        re.I,
    )
    assert re.search(
        r"fresh session with no shared conversation history, no brief, and no plan summary \(at Tier 0, a fresh session of the same model\).*"
        r"Provide only the changed files.*"
        r"at Tier 0 the builder fixes them before finishing; at Tiers 1 and 2 the reviewer reports them before the main review begins",
        cr,
        re.I,
    )

    use_raw = read(REFS / "lens-use.md")
    use_mech = flat(use_raw.split("## Mechanical checks", 1)[1])
    use_builder = flat(use_raw.split("## Builder self-check", 1)[1].split("## Reviewer verification", 1)[0])
    use_reviewer = flat(use_raw.split("## Reviewer verification", 1)[1].split("## Mechanical checks", 1)[0])
    assert re.search(
        r"\[cold-reader\]\(method-cold-reader\.md\) once per pull request at every tier.*"
        r"Tier 0: builder or orchestrator before finishing; Tiers 1–2: reviewer before the first review, reusing the comparison on fixes",
        use_mech,
        re.I,
    )
    assert re.search(r"at Tier 0 fix real mismatches from `cold-reader` before finishing", use_builder, re.I)
    assert re.search(r"At Tiers 1 and 2, verify or reuse the once-per-PR `cold-reader` comparison from Mechanical checks before passing", use_reviewer, re.I)

    assert re.search(
        r"at Tier 0, ensure `cold-reader` \(`agents/skills/case-breakdown/references/method-cold-reader\.md`\) runs once per pull request "
        r"\(before finishing, never repeated on fix rounds\) and fix real mismatches before handing over or landing",
        flat(read(BUILDER_BRIEF)),
        re.I,
    )
    assert re.search(r"once per pull request, before the first review.*reusing its recorded comparison on fixes", flat(read(REVIEWER_BRIEF)), re.I)

    adr_flat = flat(read(ADR_0053))
    assert re.search(
        r"Cold reader\.\*\* Runs once per pull request at every tier \(never repeated on fix rounds\).*"
        r"At Tier 0 \(no independent reviewer\), the builder or orchestrator calls a fresh session of the same model.*"
        r"at Tiers 1 and 2, it runs once before the first review round and reuses its recorded comparison on fixes",
        adr_flat,
        re.I,
    )
    assert "The owner chose on 2026-12-18 to run the cold reader at Tier 0 too" in adr_flat

    # Finding 5: refute-or-promote explicit carve-out for credible safety/data-loss hold
    rp = read(REFS / "method-refute-or-promote.md")
    assert re.search(
        r"never retract or downgrade an unresolved credible safety or data-loss concern for lack of a runnable reproduction.*keep it blocking as a hold with the scenario or static argument stated",
        flat(rp),
        re.I,
    )
    assert "`HOLD`" in rp
    assert re.search(r"Failure signal.*other than an unresolved credible safety or data-loss hold with its scenario or static argument stated", flat(rp), re.I)

    # Finding 6: lens-trust.md owns the 3 trust/security methods; callers point to it without subsets
    trust = flat(read(REFS / "lens-trust.md"))
    for method_name in ("stride-trust-boundary", "adversarial-inputs", "trusted-branch-reading"):
        assert method_name in trust
    adr_sec = [line for line in read(ADR_0053).splitlines() if "**Explicit security pass.**" in line]
    assert len(adr_sec) == 1
    assert "lens-trust.md" in adr_sec[0] and "stride-trust-boundary" not in adr_sec[0]
    for pointer_file in (REVIEW_WORK, REVIEW_SECURITY):
        txt = flat(read(pointer_file))
        assert "lens-trust.md" in txt, pointer_file.name
        assert "stride-trust-boundary" not in txt, f"{pointer_file.name} should point to lens-trust.md instead of naming a subset"


@pytest.mark.parametrize(
    ("lens", "change", "destination"),
    (
        pytest.param(
            "tests", "new or changed test checks",
            "[mutation](method-mutation.md) when the mutation trigger fires", id="test-checks",
        ),
        pytest.param(
            "trust", "added or changed text matchers",
            "[adversarial-inputs](method-adversarial-inputs.md)", id="matchers",
        ),
        pytest.param(
            "trust", "widened file reads or snapshots",
            "the [trust mechanical checks](lens-trust.md#mechanical-checks)", id="widened-reads",
        ),
        pytest.param(
            "rules", "additions or edits to rule, policy, or permission text and changes to branching conditions "
            "or multi-step handoffs in charters, skills, or workflows",
            "[scenario-tracing](method-scenario-tracing.md)", id="rule-scenarios",
        ),
        pytest.param(
            "rules", "edits to agent instruction files, skills, ADRs, workflow policies, or template rule text",
            "[rule-consistency-audit](method-rule-consistency-audit.md)", id="generated-rules",
        ),
        pytest.param(
            "tests", "added or changed fixtures, examples, or evaluation cases with expected verdicts",
            "the [tests mechanical checks](lens-tests.md#mechanical-checks)", id="fixture-verdicts",
        ),
    ),
)
def test_selection_routes_generic_review_checks(lens, change, destination):
    index = read(SELECTION).split("## Lens trigger index", 1)[1].split("## Disposition record", 1)[0]
    lens_entry = index.split(f"\n- `{lens}` (", 1)[1].split("\n- ", 1)[0]
    pattern = re.escape(f"  - Route {change}") + r" (?:through|to) " + re.escape(destination) + r"\."
    assert_affirmative_clause(lens_entry, pattern)


def test_review_security_and_reviewer_brief_wire_lenses_and_evidence_bar():
    """E4, D3, CB-07, CB-15, round 3 Finding 1: security pass tier gate, reviewer-brief ## What to check section."""
    sec = flat(read(REVIEW_SECURITY))
    assert "agents/skills/case-breakdown/references/lens-trust.md" in sec
    assert "method-refute-or-promote.md" in sec

    # Round 3 Finding 1: formal security pass only at Tier 2 or when brief marks security required;
    # at lower tiers when not required, triggered trust lens runs mechanical checks without the formal pass
    reviewer_role = flat(read(ROOT / "template/agents/roles/reviewer/ROLE.md"))
    assert re.search(r"Below Tier 2, `not needed`.*Carry on\. Do not apply the lens to be safe", reviewer_role, re.I)
    selection = flat(read(SELECTION))
    assert re.search(r"`trust` \(\[lens-trust\]\(lens-trust\.md\)\): always triggers at Tier 2 or when the brief's Security review line is `required`", selection, re.I)
    lens_trust_rev = flat(read(REFS / "lens-trust.md").split("## Reviewer verification", 1)[1].split("## Mechanical checks", 1)[0])
    assert re.search(
        r"Apply `agents/skills/review-security/SKILL\.md` only at Tier 2 or when the brief marks Security review `required`.*"
        r"at other tiers when not required, run Mechanical checks below without the formal security pass",
        lens_trust_rev,
        re.I,
    )

    # Round 3 Finding 2: pin every operative check inside reviewer-brief ## What to check
    raw_brief = read(REVIEWER_BRIEF)
    what_to_check_raw = raw_brief.split("## What to check\n", 1)[1].split("\n## ", 1)[0].split("\n[TIER 2 ONLY:", 1)[0]
    for pat in (
        r"Read the brief first, then the diff, not the builder's summary\. Run the project's checks and tests yourself",
        r"Record evidence for each criterion: a command and its output, or a file path",
        r"Check what the criteria leave out: files the brief did not mention, unintended deletions, secrets, leftover placeholders, and the `Docs to update:` line against the diff",
        r"Check that the new or changed tests fail when run against the base commit",
        r"Sweep `agents/skills/case-breakdown/references/selection\.md` once before review passes \(before reading any case table or its lens dispositions\), "
        r"load triggered lenses and their methods, and run `review-work`'s three ordered passes \(including a `cold-reader` teach-back once per pull request, "
        r"before the first review, on rule, doc, or skill text changes, reusing its recorded comparison on fixes\)",
        r"Run `refute-or-promote` before reporting: every blocker or major carries a concrete reproduction \(input, failing mutation, or scenario\) "
        r"or static proof when execution is unsafe, after checking no other guard closes it; "
        r"an unresolved credible safety or data-loss concern is never retracted or downgraded and still holds approval",
        r"Report gaps that affect correctness, a rule or security; skip style\. Rank each finding and give the verdict by \"Severity and verdict\" in `agents/skills/orchestrate-work/references/briefs\.md`",
    ):
        assert_affirmative_match(what_to_check_raw, pat)

    # CB-15: fresh reader reading reviewer-brief.md + review-tiers.md can resolve tier roles, lenses, and methods
    review_tiers = flat(read(ROOT / "template/agents/skills/orchestrate-work/references/review-tiers.md"))
    assert re.search(r"\| 0 \| .*Builder self-check and CI.*\| 1 \| .*Independent reviewer.*\| 2 \| .*security lens", review_tiers, re.I)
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
        for line in content.splitlines():
            for ref_path in re.findall(r"`((?:agents|references)/[^`]+)`", line):
                if ref_path.startswith("references/"):
                    matches = list(dest.glob(ref_path)) if "*" in ref_path else ([dest / ref_path] if (dest / ref_path).exists() else [])
                    assert matches, (md.name, ref_path)
                else:
                    assert re.search(r"standalone fallback when that skill is absent", line, re.I), (
                        f"{md.name} cites external {ref_path} without a standalone fallback on the same line"
                    )
    assert "no test suite" in flat(read(dest / "references/selection.md")).lower()
    assert "standalone fallback when that skill is absent" in flat(read(dest / "references/cases.md")).lower()
    assert "standalone fallback when that skill is absent" in flat(read(dest / "references/lens-trust.md")).lower()
    assert "no weak-reviewer cascade" not in flat(read(REVIEW_WORK)).lower()


def test_owner_lens_removal_rules_and_brief_wiring():
    """ADR 0053: single home in selection.md, 4th disposition, and pointers in skills and brief templates."""
    sel_raw = read(SELECTION)
    idx_sec = sel_raw.split("## Lens trigger index", 1)[1].split("## Disposition record", 1)[0]
    disp_sec = sel_raw.split("## Disposition record", 1)[1]

    for pattern in (
        r"Every triggered lens applies unless removed by the owner at planning \(Confirm\) with a risk acceptance recorded in the plan \(naming the lens, the risk accepted, and the date, below\):",
        r"- At planning \(Confirm\), the owner may remove a triggered lens only with a risk acceptance recorded in the plan that names the lens, the risk accepted, and the date\.",
        r"- The five core areas \(core lenses\) can never be removed by risk acceptance and are never skipped for any reason\.",
        r"- At Tier 2, or when the brief's Security review line is `required`, the security pass \(`review-security`\) and the `trust` lens can never be removed by risk acceptance and are never skipped for any reason\.",
        r"- Only the owner removes a lens, and only through the plan\.",
        r"- An agent never removes or skips a triggered lens, for budget or any other reason\.",
        r"- A removal covers only the change the risk acceptance describes; if later work triggers the lens on code the acceptance does not cover, the lens applies unless the owner extends the acceptance in the plan\.",
        r"- A brief carries any removed lenses and the reference to the plan's risk acceptance\.",
        r"- Case-breakdown, builder self-review, and review skip a lens removed by owner risk acceptance \(never loading its file\) and record it in their per-lens dispositions as `removed by owner risk acceptance \(<plan reference>\)`, not as not triggered or not applicable\.",
    ):
        assert_affirmative_clause(idx_sec, pattern)

    assert_affirmative_clause(disp_sec, r"Record one line per lens above the case table using one of four dispositions:")
    assert_affirmative_clause(
        disp_sec,
        r"- `removed by owner risk acceptance \(<plan reference>\)`: trigger fired, and the owner removed the lens at planning with a recorded risk acceptance; it is not recorded as not triggered or not applicable\.",
    )

    cb_skill = read(CASE_BREAKDOWN / "SKILL.md")
    assert_affirmative_clause(
        cb_skill,
        r"3\. Investigate all five core areas and every triggered lens unless removed by owner risk acceptance per \[selection\]\(references/selection\.md\) \(loading only those remaining `references/lens-\*\.md` files and the `references/method-\*\.md` files they trigger\), following the seams in \[selection\]\(references/selection\.md\)\.",
    )
    assert_affirmative_clause(
        cb_skill,
        r"2\. Load only the triggered `references/lens-\*\.md` files not removed per \[selection\]\(references/selection\.md\) and the `references/method-\*\.md` files they trigger, skipping and recording any removed lens per \[selection\]\(references/selection\.md\), and running the caller's sections \(`## Builder self-check` or `## Reviewer verification`, plus `## Mechanical checks`\)\.",
    )

    rw_raw = read(REVIEW_WORK)
    assert_affirmative_clause(
        rw_raw,
        r"1\. \*\*Pre-step and setup:\*\*.*sweep `agents/skills/case-breakdown/references/selection\.md` once before your passes to load only triggered `lens-\*\.md` and `method-\*\.md` files \(skipping any lens removed by owner risk acceptance where `selection\.md` allows\)\.",
    )
    assert_affirmative_clause(
        rw_raw,
        r"4\. \*\*Pass 2 — PR logic and triggered lenses:\*\*.*apply triggered lenses and their triggered methods \(skipping and recording any lens removed by owner risk acceptance per `agents/skills/case-breakdown/references/selection\.md` using `selection\.md`'s `removed by owner risk acceptance \(<plan reference>\)` disposition, not `not applicable`;.*check what criteria omit \(unmentioned files, half-finished sections, placeholders, secrets, unintended deletions\)\.",
    )
    assert_affirmative_clause(
        rw_raw,
        r"5\. \*\*Pass 3 — Claim tracing and case-table audit:\*\*.*Verify any removed-lens disposition uses `selection\.md`'s exact `removed by owner risk acceptance \(<plan reference>\)` string \(not `not applicable`\) and matches the plan's recorded risk acceptance\.",
    )
    assert_affirmative_clause(
        rw_raw,
        r"- The review names the exact commit or diff, applies triggered lenses \(recording any removed per `selection\.md`\) and passes, and matches the verdict to evidence-backed findings\.",
    )

    bb_raw = read(BUILDER_BRIEF)
    assert_affirmative_clause(
        bb_raw,
        r"- Removed lenses \(risk acceptance\): <lens slug\(s\) and plan reference, per agents/skills/case-breakdown/references/selection\.md; or none>",
    )
    assert_affirmative_clause(
        bb_raw,
        r"## Before your final report Review your own work first.*Sweep `agents/skills/case-breakdown/references/selection\.md` once before your self-passes, load only the triggered `lens-\*\.md` files not removed per `selection\.md` \(skipping and recording any removed lens in your per-lens dispositions per `selection\.md`\), and run their `## Builder self-check` and `## Mechanical checks` along with these trigger-gated checks \(every check runs when its method's trigger fires\):",
    )
    assert_affirmative_clause(
        bb_raw,
        r"2\. Evidence for each success criterion: the command and its result\. Self-review report per triggered lens, what it found and fixed across self-passes, and remaining minors \(and why\), plus any removed-lens disposition per `selection\.md`\.",
    )

    rb_raw = read(REVIEWER_BRIEF)
    assert_affirmative_clause(
        rb_raw,
        r"- Removed lenses \(risk acceptance\): <lens slug\(s\) and plan reference, per agents/skills/case-breakdown/references/selection\.md; or none>",
    )
    assert_affirmative_clause(
        rb_raw,
        r"- Skip and record only a removal that the plan's recorded risk acceptance permits per `agents/skills/case-breakdown/references/selection\.md` \(covering only the change the acceptance describes\); reject any listed removal that lacks a recorded acceptance, names a core lens, or names `trust` or `review-security` at Tier 2 or when Security review is `required`, and apply that lens\.",
    )
