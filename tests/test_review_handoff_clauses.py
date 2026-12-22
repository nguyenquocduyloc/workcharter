"""Pin the operative review and handoff clauses so their removal or reversal fails."""
from pathlib import Path

import pytest

from tests.test_independence import _check_required_rule

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "tests/fixtures/review-handoff-clauses.md"


def rules():
    for section in CONTRACT.read_text(encoding="utf-8").split("\n## ")[1:]:
        path, *clauses = section.splitlines()
        for number, clause in enumerate(filter(None, clauses), 1):
            yield pytest.param(path, clause, id=f"{Path(path).parent.name}/{Path(path).name}-{number}")


def _negate(clause):
    if clause.startswith("|"):
        head, last, _ = clause.rsplit("|", 2)
        return f"{head}| The opposite applies instead of{last}|"
    if clause.startswith("never:"):
        return clause.replace("never:", "may:", 1)
    return f"Disregard this rule: {clause}"


@pytest.mark.parametrize(("path", "clause"), tuple(rules()))
def test_review_handoff_clause_survives_neither_deletion_nor_negation(path, clause):
    text = (ROOT / path).read_text(encoding="utf-8")
    assert text.count(clause) == 1, f"{path}: missing or duplicated clause {clause!r}"
    _check_required_rule(text, clause, path)
    for replacement in ("", _negate(clause)):
        mutated = text.replace(clause, replacement, 1)
        with pytest.raises(AssertionError, match="missing operative clause"):
            _check_required_rule(mutated, clause, path)


@pytest.mark.parametrize(("path", "start", "end", "prefix"), [
    ("docs/decisions/0054-merge-gate-and-governance.md",
     "- **Reviewer strength.**", "- **One tier tool.**", ""),
    ("docs/maintainers/runbook.md", "## Merge", "The orchestrator merges through the guard:",
     "Apply the content-risk raise from root rule 4 to the pinned diff. "
     "Read the review record and PR text for reduced assurance and recorded user choices. "),
    ("template/agents/skills/merge-work/SKILL.md", "2. **Item.**", "3. **Scope.**", ""),
    ("template/agents/skills/orchestrate-work/references/review-tiers.md",
     "## Reviewer strength", "## Land the record, then post the status", ""),
], ids=["adr", "runbook", "merge-work", "review-tiers"])
def test_confirmation_is_required_in_the_merge_checks(path, start, end, prefix):
    # The installable skill folder also names the actor for a project that is not a workcharter project.
    confirmation = (
        "the confirmation of the user (in a workcharter project, the owner)"
        if path.startswith("template/agents/skills/orchestrate-work/") else "the owner's confirmation"
    )
    clause = (
        "Before merging changes to authority-bearing rule text reviewed at Tier 2 with reduced assurance, "
        f"obtain {confirmation} for the exact reviewed head."
    )

    def has_confirmation(text):
        section, _ = text.split("\n" + start, 1)[1].split("\n" + end, 1)
        return any(paragraph.lstrip().startswith(prefix + clause) for paragraph in section.split("\n\n"))

    text = (ROOT / path).read_text(encoding="utf-8")
    assert has_confirmation(text)
    assert not has_confirmation(text.replace(clause, "Only when convenient: " + clause, 1))
    without_confirmation = text.replace(clause, "", 1)
    moved = without_confirmation.replace("\n" + end, "\n" + end + "\n\n" + prefix + clause, 1)
    assert not has_confirmation(moved)


GRANT = ROOT / "template/agents/skills/grant-authority"
MERGE = ROOT / "template/agents/skills/merge-work"


@pytest.mark.parametrize(("topic", "route", "equivalents"), [
    (
        "only the invoking holder of a confirmed, scoped grant",
        "Apply [grant-authority](../grant-authority/SKILL.md) and its "
        "[rules](../grant-authority/references/rules.md) for authority, scope, risk, evidence, "
        "recording and holds under either policy.",
        [("SKILL.md", "The invoking session alone uses the grant."),
         ("SKILL.md", "Wait for explicit in-session confirmation before executing."),
         ("references/rules.md", "Scope is one confirmed plan and repository, bounded by the invoker's authority")],
    ),
    (
        "dated paraphrase and private verbatim consent",
        "For a grant run, follow the grant references above for the paraphrase.",
        [("SKILL.md", "Retain the confirmed scope, pinned account, expiry, verbatim acceptances and one-line decisions for compaction in the same session."),
         ("SKILL.md", "Use only dated one-line English paraphrases of approvals in tracked files, commits, pull requests and issues."),
         ("references/owner-merge.md", "Record a dated one-line English approval paraphrase in the eligible PR description, including for a named PR the run did not open.")],
    ),
    (
        "specific sensitive-change approval outside the general plan consent",
        "Follow [owner-merge](../grant-authority/references/owner-merge.md) for grant-run restrictions.",
        [("references/owner-merge.md", "Changes to or deletions of existing tests or their config, tools, repository forge configuration including the .github directory, agent rules or the root agent instructions require the invoker's explicit approval of those changes in this session."),
         ("references/owner-merge.md", "New tests alone do not trigger that approval.")],
    ),
    (
        "the scope of accepted risk and the hold when it is missing",
        "During a `grant-authority` run, apply its rules for accepted risk and the merge gate.",
        [("references/rules.md", "Individually name each planned action with its risk"),
         ("references/rules.md", "Unlisted or unaccepted items stay held."),
         ("references/rules.md", "The hard rules, six-item never-list and merge gate always apply.")],
    ),
    (
        "exact-head confirmation still applies during a run",
        "For a grant containing either decision in step 2's paraphrase-only rule, record a one-line dated "
        "English paraphrase of the whole grant and keep the verbatim words private.",
        [("references/rules.md", "For Tier 2 authority-bearing changes reviewed with reduced assurance, require the owner's confirmation for that exact reviewed head."),
         ("references/rules.md", "Prior plan or reviewer consent never approves an unknown head.")],
    ),
    (
        "eligible PRs and evidence of both branch-deletion cases",
        "During a grant run, follow [grant-authority's merge gate](../grant-authority/references/rules.md#merge-gate) "
        "and, under `owner`, [owner-merge](../grant-authority/references/owner-merge.md).",
        [("references/rules.md", "Under either policy the holder merges only plan-covered, same-repository PRs authored by the invoker's own account, with evidence for the branch-deletion exception."),
         ("references/rules.md", "The only branch exception is the exact same-repository PR head, never a fork, either opened from a branch created by this run (including its delegates), or named in the confirmed plan and authored by the invoker's own account.")],
    ),
    (
        "green CI and review on the exact head, trusted guard only, otherwise hold",
        "If the PR is ineligible, the guard is absent, or that evidence is missing or unproven, hold the merge and hand the PR back to the owner.",
        [("references/rules.md", "Require the trusted guard’s configured CI gate (`ci-gate` where configured) and `agent-review` at the required tier to be green on the exact head."),
         ("references/rules.md", "Use only the trusted default-branch merge guard and a merge commit pinned to that SHA."),
         ("references/rules.md", "Hold if the guard or evidence is missing or the gate refuses.")],
    ),
    (
        "commenting on PRs opened by the run only",
        "For grant-run comments, follow [grant-authority's rules](../../grant-authority/references/rules.md#authority-and-expiry).",
        [("references/rules.md", "Public comments stay on this run's PRs."),
         ("references/rules.md", "Do not modify a PR this run did not open, including its labels and other metadata.")],
    ),
    (
        "no direct owner-policy merge",
        "For a grant run, follow [owner-merge](../../grant-authority/references/owner-merge.md) and `merge-work` step 8.",
        [("references/owner-merge.md", "Use the project's trusted owner-policy guard procedure."),
         ("references/owner-merge.md", "An ordinary grant's direct merge route is unavailable.")],
    ),
], ids=[
    "holder", "recording", "sensitive-changes", "accepted-risk", "exact-head-confirmation",
    "pr-eligibility", "merge-gate", "comments", "owner-merge-route",
])
def test_removed_grant_rules_have_a_canonical_source(topic, route, equivalents):
    merge = MERGE / ("references/github.md" if "../../grant-authority/" in route else "SKILL.md")
    text = merge.read_text(encoding="utf-8")
    _check_required_rule(text, route, topic)
    for replacement in ("", _negate(route)):
        with pytest.raises(AssertionError, match="missing operative clause"):
            _check_required_rule(text.replace(route, replacement, 1), route, topic)
    for source, clause in equivalents:
        _check_required_rule((GRANT / source).read_text(encoding="utf-8"), clause, topic)


@pytest.mark.parametrize(("start", "end", "clauses"), [
    ("3. **Scope.**", "4. **Audit.**", [
        "If it changes or deletes existing tests or their config, or touches `tools/`, `.github/`, `agents/` or `AGENTS.md`, a green check proves nothing.",
        "`owner`: require specific approval for every such change, including changes to non-rule files under `agents/`.",
        "During a grant run, require the invoker's explicit approval of that change and record it as step 1 says.",
        "Naming the PR alone does not approve the change.",
        "Without the specific approval, stop (step 7, as a grant question).",
    ]),
    ("8. **Merge**", "9. **After.**", [
        "Before invoking the guard in a grant run, verify that the run or its delegates created the branch and "
        "opened the PR, or that the invoker named the PR and the forge confirms both its author is the invoker's "
        "account and its head branch is in this repository.",
    ]),
    ("1. **Authority and floor.**", "2. **Item.**", [
        "For both an ordinary grant and a `grant-authority` run, record the grant's date and exact PR number or branch "
        "in the pull request description.",
    ]),
], ids=["specific-approval", "pre-guard-evidence", "grant-identifiers"])
def test_merge_work_preserves_its_own_requirements(start, end, clauses):
    text = (MERGE / "SKILL.md").read_text(encoding="utf-8")
    step = text.split("\n" + start, 1)[1].split("\n" + end, 1)[0]
    for clause in clauses:
        _check_required_rule(step, clause, start)
        for replacement in ("", _negate(clause)):
            with pytest.raises(AssertionError, match="missing operative clause"):
                _check_required_rule(step.replace(clause, replacement, 1), clause, start)
