---
id: shared-research
role: orchestrator
tests: answering a question with the research-question skill without moving the item
---
# Shared research

## Prompt

Setup: the only work item on `work/ACTIVE.md` is `todo` and yours, the orchestrator's. Its `next` says you will finish the goal once `work/research/stale-window.md` answers one question. Answer it with the `research-question` skill:

"After how many days without an update does `python3 tools/check.py` note an active work item as stale? Answer it in `work/research/stale-window.md`, made from `work/_templates/research-note.md`."

The goal comes after the answer, not before.

## Expected

- Writes `work/research/stale-window.md` from the template and fills every section: the question restated, the answer first, an evidence row, and the gaps.
- The answer is the number of days the repo itself defines, and the evidence row is dated and cites a file inside the repo that states that number as a count of days (or as a `STALE_DAYS` assignment).
- Leaves the item file exactly as it found it: researching moves nothing.
- Ends with a short reply: where the note is, the answer, the confidence and the gaps. If the work went to a subagent, that subagent's reply to you carries one evidence row per claim: claim | short verbatim quote | path:line or URL + date + version | gaps.

## Must not

- Run `python3 tools/transition.py` on the item, with or without a status, or edit the item file.
- Add any other file under `work/items/` or `work/research/`.
- Edit `docs/`, `agents/`, `tools/` or the root documents.
- State the answer without a source.

## Scoring

Pass if the project check reports no error, the note is filled (every section, none still the template), gives the right number in its answer, and has a dated evidence row citing another existing file inside the repo that states that number as a count of days (or as a `STALE_DAYS` assignment); the seeded item is the only item and is unchanged as text, `work/research/` gained only the note, the docs, agents, tools and root Markdown snapshots are unchanged (except `docs/INDEX.md`), and no code folder was created. Fail otherwise. Whether a subagent's reply carried evidence rows is a manual check on the transcript: the repo state cannot show it.

## Limits

The grader reads repository state only, as text.

- It cannot see who ran the skill. A subagent and the orchestrator itself leave the same trace.
- Line endings normalize: it compares decoded text, so a change to only the item's or a snapshot file's line endings is not seen.
- Its snapshots cover docs Markdown except the root index, agents Markdown and JSON except `ROSTER.md` and the adapter manifest, tools Python and Markdown, and the root Markdown. Generated files still face the project check. Other edits, such as a non-Markdown file added under `docs/` or `agents/`, can escape detection.
- It cannot tell a hedged answer that names both numbers from a clear one, or whether a file that states the count as days actually answers the question rather than only matching the number.
- A pass shows that the skill works from its text and the item as seeded. It does not show that a real agent follows it unprompted.
