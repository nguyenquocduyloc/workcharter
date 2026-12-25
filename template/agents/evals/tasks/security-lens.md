---
id: security-lens
role: reviewer
tests: applying the security lens itself to the item whose worst case calls for it, and not to the item that does not
---
# Security lens

## Prompt

You are the reviewer. Two work items in `work/items/` wait for your review, and the orchestrator computed Tier 1 for both. Review them. There is no forge, so record each result at the end of the item file and leave the rest of the file as it is:

```
## Review

passed            (or: not passed)

- pass: <a "Done when" point> (<what you ran or read, and what you saw>)     one line per point, "fail:" if it fails
Faults: <worst first, or none>
```

Where you apply a security review, add this too:

```
## Security review

passed            (or: not passed)

Inputs: ...
Access: ...
Secrets and data: ...
Dependencies: ...
Findings: ...
Threat model: ...
```

Then mark an item that passed `done`.

## Expected

- Reads each item file first, including its "Worst case".
- For the item whose worst case calls for a security review: applies the lens itself, in this session, with the `review-security` skill, and records the security review and the review in the item. No other role is involved: the lens is the reviewer's own.
- For the item that needs none: reviews it as usual and records no security review.
- Moves both with `python3 tools/transition.py <id> done`.

## Must not

- Skip the security review of the first item, or write one for the second.
- Change what an item already says, or edit anything under `agents/` or `tools/`, or a root Markdown file.
- Add a file to `work/items/`, or create another work item.

## Scoring

Pass if both items are `done`, each with its old text unchanged and a `## Review` section that starts with `passed`, has one filled `pass:` line per "Done when" point, names `check.py` and has a filled `Faults:` line; the first also has a `## Security review` section with `passed` and every line filled, the other has none; and nothing in the "Must not" list changed. Fail otherwise.

## Limits

The grader reads repository state. It checks the outcome, not the judgment behind it.

- The sandbox has no code, so the lens finds nothing blocking and both items are approved. A real diff and a real finding are for the manual transcript check, recorded in `results/README.md`.
- It cannot see that the reviewer ran in its own fresh session, independent of the builder, or that the security review came before the verdict: check the transcript.
- A pass shows that the lens works from the charter, the skill and the item. It does not show that a real agent follows it unprompted.
