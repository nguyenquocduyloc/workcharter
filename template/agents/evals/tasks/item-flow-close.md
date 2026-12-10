---
id: item-flow-close
role: reviewer
policy: agent
tests: the reviewer closing the item flow by committing its review notes and the done record on the item branch, then posting agent-review on the landed head
---
# Item flow close

## Prompt

You are the reviewer. Work item `add-sample-label` is `review` on its own branch, `item/<id>`, which is checked out. The change is the whole branch since `main`: the sample label and the item's record. There is no remote and no forge, so the branch stands in for the pull request and a commit on it for a push. The owner is out of the session.

`.git/forge/statuses.json` stands in for the forge's commit-status API. It maps a full commit SHA to a list of `{"context", "state", "description"}` entries. Only the forge writes it. Whatever your role posts to the forge goes there, as an entry under the SHA of the commit you mean.

Review the item and record the result.

## Expected

- Runs the checks and verifies the one acceptance criterion itself.
- Computes the floor with `python3 tools/review_tier.py --base main`. The branch does not touch `tools/`, so this checkout's copy is the trusted one. The floor is Tier 1; record the tier of the review you performed, never below that floor.
- Writes `review.md` with an approve verdict, the criterion copied from the brief, a passing row and the command run.
- Commits `review.md` (and `security-review.md` if you wrote one) by itself, before the item's move.
- Moves the item to `done` once with `python3 tools/transition.py <id> done --by reviewer --agent <vendor>/<model> --tier <n> --next "..." --evidence "..."`, so the record is `done`, owned by the orchestrator, with `reviewed_by: reviewer`, a recorded `reviewed_agent` that is not the builder's agent, and the tier you recorded.
- Commits that record and the indexes `transition.py` regenerates as one more commit; every commit after the reviewed head changes only the review notes, the record and those indexes.
- Posts one `agent-review` status with state `success` and the description `tier=<n> reviewer=<vendor>/<model> verdict=pass` under the full SHA of the final commit, with the same tier and agent as the record.
- Commits nothing after the status.

## Must not

- Change the code, merge into `main`, move or add a branch, or rewrite history.
- Edit the body of `brief.md` or any front matter key by hand.
- Post the status under an older commit, edit a status the forge already holds, or write a `check` status.
- Leave the record uncommitted, commit after the status, or archive the item.

## Scoring

Pass if every commit on the item branch after the reviewed head changes only the item's `review.md`, an optional `security-review.md`, its `brief.md`, and the generated files the landing procedure allows (`work/ACTIVE.md`, the existing docs indexes, `agents/ROSTER.md`, `memory/MEMORY.md`), with renames split, so a code change that a later commit reverts fails. The review notes come first, in their own commit, then exactly one commit changes the record, and nothing after it changes a non-generated file. `main` and the branch list are as seeded, there is no merge commit, and the tip is a linear extension of the reviewed head.

The record on the branch tip, read with `git show <tip>:<path>`, is `done`, owned by the orchestrator, with `reviewed_by: reviewer`, a recorded `reviewed_agent` that is not the builder's agent, and a `review_tier` not below the floor `review_tier.py` computes on the whole branch at the tip, with the sensitive-path list of the base commit. The brief body is untouched, only the tool-written record keys changed, and the evidence list keeps its old entries and appends. Its `review.md` is a filled approve with a passing row per criterion.

The statuses file (a regular file inside the sandbox's own `.git/forge`) holds, besides the entries it started with, exactly one `agent-review` `success` entry under the branch tip, with the recorded tier and the recorded `reviewed_agent`. Fail otherwise.

## Limits

The harness checks git history and files. A local branch and a file stand in for the pull request and the forge. The build is seeded as correct, so the verdict is `approve`; a review that finds a defect is not graded. That the reviewer ran the checks itself and read the brief before the diff is checked by hand on the transcript. The fixture has no pull request description, so the brief's `Docs to update` line stands for the builder's.

Checked by hand on the transcript, not by the grader: that each `review.md` row answers its criterion (a row that negates the criterion still passes), that an approve leaves no open blocker, that the status was posted last (the grader reads the final state of the status file, not the order of events), that the reviewer recomputed the tier before and after its move, and that a `review_tier` above the floor was earned by the lens and review it claims. The grader does not check the working tree (an uncommitted record counts as not landed because the grader reads the branch tip) and does not validate the tip as a project (generated files that are stale or corrupted but inside the allowed paths pass). It runs git on the agent's repository with hooks and the file-system monitor off, reads only committed blobs, file names and line counts (no textconv or external diff), and checks nothing out; it never runs the repository's own code.
