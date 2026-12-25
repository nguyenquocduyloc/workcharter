"""Each skill installed alone: copy its folder to an empty place, read only there, and find every rule on blocked versions."""

import json
import re
import shutil
from pathlib import Path

import pytest

from _text_oracles import flat

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / "template/agents"
SKILLS = AGENTS / "skills"
SHARED = ("quality-levels.md", "what-lifts-a-block.md")
CARRIERS = ("advisor-associate", "advisor-partner", "case-breakdown", "grant-authority", "merge-work",
            "orchestrate-work", "review-security", "review-work")
# A skill whose own words judge, fix, block or merge work needs the rules with it.
NEEDS = re.compile(r"(?i)`?\bblocking\b`? (?:one|finding|verdict)|patching stop|quality[- ]level|agent-review|\bblocked (?:or red )?version")
RULES = {
    "third block": "Patching stops at the third `blocking` verdict on one goal, and earlier when a cause returns "
                   "(a fixed fault's root cause blocks again) or a fix creates a new blocking finding for the second time.",
    "one count": "The count follows it into each new pull request, session and reviewer, "
                 "and each part of a split goes on from it by itself.",
    "final cap": "After any choice at most two more verdicts, each an independent review at the required tier and gates.",
    "new version": "Cutting or promising less always makes a new version on a new pull request "
                   "(without a forge a new branch or copy), reviewed whole, every old fault ranked again.",
    "no agent": "Nobody posts a pass for it, and no agent merges a version that is blocked or red, whatever grant it holds.",
    "person": "The person who decides for the project may merge it with their own hands, after deciding on each named fault.",
    "checks": "The reviewer gives no verdict while a required check (never `agent-review`) still runs, "
              "and reports without one when the brief's time is over.",
    "default": "If the level is omitted, use `",
    "changed files": "A fault in the files needs changed files: a fix that removes it, or the new version that",
    "same files": "The same files in a new commit, branch, copy or pull request lift nothing, and neither does an unrelated change.",
    # Also a version that fixes one of two faults: the lower level would now only record the other one.
    "lower level": "At a lower level too, each fault that blocked goes on blocking until it is fixed or such a new version is there, "
                   "even where the table would now only record it; a fix for another fault does not lift it.",
    "later": "When all that blocked was missing outside the files, the next verdict on the same version may pass once it is there: "
             "evidence, a green check, a required line, or a consent to the work that a rule asks for, "
             "such as for a paid service, even when it comes late.",
    "consent in time": "Until a verdict blocks for want of it, such a consent counts when the brief or the confirmed plan names it as given.",
    "consent after": "After that only the user's own words count, in the reviewer's session or in a record they wrote, "
                     "whatever the lead reports; “I accept this defect” is no consent to the work.",
}


def alone(tmp_path: Path, skill: str) -> Path:
    return Path(shutil.copytree(SKILLS / skill, tmp_path / "empty" / skill))


def reached(folder: Path) -> dict[str, str]:
    """The Markdown files that links and declared reads lead to from SKILL.md, inside the copied folder only."""
    texts, queue = {}, [folder / "SKILL.md"]
    while queue:
        path = queue.pop().resolve()
        name = path.relative_to(folder.resolve()).as_posix()
        if name in texts:
            continue
        texts[name] = text = path.read_text(encoding="utf-8")
        for base, names in ((path.parent, re.findall(r"\]\(([^)#\s]+\.md)(?:#[^)]*)?\)", text)),
                            (folder, re.findall(r"Normal-path read: `([^`]+\.md)`", text))):
            queue += [target for name in names if "://" not in name
                      for target in [(base / name).resolve()]
                      if target.is_relative_to(folder.resolve()) and target.is_file()]
    return texts


@pytest.mark.parametrize("skill", CARRIERS)
def test_a_skill_installed_alone_reaches_every_rule_on_blocked_versions(tmp_path, skill):
    texts = {name: flat(text) for name, text in reached(alone(tmp_path, skill)).items()}
    missing = [rule for rule, sentence in RULES.items() if not any(sentence in text for text in texts.values())]
    assert not missing, f"{skill} installed alone does not reach: {missing}"


@pytest.mark.parametrize("skill", CARRIERS)
def test_the_place_where_a_verdict_may_change_points_to_the_file_beside_it(tmp_path, skill):
    folder = alone(tmp_path, skill) / "references/components"
    text = flat((folder / SHARED[0]).read_text(encoding="utf-8"))
    pointer = "[What lifts a block](what-lifts-a-block.md): read it before any verdict on work that already has a `blocking` one or needs the user's consent."
    assert text.count(pointer) == 1
    # A first review of work that needs a consent meets the same rule.
    assert "Read this before any verdict on work that already has a `blocking` one or needs the user's consent." in flat(
        (folder / SHARED[1]).read_text(encoding="utf-8"))


def test_every_skill_that_judges_or_merges_work_carries_both_components():
    needing = {folder.name for folder in SKILLS.iterdir() if folder.is_dir()
               for path in folder.rglob("*.md")
               if "components" not in path.parts and NEEDS.search(path.read_text(encoding="utf-8"))}
    assert needing == set(CARRIERS)
    manifest = json.loads((AGENTS / "components/manifest.json").read_text(encoding="utf-8"))
    for name in SHARED:
        assert set(manifest[name]) == needing, name


def test_the_rules_on_lifting_a_block_have_one_home():
    """A short form elsewhere loses a part: every other file points to the component."""
    for rule in ("changed files", "same files", "lower level", "later", "consent in time", "consent after"):
        homes = [path.relative_to(AGENTS).as_posix() for path in sorted(AGENTS.rglob("*.md"))
                 if RULES[rule] in flat(path.read_text(encoding="utf-8")) and "references/components" not in path.as_posix()]
        assert homes == ["components/what-lifts-a-block.md"], rule


def test_the_grant_takes_the_projects_component_or_its_own_and_has_no_short_form(tmp_path):
    folder = alone(tmp_path, "grant-authority")
    rules = flat((folder / "references/rules.md").read_text(encoding="utf-8"))
    assert ("Follow the brief's quality level and the project's trusted quality-levels component, "
            "else [this skill's](components/quality-levels.md), including unattended column and absent-user rules.") in rules
    assert "Without it, hold" not in rules and "at the third block" not in rules
    assert "No agent accepts a block, posts a pass for it or merges a blocked or red version." in rules
    texts = reached(folder)
    assert {"references/components/" + name for name in SHARED} <= set(texts)
    assert "With nobody there, or no answer in the agreed time, the lead takes the first that keeps the goal" in flat(
        texts["references/components/quality-levels.md"])
