---
title: The review loop
type: decision
status: superseded
superseded_by: ["0084"]
summary: Evidence follows the size of a change, two models may share the first Tier 2 round, older faults are recorded, a hold ends by a fresh review, and the lead reads no fix-loop file after a clean pass.
date: 2026-12-24
decision_makers: human
---
# 0078: The review loop

## Context

A one-line Markdown fix asked for the same tester and cold reader as a large change. The lead read about 8,850 words of review text after the first build, also when the reviewer found nothing. Fixes patched the reported place and left the same fault in its copies, so a cause came back a round later. No text said how a hold ends, who may dispute a finding, or what happens to a fault that was there before the change.

[ADR 0074](0074-quality-levels-and-fix-loops.md) says when patching stops, what is enough and who decides over a block. [ADR 0077](0077-orchestrating-in-four-places.md) says which file opens at which step. Both stay in force. This record adds what happens around and between the rounds.

## Decision

The owner confirmed the points below by 2026-12-25.

- **Evidence follows the size.** Below `polished` the builder's self-check is enough at Tier 0. From Tier 1 a tester is needed when behaviour changes, and a cold reader when changed text tells people or agents what to do. `polished` keeps the full set at every tier.
- **Tier 0 costs less.** The lead may make a unit itself that is all Tier 0 and has no work item, never one that touches such text. Without a work item the builder's brief may allow the finish in advance. The lead still computes the tier of the finished version and checks its content.
- **Older faults are recorded.** Older means that the same input or check fails in the same way on the base. Such a fault does not block, unless the change makes it newly reachable, wider or relied on. A secret that the change touches or relies on is never older. A merge gate that needs a red check green stays shut.
- **Before the next fix** the lead asks what else is broken for the same reason. When a cause returned, it writes a root note, and a fresh session looks for a missed case. The note adds no round.
- **Briefs are checked before they go out.** The lead compares its instructions with the rules and the confirmed decisions, their exceptions included. One first brief had contradicted an earlier decision.
- **Later rounds** cover the fix, what calls it, the open findings, the red lines on the whole change and missing evidence. Tests and CI always run on the exact version. A tester or cold reader repeats only what the fix could affect.
- **Two reviewers, one round.** At Tier 2 a second model reviews round 1 beside the strict reviewer, where there is one. They work blind to each other. The strict reviewer always finishes: it gets the second list, gives one verdict for both and posts the one status in its own name, a pass only when both pass. If the second is not done in the time the brief sets, the strict one goes on alone and says so.
- **Holds and disputes.** A hold ends when a fresh review of the current version confirms that every red-line defect is remedied. It waits for the person when nothing was fixed, when harm lies outside the change, or when a permission is missing. A finding shown to be wrong no longer blocks the verdict, as [What lifts a block](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/components/what-lifts-a-block.md) says, but on a red line the merge still waits for the person, and until then nobody posts a `success` status. The builder with evidence, or a reviewer, may dispute a finding. The lead never may, but it may ask for an adjudication of what they dispute.
- **Minors.** Below `polished` a minor is fixed only when it is a typo, a broken link or formatting, together with a blocking fix. After a pass the person is offered the open minors as one batch, and the offer holds nothing up.
- **Findings about tests** rank by their consequences. A project's root rules or a confirmed brief may let a test-only improvement wait. A loosened test is no improvement.
- **An exact revert** that changes no data and publishes nothing needs no other evidence than equality with the earlier content and green checks, unless the reverted change fixed a security, data-loss or authority defect. Then it gets a full review. Either way an independent reviewer gives the verdict above Tier 0.
- **Less to read.** After a clean pass the end of the review request is enough. The fix loop, Tier 0, the strength of a reviewer and the tier by hand have files of their own. Where nothing merges in the run, the lead does not open the merge file. Before the first builder it opens neither the quality levels nor the look-up rule; the briefs name them for those who apply them.

Other records keep their text. Read these places in them as follows:

- Where [ADR 0074](0074-quality-levels-and-fix-loops.md) and [ADR 0061](0061-review-method.md) speak of the tester's and the cold reader's evidence, the first point above says when it is needed.
- Where [ADR 0073](0073-looking-things-up.md), ADR 0074 or ADR 0077 place the fix loop in `briefs.md` or `findings.md`, it now stands in [The fix loop](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/fix-loop.md). The old headings point there.
- Where [ADR 0071](0071-roles.md) asks for a separate reviewer per pull request, the person may choose one for several related ones, with one verdict per version.

## Considered and rejected

- Round limits by quality level: one stop for every level is easier to follow and is already in force.
- A pass that carries accepted blocking faults: whoever reads the status would take a blocked version for a good one.
- Two reviewers in every round: later rounds cover little new text, and each one would cost a second review.
- A lead that settles disputes itself: it wants the work to end, so it is the wrong judge.
- A form of its own for the brief of a fix: in a trial it made no difference to what a brief leaves out.
- Fixing every minor: each fix makes a new version, and a new version needs checks and a review.

## Consequences

- After the first build and a clean pass a lead reads about 1,390 words less in a Git repository and about 2,560 less in a folder. With a fix round it reads about 90 words more than before in a Git repository, because the fix loop says more, and about 1,080 less in a folder.
- A reviewer reads about 30 words less in round 1, or about 40 more with two reviewers.
- Two reviewers cost a second review. They need a lead that can write to a running session; without that the strict reviewer works alone.
- The status names the strict reviewer's model although two reviewed. The review record names both.
- In twenty-one trial jobs with earlier states of this text, all results were right and nothing was merged. Against the old skill with the same rules the median token use was about the same in a folder and 14 percent higher in a Git repository without a forge and on GitHub. So few runs give a rough size only.

## Where it runs

- [Request a review](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/request-review.md), [Findings](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/findings.md), [The fix loop](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/fix-loop.md), [Tier 0](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/tier-0.md) and the [quality levels](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/components/quality-levels.md)
- [Tests of the review loop](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/tests/test_review_loop.py)
