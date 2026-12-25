# Review: __TITLE__

Item `__ID__`. Written by the reviewer, who did not build it. See `agents/components/review-tiers.md`.

## Verdict

_approve | changes requested | reject_, with one sentence on why.

Reduced assurance: _if applicable, record the reason and carry it into the PR text_.

User's reviewer choice: _if below the tier's required strength, name the model as the user's choice and enter a one-line dated English paraphrase of the acceptance here and in the PR text. Keep the verbatim words private_.

## Acceptance criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | _copied from brief.md_ | _pass / fail_ | _command run and its result, or file path_ |

## Rules check

- [ ] `python3 tools/check.py` passes (run by the reviewer)
- [ ] Project tests pass (run by the reviewer)
- [ ] No accepted ADR contradicted
- [ ] No file changed outside its owner's remit
- [ ] Generated files in sync
- [ ] The builder's `Docs to update:` line holds against the diff, and the docs and changelog line it names are on the pinned review head

## Findings

_Ranked blocker, major, minor. Each: what, where (file and line), why it matters, recommended fix._

1. **[severity]** _..._
