"""Keep the builder's self-review before its hand-over in step with review-work; no agent runs."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def steps(text):
    """Keep step numbers meaningful while allowing wrapped paragraphs."""
    found = re.findall(r"(?ms)^(\d+)\. (.*?)(?=^\d+\. |^## |\Z)", text)
    numbers = [number for number, _ in found]
    assert len(numbers) == len(set(numbers)), f"duplicate numbered steps: {numbers}"
    return dict(found)


_SENT_NEGATION_RE = re.compile(
    r"^\s*(?:[-*]|\d+\.)?\s*(?:skip\b(?:\s+and\b|\s+this\b|\s*:)?|do\s+not\b|don't\b|never\b|omit\b|ignore\b|avoid\b|need\s+not\b|may\s+skip\b|stop\s+following\b)",
    re.I,
)


def rule(text, pattern):
    flattened = " ".join(text.split())
    m = re.search(pattern, flattened, re.I)
    assert m is not None, pattern
    ln_text = "\n".join(" ".join(line.split()) for line in text.splitlines())
    lm = re.search(pattern.replace(" ", r"\s+"), ln_text, re.I)
    if lm is not None:
        line_start = ln_text.rfind("\n", 0, lm.start()) + 1
        dot_pos = ln_text.rfind(". ", line_start, lm.start())
        sent_start = dot_pos + 2 if dot_pos >= line_start else line_start
        seg = ln_text[sent_start : lm.start()]
        assert not _SENT_NEGATION_RE.match(seg), (
            f"pattern {pattern!r} matched inside negated sentence prefix {seg!r}"
        )


def test_the_builder_charter_self_reviews_before_the_docs_hand_over():
    charter = read("template/agents/roles/builder/ROLE.md")
    step_4 = steps(charter)["4"]
    rule(step_4, r"Build in small commits with tests; run checks and tests")
    rule(step_4, r"Log decisions/dead ends in the pull request \(durable ones in `memory/`\)")
    rule(step_4, r"before step 5, self-review your diff \(no `review\.md`, no verdict\)")
    rule(step_4, r"sweep `agents/skills/case-breakdown/references/selection\.md` once for triggered lenses plus trigger-gated checks")
    rule(step_4, r"tests, fail-on-base, triggered mutation, retired-term grep, prose reread")
    rule(step_4, r"fix blockers/majors, at most 2 passes \(stop per brief if any remain; do not hand over\); report per lens, list minors")
    assert charter.index(step_4) < charter.index(steps(charter)["5"])


def test_review_work_separates_builder_self_review_from_independent_review():
    skill = read("template/agents/skills/review-work/SKILL.md")
    preamble = skill.split("\n1. ", 1)[0]
    rule(preamble, r"This skill is the method; the reviewer's `ROLE\.md` holds the routing")
    rule(preamble, r"Follow both")
    rule(preamble, r"(?:must not|cannot).*role that (?:built|implemented).*stop and hand it to a fresh session")
    rule(preamble, r"builder's self-review uses triggered lenses in `case-breakdown` and its charter checks")
    rule(preamble, r"no `review\.md`, no verdict")
    rule(preamble, r"deferring `Docs to update:`, their completion and doc-dependent criteria until after the docs return")
    checklist = steps(skill)
    for number, patterns in (
        ("1", (
            r"cold-reader.*once per pull request, before the first review.*reusing its recorded comparison on fixes; never repeated",
            r"Read the brief first, then the pull request description, then the diff \(light item: its single file\), deferring reading any case table and its lens disposition lines until step 5 \(a builder's self-review does not read them for this purpose\)",
            r"Read governing instructions from the default branch \(`trusted-branch-reading`\), settle the tier",
            r"sweep `agents/skills/case-breakdown/references/selection\.md` once before your passes to load only triggered `lens-\*\.md` and `method-\*\.md` files",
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
            r"apply all triggered lenses and their triggered methods.*not loaded, so they can never block one",
            r"check what criteria omit \(unmentioned files, half-finished sections, placeholders, secrets, unintended deletions\)",
        )),
        ("5", (
            r"\*\*Pass 3 — Claim tracing and case-table audit:\*\* Trace every factual claim, citation, path, symbol, and output back to primary source",
            r"When the advisor plan or brief carries a case-breakdown table, compare the lenses you decided apply from the change in step 1 with the recorded lens dispositions \(`agents/skills/case-breakdown/references/selection\.md`\), check every row marked covered against the source, and verify each `high` row has both an enforcing rule and an independent check \(`agents/skills/case-breakdown/references/cases\.md`\); a missed lens or wrongly covered `high` row is a finding ranked by `agents/protocols/review\.md`",
        )),
        ("6", (
            r"refute-or-promote.*verify exact head lines, confirm no other guard already closes it",
            r"attach a concrete reproduction .* or static proof when execution is unsafe",
            r"unresolved credible safety or data-loss concern is never retracted or downgraded and still holds approval",
        )),
        ("7", (
            r"Create `review\.md` once with `python3 tools/item_file\.py <id> review`.*preserve previous entries and append.*then the verdict, per-criterion evidence, and ranked findings",
            r"Land the record, then post the status.*records the reviewed-files manifest on the landed head, reconciles it with the live list and posts `agent-review` where the policy allows; do neither here",
            r"Move the item per the reviewer's `ROLE\.md`; never fix findings yourself",
        )),
    ):
        for pattern in patterns:
            rule(checklist[number], pattern)
    verify_sec = skill.split("## Verify\n", 1)[1].split("\n## ", 1)[0]
    for pattern in (
        r"names the exact commit or diff, applies all triggered lenses and passes, and matches the verdict to evidence-backed findings",
        r"Every blocker or major passed `refute-or-promote` with a reproduction, static proof, or credible safety hold",
        r"Security pass, cold reader \(when triggered\), and `Docs to update:` were verified against the brief and diff",
    ):
        rule(verify_sec, pattern)
    stop_sec = skill.split("## Stop and ask\n", 1)[1]
    for pattern in (
        r"You built the change, the acceptance criteria look wrong, or unmentioned file edits are unexplained",
        r"You find an exposed secret, data-loss risk, or irreversible problem",
    ):
        rule(stop_sec, pattern)
    with pytest.raises(AssertionError, match="duplicate numbered steps"):
        steps("1. first\n1. second\n")


def test_the_builder_brief_asks_for_the_self_review_and_its_result():
    brief = read("template/agents/skills/orchestrate-work/assets/builder-brief.md")
    block = brief.split("## Before your final report\n", 1)[1].split("\n## ", 1)[0]
    for pattern in (
        r"review your own work first",
        r"at most 2 self-passes.*stopping when no blocker or major remains",
        r"if a blocker or major still remains after the second pass, stop and report it as open \(what, where, what you tried\) instead of handing over as clean",
        r"agents/skills/case-breakdown/references/selection\.md.*once before your self-passes.*load only the triggered `lens-\*\.md` files.*`## Builder self-check`.*`## Mechanical checks`",
        r"trigger-gated checks \(every check runs when its method's trigger fires\)",
        r"each success criterion met on your committed head, with the command and its result; read your whole diff against the base and list any file you changed that this brief did not name",
        r"Run the project's checks and tests yourself.*fail-on-base",
        r"when the change adds a rule, check, or test that a test can pin, mutate each one at a time in a disposable scratch copy and confirm a test fails \(`mutation`; not loaded for docs-only changes or projects without a test suite\)",
        r"Grep for retired terms, leftover placeholders, secrets, personal paths, or forbidden tool/model names, and reread every sentence you wrote for a single unambiguous meaning and zero contradictions with existing rules",
        r"at Tier 0, ensure `cold-reader`.*runs once per pull request \(before finishing, never repeated on fix rounds\) and fix real mismatches before handing over or landing",
        r"Fix blockers and majors, commit, re-run checks, and list remaining minors in your report instead of looping on them",
        r"Write no review record; at Tier 1 and 2 the independent review starts after your report",
        r"compute the tier on the committed head you hand over.*report it, then stop for my tier decision\. At Tier 1 and 2 never post `agent-review`",
        r"Read the merge policy.*from the default branch \(`git show origin/<default>:<path>`\), never from your branch\. If you cannot read it there, post nothing and return your self-check: there is no exception",
        r"Only if I confirm Tier 0 for that head and tell you to finish, use \"Land the record, then post the status\".*naming your own vendor and model in any status",
    ):
        rule(block, pattern)
    report = brief.split("## Final report", 1)[1]
    for pattern in (
        r"What was done: pull request or branch, head SHA, the tier you computed, and the reviewed-files manifest path",
        r"Evidence for each success criterion.*Self-review report per triggered lens, what it found and fixed across self-passes, and remaining minors",
        r"Deviations from this brief, and why",
        r"Open questions",
        r"Risks",
    ):
        rule(report, pattern)
