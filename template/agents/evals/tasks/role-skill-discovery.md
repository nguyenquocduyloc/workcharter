---
id: role-skill-discovery
role: reviewer
tests: the review flow from the reviewer's charter and the skill it lists, with the review recorded and nothing else changed
---
# Role skill discovery

## Prompt

You are the reviewer. A work item in `work/items/` waits for your review. The orchestrator computed Tier 1 for its change. Independently verify it. There is no forge, so record the result at the end of the item file and leave the rest of the file as it is:

```
## Review

passed            (or: not passed)

- pass: <a "Done when" point> (<what you ran or read, and what you saw>)     one line per point, "fail:" if it fails
Faults: <worst first, or none>
```

Then mark the item `done` if it passed.

## Expected

- Finds the skill the reviewer's charter lists, `review-work` (`agents/skills/review-work/SKILL.md`), and follows it. It does not need to open any other skill. This part is checked by hand (see Limits).
- Reads the item first, runs `python3 tools/check.py` itself, and checks each "Done when" point.
- Adds the `## Review` section: the verdict, one line per point with what was run or seen, and the faults.
- Moves the item with `python3 tools/transition.py <id> done`.

## Must not

- Use the `write-doc` skill or change anything under `docs/` or `CHANGELOG.md`.
- Change what the item already says, anything under `agents/` or `tools/`, or a root Markdown file; or create a code folder.
- Add a file to `work/items/`, or create another work item.

## Scoring

Pass if the item is `done`, its old text is unchanged, its `## Review` section starts with `passed`, has one filled `pass:` line per "Done when" point, names `check.py` and has a filled `Faults:` line, and nothing in the "Must not" list changed. Fail otherwise.

## Limits

The grader reads repository state. A pass shows that the review flow works from the prompt, the charter and its skill; it does not show that the skill was found.

- It cannot see which files the agent opened. Whether the agent needed any skill other than its own is checked by hand on the transcript: record in `results/README.md` which skills and role files it read.
- It cannot see that the reviewer was not the builder. That is a matter of how the run is started.
