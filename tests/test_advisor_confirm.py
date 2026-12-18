"""Pin the advisor's Confirm controls and the ADR 0052 restatement."""

import re

import pytest

from test_advisor_method import ADR_INDEX, MODES, PLAN, ROOT, confirm_section, read

ADR = ROOT / "docs/decisions/0052-advisor-method.md"
SUPERSEDED = ROOT / "docs/decisions/superseded/0046-advisor-method.md"


def test_q_e5_confirm_lens_choices_preserve_required_lenses():
    confirm = confirm_section(read(MODES))
    assert "Use the lens catalog at `agents/skills/case-breakdown/references/selection.md` to preselect triggered lenses by slug." in confirm
    assert "Present the editable lens choices as `Decide (pick any)`." in confirm
    assert "The user may add lenses and remove untriggered suggestions." in confirm
    assert "List the core lenses and every triggered lens as fixed." in confirm
    assert "At Tier 2, keep `trust` fixed and include the required security review." in confirm
    implementation = read(PLAN).split("## Implementation\n", 1)[1].split("\n## ", 1)[0]
    assert "- Lenses: <confirmed lens slugs>" in implementation
    assert "The owner may add lenses and remove only untriggered suggestions." in read(ADR)
    assert "Core lenses, triggered lenses and `trust` at Tier 2 stay fixed." in read(ADR)


@pytest.mark.parametrize(
    ("source", "rule"),
    [
        ("confirm", "ask the parallelism level for independent work, including whether to run parallel per-lens reviews."),
        ("confirm", "Follow `agents/protocols/parallel-work.md` when proposing concurrent work if that protocol is available."),
        ("confirm", "For orchestrator model selection, a minimum of `medium` applies in the orchestrator charter's dispatch mode and a minimum of `medium-high` applies in orchestrate mode."),
        ("plan", "- Parallelism level: <confirmed level and whether per-lens reviews run in parallel>"),
    ],
    ids=["parallelism", "parallel-work", "orchestrator-floor", "record-parallelism"],
)
def test_confirm_implementation_rule(source, rule):
    section = (
        confirm_section(read(MODES))
        if source == "confirm"
        else read(PLAN).split("## Implementation\n", 1)[1].split("\n## ", 1)[0]
    )
    assert rule in section


def test_0052_restates_and_indexes_0046():
    index = read(ADR_INDEX)
    assert "| Working with the owner | [0052](0052-advisor-method.md) |" in index
    assert "| [0046](superseded/0046-advisor-method.md) | Advisor method | [0052](0052-advisor-method.md) |" in index
    assert not (ROOT / "docs/decisions/0046-advisor-method.md").exists()
    _, old_metadata, old_body = read(SUPERSEDED).split("---\n", 2)
    _, metadata, body = read(ADR).split("---\n", 2)
    assert 'status: superseded\nsuperseded_by: ["0052"]' in old_metadata
    assert 'supersedes: ["0028", "0029", "0030", "0037", "0045", "0046"]' in metadata
    assert "## What changed and why\n" in body
    assert re.findall(r"^## (.*)$", body, re.M) == re.findall(r"^## (.*)$", old_body, re.M)
    assert "Builder and reviewer case wiring follows [ADR 0047](0047-review-method.md)." in body
    assert "The orchestrator charter's dispatch mode uses a minimum of `medium`. Orchestrate mode uses `medium-high` or above." in body
    assert "Ask the parallelism level at Confirm, including whether to run parallel per-lens reviews." in body
    for unchanged in ("Outcome questions", "The advisor plan", "Second opinion", "Vendor rule"):
        pattern = rf"^- \*\*{unchanged}\.\*\* .*"
        assert re.search(pattern, body, re.M).group(0) == re.search(pattern, old_body, re.M).group(0)


def test_q_i1_confirm_asks_budget_and_shows_fixed_thread_cap():
    confirm = confirm_section(read(MODES))
    assert "Ask the user to set the PR round budget." in confirm
    assert "When the user leaves the budget unchanged, use the default from the Fix loop section of `agents/skills/orchestrate-work/references/briefs.md`." in confirm
    assert "Show the per-thread cap from the same rule as fixed." in confirm
    implementation = read(PLAN).split("## Implementation\n", 1)[1].split("\n## ", 1)[0]
    assert "- PR round budget: <confirmed value or fix-loop default>" in implementation
    assert "- Per-thread cap: <fixed value from the fix-loop rule>" in implementation
    adr = read(ADR)
    assert "Of the fix-loop limits, only the PR round budget can change at Confirm." in adr
    assert "Show the per-thread cap as fixed." in adr
