"""Keep the builder's self-review before its hand-over in step with review-work; no agent runs."""
import re
from pathlib import Path

import pytest
from _text_oracles import assert_affirmative_match

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def steps(text):
    """Keep step numbers meaningful while allowing wrapped paragraphs."""
    found = re.findall(r"(?ms)^(\d+)\. (.*?)(?=^\d+\. |^## |\Z)", text)
    numbers = [number for number, _ in found]
    assert len(numbers) == len(set(numbers)), f"duplicate numbered steps: {numbers}"
    return dict(found)


def rule(text, pattern):
    assert_affirmative_match(text, pattern)


def test_the_builder_charter_self_reviews_before_handing_over():
    charter = read("template/agents/roles/builder/ROLE.md")
    step_4 = steps(charter)["4"]
    rule(step_4, r"Build in small commits with tests; run checks and tests")
    rule(step_4, r"Log decisions/dead ends in the pull request \(durable ones in `memory/`\)")
    rule(step_4, r"before step 5, self-review your diff \(no `review\.md`, no verdict\)")
    rule(step_4, r"sweep `agents/skills/case-breakdown/references/selection\.md` once for triggered lenses plus trigger-gated checks")
    rule(step_4, r"tests, fail-on-base, triggered mutation, retired-term grep, prose reread")
    rule(step_4, r"fix what you can in at most 2 self-passes\. Report per lens and hand over all remaining findings as open")
    assert charter.index(step_4) < charter.index(steps(charter)["5"])


def test_review_work_separates_builder_self_review_from_independent_review():
    skill = read("template/agents/skills/review-work/SKILL.md")
    preamble = skill.split("\n1. ", 1)[0]
    rule(preamble, r"This skill is the method; the reviewer's `ROLE\.md` holds the routing")
    rule(preamble, r"Follow both")
    rule(preamble, r"(?:must not|cannot).*role that (?:built|implemented).*stop and hand it to a fresh session")
    rule(preamble, r"builder's self-review uses triggered lenses in `case-breakdown` and its charter checks")
    rule(preamble, r"no `review\.md`, no verdict")
    rule(preamble, r"verifying `Docs to update:` and docs on the branch before handing over")
    checklist = steps(skill)
    for number, patterns in (
        ("1", (
            r"run the tester and cold-reader methods selected there and in the selection reference",
            r"Read the brief first, then the pull request description, then the diff \(light item: its single file\), deferring reading any case table and its lens disposition lines until step 5 \(a builder's self-review does not read them for this purpose\)",
            r"Read governing instructions from the default branch \(`trusted-branch-reading`\), settle the tier",
            r"sweep `agents/skills/case-breakdown/references/selection\.md` once before your passes to load only triggered and owner-added `lens-\*\.md` and triggered `method-\*\.md` files",
        )),
        ("2", (
            r"explicit security pass.*Brief's Security review section says `required`, or the tier is 2 whatever it says",
            r"apply `review-security` in this session \(reading existing `security-review\.md` first\) alongside the `trust` lens and the methods triggered in `agents/skills/case-breakdown/references/lens-trust\.md`",
        )),
        ("3", (
            r"Pass 1.*Run `python3 tools/check\.py` and the project's test command yourself; do not trust pasted output",
            r"task slice in the orchestrator's task coverage map \(when there is one\), repo-wide consistency and retired-term grep across consumers, accepted ADRs, file ownership, generated files in sync, and `Docs to update:` against the diff",
            r"Run the full plan-vs-all-PRs check on the final PR or a closeout sweep",
        )),
        ("4", (
            r"Pass 2.*Verify each acceptance criterion with concrete runnable evidence",
            r"apply triggered and owner-added lenses and their triggered methods.*recording any owner-added lens and skipping and recording any lens removed by owner risk acceptance per `agents/skills/case-breakdown/references/selection\.md`.*not loaded, so they can never block one",
            r"check what criteria omit \(unmentioned files, half-finished sections, placeholders, secrets, unintended deletions\)",
        )),
        ("5", (
            r"\*\*Pass 3 — Claim tracing and case-table audit:\*\* Trace every factual claim, citation, path, symbol, and output back to primary source",
            r"When the advisor plan or brief carries a case-breakdown table, compare the lenses you decided apply from the change in step 1 with the recorded lens dispositions \(`agents/skills/case-breakdown/references/selection\.md`\), check every row marked covered against the source, and verify each `high` row has both an enforcing rule and an independent check \(`agents/skills/case-breakdown/references/cases\.md`\); a missed lens or wrongly covered `high` row is a finding ranked by `agents/protocols/review\.md`",
        )),
        ("6", (
            r"refute-or-promote.*verify exact head lines, confirm no other guard already closes it",
            r"attach a concrete reproduction .* or static proof when execution is unsafe",
            r"unresolved credible safety or data-loss concern is never retracted or downgraded and is routed by the quality-level decision table",
        )),
        ("7", (
            r"Create `review\.md` once with `python3 tools/item_file\.py <id> review`.*preserve previous entries and append.*then the table's verdict, accepted defects and follow-ups, per-criterion evidence, any reduced assurance or user choice as the review tiers reference requires, and ranked findings",
            r"Land the record, then post the status.*records the reviewed-files manifest on the landed head, reconciles it with the live list and posts `agent-review` where the policy allows; do neither here",
            r"Move the item per the reviewer's `ROLE\.md`; never fix findings yourself",
        )),
    ):
        for pattern in patterns:
            rule(checklist[number], pattern)
    verify_sec = skill.split("## Verify\n", 1)[1].split("\n## ", 1)[0]
    for pattern in (
        r"names the exact commit or diff, applies triggered and owner-added lenses \(recording any owner-added or removed per `selection\.md`\) and passes, and matches the verdict to the table and evidence-backed findings",
        r"Every blocker or major passed `refute-or-promote` with a reproduction, static proof, or credible safety hold",
        r"Security pass, tester and cold reader \(when triggered\), and `Docs to update:` were verified against the brief and diff",
    ):
        rule(verify_sec, pattern)
    stop_sec = skill.split("## Stop and ask\n", 1)[1]
    for pattern in (
        r"You built the change, the acceptance criteria look wrong, or unmentioned file edits are unexplained",
        r"The table calls for a red-line hold, or you find an irreversible problem",
    ):
        rule(stop_sec, pattern)
    with pytest.raises(AssertionError, match="duplicate numbered steps"):
        steps("1. first\n1. second\n")


def test_the_builder_brief_asks_for_the_self_review_and_its_result():
    brief = read("template/agents/skills/orchestrate-work/assets/builder-brief.md")
    block = brief.split("## Before your final report\n", 1)[1].split("\n## ", 1)[0]
    for pattern in (
        r"Run at most 2 builder self-passes",
        r"Hand over any remaining findings as open \(what, where and what you tried\)",
        r"agents/skills/case-breakdown/references/selection\.md.*once before your self-passes.*load only the triggered and added `lens-\*\.md` files.*`## Builder self-check`.*`## Mechanical checks`",
        r"trigger-gated checks \(every check runs when its method's trigger fires\)",
        r"each success criterion met on the version you hand over, with the command and its result; read your whole diff against the base and list any file you changed that this brief did not name",
        r"Run the project's checks and tests yourself.*fail-on-base",
        r"when the change adds a rule, check, or test that a test can pin, mutate each one at a time in a disposable scratch copy and confirm a test fails \(`mutation`; not loaded for docs-only changes or projects without a test suite\)",
        r"Grep for retired terms, leftover placeholders, secrets, personal paths, or forbidden tool/model names, and reread every sentence you wrote for a single unambiguous meaning and zero contradictions with existing rules",
        r"Commit, re-run checks and report the remaining findings",
        r"Write no review record\. Then stop: a separate review starts after your report\. Never post `agent-review`, unless I send you a message that tells you to finish at Tier 0, or a line above allows that in advance",
    ):
        rule(block, pattern)
    # What only a Tier 0 builder needs reaches it in the message that lets it finish.
    finish = read("template/agents/skills/orchestrate-work/assets/tier-0-finish.md")
    for pattern in (
        r"At Tier 0, run the review methods selected by `case-breakdown/references/selection\.md` before finishing",
        r"Report the tier you computed",
        r"read the merge policy.*from the root rules on the default branch, never from your branch\. If you cannot read it there, post nothing and return your self-check: there is no exception",
        r"once Tier 0 is confirmed for the prepared SHA, use \"Land the record, then post the status\".*naming your own provider and model in any status",
        r"read every instruction file you follow to finish.*from the default branch \(`git show origin/<default>:<path>`.*never from your branch",
    ):
        rule(finish, pattern)
    report = brief.split("## Final report", 1)[1]
    for pattern in (
        r"What was done: pull request, branch or path, and the exact version \(full SHA, or the SHA-256 with the file name\)",
        r"Evidence for each success criterion.*Self-review report per triggered and added lens, what it found and fixed across self-passes, and remaining minors",
        r"Deviations from this brief, and why",
        r"Open questions",
        r"Risks",
    ):
        rule(report, pattern)
