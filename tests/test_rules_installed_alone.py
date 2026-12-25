"""Each skill that judges or merges, installed alone, still reaches the pages of the merge gate."""

import json
import re
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / "template/agents"
SKILLS = AGENTS / "skills"
GATE = ("faults.md", "finish-review.md", "merge.md", "review-tiers.md", "take-back-a-merge.md")
CARRIERS = ("advisor-associate", "advisor-partner", "case-breakdown", "grant-authority", "merge-work",
            "orchestrate-work", "review-security", "review-work")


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
def test_a_skill_installed_alone_reaches_the_gate_pages(tmp_path, skill):
    texts = reached(alone(tmp_path, skill))
    missing = [name for name in GATE if f"references/components/{name}" not in texts]
    assert not missing, f"{skill} installed alone does not reach: {missing}"


@pytest.mark.parametrize("name", GATE)
def test_every_skill_that_judges_or_merges_work_carries_the_gate_page(name):
    manifest = json.loads((AGENTS / "components/manifest.json").read_text(encoding="utf-8"))
    assert sorted(manifest[name]) == sorted(CARRIERS)
