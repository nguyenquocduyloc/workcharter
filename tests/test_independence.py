"""Independence without vendor, role duties (G2, L2, L4), CB-08 scenario trace, and CB-17 copier update."""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from tests.test_template import TEMPLATE, assert_no_conflict_markers, copier, generate, git, py

ROOT = Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(text.split())


def test_review_eligibility_requires_role_session_strength_and_method_not_vendor():
    rows = _read(TIERS).splitlines()
    assert f"| Independent reviewer (different role from builder) in a {FRESH_SESSION} | The reviewer |" in next(
        row for row in rows if row.startswith("| 1 |")
    )
    assert (
        f"| {FRESH_SESSION.capitalize()} in the reviewer role using the strongest review model available and "
        "at least the builder's, security lens and mechanical evidence (different vendor is optional) | The reviewer |"
    ) in next(row for row in rows if row.startswith("| 2 |"))

    brief = _read(REVIEWER_BRIEF).split("[TIER 2 ONLY", 1)[1].split("[END TIER 2 ONLY]", 1)[0]
    _check_required_rule(brief, REVIEWER_ELIGIBILITY, REVIEWER_BRIEF)
    _check_required_rule(brief, "Apply the security lens (`agents/skills/review-security/SKILL.md`) to this diff, "
                         "whatever the item's Security review line says.", REVIEWER_BRIEF)
    _check_required_rule(brief, "Give mechanical evidence for every behavioral check you rely on.", REVIEWER_BRIEF)
    _check_required_rule(
        _read(REVIEWER), f"Tier 1 and Tier 2 independence comes from a separate reviewer role in a {FRESH_SESSION}, "
        "using the strongest review model available and at least the builder's at Tier 2 plus the security lens and "
        "mechanical evidence (a different vendor is optional);", REVIEWER,
    )
    _check_required_rule(_read(SKILL).split("## Stop and ask", 1)[1], TIER_2_STOP, SKILL)
    _check_required_rule(
        _read(AGENTS + "skills/merge-work/SKILL.md"),
        f"At Tier 2 the review uses a {FRESH_SESSION} in the reviewer role with the strongest review model available "
        "and at least the builder's, applies the security lens (`security-review.md` for a full item), and carries "
        "mechanical evidence (a different vendor is optional).", "merge-work",
    )


def test_role_duties_g2_and_l4_across_charters_and_protocols():
    builder = _read(BUILDER)
    _check_required_rule(builder, BUILDER_DOCS, BUILDER)
    _check_required_rule(
        builder,
        "One builder may carry several related pull requests sequentially or in parallel worktrees: keep each one "
        "topic from `main` and get a separate reviewer per pull request.",
        BUILDER,
    )
    for path, clause in (
        ("template/AGENTS.md.jinja", ROOT_DOCS),
        (PARALLEL, BRANCH_DOCS),
        (PARALLEL, SEPARATE_OWNERS),
        (OWNERSHIP, "The builder writes the item-specific docs on the item branch that the parallel work protocol "
                    "authorizes and records them in `Docs to update:`."),
        (LIFECYCLE, LIFECYCLE_DOCS),
        (LIFECYCLE, PRE_PIN_DOCS),
        (ORCHESTRATOR, "Before pinning the review head, read `Docs to update:` and land your edits on the item branch, "
                       "including the user-visible `CHANGELOG.md` line under `[Unreleased]` and any cross-PR docs."),
        (ORCHESTRATOR, DONE_DOCS),
        (DONE, "The builder updates item-specific docs on the item branch within the ownership rules."),
        (DONE, "Before pinning the review head, the orchestrator lands any edits it owns and adds a "
               "`CHANGELOG.md` line under `[Unreleased]` for behavior changes."),
        (REVIEWER, "verify it, the docs and the changelog against the pinned review diff"),
        (REVIEWER, 'Orchestrator: verify the reviewed head, merge as the policy allows, then archive"'),
        (SKILL, "Land orchestrator-owned edits, including any changelog and cross-PR docs, before pinning the head."),
    ):
        _check_required_rule(_read(path), clause, path)


def test_dispatch_mode_and_cb08_downgrade_escalation_trace():
    charter = _read(ORCHESTRATOR)
    _check_orchestrator_finding_limits(charter)
    _check_required_rule(charter, CHARTER_DISPATCH, ORCHESTRATOR)
    _check_required_rule(charter, "Escalate to your parent (or the human when there is none) " + ESCALATION, ORCHESTRATOR)
    _check_required_rule(charter, "**Orchestrate mode** (minimum `medium-high` model tier)", ORCHESTRATOR)

    assert re.search(r"orchestrator \(dispatch\).*medium", _read(MODEL_FILES[0]), re.I)
    assert re.search(r"\|\s*orchestrator \(dispatch\)[^|]*\|\s*medium\s*\|", _read(MODEL_FILES[1]), re.I)


def _seed_pre_independence_tools(tpl_repo: Path) -> None:
    """Restore the pre-PR-4 vendor-based independence rule inside a scratch template copy (no origin/main ref needed)."""
    lib_path = tpl_repo / "template/tools/_lib.py"
    lib_text = lib_path.read_text(encoding="utf-8")
    old_fn_start = "def agent_independence_problem("
    old_fn_end = "\n\nITEM_ID_RE = "
    assert old_fn_start in lib_text and old_fn_end in lib_text
    before, rest = lib_text.split(old_fn_start, 1)
    _, after = rest.split(old_fn_end, 1)
    legacy_fn = (
        "def agent_vendor(agent: str) -> str:\n"
        "    return agent.split(\"/\", 1)[0].strip().lower()\n\n\n"
        "def agent_independence_problem(built_agent: str, reviewed_agent: str, tier: int) -> str | None:\n"
        "    if not built_agent or not reviewed_agent or tier < INDEPENDENT_TIER:\n"
        "        return None\n"
        "    if tier >= 2 and agent_vendor(built_agent) == agent_vendor(reviewed_agent):\n"
        "        return f\"vendor '{agent_vendor(reviewed_agent)}' built this item, and tier {tier} needs a reviewer from a different vendor\"\n"
        "    if built_agent.strip().lower() == reviewed_agent.strip().lower():\n"
        "        return f\"agent '{reviewed_agent}' built this item and cannot review it at tier {tier}\"\n"
        "    return None"
    )
    lib_path.write_text(before + legacy_fn + old_fn_end + after, encoding="utf-8")

    chk_path = tpl_repo / "template/tools/check.py"
    chk_text = chk_path.read_text(encoding="utf-8")
    old_chk = "        problem = agent_independence_problem(built_by, reviewed_by, tier, built_session, reviewed_session)"
    new_chk = (
        "        if reviewed_by and built_by and reviewed_by == built_by:\n"
        "            rep.error(\"self-review\", r, f\"reviewed_by '{reviewed_by}' cannot be the role that built the item at tier {tier}\")\n"
        "        problem = agent_independence_problem(built_agent, reviewed_agent, tier)"
    )
    assert old_chk in chk_text
    chk_path.write_text(chk_text.replace(old_chk, new_chk, 1), encoding="utf-8")

    tr_path = tpl_repo / "template/tools/transition.py"
    tr_text = tr_path.read_text(encoding="utf-8")
    old_tr = (
        "        problem = agent_independence_problem(\n"
        "            built_by,\n"
        "            by_role,\n"
        "            tier,\n"
        "            str(fm.get(\"built_session\") or \"\").strip(),\n"
        "            (session or \"\").strip(),\n"
        "        )"
    )
    new_tr = (
        "        if by_role == built_by:\n"
        "            raise ValueError(f\"independent review required: {by_role} built this item\")\n"
        "        problem = agent_independence_problem(str(fm.get(\"built_agent\") or \"\").strip(), (agent or \"\").strip(), tier)"
    )
    assert old_tr in tr_text
    tr_path.write_text(tr_text.replace(old_tr, new_tr, 1), encoding="utf-8")


def test_copier_update_closes_old_rule_item_in_review_cb17(tmp_path):
    """CB-17: a generated project created under the old vendor rule with a Tier 2 item in review (no session fields) closes cleanly after copier update to HEAD."""
    tpl_repo = tmp_path / "tpl_repo"
    shutil.copytree(
        TEMPLATE,
        tpl_repo,
        ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", "tests", "*.pyc", ".pytest_cache"),
    )
    _seed_pre_independence_tools(tpl_repo)

    git(tpl_repo, "init", "-q")
    git(tpl_repo, "add", "-A")
    git(tpl_repo, "commit", "-qm", "v-old")
    git(tpl_repo, "tag", "v0.99.0")

    proj = generate(tmp_path / "proj", tpl_repo, "--vcs-ref", "v0.99.0", profile="full")
    git(proj, "init", "-q")
    git(proj, "add", "-A")
    git(proj, "commit", "-qm", "init from old rule")

    # Seed an item under the old rule: Tier 2 item in review with built_agent only (no built_session),
    # plus a previously done Tier 2 item with different-vendor built_agent/reviewed_agent and no sessions.
    r = py(proj, "tools/new_item.py", "legacy-review", "--title", "Legacy review item")
    assert r.returncode == 0, r.stderr
    legacy_id = Path(r.stdout.strip()).parent.name
    assert py(proj, "tools/transition.py", legacy_id, "doing", "--by", "builder",
              "--agent", "vendor-a/model-1", "--next", "build").returncode == 0
    assert py(proj, "tools/transition.py", legacy_id, "review", "--by", "builder",
              "--evidence", "python3 tools/check.py", "--next", "verify").returncode == 0
    assert py(proj, "tools/item_file.py", legacy_id, "review").returncode == 0
    assert py(proj, "tools/item_file.py", legacy_id, "security-review").returncode == 0

    # Under the old rule (v0.99.0), same-vendor vendor-a/model-1 cannot close Tier 2:
    refused = py(proj, "tools/transition.py", legacy_id, "done", "--by", "reviewer",
                 "--agent", "vendor-a/model-1", "--tier", "2", "--evidence", "checked")
    assert refused.returncode != 0
    assert "vendor-a" in (refused.stderr + refused.stdout)

    r2 = py(proj, "tools/new_item.py", "legacy-done", "--title", "Legacy done item")
    assert r2.returncode == 0, r2.stderr
    done_id = Path(r2.stdout.strip()).parent.name
    assert py(proj, "tools/transition.py", done_id, "doing", "--by", "builder",
              "--agent", "vendor-a/model-1", "--next", "build").returncode == 0
    assert py(proj, "tools/transition.py", done_id, "review", "--by", "builder",
              "--evidence", "python3 tools/check.py", "--next", "verify").returncode == 0
    assert py(proj, "tools/item_file.py", done_id, "review").returncode == 0
    assert py(proj, "tools/transition.py", done_id, "done", "--by", "reviewer",
              "--agent", "vendor-b/model-2", "--tier", "2", "--evidence", "checked").returncode == 0

    git(proj, "add", "-A")
    git(proj, "commit", "-qm", "items recorded under old rule")

    # Update tpl_repo to working tree files from this branch
    for item in tpl_repo.iterdir():
        if item.name != ".git":
            if item.is_dir():
                shutil.rmtree(item)
            else:
                item.unlink()
    for src in TEMPLATE.iterdir():
        if src.name in (".git", ".venv", "__pycache__", ".pytest_cache"):
            continue
        dst = tpl_repo / src.name
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
        else:
            shutil.copy2(src, dst)
    git(tpl_repo, "add", "-A")
    git(tpl_repo, "commit", "-qm", "v-new")
    git(tpl_repo, "tag", "v0.99.1")

    upd = copier("update", "--defaults", "--trust", "-q", "--vcs-ref", "v0.99.1", cwd=proj)
    assert upd.returncode == 0, f"{upd.stdout}\n{upd.stderr}"
    assert_no_conflict_markers(proj)

    # Old done item remains valid under new check.py --strict
    chk = py(proj, "tools/check.py", "--strict")
    assert chk.returncode == 0, f"{chk.stdout}\n{chk.stderr}"

    # Old in-review item (no built_session) closes cleanly even when reviewer uses the same model
    close = py(
        proj, "tools/transition.py", legacy_id, "done",
        "--by", "reviewer", "--agent", "vendor-a/model-1", "--tier", "2",
        "--evidence", "verified criteria and security lens",
    )
    assert close.returncode == 0, f"{close.stdout}\n{close.stderr}"
    assert py(proj, "tools/check.py", "--strict").returncode == 0



AGENTS = "template/agents/"
ORCHESTRATOR = AGENTS + "roles/orchestrator/ROLE.md.jinja"
BUILDER = AGENTS + "roles/builder/ROLE.md"
LIFECYCLE = AGENTS + "protocols/lifecycle.md"
REVIEW = AGENTS + "protocols/review.md"
SKILL = AGENTS + "skills/orchestrate-work/SKILL.md"
TIERS = AGENTS + "skills/orchestrate-work/references/review-tiers.md"
MODEL_FILES = (AGENTS + "models.md", AGENTS + "skills/advisor-partner/references/models.md")
ROLES_ADR = "docs/decisions/0051-roles.md"
GOVERNANCE_ADR = "docs/decisions/0050-merge-gate-and-governance.md"
FRESH_SESSION = "fresh session (a new session with no memory of the build)"
DEPENDENCY_RULE = (
    "Branch a dependent pull request from `main` only after the pull request it depends on has merged (no stacking)."
)
MAJOR_AUTHORITY = "only the owner does, in their own words or through a grant that explicitly covers it"
DISPATCH_LIMITS = "never classify findings and never split."
ESCALATION = "when a request hits any of these restrictions or when you encounter a surprise or disputed severity."
ADJUDICATION = "and run its one blind adjudication at the cap."
REVIEWER_MODEL_RULE = (
    f"Tier 1 reviewers may use any model at the `medium` floor or above in a {FRESH_SESSION}. "
    "Tier 2 reviewers use the strongest review model available and at least as strong as the builder's."
)

PARALLEL = AGENTS + "protocols/parallel-work.md"
DONE = AGENTS + "protocols/definition-of-done.md"
OWNERSHIP = "template/docs/dev/explanation/ownership-and-handoffs.md"
REVIEWER = AGENTS + "roles/reviewer/ROLE.md"
REVIEWER_BRIEF = AGENTS + "skills/orchestrate-work/assets/reviewer-brief.md"
BRIEFS = AGENTS + "skills/orchestrate-work/references/briefs.md"

REVIEWER_ELIGIBILITY = (
    f"You must run in a {FRESH_SESSION} in a different role from the builder, "
    "using the strongest review model available and at least the builder's (<builder vendor>/<builder model>); "
    "a different vendor is optional."
)
TIER_2_STOP = (
    f"A tier 2 review needs an independent reviewer in a {FRESH_SESSION} using the strongest review model available "
    "(at least the builder's), the security lens and mechanical evidence (a different vendor is optional); "
    "if that model floor is unavailable or a dispatch-mode orchestrator meets a surprise or disputed severity, "
    "stop and escalate (never downgrade a finding)."
)
BUILDER_DOCS = "Write the item-specific docs on this branch under the ownership rules in `agents/protocols/parallel-work.md`."
ROOT_DOCS = "Builders may edit item-specific docs on the item branch under the ownership exception in `agents/protocols/parallel-work.md`."
BRANCH_DOCS = (
    "A builder may update item-specific documentation under `docs/` on the item's branch where the path inherits "
    "the orchestrator's docs ownership."
)
SEPARATE_OWNERS = "Paths with a different folder owner or an explicit `writes_files` claim stay with their owners."
LIFECYCLE_DOCS = (
    "Before moving to `review`, the builder writes the item-specific docs on the item branch within the ownership "
    "rules in `agents/protocols/parallel-work.md`."
)
PRE_PIN_DOCS = (
    "Before pinning the review head, the orchestrator lands the `CHANGELOG.md` line and any other edits it owns, "
    "including cross-PR docs."
)
DONE_DOCS = "For a `done` item, verify docs and changelog on the reviewed head without editing them."
CHARTER_DISPATCH = (
    "**Dispatch mode** (at least the `medium` model tier): permitted operations are only to dispatch from a "
    "confirmed plan, read results, and run the gates."
)
PORTABLE_DISPATCH = (
    "When the orchestrator charter is absent, Dispatch mode may only dispatch from a confirmed plan, read results "
    "and run gates."
)
PORTABLE_LIMITS = "In Dispatch mode, never classify findings, downgrade findings, split work, accept a major or clear a disputed merge."
PORTABLE_ESCALATION = "Escalate to your parent or the user on any request outside these limits, surprise or severity dispute."


def _check_required_rule(text, required, path):
    # Match a complete operative clause. A quoted phrase after a negation does not satisfy it.
    text = _flat(text).casefold()
    required = _flat(required).casefold()
    for match in re.finditer(re.escape(required), text):
        prefix = re.split(r"[.!?]\s+", text[:match.start()])[-1]
        if not re.search(r"\b(?:do not|don't|must not|does not|did not|need not|cannot|never|may skip|skip|ignore)\s+$", prefix):
            return
    raise AssertionError(f"{path}: missing operative clause {required!r}")


def test_standalone_dispatch_escalates_instead_of_splitting():
    skill = _read(SKILL)
    preamble, plan = skill.split("\n1. ", 1)
    for clause in (PORTABLE_DISPATCH, PORTABLE_LIMITS, PORTABLE_ESCALATION):
        _check_required_rule(preamble, clause, SKILL)
    _check_required_rule(plan.split("\n3. ", 1)[0], "in Orchestrate mode read `references/split-work.md` "
                         "on demand to split into pull requests and waves.", SKILL)
    _check_required_rule(_read(BRIEFS), "In Dispatch mode, escalate the stalled work to your parent or the user.", BRIEFS)


@pytest.mark.parametrize(("probe", "path", "before", "after"), [
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, BUILDER, BUILDER_DOCS,
                 f"Do not {BUILDER_DOCS[0].lower() + BUILDER_DOCS[1:]}", id="builder-prohibited-from-writing-docs"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, PARALLEL, BRANCH_DOCS,
                 BRANCH_DOCS.replace("on the item's branch", "on any branch"), id="ownership-no-branch-boundary"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, PARALLEL, SEPARATE_OWNERS,
                 "The builder may also edit separately owned paths.", id="ownership-overrides-explicit-claims"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, LIFECYCLE, LIFECYCLE_DOCS,
                 LIFECYCLE_DOCS.replace("writes", "does not write"), id="lifecycle-docs-negated"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, LIFECYCLE, PRE_PIN_DOCS,
                 PRE_PIN_DOCS.replace("Before pinning the review head", "After the item is done"), id="changelog-after-done"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, ORCHESTRATOR, DONE_DOCS,
                 DONE_DOCS.replace("verify", "update").replace(" without editing them", ""), id="done-edits"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, REVIEWER,
                 "the docs and the changelog against the pinned review diff",
                 "the docs against the pinned review diff", id="review-skips-changelog"),
    pytest.param(test_dispatch_mode_and_cb08_downgrade_escalation_trace, ORCHESTRATOR, "Escalate to your parent",
                 "Do not escalate to your parent", id="dispatch-escalation-negated"),
    pytest.param(test_standalone_dispatch_escalates_instead_of_splitting, SKILL, PORTABLE_LIMITS,
                 PORTABLE_LIMITS.replace("split work, ", ""), id="portable-split-allowed"),
    pytest.param(test_standalone_dispatch_escalates_instead_of_splitting, BRIEFS,
                 "In Dispatch mode, escalate the stalled work to your parent or the user.",
                 "In Dispatch mode, split the stalled work.", id="fixture-split-allowed"),
    pytest.param(test_review_eligibility_requires_role_session_strength_and_method_not_vendor, TIERS,
                 "security lens and mechanical evidence (different vendor is optional) |",
                 "security lens (different vendor is optional) |", id="tier-table-evidence-removed"),
    pytest.param(test_review_eligibility_requires_role_session_strength_and_method_not_vendor, REVIEWER_BRIEF,
                 "Give mechanical evidence for every behavioral check you rely on.",
                 "Do not give mechanical evidence for every behavioral check you rely on.", id="reviewer-evidence-negated"),
    pytest.param(test_review_eligibility_requires_role_session_strength_and_method_not_vendor, REVIEWER_BRIEF,
                 "a different vendor is optional.", "a different vendor is mandatory.", id="reviewer-vendor-mandatory"),
    pytest.param(test_review_eligibility_requires_role_session_strength_and_method_not_vendor, SKILL,
                 "(a different vendor is optional);", "(a different vendor is required);", id="skill-vendor-mandatory"),
])
def test_reversed_rules_fail_their_policy_checks(monkeypatch, probe, path, before, after):
    original = _read
    text = original(path)
    assert text.count(before) == 1
    probe()
    monkeypatch.setattr(sys.modules[__name__], "_read", lambda p: text.replace(before, after, 1) if p == path else original(p))
    with pytest.raises(AssertionError):
        probe()


# Each mutation restores the former reading or removes the clause that rules it out.
@pytest.mark.parametrize(("paths", "required", "mutation"), [
    pytest.param((ORCHESTRATOR, ROLES_ADR), DISPATCH_LIMITS, "never classify findings.", id="dispatch-split"),
    pytest.param((ORCHESTRATOR, ROLES_ADR), ESCALATION, "when you encounter a surprise.", id="dispatch-escalation"),
    pytest.param((ORCHESTRATOR, ROLES_ADR), ADJUDICATION, ".", id="orchestrate-adjudication"),
    pytest.param((ROLES_ADR,),
                 "never downgrades a reviewer's finding, never accepts a major "
                 f"({MAJOR_AUTHORITY}) and never clears a merge on a disputed severity.",
                 "never downgrades a reviewer's finding.", id="adr-all-modes"),
    pytest.param(MODEL_FILES, REVIEWER_MODEL_RULE,
                 REVIEWER_MODEL_RULE.replace("any model", "the strongest model only"), id="reviewer-model-floors"),
    pytest.param(MODEL_FILES, REVIEWER_MODEL_RULE,
                 REVIEWER_MODEL_RULE.replace("and at least as strong as the builder's", ""),
                 id="reviewer-model-strength"),
    pytest.param((LIFECYCLE,), "both `built_by` and `reviewed_by` must be recorded and must differ. "
                 "The tools refuse a missing role.", "Roles must differ when both are recorded.", id="required-roles"),
    pytest.param((LIFECYCLE,), "They compare `built_session` and `reviewed_session` only when both are recorded "
                 "and refuse matching session aliases.", "The tools require two different session ids.", id="optional-sessions"),
    pytest.param((LIFECYCLE,), "An agent records only the role it actually holds and the alias generated for its own session. "
                 "A false attestation is a security finding.", "", id="false-attestation"),
    pytest.param(("AGENTS.md", GOVERNANCE_ADR), f"in a {FRESH_SESSION}", "in a fresh context",
                 id="fresh-session-tier-1"),
    pytest.param(("AGENTS.md", GOVERNANCE_ADR, TIERS), f"{FRESH_SESSION} in the reviewer role",
                 "fresh reviewer session", id="fresh-session-tier-2"),
    pytest.param((TIERS,), f"in a {FRESH_SESSION} | The reviewer |", "in a fresh context | The reviewer |",
                 id="tier-table-fresh-session"),
    pytest.param((REVIEW,), f"Tier 1 and Tier 2 both use a {FRESH_SESSION} in the reviewer role.",
                 "Tier 1 and Tier 2 both use a fresh context in the reviewer role.", id="review-protocol-fresh-session"),
    pytest.param((BUILDER, ROLES_ADR, SKILL), DEPENDENCY_RULE,
                 "Dependent pull requests wait (no stacking).", id="dependent-branch-timing"),
])
def test_cold_reader_rules(paths, required, mutation):
    for path in paths:
        text = _flat(_read(path))
        _check_required_rule(text, required, path)
        with pytest.raises(AssertionError):
            mutated = re.sub(re.escape(required), lambda _: mutation, text, flags=re.I)
            _check_required_rule(mutated, required, path)


def _check_session_attestation(text):
    assert not re.search(r"missing session .*?never lets? a builder close its own review", _flat(text), re.I)


@pytest.mark.parametrize("path", [LIFECYCLE, "template/tools/_lib.py"])
def test_session_docs_do_not_claim_to_verify_identity(path):
    text = _read(path)
    _check_session_attestation(text)
    with pytest.raises(AssertionError):
        _check_session_attestation(text + "\nMissing session fields never let a builder close its own review.")


def _orchestrator_never_list(charter):
    rendered = charter.replace("{{ merge_policy }}", "agent")
    return yaml.safe_load(rendered.split("---", 2)[1])["never"]


def _check_orchestrator_finding_limits(charter):
    never = _orchestrator_never_list(charter)
    assert never[-3:] == [
        "downgrade a reviewer's finding",
        f"accept a major ({MAJOR_AUTHORITY})",
        "clear a merge on a disputed severity",
    ]
    assert not any(re.search(r"\b(classify|split)\b", entry) for entry in never)


def test_dispatch_limits_do_not_enter_the_orchestrator_never_list():
    charter = _read(ORCHESTRATOR)
    _check_orchestrator_finding_limits(charter)
    original = "downgrade a reviewer's finding"
    with pytest.raises(AssertionError):
        _check_orchestrator_finding_limits(charter.replace(original, f"classify findings, split, {original}", 1))


def _check_exact_tier_bound(tiers, tier, limit):
    row = next(line for line in tiers.splitlines() if line.startswith(f"| {tier} |"))
    assert row.startswith(f"| {tier} | At most {limit} changed lines,")


@pytest.mark.parametrize(("tier", "constant"), [(0, "TIER_ONE_LINES"), (1, "TIER_TWO_LINES")])
def test_review_tier_reference_uses_exact_bounds(tier, constant):
    tool = _read("template/tools/review_tier.py")
    limit = re.search(rf"^{constant} = (\d+)\b", tool, re.M)[1]
    tiers = _read(TIERS)
    _check_exact_tier_bound(tiers, tier, limit)
    with pytest.raises(AssertionError):
        _check_exact_tier_bound(tiers.replace(f"At most {limit} changed lines", f"About {limit} changed lines or fewer"), tier, limit)
