"""Finishing a review and merging each have one file in orchestrate-work, and every old place points to it."""
import re
from pathlib import Path

import pytest

from _text_oracles import flat

SKILL = Path(__file__).resolve().parents[1] / "template/agents/skills/orchestrate-work"
CORE, TIERS, STRENGTH = "SKILL.md", "references/review-tiers.md", "references/reviewer-strength.md"
FINISH, MERGE = "references/finish-review.md", "references/merge.md"
LAND, STATUS = "Land the record, then post the status", "The status"
VERDICT, CLOSED = "Post a verdict", "Authority fails closed"
CONFIRM, MERGING, REVERT = "Owner confirmation", "Merge the pull request", "Revert a broken merge"

READERS = {
    FINISH: ("The reviewer, or the builder at Tier 0, reads this to finish a review that has a work item, or a merge policy "
             "on GitHub, and its target check already before the diff. Whoever merges reads that check here too. The "
             "orchestrator lands and posts nothing by it. It reads the target check after a stop, \"The status\" before "
             "it states an invoker's consent and after a push to a branch that has a status, and "
             "\"Post a verdict\" when it holds a grant and a verdict is `blocking`."),
    MERGE: "Whoever merges under this skill, or holds the grant for it, reads this before any merge, and when a merge broke the default branch.",
}
SECTIONS = {FINISH: [LAND, STATUS, VERDICT], MERGE: [CLOSED, CONFIRM, MERGING, REVERT]}
# What binds only the orchestrator. It stays in review-tiers.md, and only there.
ORCHESTRATOR_RULE = "You never post it for a reviewer."
# The dispatching session needs this from step 6 on, long before it opens merge.md.
IRREVERSIBLE = "Never do an irreversible action yourself:"
GRANT_RULE = "Without `grant-authority`, every exception that depends on it is off."
# Whoever posts the status reads both here. The orchestrator gets a pointer to each.
ELIGIBLE = "The dispatching session states it only for an eligible pull request."
STALE = ("A push to the branch makes the status stale. Recompute the tier on the new diff, have the delta re-reviewed "
         "and have the status posted again on the new head.")
CONSENT_POINTER = ("- For the invoker's consent of a `grant-authority` run to the pass-status write, and for which pull "
                   "requests you may state it, see the first bullet of [The status](finish-review.md#the-status).")
STALE_POINTER = ("- For what a push to the branch does to the status, see the last bullet of "
                 "[The status](finish-review.md#the-status).")
STATUS_POINTER = "This section is now in [Finish a review](finish-review.md#the-status)."
# The old places, with all that each keeps. The first also sends its readers on before the diff and after a stop.
BEFORE_THE_DIFF = "Read what to record, and the target check, there before you read the diff, at any tier."
AFTER_A_STOP = "When that check stops a review or a merge, what the dispatcher and the builder do next is there too."
TRUSTED_COPY = "Read that file from the same source as step 3 of [the skill](../SKILL.md) says; hold if it is missing."
OLD_HEADINGS = {
    LAND: ("This section is now in [Finish a review](finish-review.md#land-the-record-then-post-the-status).\n\n"
           f"{BEFORE_THE_DIFF} {AFTER_A_STOP} {TRUSTED_COPY}"),
    STATUS: f"""{STATUS_POINTER}

For the orchestrator, about the `agent-review` status:

- {ORCHESTRATOR_RULE}
{CONSENT_POINTER}
{STALE_POINTER}""",
}
STRENGTH_POINTER = "This section is now in [Reviewer strength](reviewer-strength.md)."
CONFIRM_POINTER = "The owner's confirmation before a merge is in [Merge](merge.md#owner-confirmation)."
STEPS = {
    "8": "8. **Merge** as `references/merge.md` says, read as step 3 says. Without that file, merge nothing and hand back. "
         "Where your place file says that nothing is merged, hand back.",
    "9": "9. **If a merge breaks the default branch,** revert it as `references/merge.md` says, read as step 3 says.",
}
# Named rules, so that one deleted or taken out of its section is missed as well.
RULES = (
    (FINISH, LAND, "if it cannot be read, post nothing, merge nothing and hand back the verdict and head."),
    (FINISH, LAND, "Never record a higher one."),
    (FINISH, LAND, "Before reading the diff at any tier, record the target branch, remote tip and head"),
    (FINISH, LAND, "**Target check.** Verify the branch name against any brief."),
    (FINISH, LAND, "If the live target name differs from the record,"),
    (FINISH, LAND, "On a stop, push nothing."),
    (FINISH, LAND, "the [content-risk check](review-tiers.md#tiers)"),
    (FINISH, LAND, "**Initial tier check, with or without a tracker.**"),
    (FINISH, LAND, "**Final tier check.**"),
    (FINISH, LAND, "**Whole-range check.**"),
    (FINISH, LAND, "never force-push."),
    (FINISH, LAND, "Push nothing after the status."),
    (FINISH, STATUS, "Only the one who did the review posts it, and names its own provider and model."),
    (FINISH, STATUS, "The consent is used up by its first `success` write:"),
    (TIERS, STATUS, ORCHESTRATOR_RULE),
    (FINISH, STATUS, 'reviewed_files.py" manifest --base'),
    (FINISH, STATUS, 'reviewed_files.py" reconcile --repo'),
    (MERGE, CONFIRM, "Until the owner confirms, stop before invoking the guard or merging by another route."),
    (MERGE, CONFIRM, "Any head change invalidates this confirmation."),
    (MERGE, MERGING, "Immediately before any merge in step 8 of [the skill](../SKILL.md), even through a guard alone,"),
    (MERGE, MERGING, "read from the same source as step 3 of the skill says; hold if it is missing."),
    (MERGE, MERGING, "Hold if unverified."),
    (MERGE, MERGING, "If no policy can be read there, post no status, merge nothing and hand back the verdict and head."),
    (MERGE, MERGING, "Never bypass branch protection, force-push or approve."),
    (MERGE, MERGING, "If a permission system blocks the merge, stop and report."),
    (MERGE, MERGING, "The guard replaces none of the review checks of `merge-work`: where that skill is available, "
                     "complete its step 2 before either route, under both policies."),
    (MERGE, CLOSED, "A route that cannot run where you work is not available. Never merge by hand instead."),
    (FINISH, VERDICT, "it writes nothing and reports the finding to the grant holder,"),
    (MERGE, REVERT, "`git revert -m 1 <merge-sha>` on a new branch"),
)
# The other files a sentence stands in on purpose: reviewer-strength.md says the first of the user's reviewer choice,
# and each way to land dependent pull requests carries the new-head rule.
DEPENDENT = ["references/components/dependent-prs-chain.md", "references/components/dependent-prs-stack.md"]
ALSO_IN = {
    "Keep the verbatim words private.": [STRENGTH],
    "If HEAD is unchanged, make an empty commit or stop.": DEPENDENT,
    "Push the new head for fresh CI and review.": DEPENDENT,
}


def folder():
    return {path.relative_to(SKILL).as_posix(): path.read_text(encoding="utf-8") for path in SKILL.rglob("*.md")}


def sections(text):
    return {part.split("\n", 1)[0]: part.partition("\n")[2].strip() for part in ("\n" + text).split("\n## ")[1:]}


def sentences(text):
    found = (sentence for line in text.splitlines() if not line.startswith("#")
             for sentence in re.split(r"(?<=[.!?:])\s+", flat(line)))
    return {sentence for sentence in found if len(sentence.split()) >= 5}


def problems(files):
    found = [f"missing file: {name}" for name in SECTIONS if name not in files]
    for name in SECTIONS.keys() & files.keys():
        parts = sections(files[name])
        if list(parts) != SECTIONS[name] or not all(parts.values()):
            found.append(f"wrong sections: {name}")
        if files[name].split("\n\n")[1] != READERS[name]:
            found.append(f"does not say who reads it: {name}")
        for sentence in sentences(files[name]):
            places = [other for other, text in files.items() for _ in range(flat(text).count(sentence))]
            if sorted(places) != sorted([name, *ALSO_IN.get(sentence, [])]):
                found.append(f"stands in more than one place: {sentence}")
    for name, heading, rule in RULES:
        if rule not in flat(sections(files.get(name, "")).get(heading, "")):
            found.append(f"rule left its section: {rule}")
    for rule in (ORCHESTRATOR_RULE, GRANT_RULE):
        if sum(flat(text).count(rule) for text in files.values()) != 1:
            found.append(f"orchestrator rule does not stand in exactly one place: {rule}")
    if [line.endswith(f" {GRANT_RULE}") for line in files[CORE].splitlines() if line.startswith(IRREVERSIBLE)] != [True]:
        found.append("the paragraph on irreversible actions does not end with the grant rule")
    bullets = [line for line in sections(files.get(FINISH, "")).get(STATUS, "").splitlines() if line.startswith("- ")]
    if not bullets or not bullets[0].endswith(f" {ELIGIBLE}"):
        found.append("the bullet on the invoker's consent does not end with its limit")
    if not bullets or bullets[-1] != f"- {STALE}":
        found.append("the last point of the status is not the stale rule")
    old = sections(files[TIERS])
    for heading, pointer in OLD_HEADINGS.items():
        if old.get(heading) != pointer:
            found.append(f"old heading changed: {heading}")
    if old.get("Reviewer strength") != STRENGTH_POINTER:
        found.append("old heading changed: Reviewer strength")
    if CONFIRM_POINTER not in files[STRENGTH].splitlines():
        found.append("reviewer-strength.md does not point to the owner confirmation")
    for number, line in STEPS.items():
        if [text for text in files[CORE].splitlines() if text.startswith(f"{number}. ")] != [line]:
            found.append(f"step {number} does not just point to merge.md, read as step 3 says")
    return found


def test_each_procedure_has_one_file_and_every_old_place_points_to_it():
    assert problems(folder()) == []


def drop(name, text):
    def change(files):
        assert files[name].count(text) == 1, text
        files[name] = files[name].replace(text, "")
    return change


def unsourced(number):
    """The step still points to merge.md, but no longer says to read it from a trusted source."""
    def change(files):
        line = STEPS[number]
        assert line.count(", read as step 3 says") == 1 and files[CORE].count(line) == 1, line
        files[CORE] = files[CORE].replace(line, line.replace(", read as step 3 says", ""))
    return change


def copy_back(source, rule, target):
    def change(files):
        assert flat(files[source]).count(rule) == 1, rule
        files[target] += f"\n{rule}\n"
    return change


def remove(name):
    return lambda files: files.pop(name)


@pytest.mark.parametrize(("change", "expected"), [
    (remove(MERGE), f"missing file: {MERGE}"),
    (remove(FINISH), f"missing file: {FINISH}"),
    (drop(TIERS, OLD_HEADINGS[LAND]), "old heading changed: Land"),
    (drop(TIERS, BEFORE_THE_DIFF), "old heading changed: Land"),
    (drop(TIERS, AFTER_A_STOP), "old heading changed: Land"),
    (drop(TIERS, STATUS_POINTER), "old heading changed: The status"),
    (drop(TIERS, f"## {STATUS}\n"), "old heading changed: The status"),
    (drop(TIERS, TRUSTED_COPY), "old heading changed: Land"),
    (drop(TIERS, CONSENT_POINTER), "old heading changed: The status"),
    (drop(TIERS, STALE_POINTER), "old heading changed: The status"),
    (drop(TIERS, ORCHESTRATOR_RULE), f"rule left its section: {ORCHESTRATOR_RULE}"),
    (copy_back(TIERS, ORCHESTRATOR_RULE, FINISH), "orchestrator rule does not stand in exactly one place"),
    (drop(CORE, GRANT_RULE), "the paragraph on irreversible actions"),
    (copy_back(CORE, GRANT_RULE, MERGE), "orchestrator rule does not stand in exactly one place"),
    (drop(FINISH, ELIGIBLE), "the bullet on the invoker's consent"),
    (copy_back(FINISH, ELIGIBLE, TIERS), "stands in more than one place"),
    (drop(FINISH, f"- {STALE}\n"), "the last point of the status"),
    (copy_back(FINISH, STALE, TIERS), "stands in more than one place"),
    (drop(FINISH, "(review-tiers.md#tiers)"), "rule left its section"),
    (drop(MERGE, ", read from the same source as step 3 of the skill says; hold if it is missing"), "rule left its section"),
    (drop(STRENGTH, CONFIRM_POINTER), "reviewer-strength.md does not point"),
    (drop(TIERS, STRENGTH_POINTER), "old heading changed: Reviewer strength"),
    (drop(CORE, STEPS["8"]), "step 8"),
    (drop(CORE, " Without that file, merge nothing and hand back."), "step 8"),
    (drop(CORE, STEPS["9"]), "step 9"),
    (drop(CORE, " Where your place file says that nothing is merged, hand back."), "step 8"),
    (unsourced("8"), "step 8"),
    (unsourced("9"), "step 9"),
    (drop(FINISH, f"## {STATUS}\n"), "wrong sections"),
    (drop(MERGE, f"## {CONFIRM}\n"), "wrong sections"),
    (drop(MERGE, READERS[MERGE]), "does not say who reads it"),
    (drop(MERGE, " Hold if unverified."), "rule left its section"),
    (drop(FINISH, "Push nothing after the status."), "rule left its section"),
    (copy_back(FINISH, "Never record a higher one.", TIERS), "stands in more than one place"),
    (copy_back(FINISH, "Use the commit that landed the parent.", MERGE), "stands in more than one place"),
    (copy_back(FINISH, "Push the new head for fresh CI and review.", TIERS), "stands in more than one place"),
    (copy_back(MERGE, "Any head change invalidates this confirmation.", TIERS), "stands in more than one place"),
    (copy_back(MERGE, "Never bypass branch protection, force-push or approve.", CORE), "stands in more than one place"),
    (copy_back(MERGE, "A revert is an ordinary change.", "references/briefs.md"), "stands in more than one place"),
])
def test_a_dropped_pointer_a_copied_rule_or_a_missing_file_is_found(change, expected):
    files = folder()
    change(files)
    assert any(problem.startswith(expected) for problem in problems(files)), problems(files)
