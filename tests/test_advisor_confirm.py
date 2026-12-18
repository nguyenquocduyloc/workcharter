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
    fixed_lenses = "Core lenses and every triggered lens are always fixed. At Tier 2, `trust` is also fixed."
    assert fixed_lenses in confirm
    assert "Include the required security review at that tier." in confirm
    implementation = read(PLAN).split("## Implementation\n", 1)[1].split("\n## ", 1)[0]
    assert "- Lenses: <confirmed lens slugs>" in implementation
    adr = read(ADR)
    change_summary = adr.split("## What changed and why\n", 1)[1].split("\n## ", 1)[0]
    lens_rule = next(line for line in adr.splitlines() if line.startswith("- **Lens selection at Confirm.**"))
    assert f"Confirm now includes a pick-any lens choice. {fixed_lenses}" in change_summary.splitlines()
    assert lens_rule == (
        "- **Lens selection at Confirm.** Use the "
        "[lens catalog](../../template/agents/skills/case-breakdown/references/selection.md) "
        "to preselect triggered lenses by slug. The owner may add lenses and remove only untriggered suggestions. "
        f"{fixed_lenses} The advisor presents editable lens choices as pick-any and records the confirmed slugs in Implementation."
    )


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


def test_0052_points_to_current_answer_format():
    adr = read(ADR)
    summary = adr.split("## What changed and why\n", 1)[1].split("\n## ", 1)[0]
    rounds = next(line for line in adr.splitlines() if line.startswith("- **Rounds.**"))
    current_record = "[ADR 0049](0049-asking-and-authority.md)"
    assert f"The answer format follows {current_record}." in rounds
    assert f"The answer-format reference now points to {current_record}, which superseded 0036." in summary


@pytest.mark.xfail(
    not (ROOT / "docs/decisions/0051-roles.md").is_file(),
    reason="PR #133 adds ADR 0051 and defines dispatch mode in the orchestrator charter",
    raises=AssertionError,
    strict=True,
)
def test_orchestrator_charter_defines_dispatch_mode():
    charter = read(ROOT / "template/agents/roles/orchestrator/ROLE.md.jinja")
    dispatch = re.search(r"^- \*\*Dispatch mode\*\* (?P<definition>[^\n]+)$", charter, re.M)
    assert dispatch, "The orchestrator charter must define dispatch mode"
    definition = dispatch.group("definition")
    assert "`medium` model tier" in definition
    assert "dispatch from a confirmed plan, read results, and run the gates" in definition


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
    assert (
        "In Implementation, present the fix-loop limits beside quality and deadline. "
        "Ask the user to set the PR round budget. When the user leaves the budget unchanged, use the default from "
        "the Fix loop section of `agents/skills/orchestrate-work/references/briefs.md`. "
        "Show the per-thread cap from the same rule as fixed."
    ) in confirm.splitlines()
    implementation = read(PLAN).split("## Implementation\n", 1)[1].split("\n## ", 1)[0]
    assert "- PR round budget: <confirmed value or fix-loop default>" in implementation.splitlines()
    assert "- Per-thread cap: <fixed value from the fix-loop rule>" in implementation.splitlines()
    adr = read(ADR)
    assert (
        "Confirm now presents the fix-loop limits. "
        "The existing precedence leaves the per-thread cap fixed when the owner sets the PR round budget."
    ) in adr.splitlines()
    assert (
        "- **Fix-loop limits at Confirm.** In Implementation, ask the owner to set the PR round budget beside quality and deadline. "
        "Take both values from the [fix-loop rule](../../template/agents/skills/orchestrate-work/references/briefs.md#fix-loop), "
        "using its budget default when the owner leaves the budget unchanged. "
        "Of the fix-loop limits, only the PR round budget can change at Confirm. "
        "Show the per-thread cap as fixed. Record both in the advisor plan."
    ) in adr.splitlines()
