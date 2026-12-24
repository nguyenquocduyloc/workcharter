"""Extreme adds an explicit execution blueprint and a pre-Confirm stress test."""
from pathlib import Path

import pytest

from test_advisor_hardcore import REFERENCES, SKILL_DIR, check_contract, read

EXTREME = REFERENCES / "extreme.md"


def test_extreme_keeps_hardcore_and_limits_execution_preparation_to_delivery():
    check_contract(EXTREME)
    check_contract(REFERENCES / "modes.md")
    assert "[hardcore gates](hardcore.md)" in read(EXTREME)
    assert "Advise and Explain keep the discussion on the objective and methods without preparing execution." in read(EXTREME)
    assert "Before understanding Confirm" in read(EXTREME)


@pytest.mark.parametrize(("rule", "reversal"), [
    ("Keep all [hardcore gates](hardcore.md)", "Use only the extreme rules"),
    ("co-decide the stages, dependencies, milestones, review gates and who or which model runs each stage", "choose a work order yourself"),
    ("Explain the candidate ways to organize the work before asking for choices.", "Ask without explaining alternatives."),
    ("Co-design and confirmation confer no new spending, access or account authority.", "Co-design grants authority."),
    ("Every method choice stays the user's at Method Confirm", "The advisor may take every method choice at Method Confirm"),
    ("Before understanding Confirm, run a separate adversarial stress test", "After delivery, optionally run a stress test"),
    ("Otherwise perform the adversarial pass yourself.", "Otherwise skip the test."),
    ("settle blocking cases before Confirm", "settle blockers after delivery"),
    ("repeat the affected checks", "reuse the earlier result"),
])
def test_extreme_blueprint_and_stress_test_mutations(rule, reversal):
    text = read(EXTREME)
    check_contract(EXTREME)
    assert rule in text
    for changed in (text.replace(rule, "", 1), text.replace(rule, reversal, 1)):
        with pytest.raises(AssertionError):
            check_contract(EXTREME, changed)


def test_extreme_has_an_explicit_intensity_and_records_its_evidence():
    check_contract(SKILL_DIR / "SKILL.md")
    plan = SKILL_DIR / "assets/plan.md"
    check_contract(plan)
    assert "Only the user picks **hardcore** or **extreme**" in read(SKILL_DIR / "SKILL.md")
    assert "At extreme add the blueprint and adversarial stress-test result." in read(plan)
