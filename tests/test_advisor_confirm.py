"""Pin the advisor's Confirm controls and the ADR 0052 restatement."""

import re

import pytest

from test_advisor_method import ADR_INDEX, MODES, PLAN, ROOT, confirm_section, read

ADR = ROOT / "docs/decisions/0052-advisor-method.md"
SUPERSEDED = ROOT / "docs/decisions/superseded/0046-advisor-method.md"


@pytest.mark.parametrize(
    ("source", "rule"),
    [
        ("confirm", "ask the parallelism level for independent work, including whether to run parallel per-lens reviews."),
        ("confirm", "Follow the project's parallel-work rules when proposing concurrent work ([parallel-work](../../../protocols/parallel-work.md))."),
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
