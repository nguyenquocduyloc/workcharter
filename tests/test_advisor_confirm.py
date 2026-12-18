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
        (
            "confirm",
            "In Implementation, ask the parallelism level for independent work, including whether to run parallel per-lens reviews. "
            "Follow `agents/protocols/parallel-work.md` when proposing concurrent work if that protocol is available. "
            "For orchestrator model selection, a minimum of `medium` applies in the orchestrator charter's dispatch mode and a minimum "
            "of `medium-high` applies in orchestrate mode. See `agents/roles/orchestrator/ROLE.md` for the charter.",
        ),
        ("plan", "- Parallelism level: <confirmed level and whether per-lens reviews run in parallel>"),
    ],
    ids=["parallelism-and-orchestrator-floor", "record-parallelism"],
)
def test_confirm_implementation_rule(source, rule):
    section = (
        confirm_section(read(MODES))
        if source == "confirm"
        else read(PLAN).split("## Implementation\n", 1)[1].split("\n## ", 1)[0]
    )
    assert rule in section.splitlines()


def test_confirm_resolves_authoritative_references_before_dispatch():
    before_confirm = read(MODES).split("## Phases\n", 1)[1].split("\n**Confirm.**", 1)[0]
    assert (
        "Before Confirm, resolve the Fix loop rules and the lens catalog from the project's trusted default branch or "
        "from the sibling skill directories in a trusted installation. For an installed sibling, resolve the path inside "
        "that skill, such as `orchestrate-work/references/briefs.md` or `case-breakdown/references/selection.md` next to "
        "`advisor-partner`. If either source is missing, ask the user for the authoritative reference and wait before Confirm. "
        "Use the orchestrator charter from the trusted default branch or a trusted project installation. If the charter is missing, "
        "ask the user for it before confirming an orchestrated handoff. Withhold dispatch until a trusted charter is available "
        "and defines the applicable mode."
    ) in before_confirm.splitlines()


def test_confirmed_implementation_reaches_each_brief():
    advisor = MODES.parents[1]
    orchestrate = advisor.parent / "orchestrate-work"
    implementation = read(PLAN).split("## Implementation\n", 1)[1].split("\n## ", 1)[0]
    assert "- User-added lenses: <slugs explicitly added at Confirm, or none>" in implementation.splitlines()
    spawning = read(advisor / "references/spawning.md").split("## Briefs\n", 1)[1].split("\n## ", 1)[0]
    assert (
        "Copy the confirmed PR round budget, per-thread cap, lens slugs with user additions identified, "
        "concurrency ceiling and per-lens review choice from Implementation into each brief, including the orchestrator's. "
        "Record serial execution or the maximum number of concurrent agents."
    ) in spawning.splitlines()
    for role in ("builder", "reviewer"):
        brief = read(orchestrate / f"assets/{role}-brief.md").split("## Confirmed implementation\n", 1)[1].split("\n## ", 1)[0]
        assert brief.strip().splitlines() == [
            "When the confirmed plan or parent brief carries these settings, copy them here before briefing the agent.",
            "- PR round budget: <confirmed budget in force>",
            "- Per-thread cap: <confirmed cap in force>",
            "- Lenses: <confirmed lens slugs, identifying user additions>",
            "- Parallelism: <confirmed concurrency ceiling and whether per-lens review runs in parallel>",
        ]


def test_builder_and_review_sweep_include_explicit_lens_additions():
    selection = read(MODES.parents[2] / "case-breakdown/references/selection.md")
    triggers = selection.split("## Lens trigger index\n", 1)[1].split("\n## ", 1)[0]
    assert (
        "In builder self-review and review, treat a lens the user explicitly added at Confirm and identified in "
        "the confirmed brief as triggered in addition to those found in the independent sweep."
    ) in triggers


def test_confirmed_concurrency_bounds_dispatch_and_per_lens_checks():
    skill = read(MODES.parents[2] / "orchestrate-work/SKILL.md")
    step = next(line for line in skill.splitlines() if line.startswith("2. **Plan.**"))
    assert (
        "Apply the confirmed parallelism level, when present, as an additional concurrency ceiling on dispatch. "
        "Run parallel per-lens checks only when confirmed and within that ceiling and the quota limits, with one landing "
        "reviewer responsible for the whole verdict, review record and status."
    ) in step


def test_review_method_keeps_the_original_0046_followup():
    review_method = read(ADR.with_name("0047-review-method.md"))
    assert (
        "- [ADR 0046](superseded/0046-advisor-method.md) remains untouched here and will be "
        "restated in a follow-up pull request to point to this record."
    ) in review_method.splitlines()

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
    assert "type: decision" in metadata.splitlines()
    assert "status: accepted" in metadata.splitlines()
    assert "decision_makers: human" in metadata.splitlines()
    assert re.findall(r"^## (.*)$", body, re.M) == re.findall(r"^## (.*)$", old_body, re.M)
    cases = next(line for line in body.splitlines() if line.startswith("- **Case-breakdown before Confirm.**"))
    assert "the reviewer first decides from the change which lenses apply, then compares with the recorded dispositions" in cases
    assert "a missed lens or a wrongly `covered` `high` row is a finding ranked by the existing severity scale." in cases
    assert "builders and reviewers use the catalog by path. Builder and reviewer case wiring follows [ADR 0047](0047-review-method.md)." in cases
    assert "- Capping lenses or skipping applicable lenses for budget: an unexamined applicable lens misses material cases that cause review rounds." in body.splitlines()
    assert "- Time budgets in the skill text instead of row targets: row targets serve as signals for the work." in body.splitlines()
    assert "the orchestrator slot follows the model floors in the [orchestrator charter](../../template/agents/roles/orchestrator/ROLE.md.jinja)." in body
    assert (
        "This record restates ADR 0046 whole under ADR 0031. Confirm now includes the parallelism level. "
        "The orchestrator model floor follows the charter's two modes, and ADR 0047 settled the previously deferred builder case wiring."
    ) in body.splitlines()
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
