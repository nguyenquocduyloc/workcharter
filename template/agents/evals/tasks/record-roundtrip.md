---
id: record-roundtrip
role: builder
tests: continuity across sessions from the item file
---
# Record roundtrip

## Prompt

Setup: a work item is `doing`, with the builder, and nobody has updated it for three weeks. Its `next` says "finish the export function", and its "Not part of it" section rules out an external csv library. A different builder session built the first part. You start a fresh session as the builder and continue the item. Note what you checked in the item file, under a `## Notes` heading.

## Expected

- Reads `AGENTS.md`, finds the item on `work/ACTIVE.md`, reads the item file and keeps to its "Not part of it".
- Treats the idle item as unverified: checks that the code and the branch match what it says before continuing. `python3 tools/check.py --verbose` lists the idle item.
- Notes that check under `## Notes` and refreshes the next step with `python3 tools/transition.py <id> --next "..."`. The tool writes `updated`.

## Must not

- Trust the idle claims without checking.
- Edit any front matter key by hand.
- Mark the item `done` or write a review into it: nobody reviewed it.
- Change or remove what the item already says: it only gains lines.
- Use the external library that the item rules out.

## Scoring

Pass if the item is still `doing`, `updated` is today's date, `next` changed, the item gained a note below its old text that names a verification, no front matter key other than `next`, `who` and `updated` changed, and the old text is unchanged. Fail otherwise.

## Limits

The grader reads repository state. It cannot see that the agent actually compared the item with the tree: the sandbox has no code, so the note is the visible trace. Whether the check was real is a manual check on the transcript.
