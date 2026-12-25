<!-- One topic, branched from main. Leave out a part that has nothing to say. -->
## Summary
<!-- One topic, one short paragraph: what changed and why, plus the base commit on main. A small diagram, tree or diff sketch is welcome when it explains the change faster than prose. -->

## What changed
<!-- Files and behavior changed, whether template/ is touched, and any intentional out-of-scope / follow-ups. -->

## Evidence
<!-- Commands and exact results. Always run `python -m pytest tests/test_repo_governance.py -q` locally and give the full-suite result from CI (`.github/scripts/ci_result.sh`); never run the full suite locally. If template/ changed, include generated-project checks (`check.py --strict`, `sync_indexes.py --check`, `sync_agents.py --check`, `eval_harness.py --verify-fixtures`, `unittest`). -->

## Decisions only the owner can make
<!-- Numbered choices or trade-offs needing owner sign-off. Write "None." if there are none. -->
1.

## Merge danger
<!-- Door type: `two-way` when a revert undoes it cleanly; `one-way` when it migrates data, publishes, deletes, or changes external state. Blast radius in one word, e.g. `low`, `medium`, `high`, or a one-word scope. -->
Door type:
Blast radius:

Tier: <!-- 0, 1 or 2, and in one line what a mistake here could cost: template/agents/components/review-tiers.md -->
