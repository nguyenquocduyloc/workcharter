"""The `case-breakdown` skill, its selection/case references, and advisor-only wiring.

Reads the template directly; generates nothing. Modelled on `tests/test_second_opinion.py`
and pins the CB-01..CB-11 case table rules so negating or removing any rule fails.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = "template/agents/skills/case-breakdown/"
SKILL_DIR = ROOT / SKILL
REFS = SKILL_DIR / "references"
SELECTION = SKILL + "references/selection.md"
CASES = SKILL + "references/cases.md"
PACKS = (
    "pack-rules.md",
    "pack-trust.md",
    "pack-evidence.md",
    "pack-use.md",
    "pack-operations.md",
)
STATUS_TOKENS = ("ask-owner", "coverage gap", "planned", "covered", "excluded")
TOOL_TOKENS = (
    "anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
    "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini",
)
REMOVED_ROLE_NAMES = re.compile(
    r"\b(?:planners?|scribes?|researchers?|architects?)\b|security role|roles/security", re.I
)

_NUM = (
    r"(?:\d+(?:\s*[-–—]\s*\d+|\s+to\s+\d+)?"
    r"|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve"
    r"|a\s+couple(?:\s+of)?|a\s+few|several|half\s+a\s+dozen)"
)
_NUM_EXPR = rf"{_NUM}(?:\s+or\s+{_NUM})?"
_PACK_MOD = r"(?:(?:triggered|selected|applicable|relevant|active|extra|additional|total|core)\s+)*"
PACK_CAP_RE = re.compile(
    "|".join((
        rf"\b(?:at\s+most|no\s+more\s+than|not\s+more\s+than|up\s+to|fewer\s+than|less\s+than|under|only|just|max(?:imum)?(?:\s+of)?)\s+{_NUM_EXPR}\s+{_PACK_MOD}packs?\b",
        rf"\b(?:cap(?:ped)?|limit(?:ed)?|restrict(?:ed)?|throttl(?:e|ed))\s+(?:at|to|of)\s+{_NUM_EXPR}\s+{_PACK_MOD}packs?\b",
        rf"\b(?:start|begin)\s+with\s+(?:at\s+most\s+|up\s+to\s+|only\s+|just\s+)?{_NUM_EXPR}\s+{_PACK_MOD}packs?\b",
        rf"\b(?:pick|select|choose|load|open|keep|use|run)\s+(?:at\s+most\s+|up\s+to\s+|only\s+|just\s+)?{_NUM_EXPR}\s+{_PACK_MOD}packs?\b",
        rf"\b{_NUM_EXPR}-packs?\s+(?:cap|limit|max(?:imum)?|budget)\b",
        rf"\b{_NUM_EXPR}\s+{_PACK_MOD}packs?\s+(?:at\s+most|or\s+fewer|or\s+less|cap|limit|max(?:imum)?)\b",
        rf"\b(?:cap(?:ped)?|limit(?:ed)?|restrict(?:ed)?)\s+(?:the\s+(?:number\s+of\s+)?)?packs?\s+(?:at|to)\s+{_NUM_EXPR}\b",
        rf"\b(?:cap|limit|maximum)\s+on\s+{_PACK_MOD}packs?\s+(?:of|at|to)\s+{_NUM_EXPR}\b",
        rf"\bpack\s+(?:cap|limit|max(?:imum)?)\s*(?:of|at|:|\()\s*(?:at\s+most\s+|up\s+to\s+)?{_NUM_EXPR}\b",
    )),
    re.I,
)


def find_pack_cap(text, *, allow_selection_anti_cap=False):
    cleaned = flat(text)
    if allow_selection_anti_cap:
        cleaned = cleaned.replace("never impose a 2-pack cap", "", 1)
    m = PACK_CAP_RE.search(cleaned)
    return m.group(0) if m else None


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def flat(text):
    return " ".join(text.split())


def has(text, pattern):
    assert re.search(pattern, flat(text), re.I), pattern


def test_skill_front_matter_and_short_body():
    """CB-07: model-invocable front matter, short description, and <= 40 trimmed body lines."""
    skill_md = SKILL_DIR / "SKILL.md"
    assert skill_md.is_file()
    text = skill_md.read_text(encoding="utf-8")
    front = text.split("---", 2)[1]
    assert re.search(r"^name: case-breakdown$", front, re.M)
    desc = re.search(r"^description: (.+)$", front, re.M)
    assert desc and len(desc.group(1)) <= 240
    assert "invocation" not in front, "advisor/model-invocable skill must not restrict invocation"
    assert "metadata:" not in front, "portable skill declares no metadata"
    body = text.split("---", 2)[2]
    lines = body.strip().splitlines()
    assert 20 <= len(lines) <= 40, f"{len(lines)} body lines; stay near 30 and under the checker's 40"
    assert not re.search(r"https?://|www\.", text), "a portable skill uses no external URLs"


def test_references_are_flat_and_all_links_stay_inside_skill_folder():
    """CB-06: all references live flat in references/*.md (no subfolders), each pack ~30-50 lines."""
    assert REFS.is_dir()
    subdirs = [p for p in REFS.iterdir() if p.is_dir()]
    assert not subdirs, f"nested folders under references/ are missed by check.py: {subdirs}"
    actual_md = sorted(p.name for p in REFS.glob("*.md"))
    expected_md = sorted(["selection.md", "cases.md", *PACKS])
    assert actual_md == expected_md
    for pack in PACKS:
        line_count = len((REFS / pack).read_text(encoding="utf-8").splitlines())
        assert 25 <= line_count <= 55, f"{pack} has {line_count} lines; target ~30-50"

    links = []
    for md in sorted(SKILL_DIR.rglob("*.md")):
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", md.read_text(encoding="utf-8")):
            links.append(target)
            path = target.split("#", 1)[0]
            assert path and not re.match(r"^(?:https?:|mailto:)", path, re.I), target
            resolved = (md.parent / path).resolve()
            assert resolved.is_relative_to(SKILL_DIR.resolve()) and resolved.exists(), target
    assert "references/selection.md" in links and "references/cases.md" in links
    for pack in PACKS:
        assert pack in links


def test_selection_sweeps_every_pack_with_no_cap_and_self_sufficient_triggers():
    """CB-01: self-sufficient trigger index, sweep every pack, no cap, never skip for budget."""
    text = read(SELECTION)
    has(text, r"Read this file alone to decide which packs apply.*Never open a pack file just to learn whether it applies")
    has(text, r"Every pass sweeps every pack's observable trigger.*never by project label")
    has(text, r"There is no cap on packs.*never impose a 2-pack cap.*applicable pack is never skipped for budget")
    for path in sorted(SKILL_DIR.rglob("*.md")):
        cap = find_pack_cap(
            path.read_text(encoding="utf-8"),
            allow_selection_anti_cap=(path == ROOT / SELECTION),
        )
        assert cap is None, f"{path.name} imposes a pack cap: {cap!r}"

    for core in ("`fidelity`", "`outcome`", "`people`", "`assumptions`", "`consistency`"):
        assert core in text, core
    has(text, r"`assumptions` vs `evidence`")
    has(text, r"`people` vs `trust`")
    for pack in PACKS:
        assert f"({pack})" in text, pack
    has(text, r"`selected \(<CB-xx>, \.\.\.\)`.*`examined, no material case`.*`not applicable")
    has(text, r"one cross-pack interaction check on the most consequential outcome")
    has(text, r"\*\*Split\*\* is an exit gate.*not a row area")


def test_status_vocabulary_and_blocking_rules_live_only_in_cases():
    """CB-02: one authoritative definition of statuses in cases.md; other skill files link to it."""
    cases = read(CASES)
    for token in STATUS_TOKENS:
        assert f"- `{token}`:" in cases, f"{token} must be defined in cases.md"
    assert "Advisor-decided" in cases

    others = [SKILL_DIR / "SKILL.md", REFS / "selection.md", *(REFS / p for p in PACKS)]
    for path in others:
        content = path.read_text(encoding="utf-8")
        assert "cases.md" in content, f"{path.name} must link to cases.md"
        for token in STATUS_TOKENS:
            assert f"`{token}`" not in content, f"{path.name} must not redefine or cite status token `{token}`"
        assert not re.search(r"blocks Confirm|must be planned before the work is handed off", content, re.I), (
            f"{path.name} must not duplicate status blocking rules from cases.md"
        )


def test_cases_contract_risk_non_code_checks_authority_freeze_split_and_measurement():
    """CB-03, CB-08, CB-09, CB-10: table contract, non-code checks, exclusion rule, freeze, split."""
    text = read(CASES)
    # Exact 8-column header and format rules
    assert "`ID | Area | Risk | Status | Case | Expected | Enforced | Check`" in text
    has(text, r"IDs are `CB-01`, `CB-02`.*never encode the area.*never reused or renumbered.*ID order")
    has(text, r"Pipes are unpadded.*8 cells per row.*Escape literal pipes")
    has(text, r"Use `—` for an absent value.*never leave a blank cell.*Do not add a tally line")
    has(text, r"`Area`: stable slug from")
    has(text, r"`Case`: the trigger")
    has(text, r"`Expected`: the observable outcome(?:, citing| and cites) its decision id\.")
    assert not re.search(r"when governed|if governed|where governed", text, re.I), (
        "Expected must cite its decision id without exception"
    )

    # Risk and linked severity definition (linked in backticks, not copied)
    has(text, r"`high`: irreversible, security, privacy or secrets, authority, money, legal, safety, or material third-party harm")
    has(text, r"`normal`: covers other material cases")
    has(text, r"Only blocker or major cases enter the table.*`agents/skills/orchestrate-work/references/briefs\.md`")
    assert "meets the letter of the spec" not in text, "link briefs.md severity instead of copying it"

    # Statuses & coverage bar
    has(text, r"`ask-owner`: an owner decision is owed; blocks Confirm")
    has(text, r"`coverage gap`:.*must be planned before the work is handed off")
    has(text, r"`covered`:.*Verify every cited rule, file and test against the source before marking a row `covered`")
    has(text, r"High-risk rows need both an enforcing rule.*and an independent check.*Normal rows need one")

    # CB-08: independent check + non-code examples
    has(text, r"`Check` is any independent verification derived from the expected behaviour, not from the implementation.*"
              r"test, recalculation, inspection, user task, pilot or reconciliation.*"
              r"what is checked and what result fails.*runnable without the row's author.*bare sign-off is not enough")
    has(text, r"Non-code plans.*policy, budget or campaign.*non-code independent checks rather than marking every high-risk row `excluded`.*"
              r"policy walkthrough.*budget recalculation or reconciliation.*user task or pilot")

    # CB-09: owner acceptance of excluded never waives a hard rule or closes a blocker
    has(text, r"An owner's acceptance of an `excluded` row never waives a hard rule and never closes a real blocker")

    # Keyed notes and swap test
    has(text, r"keyed notes below the table for every `ask-owner`, `coverage gap` and `excluded` row")
    has(text, r"swap test.*generic rows.*concrete subject, condition and result")

    # CB-10: freeze at Confirm, append-and-report only
    has(text, r"table freezes at Confirm\. Existing rows are never silently edited; new IDs are appended and reported")
    has(text, r"When briefing other agents, copy the clean table as written; the plan already keeps secrets out")

    # CB-03: row targets as signals (never quotas) and >30 split rule
    has(text, r"Row targets: 6–12 \(long\), 10–20 \(hardcore\), 15–30 \(extreme\).*signals, never quotas.*"
              r"do not pad.*do not merge distinct cases to dodge a split")
    has(text, r"More than 30 real blocker or major rows forces a split before Confirm")

    # Measurement
    for label in ("selection miss", "investigation miss", "verification miss", "outside the checklist", "changed scope"):
        assert label in text, label
    has(text, r"fix rounds, final-gate rounds, unique blocker and major findings \(also per 100 changed lines\), and the total effort")


def test_skill_files_stay_tool_neutral_and_free_of_secrets_or_personal_paths():
    """CB-04 & CB-05: no vendor/model/tool names, no removed roles, no personal paths or session ids."""
    for path in sorted(SKILL_DIR.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        lower = text.lower()
        for token in TOOL_TOKENS:
            assert token not in lower, (path.name, token)
        assert "python3 tools/" not in text, path.name
        assert not REMOVED_ROLE_NAMES.search(text), path.name
        assert not re.search(r"/Users/|/home/|[A-Za-z]:\\", text), path.name
        assert not re.search(r"\bADR[- ]?0\d{3}\b", text), path.name


def test_advisor_only_wiring_and_no_builder_duty():
    """CB-07 & CB-11: advisor lists case-breakdown; other roles do not; no builder duty anywhere."""
    def charter_skills(rel):
        text = read(rel)
        m = re.search(r"^skills:\s*\[(.*)\]$", text, re.M)
        assert m, rel
        return [s.strip() for s in m.group(1).split(",") if s.strip()]

    assert "case-breakdown" in charter_skills("template/agents/roles/advisor/ROLE.md")
    for other in (
        "template/agents/roles/builder/ROLE.md",
        "template/agents/roles/orchestrator/ROLE.md.jinja",
        "template/agents/roles/reviewer/ROLE.md",
    ):
        assert "case-breakdown" not in charter_skills(other), other

    how_to = flat(read("template/docs/dev/how-to/use-with-other-agents.md"))
    has(how_to, r"`--all` selects `advisor-partner`, `case-breakdown`, `grant`, `grant-authority`")

    for path in sorted(SKILL_DIR.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"\blight\.md\b|\blight pass\b|\bbuilder\b", text, re.I), (
            f"{path.name} must contain no builder duty (deferred)"
        )


@pytest.mark.parametrize("phrase", [
    "at most two packs",
    "no more than three packs",
    "up to two packs",
    "capped at 2 packs",
    "limit packs to two",
    "a two-pack limit",
])
def test_pack_cap_detector_rejects_worded_and_numeric_caps(phrase):
    assert find_pack_cap(f"Start the sweep with {phrase}.") is not None
