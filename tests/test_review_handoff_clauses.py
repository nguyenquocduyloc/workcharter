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
    clause = (
        "Before merging changes to authority-bearing rule text reviewed at Tier 2 with reduced assurance, "
        "obtain the owner's confirmation for the exact reviewed head."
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
