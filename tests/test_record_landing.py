"""A light Tier 0 item goes to `done` with the shipped tools and raises no tier floor; no forge writes or agent runs."""
import json
from pathlib import Path

from tests.test_template import generate, git, py


def test_a_light_item_lands_with_no_tier_floor_after_checking_the_prepared_head(tmp_path):
    project = generate(tmp_path / "project", profile="lean")

    def run(*args):
        result = py(project, *args)
        assert result.returncode == 0, result.stderr + result.stdout
        return result.stdout.strip()

    def commit(message):
        git(project, "add", "-A")
        git(project, "commit", "-qm", message)
        return git(project, "rev-parse", "HEAD").strip()

    git(project, "init", "-q")
    item_file = Path(run("tools/new_item.py", "tier-zero", "--light", "--status", "doing"))
    item = item_file.stem
    base = commit("Seed the light item")
    run("tools/transition.py", item, "review", "--by", "builder", "--next", "verify", "--evidence", "checked")
    handover = commit("Hand over the builder check")
    with (project / "CHANGELOG.md").open("a", encoding="utf-8") as changelog:
        changelog.write("\n- Clarify the handoff.\n")
    prepared = commit("Prepare the reviewed head")
    run("tools/check.py", "--strict")
    run("tools/transition.py", item, "done", "--by", "builder", "--tier", "0", "--evidence", "rechecked prepared head")
    landed = commit("Land the record")

    for sha in (handover, prepared, landed):
        result = json.loads(run("tools/review_tier.py", "--base", base, "--head", sha, "--json"))
        assert result["tier"] is None and not result["sensitive"], result

    def paths_since(start):
        return set(git(project, "log", "--no-renames", "--name-only", "--format=", f"{start}..{landed}").split())

    assert "CHANGELOG.md" in paths_since(handover)
    assert paths_since(prepared) == {f"work/items/{item}.md", "work/ACTIVE.md"}
