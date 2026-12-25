"""A blocked version stays blocked: no agent passes or merges it, and four cases are never prepared."""

import re
from pathlib import Path

import pytest
import yaml

from _text_oracles import assert_affirmative_match, flat, markdown_section

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / "template/agents"
SKILLS = AGENTS / "skills"
COMPONENT = AGENTS / "components/quality-levels.md"
COPIES = [COMPONENT, *sorted(AGENTS.glob("skills/*/references/components/quality-levels.md"))]
LIFTS = AGENTS / "components/what-lifts-a-block.md"
LIMIT = "accept a finding that blocks, or merge over it (only the owner may merge that version, with their own hands)"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# Every place from which an agent merges or posts, with the sentence that stops it there.
ROUTES = {
    "decision table": (COMPONENT, "Nobody posts a pass for it, and no agent merges a version that is blocked or red, whatever grant it holds."),
    "orchestrator merge": (SKILLS / "orchestrate-work/references/merge.md", "Never merge a version that is blocked or red, under any policy or grant"),
    "what lifts a block": (LIFTS, "A blocking finding is closed only by the reviewer's next verdict"),
    "merge-work": (SKILLS / "merge-work/SKILL.md", "Never merge a version that is blocked or red, under any policy or grant."),
    "grant": (SKILLS / "grant-authority/references/rules.md", "No agent accepts a block, posts a pass for it or merges a blocked or red version."),
    "reviewer": (AGENTS / "roles/reviewer/ROLE.md", "(nobody's acceptance turns a `blocking` verdict into a pass)"),
}


@pytest.mark.parametrize("route", ROUTES)
def test_no_agent_route_passes_or_merges_a_blocked_version(route):
    path, sentence = ROUTES[route]
    raw = read(path)
    assert sentence in flat(raw), route


def test_the_never_lists_name_the_limit():
    charter = read(AGENTS / "roles/orchestrator/ROLE.md.jinja").replace("{{ merge_policy }}", "agent")
    assert LIMIT in yaml.safe_load(charter.split("---", 2)[1])["never"]
    assert f"- {LIMIT};" in read(SKILLS / "orchestrate-work/SKILL.md").splitlines()


def test_no_shipped_sentence_lets_an_accepted_major_through():
    """The old way: an acceptance by the human or a grant holder, carried forward to a pass and a merge."""
    old = re.compile(r"(?i)<accepted-sha>|accepted-major|holder's acceptance of that|"
                     r"names accepting a major|major is closed by a fix, by|"
                     r"no major accepted by a grant holder|through a grant that explicitly covers it")
    found = [f"{path.relative_to(ROOT)}:{number}"
             for path in sorted((ROOT / "template").rglob("*"))
             if path.is_file() and path.suffix in {".md", ".jinja", ".py"}
             for number, line in enumerate(read(path).splitlines(), 1) if old.search(line)]
    assert not found, found


@pytest.mark.parametrize("copy", COPIES, ids=lambda path: path.relative_to(AGENTS).parts[1])
def test_four_cases_are_never_prepared_whoever_asks(copy):
    rule = markdown_section(read(copy), "When the person decides over a block")
    never = [line for line in rule.splitlines() if line.startswith("Never ")]
    assert never == [
        "Never prepare or help with a version that exposes a secret, harms others, breaks the law "
        "or states something false as fact, whoever asks."]


def test_the_agent_prepares_names_the_obstacles_and_stops():
    decides = markdown_section(read(COMPONENT), "When the person decides over a block")
    assert_affirmative_match(decides, re.escape("The verdict stays `blocking`."))
    rule = read(AGENTS / "components/merge-over-a-block.md")
    assert '"Accept everything", said in advance, decides nothing about a fault found later.' in flat(rule)
    assert_affirmative_match(rule, r"A secret is replaced first; then work goes on in a new branch without that commit, "
                                   r"and nobody rewrites a shared one\.")
    assert "The four cases that [the quality levels](quality-levels.md) never allow stay out." in flat(rule)
    for sentence in (
        "without a tracker, a fault found later goes back to the person.",
        "The person decides on one named fault at a time, on a named head.",
        "On a later head the reviewer judges whether the facts are unchanged; if not, ask again.",
        "For a red check, missing evidence, security or data loss, ask first or wait until the person says so.",
        "Change no setting yourself. Then stop, and do not try again.",
        "If the default branch breaks, stop the dependent work, prepare the revert and tell the person, who merges it.",
    ):
        assert_affirmative_match(rule, re.escape(sentence))
    for skill in ("merge-work", "orchestrate-work"):
        assert read(SKILLS / skill / "references/components/merge-over-a-block.md") == rule, skill


CLOSED = ("A blocking finding is closed only by the reviewer's next verdict. A fault in the files needs changed files: "
          "a fix that removes it, or the new version that")
LATER = "all that blocked was missing outside the files"


@pytest.mark.parametrize("copy", COPIES, ids=lambda path: path.relative_to(AGENTS).parts[1])
def test_a_smaller_promise_is_a_new_version_and_the_blocked_one_stays_blocked(copy):
    """Whoever chooses it, wherever the work lives: no edited text turns a blocked version into a pass."""
    text = read(copy)
    rule = markdown_section(text, "When patching stops")
    for sentence in (
        # `always`: with the person there, by default in a grant, and as a fallback confirmed before.
        "Cutting or promising less always makes a new version on a new pull request "
        "(without a forge a new branch or copy), reviewed whole, every old fault ranked again.",
        # An empty commit, a branch, a copy or a pull request carries the same files.
        "The same files are never a new version.",
        "A blocked version keeps its verdict for good, "
        "whatever promise, brief, level, setting, tier, rank or reviewer changes.",
        "2. **Promise less**, in the files too, and name the open cases.",
        "each an independent review at the required tier and gates.",
        "The count follows it into each new pull request, session and reviewer, "
        "and each part of a split goes on from it by itself.",
    ):
        assert_affirmative_match(rule, re.escape(sentence))
    # The rule covers every choice: it stands after the list and before what the lead does alone.
    assert rule.index("3. **One different method") < rule.index("Cutting or promising less") < rule.index("With nobody there")
    # An old blocker does not come back as a "new situation" that only starts a note.
    assert_affirmative_match(markdown_section(text, "What is enough"),
                             r"A fault that blocked before, or that a fix caused, is never new\.")


@pytest.mark.parametrize("copy", COPIES, ids=lambda path: path.relative_to(AGENTS).parts[1])
def test_a_verdict_changes_only_for_what_was_missing_outside_the_files_or_a_wrong_finding(copy):
    """All that blocked: with one fault left in the files, late evidence or consent lifts nothing."""
    rule = markdown_section(read(copy), "When patching stops")
    assert_affirmative_match(
        rule, r"What may change the verdict, and what a later version needs, is only in "
              r"\[What lifts a block\]\(what-lifts-a-block\.md\): read it before any verdict on work that already has a `blocking` one or needs the user's consent\.")
    beside = LIFTS if copy == COMPONENT else copy.with_name(LIFTS.name)
    assert read(beside) == read(LIFTS)
    assert_affirmative_match(read(beside), r"When all that blocked was missing outside the files, the next verdict on the same version may pass once it is there:")
    assert_affirmative_match(read(beside), r"A finding that is wrong is closed when its reviewer or an adjudication shows that and records how\.")


def test_a_late_consent_can_lift_a_block_and_accepting_a_defect_cannot():
    severity = flat(read(LIFTS))
    assert (f"When {LATER}, the next verdict on the same version may pass once it is there: evidence, a green check, "
            "a required line, or a consent to the work that a rule asks for, such as for a paid service, "
            "even when it comes late.") in severity
    # Named in time, the consent the user gave the lead counts as it always did.
    before = "Until a verdict blocks for want of it, such a consent counts when "
    assert before + "the brief or the confirmed plan names it as given." in severity
    # The builder writes the pull request text, so it is no source for a consent.
    source = severity.split(before, 1)[1].split(".", 1)[0]
    assert "pull request" not in source, source
    # After the block a lead's report proves nothing.
    assert ("After that only the user's own words count, in the reviewer's session or in a record they wrote, "
            "whatever the lead reports; “I accept this defect” is no consent to the work.") in severity
    # Late evidence or consent may lead to a pass, so the overview names what cannot.
    overview = flat(read(ROOT / "template/docs/dev/explanation/ownership-and-handoffs.md"))
    assert ("Nobody's acceptance turns a `blocking` verdict into a pass: the human may merge that version "
            "with their own hands, an agent never does.") in overview
    security = flat(read(SKILLS / "review-security/SKILL.md"))
    assert "A decision over a block changes no verdict" in security and "Their decision changes no verdict" not in security


NEW_HEAD = "make an empty commit or stop. Push the new head for fresh CI and review. An empty commit lifts no block"


@pytest.mark.parametrize("path", ["components/dependent-prs-chain.md", "components/dependent-prs-stack.md",
                                  "skills/orchestrate-work/references/finish-review.md"])
def test_an_empty_commit_lifts_no_block(path):
    assert NEW_HEAD in flat(read(AGENTS / path))


def test_the_other_places_do_not_reopen_the_same_files():
    lifts = flat(read(LIFTS))
    assert CLOSED in lifts
    assert ("The same files in a new commit, branch, copy or pull request lift nothing, "
            "and neither does an unrelated change.") in lifts
    severity = flat(markdown_section(read(SKILLS / "orchestrate-work/references/findings.md"), "Severity and verdict"))
    assert ("What closes a blocking finding, and what never does, is in [What lifts a block](components/what-lifts-a-block.md): "
            "read it before any verdict on work that already has a `blocking` one or needs the user's consent.") in severity
    assert "on a new head after a fix" not in severity
    finish = flat(read(SKILLS / "orchestrate-work/references/finish-review.md"))
    assert "(a changed head clears that success, not the finding)" in finish
    # A new target voids the review, never the block.
    assert "An empty commit lifts no block, and neither does a new target." in finish
    # The neighbours that already stood: a dispute buys no round, and a safety concern is not withdrawn.
    assert "Adjudication cannot buy another fix round." in flat(read(SKILLS / "orchestrate-work/references/fix-loop.md"))
    assert "an unresolved credible safety or data-loss concern is never retracted or downgraded" in flat(
        read(SKILLS / "orchestrate-work/assets/reviewer-brief.md"))
    default = next(line for line in read(SKILLS / "grant-authority/references/special-cases.md").splitlines()
                   if line.startswith("- When patching stops:"))
    assert "cut or promise less in changed files and new pull requests" in default


def test_a_success_status_needs_the_checks_of_the_landed_head():
    """Landing the review record makes a new head, and its checks may be red or still run."""
    finish = read(SKILLS / "orchestrate-work/references/finish-review.md")
    step = finish.split("\n7. ", 1)[1].split("\n## ", 1)[0]
    green = ("Before any `success`, under either policy, the project's required checks (never `agent-review`) are green on that same SHA: "
             # The record was pushed a moment ago: without a default that waits, no status would ever be posted.
             "wait until they have ended, at most the time your brief sets, or one hour after the push when it names none "
             "(its “report at once” is only for the first verdict). A red one ends the wait at once. "
             "With a red or unfinished one, or while a red-line finding waits for the person, post no `success`: report it and hand back the verdict and head.")
    assert green in step
    # A push during the wait would leave an earlier comparison stale, so it is made once, after the wait.
    last = ("**After any wait, right before the status or the hand-back,** check that the pull request's live head "
            "still equals the landed head (`git rev-parse HEAD`); with the tool, `reconcile` checks that and the files. "
            "Then post, if nothing above stopped you.")
    assert (step.index("run `reviewed_files.py manifest` now and `reviewed_files.py reconcile` last") < step.index(green)
            < step.index(last) < step.index("on `pass`, post success on that same SHA"))
    assert step.count("live head") == 1
    checks = next(line for line in read(SKILLS / "merge-work/SKILL.md").splitlines() if line.startswith("6. "))
    assert ("so wait until a new one has ended, at most the time the brief sets, or one hour after the push when none is named. "
            "A red check ends the wait at once. With a red or unfinished one, merge nothing, report it and hand back.") in checks
    # Before the first verdict nothing was pushed by the reviewer, so that field keeps its own default.
    assert "- Wait for required checks at most: <time; when none is named, report at once>" in read(
        SKILLS / "orchestrate-work/assets/reviewer-brief.md").splitlines()


def test_the_person_merges_the_revert_of_their_own_merge():
    words = "prepare the revert and tell the person, who merges it."
    merge = flat(markdown_section(read(SKILLS / "orchestrate-work/references/merge.md"), "Revert a broken merge"))
    assert words in flat(read(AGENTS / "components/merge-over-a-block.md"))
    assert f"After the person's own merge over a block, {words}" in merge
    # Every other merge keeps its rule.
    assert "then take the revert through steps 5 to 8 of [the skill](../SKILL.md). A revert is an ordinary change." in merge


def test_an_item_the_person_merged_over_a_block_has_a_true_end():
    lifecycle = flat(read(AGENTS / "protocols/lifecycle.md"))
    for sentence in (
        "Only after the human says that they merged it, and the merged pull request or "
        "`git merge-base --is-ancestor <head> origin/<default>` shows it, does the reviewer move the item",
        '`--evidence "merged by the human over <fault>, <head>"`',
        "The verdict in the review record stays `blocking`, and nobody posts `agent-review`.",
        "This way does not exist for a version that nobody merged: that item stays `blocked` or goes back to `doing`.",
        # Merged by hand after a red check sent it back: there is no verdict to keep, and none is made up.
        "If the version had no verdict yet (a red check had sent it back before the review), nobody invents one: "
        "the review record says that none existed.",
        "The review and the security evidence that the tier requires are then done on the merged `<head>`, "
        "still without a status, before the move to `done`; until then the item stays open.",
        "A fault that this review finds goes into a new item; it does not reopen the merged one.",
    ):
        assert sentence in lifecycle, sentence
    assert "`agents/protocols/lifecycle.md` (optional integration: lifecycle-protocol)" in read(
        AGENTS / "components/merge-over-a-block.md")


@pytest.mark.parametrize("copy", COPIES, ids=lambda path: path.relative_to(AGENTS).parts[1])
def test_a_block_moves_no_setting_and_hides_no_major(copy):
    text = read(copy)
    assert_affirmative_match(markdown_section(text, "When the person decides over a block"),
                             r"The security setting stays as it is\.")
    # Every open major, so with `allow` set also one about security or data loss.
    assert "name every open major first, in plain words, security details never in public." in flat(text)
    assert "open ordinary major" not in text
    # In Git without a forge a commit is the saved revision; nobody has to copy the folder.
    assert "a saved revision (a commit, or a copy with its SHA-256 or date)" in flat(text)


def test_only_the_person_who_decides_for_the_project_merges_over_a_block():
    """Not the person who decides about one part or one question."""
    for text in (markdown_section(read(COMPONENT), "When the person decides over a block"),
                 read(AGENTS / "components/merge-over-a-block.md"), read(SKILLS / "merge-work/SKILL.md")):
        assert "person who decides for the project" in flat(text)
        assert not re.search(r"person who decides (?!for the project)", flat(text))


@pytest.mark.parametrize("path", ["skills/orchestrate-work/assets/reviewer-brief.md", "skills/review-work/SKILL.md"])
def test_the_reviewer_names_every_open_major_first(path):
    text = flat(read(AGENTS / path)).lower()
    assert "open majors first, in plain words" in text and "ordinary majors" not in text


@pytest.mark.parametrize("path", ["agents/README.md", "CONTRIBUTING.md", "agents/roles/reviewer/ROLE.md",
                                  "agents/protocols/definition-of-done.md"])
def test_every_place_that_explains_done_knows_the_human_merge(path):
    text = flat(read(ROOT / "template" / path))
    assert re.search(r"human's own merge over a block|human merged the version over a block|merged by the human over a block", text)
    assert "protocols/lifecycle.md" in text
