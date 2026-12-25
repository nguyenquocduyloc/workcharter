"""The merge page names each condition it sets; no agent runs and no forge writes."""
from pathlib import Path

import pytest

from _text_oracles import flat

AGENTS = Path(__file__).resolve().parents[1] / "template/agents"
COPIES = sorted([AGENTS / "components/merge.md", *AGENTS.glob("skills/*/references/components/merge.md")])
# One or two bare words for each point of a section: enough to notice that a point is gone.
POINTS = {
    "What binds": ("May you?", "own work", "dispute", "checked commit", "gone around", "known fault",
                   "without a yes", "Only the user lifts"),
    "May you?": ("default branch", "`agents`", "no such line", "From a fork", "Passed on", "decides", "deploys",
                 "handed over the whole work", "checks less", "cannot tell"),
    "The user wants a known fault merged": ("whoever merges", "accepted by the user", "exactly that", "no yes covers", "does not go in", "faults you named"),
}


def test_the_merge_page_has_copies_to_check():
    assert AGENTS / "components/merge.md" in COPIES and len(COPIES) > 1


@pytest.mark.parametrize("copy", COPIES, ids=lambda path: path.relative_to(AGENTS).as_posix())
def test_the_merge_page_names_its_conditions(copy):
    text = copy.read_text(encoding="utf-8")
    for heading, words in POINTS.items():
        section = flat(text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0])
        missing = [word for word in words if word not in section]
        assert not missing, f"{heading}: {missing}"
