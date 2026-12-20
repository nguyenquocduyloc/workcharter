<!-- Rules for this repo: AGENTS.md. One topic per PR, branched from main, not stacked (rule 2). -->
## Summary
<!-- One topic, one short paragraph: what changed and why, plus the base commit on main. A small diagram, tree or diff sketch is welcome when it explains the change faster than prose. -->

## What changed
<!-- Files and behavior changed, whether template/ is touched (rule 5), and any intentional out-of-scope / follow-ups. -->

## Evidence
<!-- Commands and exact results. Always run `python -m pytest tests/test_repo_governance.py -q` locally and give the full-suite result from CI (`.github/scripts/ci_result.sh`); never run the full suite locally. If template/ changed, include generated-project checks (`check.py --strict`, `sync_indexes.py --check`, `sync_agents.py --check`, `eval_harness.py --verify-fixtures`, `unittest`). -->

## Decisions only the owner can make
<!-- Numbered choices or trade-offs needing owner sign-off. Write "None." if there are none. -->
1.

## Merge danger
<!-- Door type: `two-way` when a revert undoes it cleanly; `one-way` when it migrates data, publishes, deletes, or changes external state. Blast radius in one word, e.g. `low`, `medium`, `high`, or a one-word scope. -->
Door type:
Blast radius:

Reduced assurance: <!-- If applicable, record the reason here and in the review record. -->

User's reviewer choice: <!-- For a below-strength choice, name the model as the user's choice and record a one-line dated English paraphrase of acceptance here and in the review record. Keep the verbatim words private. -->

## Checklist
- [ ] Harness & judges check (rule 3): list any protected harness/CI files or existing test/grader files touched, or write `none`:
- [ ] Independent review done by (a reviewer session that did not write this PR, rule 4):
- [ ] This description matches the final head (`<short-sha>`)
