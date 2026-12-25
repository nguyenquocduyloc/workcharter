"""Independence without vendor, role duties (G2, L2, L4), CB-08 scenario trace, and CB-17 copier update."""
from __future__ import annotations

import re
import shutil
import sys
import tarfile
from pathlib import Path

import pytest
import yaml

from tests._text_oracles import assert_affirmative_clause, flat
from tests.test_template import TEMPLATE, assert_no_conflict_markers, copier, generate, git, py

ROOT = Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_review_eligibility_requires_role_session_strength_and_method_not_vendor():
    rows = _read(TIERS).splitlines()
    assert f"| Independent reviewer (different role from builder) in a {FRESH_SESSION}, with a model at least as strong as the builder's and at least at the `medium` floor by default | The reviewer |" in next(
        row for row in rows if row.startswith("| 1 |")
    )
    assert (
        f"| {FRESH_SESSION.capitalize()} in the reviewer role, with the security lens and mechanical evidence. "
        "Apply [reviewer strength](reviewer-strength.md) | The reviewer |"
    ) in next(row for row in rows if row.startswith("| 2 |"))

    brief = _read(REVIEWER_BRIEF).split("[ONLY AT TIER 2]", 1)[1].split("[END]", 1)[0]
    _check_required_rule(brief, REVIEWER_ELIGIBILITY, REVIEWER_BRIEF)
    _check_required_rule(brief, "Apply the security lens to this diff, whatever the item's Security review line says: "
                         "`agents/skills/review-security/SKILL.md` (optional integration: review-security) if available. "
                         "Otherwise make the pass yourself.", REVIEWER_BRIEF)
    _check_required_rule(brief, "Give mechanical evidence for every behavioral check you rely on.", REVIEWER_BRIEF)
    _check_required_rule(
        _read(REVIEWER), f"At Tier 1 and Tier 2, review in a separate reviewer role in a {FRESH_SESSION}. "
        "Tier 2 also requires the security lens and mechanical evidence.", REVIEWER,
    )
    _check_required_rule(_read(SKILL).split("## Stop and ask", 1)[1], TIER_2_STOP, SKILL)
    _check_required_rule(
        _read(AGENTS + "skills/merge-work/SKILL.md"),
        f"At Tier 2 the review uses a {FRESH_SESSION} in the reviewer role, "
        "applies the security lens (`security-review.md` for a full item), and carries mechanical evidence.", "merge-work",
    )


def test_role_duties_g2_and_l4_across_charters_and_protocols():
    builder = _read(BUILDER)
    _check_required_rule(builder, BUILDER_DOCS, BUILDER)
    _check_required_rule(
        builder,
        "One builder may carry several related pull requests sequentially or in parallel worktrees: keep each one "
        "topic, normally from the default branch, and get a separate reviewer per pull request.",
        BUILDER,
    )
    for path, clause in (
        ("template/AGENTS.md.jinja", ROOT_DOCS),
        (PARALLEL, BRANCH_DOCS),
        (PARALLEL, SEPARATE_OWNERS),
        (OWNERSHIP, "The builder writes the item-specific docs on the item branch that the parallel work protocol "
                    "authorizes and records them in `Docs to update:`."),
        (LIFECYCLE, LIFECYCLE_DOCS),
        (LIFECYCLE, "Never supply a private session ID."),
        (SKILL, "One builder may carry several related units sequentially or in parallel worktrees, "
                "each one topic, normally from the default branch, with a separate reviewer per unit."),
        (LIFECYCLE, PRE_PIN_DOCS),
        (ORCHESTRATOR, "Before pinning the review head, read `Docs to update:` and land your edits on the item branch, "
                       "including the user-visible `CHANGELOG.md` line under `[Unreleased]` and any cross-PR docs."),
        (ORCHESTRATOR, DONE_DOCS),
        (DONE, "The builder updates item-specific docs on the item branch within the ownership rules."),
        (DONE, "Before pinning the review head, the orchestrator lands any edits it owns and adds a "
               "`CHANGELOG.md` line under `[Unreleased]` for behavior changes."),
        (REVIEWER, "verify it, the docs and the changelog against the pinned review diff"),
        (REVIEWER, 'Orchestrator: verify the reviewed head, merge as the policy allows, then archive"'),
        (SKILL, "Land orchestrator-owned edits, including any changelog and docs shared by several units, before pinning the version."),
    ):
        _check_required_rule(_read(path), clause, path)
    for path, clause in AFFIRMATIVE_ROUND5_CLAUSES:
        _check_affirmative_clause(path, clause)


def test_docs_before_review_eval_uses_no_write_doc_skill():
    eval_task = _read(DOCS_BEFORE_REVIEW_EVAL)
    assert "role: builder" in eval_task
    assert "write-doc" not in eval_task
    assert_affirmative_clause(eval_task, re.escape(DOCS_BEFORE_REVIEW_GLOSSARY_CLAUSE))
    assert "skills: []" in _read(BUILDER)


def test_dispatch_mode_and_cb08_downgrade_escalation_trace():
    charter = _read(ORCHESTRATOR)
    _check_orchestrator_finding_limits(charter)
    _check_required_rule(charter, CHARTER_DISPATCH, ORCHESTRATOR)
    _check_required_rule(charter, "Escalate to your parent (or the human when there is none) " + ESCALATION, ORCHESTRATOR)
    _check_required_rule(charter, "**Orchestrate mode** (minimum `medium-high` model tier)", ORCHESTRATOR)

    assert re.search(r"orchestrator \(dispatch\).*medium", _read(MODEL_FILES[0]), re.I)
    assert re.search(r"\|\s*orchestrator \(dispatch\)[^|]*\|\s*medium\s*\|", _read(MODEL_FILES[1]), re.I)


def test_copier_update_closes_old_rule_item_in_review_cb17(tmp_path):
    """CB-17: a generated project created under the old vendor rule with a Tier 2 item in review (no session fields) closes cleanly after copier update to HEAD."""
    tpl_repo = tmp_path / "tpl_repo"
    fixture = ROOT / "tests/fixtures/pre-independence-template.tar.gz"
    with tarfile.open(fixture, "r:gz") as archive:
        archive.extractall(tpl_repo, filter="data")

    git(tpl_repo, "init", "-q")
    git(tpl_repo, "add", "-A")
    git(tpl_repo, "commit", "-qm", "v-old")
    git(tpl_repo, "tag", "v0.12.0")

    proj = generate(tmp_path / "proj", tpl_repo, "--vcs-ref", "v0.12.0", profile="full")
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

    # Under the old rule (v0.12.0), same-vendor vendor-a/model-1 cannot close Tier 2:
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

    # Use the working tree as the new template. Order the synthetic tags across
    # the real retirement migration so adapter regeneration also runs here.
    shutil.rmtree(tpl_repo / "template")
    shutil.copytree(TEMPLATE / "template", tpl_repo / "template",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy2(TEMPLATE / "copier.yml", tpl_repo / "copier.yml")
    git(tpl_repo, "add", "-A")
    git(tpl_repo, "commit", "-qm", "v-new")
    git(tpl_repo, "tag", "v0.14.0")

    upd = copier("update", "--defaults", "--trust", "-q", "--vcs-ref", "v0.14.0", cwd=proj)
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
ROLES_ADR = "docs/decisions/0071-roles.md"
PRIOR_ROLES_ADR = "docs/decisions/superseded/0051-roles.md"
GOVERNANCE_ADR = "docs/decisions/0054-merge-gate-and-governance.md"
FRESH_SESSION = "fresh session (a new session with no memory of the build)"
DEPENDENCY_RULE = (
    "Branch a dependent pull request from `main` only after the pull request it depends on has merged (no stacking)."
)
DEPENDENCY_POINTER = (
    'When a pull request depends on one that is not merged yet, choose how to go on under "Dependent pull requests" '
    "in `agents/protocols/parallel-work.md`."
)
# The first text stands in ADR 0071, which is not rewritten. ADR 0074 says how to read it.
MAJOR_AUTHORITY = "only the owner does, in their own words or through a grant that explicitly covers it"
BLOCK_LIMIT = "accept a finding that blocks, or merge over it (only the owner may merge that version, with their own hands)"
DISPATCH_LIMITS = "never classify findings and never split."
ESCALATION = "when a request hits any of these restrictions or when you encounter a surprise or disputed severity."
ADJUDICATION = "and may request blind adjudication only for a genuinely disputed finding."

PARALLEL = AGENTS + "protocols/parallel-work.md"
DONE = AGENTS + "protocols/definition-of-done.md"
OWNERSHIP = "template/docs/dev/explanation/ownership-and-handoffs.md"
REVIEWER = AGENTS + "roles/reviewer/ROLE.md"
REVIEWER_BRIEF = AGENTS + "skills/orchestrate-work/assets/reviewer-brief.md"
BUILDER_BRIEF = AGENTS + "skills/orchestrate-work/assets/builder-brief.md"
REVIEW_WORK = AGENTS + "skills/review-work/SKILL.md"
MERGE_WORK = AGENTS + "skills/merge-work/SKILL.md"
AGENTS_README = AGENTS + "README.md"
REVIEW_TEMPLATE = "template/work/_templates/review.md"
CONTRIBUTING_TEMPLATE = "template/CONTRIBUTING.md"
BRIEF_TEMPLATE = "template/work/_templates/brief.md"
FIRST_WORK_ITEM = "template/docs/dev/tutorials/first-work-item.md"
DOCS_BEFORE_REVIEW_EVAL = AGENTS + "evals/tasks/docs-before-review.md"
FIX_LOOP = AGENTS + "skills/orchestrate-work/references/fix-loop.md"
GITHUB_PLACE = AGENTS + "skills/orchestrate-work/references/places/github.md"
GIT_PLACE = AGENTS + "skills/orchestrate-work/references/places/git.md"

REVIEWER_ELIGIBILITY = f"You must run in a {FRESH_SESSION} in a different role from the builder."
TIER_2_STOP = (
    f"A Tier 2 review needs an independent reviewer in a {FRESH_SESSION}, the security lens and mechanical evidence. "
    "Stop and escalate if no reviewer meets the applicable selection rules in `references/reviewer-strength.md`."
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
PORTABLE_LIMITS = "Splitting work, classifying findings and asking for adjudication belong to Orchestrate mode only."
PORTABLE_ESCALATION = (
    "In Dispatch mode, never clear a disputed merge, whatever the dispute is about, and escalate to your parent or "
    "the user on any request outside these limits, surprise, stalled work or severity dispute."
)
# These hold in both modes, so they stand once.
PORTABLE_NEVER = f"must never: - write product code; - answer a question that is meant for the human; - mark an item done; - merge outside the project's merge policy or, where none exists, without the owner's direct word; - change an accepted ADR's decision; - document something unverified; - downgrade a reviewer's finding; - {BLOCK_LIMIT}; - clear a merge on a disputed severity."


def _check_required_rule(text, required, path):
    # Match a complete operative clause. A quoted phrase after a negation does not satisfy it.
    text = flat(text).casefold()
    required = flat(required).casefold()
    for match in re.finditer(re.escape(required), text):
        prefix = re.split(r"[.!?]\s+", text[:match.start()])[-1]
        if not re.search(
            r"\b(?:do not|don't|must not|does not|did not|need not|cannot|never|may skip|skip|ignore|disregard this rule:)\s+$",
            prefix,
        ):
            return
    raise AssertionError(f"{path}: missing operative clause {required!r}")


DOCS_BEFORE_REVIEW_GLOSSARY_CLAUSE = (
    "- For the item whose line lists a glossary row: adds the row to `docs/dev/reference/glossary.md`, "
    "regenerates the docs index if needed, leaves `CHANGELOG.md` untouched for the orchestrator, "
    "and runs `python3 tools/check.py`."
)

# 18 complete normalized paragraphs, list items, or Markdown table rows added or restored in round 5.
AFFIRMATIVE_ROUND5_CLAUSES = (
    (
        REVIEW_TEMPLATE,
        "- [ ] The builder's `Docs to update:` line holds against the diff, and the docs and changelog line it names "
        "are on the pinned review head",
    ),
    (
        CONTRIBUTING_TEMPLATE,
        "3. **Build.** The builder implements on a branch named `item/<item-id>`, in small commits, updates "
        "item-specific `docs/` files that inherit orchestrator ownership on that branch (`docs/decisions/`, "
        "`docs/security/`, and separately owned paths stay with their owners), and writes its `Docs to update:` line "
        "in the pull request description. `Docs to update: none, behavior unchanged.` needs no doc change. Before "
        "pinning the review head, the orchestrator lands any `CHANGELOG.md` line and cross-PR `docs/` edits it owns.",
    ),
    (
        CONTRIBUTING_TEMPLATE,
        "4. **Review.** A different role runs `python3 tools/check.py`, verifies each acceptance criterion, checks the "
        "`Docs to update:` line, docs, and `CHANGELOG.md` against the pinned review head diff, and writes `review.md`, "
        "then marks the item `done` with the review tier. At Tier 0 the builder's own check is the review. "
        "Use the [review tiers](agents/skills/orchestrate-work/references/review-tiers.md) for content risk and reviewer selection.",
    ),
    (
        BRIEF_TEMPLATE,
        "_The brief's expectation. The builder updates item-specific `docs/` files that inherit orchestrator ownership "
        "on the branch before `review` (`docs/decisions/`, `docs/security/`, and separately owned paths stay with "
        "their owners) and states its own `Docs to update:` line in the pull request description; before pinning the "
        "review head, the orchestrator lands `CHANGELOG.md` and any other edits it owns; the reviewer verifies the "
        "line, docs, and changelog on the pinned review head._",
    ),
    (
        PRIOR_ROLES_ADR,
        "1. **Pre-review documentation duty.** Waiting on the orchestrator for branch docs cost two extra hand-overs "
        "per pull request. The builder now writes item-specific `docs/` updates that inherit orchestrator ownership on "
        "the branch before `review` (`docs/decisions/`, `docs/security/`, and separately owned paths stay with their "
        "owners), the orchestrator lands `CHANGELOG.md` and cross-PR doc edits before pinning the review head, and the "
        "reviewer verifies `Docs to update:`, docs, and changelog on the pinned review head.",
    ),
    (
        ROLES_ADR,
        "  | `orchestrator` | Turns a request or a brief into briefed items, dispatches builders and reviewers, lands "
        "`CHANGELOG.md` and cross-PR doc edits before pinning the review head, merges as the project's merge policy "
        "allows | `work/`, `CHANGELOG.md`, `brief.md`, `plan.md`, `tasks.md`, `research.md`, and cross-PR coherence "
        "across `docs/` except `docs/decisions/` and `docs/security/` |",
    ),
    (
        ROLES_ADR,
        "  | `builder` | Implements an item exactly as briefed, updates item-specific `docs/` files that inherit "
        "orchestrator ownership on its branch before `review` (`docs/decisions/`, `docs/security/`, and separately "
        "owned paths stay with their owners), and never merges | the code folders, `tools/`, and item-specific "
        "`docs/` updates on its branch where the path inherits orchestrator ownership |",
    ),
    (
        ROLES_ADR,
        "  | `reviewer` | Verifies independently, verifies `Docs to update:`, docs, and `CHANGELOG.md` on the pinned "
        "review head, applies the security lens when the brief or the tier requires one, routes the item on | "
        "`review.md`, `security-review.md`, `docs/security/`, `agents/evals/` |",
    ),
    (
        ROLES_ADR,
        "- **Where the old roles went.** The planner and the scribe are the orchestrator (briefs, plans, tasks, "
        "`CHANGELOG.md`, cross-PR doc coherence). The architect is the advisor (decisions, harness, design). The "
        "researcher is the `research-question` skill, shared by the advisor and the orchestrator, with `research.md` as "
        "the orchestrator's item file. Security is a lens of the reviewer: the `review-security` skill and "
        "`security-review.md` ship in every project, and the `security` module keeps only `docs/security/` and "
        "`SECURITY.md`. The builder writes item-specific `docs/` updates that inherit orchestrator ownership on its "
        "branch before `review` (`docs/decisions/`, `docs/security/`, and separately owned paths stay with their "
        "owners) and declares documentation and changelog needs in `Docs to update:`. Before pinning the review head, "
        "the orchestrator lands `CHANGELOG.md` and cross-PR doc edits it owns, and the reviewer verifies that "
        "declaration, the updated docs, and the changelog on the pinned review head.",
    ),
    (
        BUILDER_BRIEF,
        "## Work item (delete this block if the project tracks no work items) Item <id> (<full or light>). Work it as "
        "your charter says. Before requesting review, write the item-specific docs your change needs under `docs/` (optional integration: project-docs) on "
        "this branch where `agents/protocols/parallel-work.md` (optional integration: parallel-work-protocol) allows "
        "(`docs/decisions/` (optional integration: decision-records), `docs/security/` (optional integration: security-docs), and other "
        "separately held paths stay with their assigned role), write the `Docs to update:` line (naming the updated "
        "docs and any needed `CHANGELOG.md` (optional integration: changelog) line, or `none, behavior unchanged.`) in the pull request description "
        "(or `## Docs to update` for a light item; for a full item without a pull request, in your final report), move directly to `review` (`python3 tools/transition.py <id> review "
        "--by builder ...` (optional integration: work-tracker)), commit the record, push it where there is a forge, and finish below. Keep each pull request to one "
        "topic, normally from the default branch.",
    ),
    (
        BUILDER_BRIEF,
        "- GitHub: push your branch, never with a force-push, and open its pull request if it has none. In its description "
        "say in plain words what changed, how it was checked and which docs changed. A contributor to another builder's "
        "pull request instead pushes its own branch or returns a patch, opens no pull request and writes to none. For an "
        "unmerged dependency, follow \"Dependent pull requests\" in `agents/protocols/parallel-work.md` (optional "
        "integration: parallel-work-protocol) or, without that file, the line on units that depend on each other in "
        "`<orchestrate-work>/references/places/github.md`.",
    ),
    (
        REVIEWER_BRIEF,
        "- Check what the criteria leave out: files the brief did not mention, unintended deletions, secrets, leftover "
        "placeholders, and the `Docs to update:` line, where the project uses one, against the diff, verifying docs and `CHANGELOG.md` (optional integration: changelog) on the "
        "pinned review head.",
    ),
    (
        OWNERSHIP,
        "The tools keep the record in the front matter of `brief.md` up to date; nobody edits it by hand. The builder "
        "writes the item-specific docs on the item branch that the parallel work protocol authorizes and records them "
        "in `Docs to update:`. Separately owned paths go to their owners. The orchestrator lands its own docs and "
        "changelog edits before the review head is pinned. The reviewer verifies the line, docs, and changelog on the "
        "pinned review head. The human owns root `AGENTS.md`. The checker catches conflicting declarations. The "
        "charters, review and diff establish who may edit a path.",
    ),
    (
        FIRST_WORK_ITEM,
        "The front matter now holds `reviewed_by: reviewer` and `review_tier: 1`. At Tier 0 (a short Markdown-only "
        "change) the builder may mark its own item `done` after its own check, with `--tier 0`. If the builder's "
        "`Docs to update:` line had listed docs, the builder would have written item-specific `docs/` updates "
        "inheriting orchestrator ownership on the branch before asking for `review` (`docs/decisions/`, "
        "`docs/security/`, and separately owned paths stay with their owners), the orchestrator would have landed any "
        "`CHANGELOG.md` line before pinning the review head, and the reviewer would have verified the line, docs, and "
        "changelog on the pinned review head.",
    ),
    (
        AGENTS_README,
        "| `doing` | Builder writes permitted item-specific docs on the branch and records `Docs to update:`. | builder |",
    ),
    (
        AGENTS_README,
        "| `review` | Orchestrator lands its edits (including `CHANGELOG.md`) before pinning the head. Reviewer verifies "
        "`Docs to update:`, docs, and changelog on the pinned head. | reviewer |",
    ),
    (
        REVIEW_WORK,
        "3. **Pass 1 — Task slice and repo-wide consistency:** Run `python3 tools/check.py` and the project's test "
        "command yourself; do not trust pasted output. Check the task slice in the orchestrator's task coverage map "
        "(when there is one), repo-wide consistency and retired-term grep across consumers, accepted ADRs, file "
        "ownership, generated files in sync, and `Docs to update:` against the diff (`agents/protocols/lifecycle.md`), "
        "with docs and `CHANGELOG.md` on the pinned review head. Run the full plan-vs-all-PRs check on the final PR or "
        "a closeout sweep.",
    ),
    (
        REVIEW_WORK,
        "- Security pass, tester and cold reader (when triggered), and `Docs to update:` were verified against the brief and "
        "diff, with docs and `CHANGELOG.md` on the pinned review head.",
    ),
    (
        MERGE_WORK,
        "2. **Item.** Under both policies, with an item: status `done`, `review_tier` recorded and not below the "
        "floor (a lower one means nobody reviewed it at the tier its diff needs: stop, step 7), `built_by` and "
        "`reviewed_by` differ (and when both `built_session` and `reviewed_session` are set, they differ) unless the "
        "tier is 0, and a full item's `review.md` (required at Tier 1 and 2) exists. At "
        "Tier 2 the review uses a fresh session (a new session with no memory of the build) in the reviewer role, "
        "applies the security lens (`security-review.md` for a full item), and carries mechanical evidence. With no item (a pull "
        "request nobody tracked), say so in the pull request description and skip the record checks: the acceptance "
        "criteria and the `Docs to update:` line come from its description, and the floor still binds, through the "
        "`agent-review` status under `agent` and, under `owner`, through a review you can name at that tier; with "
        "neither, stop (step 7). If behavior changed, the docs named in `Docs to update:` and any needed `CHANGELOG.md` "
        "line are on the reviewed head.",
    ),
)


def _check_affirmative_clause(path: str, clause: str) -> None:
    # Isolate Markdown table rows as blank-line-delimited clauses so the shared oracle checks full rows uniformly.
    raw = re.sub(r"\n(?=[ \t]*\|)", "\n\n", _read(path))
    assert_affirmative_clause(raw, re.escape(clause))


def test_standalone_dispatch_escalates_instead_of_splitting():
    skill = _read(SKILL)
    roles = skill.split("\n## Roles and modes\n", 1)[1].split("\n## ", 1)[0]
    for clause in (PORTABLE_DISPATCH, PORTABLE_LIMITS, PORTABLE_ESCALATION):
        _check_required_rule(roles, clause, SKILL)
    limits = skill.split("\n## Limits, in every place and mode\n", 1)[1].split("\n## ", 1)[0]
    _check_required_rule(limits, "The orchestrator, in Orchestrate mode and in Dispatch mode, " + PORTABLE_NEVER, SKILL)
    _check_required_rule(skill.split("\n2. ", 1)[1].split("\n3. ", 1)[0], "In Orchestrate mode, read "
                         "`references/split-work.md` only when there are more than three units,", SKILL)
    _check_required_rule(_read(FIX_LOOP), "In Dispatch mode, escalate the stalled work to your parent or the user.", FIX_LOOP)


@pytest.mark.parametrize(("probe", "path", "before", "after"), [
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, LIFECYCLE,
                 "Never supply a private session ID.", "", id="private-session-id-rule-removed"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, SKILL,
                 "with a separate reviewer per unit.", "with a reviewer shared across units.",
                 id="shared-reviewer"),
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
                 PORTABLE_LIMITS.replace("Splitting work, classifying", "Classifying"), id="portable-split-allowed"),
    pytest.param(test_standalone_dispatch_escalates_instead_of_splitting, FIX_LOOP,
                 "In Dispatch mode, escalate the stalled work to your parent or the user.",
                 "In Dispatch mode, split the stalled work.", id="fixture-split-allowed"),
    pytest.param(test_review_eligibility_requires_role_session_strength_and_method_not_vendor, TIERS,
                 "with the security lens and mechanical evidence. Apply [reviewer strength](reviewer-strength.md) |",
                 "with the security lens. Apply [reviewer strength](reviewer-strength.md) |", id="tier-table-evidence-removed"),
    pytest.param(test_review_eligibility_requires_role_session_strength_and_method_not_vendor, REVIEWER_BRIEF,
                 "Give mechanical evidence for every behavioral check you rely on.",
                 "Do not give mechanical evidence for every behavioral check you rely on.", id="reviewer-evidence-negated"),
    pytest.param(test_review_eligibility_requires_role_session_strength_and_method_not_vendor, REVIEWER_BRIEF,
                 REVIEWER_ELIGIBILITY, REVIEWER_ELIGIBILITY.replace("different role", "same role"), id="reviewer-same-role"),
    pytest.param(test_review_eligibility_requires_role_session_strength_and_method_not_vendor, SKILL,
                 TIER_2_STOP, TIER_2_STOP.replace("Stop and escalate", "Proceed"), id="skill-no-escalation"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, REVIEW_TEMPLATE,
                 "and the docs and changelog line it names are on the pinned review head",
                 "and the docs it names under `docs/` are on the branch", id="review-template-drops-changelog"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, CONTRIBUTING_TEMPLATE,
                 "updates item-specific `docs/` files that inherit orchestrator ownership on that branch (`docs/decisions/`, `docs/security/`, and separately owned paths stay with their owners)",
                 "updates any `docs/` files needed for its own change on that branch", id="contributing-drops-ownership-carveout"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, CONTRIBUTING_TEMPLATE,
                 "Before pinning the review head, the orchestrator lands any `CHANGELOG.md` line and cross-PR `docs/` edits it owns.",
                 "The orchestrator keeps `CHANGELOG.md` and cross-PR coherence across `docs/`.", id="contributing-drops-pre-pin-changelog"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, CONTRIBUTING_TEMPLATE,
                 "checks the `Docs to update:` line, docs, and `CHANGELOG.md` against the pinned review head diff",
                 "checks the `Docs to update:` line and the docs against the diff", id="contributing-review-drops-log"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, BRIEF_TEMPLATE,
                 "updates item-specific `docs/` files that inherit orchestrator ownership on the branch before `review` (`docs/decisions/`, `docs/security/`, and separately owned paths stay with their owners)",
                 "updates the docs needed for its own change on the branch before `review`", id="brief-drops-ownership-carveout"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, BRIEF_TEMPLATE,
                 "before pinning the review head, the orchestrator lands `CHANGELOG.md` and any other edits it owns; the reviewer verifies the line, docs, and changelog on the pinned review head.",
                 "the reviewer verifies both against the diff; the orchestrator keeps `CHANGELOG.md` and cross-PR coherence.", id="brief-drops-pre-pin-and-log"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, PRIOR_ROLES_ADR,
                 "writes item-specific `docs/` updates that inherit orchestrator ownership on the branch before `review` (`docs/decisions/`, `docs/security/`, and separately owned paths stay with their owners), the orchestrator lands `CHANGELOG.md` and cross-PR doc edits before pinning the review head, and the reviewer verifies `Docs to update:`, docs, and changelog on the pinned review head.",
                 "writes the `docs/` updates its own change needs on the branch before `review`, the reviewer verifies `Docs to update:` and those docs against the diff, and the orchestrator keeps `CHANGELOG.md` and cross-PR doc coherence.", id="adr-0051-summary-drops-carveout-and-pin"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, ROLES_ADR,
                 "cross-PR coherence across `docs/` except `docs/decisions/` and `docs/security/`",
                 "cross-PR coherence across `docs/` except `docs/decisions/`", id="adr-0051-table-drops-security-carveout"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, ROLES_ADR,
                 "verifies `Docs to update:`, docs, and `CHANGELOG.md` on the pinned review head",
                 "verifies `Docs to update:` and docs against the diff", id="adr-0051-table-drops-reviewer-changelog"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, ROLES_ADR,
                 "Before pinning the review head, the orchestrator lands `CHANGELOG.md` and cross-PR doc edits it owns, and the reviewer verifies that declaration, the updated docs, and the changelog on the pinned review head.",
                 "The reviewer verifies that declaration and the updated docs against the diff, and the orchestrator owns `CHANGELOG.md` and cross-PR doc coherence.", id="adr-0051-roles-went-drops-pin-and-changelog"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, BUILDER_BRIEF,
                 "where `agents/protocols/parallel-work.md` (optional integration: parallel-work-protocol) allows (`docs/decisions/` (optional integration: decision-records), `docs/security/` (optional integration: security-docs), and other separately held paths stay with their assigned role)",
                 "", id="builder-brief-drops-ownership-carveout"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, REVIEWER_BRIEF,
                 ", verifying docs and `CHANGELOG.md` (optional integration: changelog) on the pinned review head.",
                 ".", id="reviewer-brief-drops-changelog-pin"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, OWNERSHIP,
                 "The reviewer verifies the line, docs, and changelog on the pinned review head.",
                 "The reviewer checks the line and the branch diff.", id="ownership-doc-drops-changelog-pin"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, FIRST_WORK_ITEM,
                 "the builder would have written item-specific `docs/` updates inheriting orchestrator ownership on the branch before asking for `review` (`docs/decisions/`, `docs/security/`, and separately owned paths stay with their owners), the orchestrator would have landed any `CHANGELOG.md` line before pinning the review head, and the reviewer would have verified the line, docs, and changelog on the pinned review head.",
                 "the builder would have written them on the branch before asking for `review`, with the reviewer verifying them against the diff and the orchestrator keeping the changelog.", id="tutorial-drops-carveout-and-pin"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, AGENTS_README,
                 "Orchestrator lands its edits (including `CHANGELOG.md`) before pinning the head. Reviewer verifies `Docs to update:`, docs, and changelog on the pinned head.",
                 "Orchestrator lands its edits before pinning the head. Reviewer verifies `Docs to update:` and the branch.", id="agents-readme-drops-changelog-pin"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, REVIEW_WORK,
                 "against the diff (`agents/protocols/lifecycle.md`), with docs and `CHANGELOG.md` on the pinned review head.",
                 "against the diff (`agents/protocols/lifecycle.md`).", id="review-work-pass1-drops-changelog-pin"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, MERGE_WORK,
                 "the docs named in `Docs to update:` and any needed `CHANGELOG.md` line are on the reviewed head.",
                 "the docs named in `Docs to update:` are on the branch and any needed `CHANGELOG.md` line is written.", id="merge-work-drops-reviewed-head"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, ROLES_ADR,
                 "lands `CHANGELOG.md` and cross-PR doc edits before pinning the review head, merges as the project's merge policy allows",
                 "lands `CHANGELOG.md` and cross-PR doc edits after pinning the review head, merges as the project's merge policy allows",
                 id="adr-0051-table-orchestrator-after-pin"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, REVIEW_TEMPLATE,
                 "- [ ] The builder's `Docs to update:` line holds against the diff",
                 "- [ ] If requested, the builder's `Docs to update:` line holds against the diff",
                 id="review-template-conditional"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, CONTRIBUTING_TEMPLATE,
                 "checks the `Docs to update:` line, docs, and `CHANGELOG.md` against the pinned review head diff,",
                 "when asked, checks the `Docs to update:` line, docs, and `CHANGELOG.md` against the pinned review head diff,",
                 id="contributing-review-conditional"),
    pytest.param(test_role_duties_g2_and_l4_across_charters_and_protocols, MERGE_WORK,
                 "If behavior changed, the docs named in `Docs to update:` and any needed `CHANGELOG.md` line are on the reviewed head.",
                 "If behavior changed and the reviewer asks, the docs named in `Docs to update:` and any needed `CHANGELOG.md` line are on the reviewed head.",
                 id="merge-work-conditional"),
    pytest.param(test_docs_before_review_eval_uses_no_write_doc_skill, DOCS_BEFORE_REVIEW_EVAL,
                 "- For the item whose line lists a glossary row: adds the row",
                 "- If requested, for the item whose line lists a glossary row: adds the row",
                 id="eval-glossary-conditional"),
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
    pytest.param((ORCHESTRATOR,), ADJUDICATION, ".", id="orchestrate-adjudication"),
    pytest.param((ROLES_ADR,),
                 "never downgrades a reviewer's finding, never accepts a major "
                 f"({MAJOR_AUTHORITY}) and never clears a merge on a disputed severity.",
                 "never downgrades a reviewer's finding.", id="adr-all-modes"),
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
    pytest.param((TIERS,), f"in a {FRESH_SESSION}, with a model", "in a fresh context, with a model",
                 id="tier-table-fresh-session"),
    pytest.param((REVIEW,), f"Tier 1 and Tier 2 both use a {FRESH_SESSION} in the reviewer role.",
                 "Tier 1 and Tier 2 both use a fresh context in the reviewer role.", id="review-protocol-fresh-session"),
    pytest.param((GITHUB_PLACE,), 'when a pull request depends on one that is not merged yet, follow "Dependent pull requests" '
                 "in `agents/protocols/parallel-work.md` (optional integration: parallel-work-protocol).",
                 DEPENDENCY_RULE, id="skill-dependent-choice-pointer"),
    pytest.param((GITHUB_PLACE,), "Without that file, wait for the merge while other work can go on, and mark a tracked item "
                 "`blocked` on it; only when waiting would "
                 "stall the work (nobody in this run or team has other work that can go on; a builder takes that from its "
                 "brief or asks), use the [GitHub stack](../components/dependent-prs-stack.md) where the project "
                 "already uses stacks or its merge gate supports them, but never where merges must go through the shipped "
                 "`merge_guarded.py`; else the "
                 "[plain chain](../components/dependent-prs-chain.md).", DEPENDENCY_RULE,
                 id="skill-dependent-choice-alone"),
    pytest.param((GITHUB_PLACE,), "With a head on a fork, or where pull requests land by squash or rebase, always wait.",
                 "With a head on a fork, or where pull requests land by squash or rebase, use the plain chain.", id="skill-dependent-always-wait"),
    pytest.param((GIT_PLACE,), "A unit that is right only on top of another always waits:",
                 "A unit that is right only on top of another uses the plain chain:", id="git-dependent-always-wait"),
    pytest.param((GITHUB_PLACE,), "Edits that overlap the parent's, hand-maintained shared files and decision-record "
                 "restatements always wait too.", "Edits that overlap the parent's go on in the child.",
                 id="skill-overlapping-edits-wait"),
    pytest.param((BUILDER,), DEPENDENCY_POINTER, DEPENDENCY_RULE, id="dependent-choice-pointer"),
    pytest.param((ROLES_ADR,), "When waiting for a merge would stall the work, a dependent pull request uses the "
                 "GitHub stack where the project already uses stacks or its merge gate supports them, but never "
                 "where merges must go through the shipped guard; else the plain chain.", DEPENDENCY_RULE, id="adr-dependent-choice"),
    *(pytest.param((ROLES_ADR,), rule, reversal, id=name) for name, rule, reversal in (
        ("adr-different-files", "This covers work on different files only: overlapping edits, hand-maintained shared "
         "files and decision-record restatements still wait for the merge.", "This covers every kind of work."),
        ("adr-no-merge-no-done", "Until then the pull request is not merged and its item is not `done`, under either "
         "merge policy.", "Until then the pull request may be merged and its item may be `done`."),
        ("adr-one-target-one-head", "Compare the reviewed branch name and landed head with the live ones "
         "immediately before merging.", "A review covers one head, whatever the target."),
        ("adr-target-check", "For live target mismatches and branch advances, follow the "
         "[target check](../../template/agents/skills/orchestrate-work/references/review-tiers.md"
         "#land-the-record-then-post-the-status).", "Treat every advance as a retarget."),
        ("adr-rejected-parent", "The children of a rejected parent are rebuilt from the default branch, so that none "
         "of its commits stay in their history.", "The children of a rejected parent revert its commits."),
    )),
])
def test_cold_reader_rules(paths, required, mutation):
    for path in paths:
        text = flat(_read(path))
        _check_required_rule(text, required, path)
        with pytest.raises(AssertionError):
            mutated = re.sub(re.escape(required), lambda _: mutation, text, flags=re.I)
            _check_required_rule(mutated, required, path)


def _check_session_attestation(text):
    assert not re.search(r"missing session .*?never lets? a builder close its own review", flat(text), re.I)


@pytest.mark.parametrize(("path", "comparison"), [
    (LIFECYCLE, "They compare `built_session` and `reviewed_session` only when both are recorded "
                "and refuse matching session aliases."),
    ("template/tools/_lib.py", "When both records carry a session alias, the aliases must differ."),
])
def test_session_docs_require_comparison_without_claiming_to_verify_identity(path, comparison):
    text = flat(_read(path))
    _check_required_rule(text, comparison, path)
    _check_session_attestation(text)
    with pytest.raises(AssertionError):
        _check_required_rule(text.replace(comparison, ""), comparison, path)
    with pytest.raises(AssertionError):
        _check_session_attestation(text + "\nMissing session fields never let a builder close its own review.")


def _orchestrator_never_list(charter):
    rendered = charter.replace("{{ merge_policy }}", "agent")
    return yaml.safe_load(rendered.split("---", 2)[1])["never"]


def _check_orchestrator_finding_limits(charter):
    never = _orchestrator_never_list(charter)
    assert never[-3:] == [
        "downgrade a reviewer's finding",
        BLOCK_LIMIT,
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
