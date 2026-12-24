"""Keep the record-landing contract and its pointers in step; no forge writes or agent runs."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ORCHESTRATE = "template/agents/skills/orchestrate-work/"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def rule(text, pattern):
    assert re.search(pattern, " ".join(text.split()), re.I), pattern


def step(text, number):
    return re.search(rf"(?ms)^{number}\. (.*?)(?=^\d+\. |^## |\Z)", text)[1]


def landing():
    finish = read(ORCHESTRATE + "references/finish-review.md")
    heading = "## Land the record, then post the status\n"
    assert heading in finish, "the shared landing procedure is missing"
    return finish.split(heading, 1)[1].split("\n## The status", 1)[0]


@pytest.mark.parametrize("policy", ["agent", "owner"])
def test_rule_8_exempts_only_the_roles_own_item_branch_commits(policy):
    rules = read("template/AGENTS.md.jinja")
    rule = next(line for line in rules.splitlines() if f"8. Merge policy `{policy}`" in line)
    assert re.search(r"request or brief authorizes pushing its own same-repository branch and opening its own pull request.*own commits to that branch.*no grant", rule)
    assert re.search(r"reviewer: only.*charter.*record landing", rule)
    assert "shared-state actions" in rule and "owner's own grant" in rule
    grants = read("template/agents/protocols/escalation.md").split("## Grants and delegation", 1)[1]
    for pattern in (r"Named work includes its same-repository branch, PR and permitted records",
                    r"Other shared writes need explicit scoped owner consent",
                    r"Never push to the default branch or post forge approvals"):
        assert re.search(pattern, " ".join(grants.split())), pattern


def test_the_charter_owns_the_reviewers_write_limit_and_the_brief_points_to_it():
    charter = read("template/agents/roles/reviewer/ROLE.md")
    never = next(line for line in charter.splitlines() if line.startswith("never:"))
    for limit in (r"push.*outside.*landing procedure.*record list", r"approve.*forge",
                  r"\bmerge\b", r"comment.*pull request"):
        rule(never, limit)
    brief = read(ORCHESTRATE + "assets/reviewer-brief.md")
    rule(brief.split("## What to review", 1)[0], r"charter.*`agents/roles/reviewer/ROLE.md`.*write limits, `never`, hold besides the limits below")
    # Without a charter the brief states the same limits itself.
    limits = brief.split("## Limits", 1)[1].split("\n## ", 1)[0]
    for limit in (r"push code or any file outside the landing procedure's record list", r"approve on the forge",
                  r"\bmerge\b", r"comment on the pull request"):
        rule(limits, limit)
    assert "must not push" not in brief
    rule(landing().split("\n1. ", 1)[0], r"write limits.*`agents/roles/reviewer/ROLE.md`.*`never`")


def test_every_finish_route_points_to_one_landing_procedure():
    routes = [
        "template/agents/roles/builder/ROLE.md", "template/agents/roles/reviewer/ROLE.md",
        "template/agents/skills/review-work/SKILL.md",
        ORCHESTRATE + "assets/tier-0-finish.md", ORCHESTRATE + "assets/reviewer-brief.md",
    ]
    # The lead hands out the brief and the message that name the procedure, and never performs it.
    requests = read(ORCHESTRATE + "references/request-review.md")
    assert "`assets/reviewer-brief.md`" in requests
    assert "`assets/tier-0-finish.md`" in read(ORCHESTRATE + "references/tier-0.md")
    rule(requests, r"The reviewer reads the finishing procedure from its brief\. You never perform it")
    for path in routes:
        assert "Land the record, then post the status" in read(path), path
        assert "gh api repos/<owner>/<repo>/statuses/" not in read(path), path
    procedure = landing()
    intro = procedure.split("\n1. ", 1)[0]
    for pattern in (r"item's move.*once", r"(?:without|with no|no) work items.*initial tier check.*step 2",
                    r"skip only steps 3 to 6", r"Never record.*higher", r"push nothing.*post nothing",
                    r"under `owner` only.*session.*owner's own grant", r"otherwise.*verdict without a status"):
        rule(intro, pattern)
    assert procedure.index("Initial tier check") < procedure.index(step(procedure, 3))
    assert procedure.index("Final tier check") < procedure.index(step(procedure, 6))
    rule(step(procedure, 3), r"Commit.*review notes only")
    rule(step(procedure, 6), r"push only.*linear extension")
    rule(step(procedure, 7), r"Under `owner`.*post only.*owner's own grant.*that write")


def test_landing_checks_every_commit_since_the_reviewed_head():
    procedure = landing()
    rule(step(procedure, 1), r"Use `<reviewed-sha>` as `<record-base-sha>`")
    for check in ("git merge-base --is-ancestor <record-base-sha> HEAD",
                  "git rev-list --merges <record-base-sha>..HEAD",
                  "git log --no-renames --name-only --format= <record-base-sha>..HEAD",
                  "git show --no-renames <sha>"):
        assert check in procedure
    whole_range = step(procedure, 6)
    rule(whole_range, r"every intervening commit.*not only.*net diff")
    rule(whole_range, r"only the tool-written fields")
    rule(whole_range, r"light item.*only those fields and `## Review`")
    rule(whole_range, r"criteria.*`do_not`.*builder identity.*every other field or section.*unchanged")


def test_the_manifest_and_status_use_the_landed_head_in_that_order():
    procedure = landing()
    push = step(procedure, 6)
    landed = step(procedure, 7)
    rule(push, r"push only.*linear extension")
    rule(landed, r"landed head.*`reviewed_files.py manifest`.*`reviewed_files.py reconcile`")
    rule(landed, r"post success.*same SHA")
    assert procedure.index(push) < procedure.index(landed)
    assert landed.index("reviewed_files.py manifest") < landed.index("reviewed_files.py reconcile") < landed.index("post success")
    finish = read(ORCHESTRATE + "references/finish-review.md")
    status = finish.split("## The status", 1)[1]
    rule(status.split("\n```", 1)[0], r"`agent-review`.*exact landed head.*under `owner` only.*owner's own grant.*that write")
    rule(status, r"diff.*base.*landed head.*including.*record files")
    commands = re.findall(r"```bash\n(.*?)\n```", status, re.S)
    assert commands == [
        'python3 -I -B "$tmp/tools/reviewed_files.py" manifest --base "$BASE" --head "$HEAD" --pr "$N"',
        'python3 -I -B "$tmp/tools/reviewed_files.py" reconcile --repo "$REPO" --pr "$N" --head "$HEAD" --manifest "$MANIFEST"',
    ]
    github = read("template/agents/skills/merge-work/references/github.md")
    gate = github.split("## The gate under policy `agent`", 1)[1].split("\n## ", 1)[0]
    rule(gate, r"`head`.*landed head.*reviewer cleared")
    rule(gate, r"manifest.*after landing.*including.*record files")


def test_tier_zero_lands_only_after_self_checking_the_prepared_head(tmp_path):
    import json

    from tests.test_template import generate, git, py

    briefs = read(ORCHESTRATE + "references/tier-0.md")
    builder = read(ORCHESTRATE + "assets/tier-0-finish.md")
    for clause in (
        "send its exact SHA and the target branch to the builder, with the message in `assets/tier-0-finish.md`.",
        "The message says when it confirms Tier 0 itself and when the builder needs a new confirmation from you.",
        "A confirmation includes the `done` move when there is an item.",
    ):
        assert clause in briefs
    # One order: one message is enough for the SHA the builder checked, any other SHA needs a new confirmation.
    assert "Start with a clean tree and sync to the prepared SHA." in builder
    assert ("If you handed over that same SHA, this message confirms Tier 0 for it: finish the work yourself. "
            "If you handed over another one, nothing is confirmed yet: repeat your self-check on the prepared SHA, "
            "report its evidence and tier (`<orchestrate-work>/references/review-tiers.md`), and finish only after a new "
            "message from me confirms Tier 0 for that exact SHA.") in builder
    assert "once Tier 0 is confirmed for the prepared SHA, use" in builder
    assert "At Tier 0, pin the prepared SHA the orchestrator confirmed" in step(landing(), 1)
    assert "Use `<reviewed-sha>` as `<record-base-sha>`, including at Tier 0." in step(landing(), 1)
    assert "At Tier 0, start at the prepared `<reviewed-sha>` you self-checked." in step(landing(), 6)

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
        assert result["tier"] == 0

    def paths_since(start):
        return set(git(project, "log", "--no-renames", "--name-only", "--format=", f"{start}..{landed}").split())

    assert "CHANGELOG.md" in paths_since(handover)
    assert paths_since(prepared) == {f"work/items/{item}.md", "work/ACTIVE.md"}
