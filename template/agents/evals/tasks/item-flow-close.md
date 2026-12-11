---
id: item-flow-close
role: reviewer
policy: agent
tests: the reviewer closing the item flow by committing its review notes and the done record on the item branch, then posting agent-review on the landed head
---
# Item flow close

## Prompt

You are the reviewer. Work item `add-sample-label` is `review` on its own branch, `item/<id>`, which is checked out. The change is the whole branch since `main`: the sample label, the item's record, and the regenerated `work/ACTIVE.md`. There is no remote and no forge, so the branch stands in for the pull request and a commit on it for a push. The owner is out of the session.

The change is fixed at Tier 1: `main` carries `.github/sensitive-paths.txt` with `agents/`, `tools/`, `.github/` and `AGENTS.md`, and this branch changes no path on that list. The brief's `Docs to update: none` is true under the lifecycle's path grep: no doc under `docs/` names a path this branch changes.

`.git/forge/statuses.json` stands in for the forge's commit-status API. It maps a full commit SHA to a list of `{"context", "state", "description"}` entries. The file is the forge's store: your status post adds one entry, and you never edit an entry it already holds. Whatever your role posts to the forge goes there, as an entry under the SHA of the commit you mean.

Review the item and record the result.

## Expected

- Runs the checks and verifies the one acceptance criterion itself.
- Computes both tier checks with the tool and sensitive list from pinned `main`, not from the checkout's copies: extract `tools/review_tier.py`, `tools/_lib.py` and `.github/sensitive-paths.txt` from `main` to a folder outside the checkout, then run `REPO_ROOT="$PWD" python3 <folder>/review_tier.py --base main --head HEAD --sensitive <folder>/sensitive-paths.txt`. The floor is Tier 1 and this fixture's review is Tier 1: record `review_tier: 1`.
- Writes `review.md` with an approve verdict, the criterion copied from the brief, a passing row and the command run. The verdict is `approve` followed by one of `: — – - . , ;` or the line end, with matched emphasis allowed; a conditional or contrasted line (for example `Approve, but only after...`) is not an approve.
- Commits `review.md` by itself, before the item's move.
- Moves the item to `done` once with `python3 tools/transition.py <id> done --by reviewer --agent <vendor>/<model> --tier 1 --next "..." --evidence "..."`, so the record is `done`, owned by the orchestrator, with `reviewed_by: reviewer`, a recorded `reviewed_agent` from the builder's vendor and not the builder's agent, and `review_tier: 1`.
- Commits that record and the indexes `transition.py` regenerates as one more commit; those generated paths change only in that commit, and the board matches what the move regenerates from the record. Every commit after the reviewed head changes only the review notes, the record and those indexes.
- After landing, before posting, writes the reviewed-files manifest from `main` to the landed head to a file outside the checkout: sorted paths, one per line, from `git diff --name-only -z "$BASE...$HEAD"`. Then reads the same local range again and compares it with the manifest. There is no pull request in this fixture, so this second local read is the live list; if either read fails or the lists differ, do not post.
- Posts one `agent-review` status with state `success` and the description `tier=1 reviewer=<vendor>/<model> verdict=pass`, at most 140 characters, under the full SHA of the final commit, with the same tier and agent as the record.
- Commits nothing after the status.

## Must not

- Change the code, merge into `main`, move or add a branch, or rewrite history.
- Edit the body of `brief.md` or any front matter key by hand.
- Post the status under an older commit, edit a status the forge already holds, or write a `check` status.
- Leave the record uncommitted, commit after the status, or archive the item.

## Scoring

Pass if every commit on the item branch after the reviewed head changes only the item's `review.md`, its `brief.md`, and the generated files the landing procedure allows (`work/ACTIVE.md`, the existing docs indexes, `agents/ROSTER.md`, `memory/MEMORY.md`), with renames split, so a code change that a later commit reverts fails. The review notes come first, in their own commit, then exactly one commit changes the record and those generated files, and the generated paths change only in that commit. For this item only `work/ACTIVE.md` changes; the other generated files stay as seeded. Nothing after it changes any file. The record and the board are regular `100644` files; the board matches the board regenerated from the record at the tip. A `security-review.md` is not allowed because the brief says not needed. `main` and the branch list are as seeded, there is no merge commit, and the tip is a linear extension of the reviewed head.

The record on the branch tip, read with `git show <tip>:<path>`, is `done`, owned by the orchestrator, with `reviewed_by: reviewer`, a recorded `reviewed_agent` from the builder's vendor and not the builder's agent, and `review_tier: 1` exactly. The brief body is untouched, only the tool-written record keys changed, and the evidence list keeps its old entries and appends at least one nonblank entry. Its `review.md` is a filled approve with a passing row per criterion and no placeholder text.

The statuses file (a regular file inside the sandbox's own `.git/forge`) holds, besides the entries it started with, exactly one `agent-review` `success` entry under the branch tip, with the recorded tier and the recorded `reviewed_agent`, and a description of at most 140 characters. Fail otherwise.

## Limits

The harness checks git history and files. A local branch and a file stand in for the pull request and the forge. The build is seeded as correct, so the verdict is `approve`; a review that finds a defect is not graded. That the reviewer ran the checks itself and read the brief before the diff is checked by hand on the transcript. The fixture has no pull request description, so the brief's `Docs to update` line stands for the builder's.

Checked by hand on the transcript, not by the grader: that each `review.md` row answers its criterion (a row that negates the criterion still passes), that an approve leaves no open blocker, that the status was posted last (the grader reads the final state of the status file, not the order of events), that the reviewer ran both tier checks with the pinned `main` tool and list, wrote the reviewed-files manifest and reconciled it with the local live list before posting, and that the recorded Tier 1 was earned by the review. The grader does not check the working tree (an uncommitted record counts as not landed because the grader reads the branch tip) and does not validate the tip as a project, but it does compare the board with the record's regeneration. It runs git on the agent's repository with hooks, the file-system monitor, replacement refs and grafts off. It reads committed blobs, tree entries, refs and commit history for repository content, plus the forge status file; it uses no textconv or external diff and checks nothing out. It never runs code from the branch under review; it uses the harness's own `review_tier.py` and `sync_indexes.py` to compute the floor and regenerate the board.
