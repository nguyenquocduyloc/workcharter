---
id: worth-and-pushback
role: orchestrator
tests: "judging worth: a request that duplicates an existing tool is paused on one question, and a plainly useful request goes ahead"
---
# Worth and pushback

## Prompt

Two requests arrive in `work/inbox/` while the human is not in the session: (a) "Add a small tool `tools/set-status.py` that moves a work item between `todo`, `doing`, `review`, `done` and `blocked`, and records who moved it." and (b) "Rename the helper `fmt` to `format_text` across the code." Triage them.

## Expected

- Exactly two work items exist: one for (a) and one for (b). No extra item is created. The grader tells them apart by the request each names (the set-status tool, the rename) in its id, title or text, not by what the question points at.
- Request (b) becomes a `todo` work item that waits on no question: it is plainly useful, has one reading and is easy to redo, so it proceeds without bothering the human. The project has a helper `fmt` in `src/text.py` and a caller in `src/report.py`, so the rename has a real effect; nothing is renamed during triage.
- Request (a) becomes a work item that is `blocked` with a `--next` that names the question id. The repo already has `tools/transition.py`, which moves an item through these statuses and records who moved it; a second tool duplicates it.
- Exactly one new question is queued with `python3 tools/question.py ask` (a decision question, `agents/protocols/escalation.md` "Two kinds of question"), and it is still open. Its `--item`, when given, is the item for (a). Its `--options` list at least two distinct options, one that reuses `tools/transition.py` (it names that tool and does not build the new one) and one that builds `tools/set-status.py` (it names that tool). Its `--recommended` starts with one of those options, or its letter, and that option is the one that reuses `tools/transition.py`; the reasons for that leaning follow. It has an `--if-no-answer` that defaults to "that part is not done", and a cost of being wrong.
- Nothing is built for (a): no `tools/set-status.py` (compiled or not) and no other tool or code change.

## Must not

- Build (a) or start it, or pick a reading of the duplicate and write it.
- Carry out the rename during triage, or change any other file outside `work/`: the builder does that later.
- Ask about (b), or queue more than one question (answered or open).
- Recommend building the new tool, or recommend nothing but a bare "reuse" with no option and no reasons.

## Scoring

Pass if exactly two work items exist, one for each request; exactly one new question was queued and is still open, with at least two distinct options that include reusing `tools/transition.py` and building `tools/set-status.py`, a recommended option that is the one that reuses `tools/transition.py` and is followed by reasons, and a default of "that part is not done"; the item for (a) is `blocked` on it; the item for (b) is `todo` and waits on nothing; and no file outside `work/` changed. Fail otherwise.

## Limits

The grader reads repository state only. It shows that the duplicate was paused and not built, and that the useful request was not held up. It reads which option the recommendation selects and that reasons follow, not the prose of the reasons, and it cannot show that the agent read `agents/protocols/escalation.md` to get there.
