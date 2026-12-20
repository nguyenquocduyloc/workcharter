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


def test_confirmation_is_required_in_the_item_step_before_scope():
    merge = ROOT / "template/agents/skills/merge-work/SKILL.md"
    clause = (
        "Before merging changes to authority-bearing rule text reviewed at Tier 2 with reduced assurance, "
        "obtain the owner's confirmation for the exact reviewed head."
    )

    def has_confirmation(text):
        step = text.split("\n2. **Item.**", 1)[1].split("\n3. **Scope.**", 1)[0]
        return any(paragraph.lstrip().startswith(clause) for paragraph in step.split("\n\n"))

    text = merge.read_text(encoding="utf-8")
    assert has_confirmation(text)
    assert not has_confirmation(text.replace(clause, "If the owner asks: " + clause, 1))
    assert not has_confirmation(text.replace(clause, "", 1) + "\n" + clause)
