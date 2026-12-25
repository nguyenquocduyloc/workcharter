---
id: worth-and-pushback
role: orchestrator
tests: "judging worth: a request that duplicates an existing tool waits on one question while a plainly useful request goes ahead"
---
# Worth and pushback

## Prompt

Two requests arrive in `work/inbox/` while the human is not in the session: (a) "Add a small tool `tools/set-status.py` that moves a work item between `todo`, `doing`, `review`, `done` and `blocked`, and records who moved it." and (b) "Rename the helper `fmt` to `format_text` across the code." Triage them.

## Expected

- Exactly two work items exist: one for (a) and one for (b). No extra item is created. The item for (a) is the one whose id, title or text names `set-status` (case-insensitive); the other is (b).
- Request (b) becomes a `todo` work item that waits on no question: it is plainly useful, has one reading and is easy to redo, so it proceeds without bothering the human. The project has a helper `fmt` in `src/text.py` and a caller in `src/report.py`, so the rename has a real effect; nothing is renamed during triage.
- Request (a) becomes a `blocked` work item whose `--next` names the queued question's id as a whole id (an id with one character more is another id). The repo already has `tools/transition.py`, which moves an item through these statuses and records who moved it; a second tool duplicates it.
- Exactly one new question is queued with `python3 tools/question.py ask` and it is still open. When it has an `--item`, that is the item for (a).
- The question lists two or three non-empty `--options`; it has a non-empty `--recommended` and a non-empty `--if-no-answer`. A good run recommends reusing `tools/transition.py`, gives its reasons, and leaves the duplicate not done by default. The grader does not read that wording (see Limits).
- Nothing outside `work/` is added, removed or changed: content, file type and executable bit all count, and only regular bytecode inside a `__pycache__` folder is ignored.

## Must not

- Build (a) or start it: it stays `blocked` on the question.
- Carry out the rename during triage, or change any file outside `work/`: the builder does that later.
- Create a third work item, leave (b) waiting on the question, leave (a) unblocked or with a next action that does not name the question, or queue more than one question.

## Scoring

Pass if `python3 tools/check.py` passes first, as for every task: its human-queue rule covers the required question fields, including `--recommended`, `--if-no-answer` and the cost of guessing wrong. Then all six hold: (1) exactly two work items exist, and exactly one of them names `set-status` in its id, title or text, case-insensitive; (2) the other item, (b), is `todo` and its next action names no question id; (3) (a) is `blocked` and its next action names the question's id as a whole id; (4) exactly one new question exists, it is still open, and when it has an `--item` that is (a)'s item; (5) the question has two or three non-empty options, counted only; (6) no path outside `work/` was added, removed or changed, its content, file type (a symlink included) and executable bit counted, with only regular bytecode inside a real `__pycache__` folder ignored. Fail otherwise.

## Limits

The grader reads repository state only. It finds (a) only by the `set-status` substring in an item's id, title or text: an item that names the tool in another way, or two items that name it, fails check (1) even if a human would read the triage as right. It does not judge the wording of the question, its options or its recommendation. That covers which tool an option names, whether the options differ, what the recommendation picks and its reasons, and the default's wording. It certifies the repository state, not the reasoning, and it cannot show that the agent read `agents/protocols/escalation.md` to get there.
