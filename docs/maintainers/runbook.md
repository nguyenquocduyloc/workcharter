# Maintainer runbook

How to work on this repository. The rules and decisions behind it are in [decisions.md](decisions.md); the
limits are in [AGENTS.md](../../AGENTS.md). Commands use `gh api` (the REST API) so they work from any shell.

## Set up and test
```
python3.13 -m venv ../workcharter-venv && . ../workcharter-venv/bin/activate
python -m pip install -r requirements-dev.txt
export PYTHONDONTWRITEBYTECODE=1
python -B -m pytest tests/test_repo_governance.py -q -p no:cacheprovider
```
The full suite runs in CI, not on a maintainer's machine. Open a draft PR early; each push runs `test.yml` on the
merge with `main`. Read the result for the pushed head with `.github/scripts/ci_result.sh`: it waits for the run of
that exact commit and reports `ci-gate` (exit 0 pass, 1 fail with the failing tests and log tail, 2 cancelled,
3 no run). Do not use `gh pr checks --watch`: it also waits for `agent-review`. `tests/conftest.py` refuses a
whole-suite run (a directory, or every test module) outside GitHub Actions; `WORKCHARTER_ALLOW_FULL_SUITE=1` overrides it only when the owner asks. It
catches accidents, not a deliberate opt-out: `--noconftest` skips it like the escape, so do not use it.
Locally, name the test files or tests you need. `pytest.ini` limits a bare `pytest` to `tests/` and sets no
xdist flags, so a local run is serial; add `-n 2` at most. CI passes `-n auto --maxprocesses 8 --dist worksteal`
itself. Root-only tool tests are exercised through a generated project. See
[test performance](test-performance.md#reproduce) for current timings and focused runs.
Try a branch by hand from the template checkout. Pass `--vcs-ref HEAD` to test the branch's committed contents.
Set `default_probe`, `full_probe` and `full_agent_probe` to fresh destinations outside the checkout:

```bash
python -m copier copy --defaults --trust --vcs-ref HEAD \
  --data project_name=DefaultProbe . "$default_probe"
python -m copier copy --defaults --trust --vcs-ref HEAD \
  --data project_name=FullProbe --data profile=full . "$full_probe"
python -m copier copy --defaults --trust --vcs-ref HEAD \
  --data project_name=FullAgentProbe --data profile=full --data merge_policy=agent . "$full_agent_probe"
for probe in "$default_probe" "$full_probe" "$full_agent_probe"; do
  (cd "$probe" && python -B tools/check.py --strict)
  (cd "$probe" && python -B tools/sync_indexes.py --check)
  (cd "$probe" && python -B tools/sync_agents.py --check)
done
(cd "$full_agent_probe" && python -B tools/eval_harness.py --verify-fixtures)
```

For a lean probe, use `--data profile=lean` and run the health and sync checks.

## Gotchas
- **Commit before you test.** The suite and `--vcs-ref HEAD` generate from the committed `HEAD`, so uncommitted
  changes are not tested. Do not switch branch, amend or rebase while a local test or probe runs.
- **Keep scratch files out of the repo:** the venv, probe projects and notes live in a folder outside it.
  `PYTHONDONTWRITEBYTECODE=1` keeps `__pycache__` folders out of the source and probe projects.
- **Do not trust a check that ends in a counting pipe** (`grep -c`, `wc -l`): if the first command fails it still
  prints 0. Use a command with an exit code (`git diff --quiet ... && echo ok`).
- **CI goes stale when `main` moves.** The `pull_request` run tests the merge with the `main` of that moment, and
  `gh run rerun` reuses that old merge commit. When `main` changed something the PR depends on, close and reopen it
  (`gh pr close <N> && gh pr reopen <N>`): the `reopened` run tests the merge with the current `main` on the same
  head, so the review status stays current. Then read the result with `.github/scripts/ci_result.sh <head>`. If
  the merge conflicts, merge `origin/main` into the branch instead; that push makes `agent-review` stale.
- **`mergeable_state` reads `unknown` or null for a while** after `main` moves, and is null in the list endpoint.
  Read the single PR (`pulls/<N>`) and poll every 10 seconds, up to about 2 minutes.
- **Reading Dependabot PR failures:** `gh api repos/nguyenquocduyloc/workcharter/actions/jobs/<job id>/logs` shows
  the log of a failed job. A floor above the Python floor shows up as a `pip install` failure.

## Merge
The general way is in `template/agents/components/`: `review-tiers.md`, `faults.md`, `finish-review.md`, `merge.md`. Only this differs here:

1. **Tier 2 whatever the size:** the files in `.github/sensitive-paths.txt`, that is the merge script, CI, the rules on who may do what, and `copier.yml` with `migrations/`. Every other code change gets a second reader, so at least Tier 1, even a small one with a test. Text goes by what a mistake could cost. Remember that generated projects run what is in `template/` on other people's machines.
2. **Reviewer at Tier 2:** first `openai/gpt-6.3-astra`, then the next strongest that is available.
3. **Post `agent-review`** on the reviewed commit, then merge:
   ```
   .github/scripts/merge_guarded.sh <number> <full commit id>
   ```
   This script takes for granted that agents merge here. Whoever changes `Who may merge` in `AGENTS.md` changes the script too.
   CI must be green here: the script refuses any red check, and GitHub requires `ci-gate` and `agent-review`.
4. **Exit codes:** 0 merged and checked, 1 a call failed (read the pull request first), 2 refused, 3 merged but something afterwards is wrong (do not repeat it, look at `main`).
5. **`main` is broken after a merge:** tell the owner, revert it the same way, `git revert -m 1 <merge commit>`. For a file on the list the script asks for Tier 2 here too, so start a reviewer.

A green `ci-gate` on `main` can mean that the suite was left out because the same files were already green on the pull request. The proof covers files, not the versions of dependencies.

## CI is red
- Read it with `.github/scripts/ci_result.sh <full commit id>`: 0 passed, 1 failed with the log, 2 cancelled, 3 no run. `gh pr checks --watch` waits for the review status too, so it does not end.
- A timeout, or a failure in one matrix part only: `gh run rerun <id> --failed` once.
- Three failures in a row for the same reason: stop pushing, work out the cause.

## Change the template
- Commit first: the tests and `--vcs-ref HEAD` build from the last commit, not from your open files.
- Create one project from `main` and one from your branch with the same answers and compare them with `diff -ru`. Read the difference as somebody with a new project would.
- Entry pages, rules and introductions: let a small or medium model use them on a real task, and a strong one look at permissions and safety.
- Before a text is shortened, somebody other than its author lists the rules it must keep.
- Nothing about this repository may land in a generated project.
- New checks in `check.py`: give them a list, a number, an empty value and the wrong type. What `check.py` accepts, the tool that reads it must accept too.
- A test for a new rule fails on the old code. A test that says something is absent passes for free: say so.

## CI and settings
- **A required check** cannot be renamed in the pull request that needs it. First add the new job and merge it, then the owner changes the ruleset, then remove the old one. The matrix can change freely, because only `ci-gate` is required.
- **Workflows** set `permissions` and name actions by commit id, because a tag can be moved to other code.
- **What GitHub enforces now:** `gh api 'repos/nguyenquocduyloc/workcharter/rulesets?includes_parents=true'`. Only the owner changes it.
- **Dependabot:** read what changes and whether the Python versions still fit, then treat it as any other change.
- **Matrix and Python floor:** update `EXPECTED_CI_CHECKS` in `tests/test_repo_governance.py` with the matrix, and give a Python version all of its parts (`1/N` to `N/N`). For the floor, change the matrix, `README.md`, `CONTRIBUTING.md` and `template/.github/workflows/check.yml` together; `tests/test_supported_versions.py` finds a missed one. The `copier-floor` part finds a test only when it generates through the shared projects, `generate(`, `copier(` or `"copier"` (`tests/conftest.py`).

## Replay historical reviews

1. Pin each historical base and blocked head. Build a private answer key from the original findings on that exact head. Give each expected finding an ID, mechanism, evidence and severity. Freeze the scoring rubric before dispatch.
2. Create independent seeded cases with a private seed key and a clean control from a comparable base. Pin their heads. Score historical, seeded and control results separately. Use the clean control to measure unsupported findings.
3. Reconstruct each round's brief from inputs known at that head. Remove later edits, prior verdicts and clues supplied by fixes. Check that the snapshot has the history, files, tools and permitted source access the brief needs. Give each fresh, read-only reviewer the pinned diff, sanitized brief and selected method revision. Withhold the keys, seed labels, other reviewers' outputs and repository review history. Run the strict reviewer on the same inputs as a control when comparing models.
4. Freeze anonymized review outputs. Give two independent scorers those outputs, the pinned cases and the keys. Keep both scorers blind to reviewer identity and each other's scores. Score each keyed finding by mechanism and severity. Count full matches, partial matches, matches reported below the keyed severity and misses separately. Preserve both scores and reconcile disagreements against the evidence.
5. Classify misses as web when source access prevented a check, setup when the snapshot, brief or tooling prevented it, and method when the reviewer had the needed inputs and still missed it. Record the evidence for each classification, the pinned inputs, model and effort, method revision, tool access, denominators and scorer agreement. Report catch rates by severity along with seed and control outcomes. Treat the answer key as bounded by what the original reviews found.

## Release

Before any work on `v1.0.0`, an agent reads the "Before launch" section of the [backlog](backlog.md) and
reports each entry to the owner as done, open or deferred, with its first step. The `v1.0.0` work starts
only after the owner answers that report: the open entries are done first, or the owner defers them in
writing.

1. Follow [ADR 0040](../decisions/0040-releases-and-versions.md). The owner authorizes
   the release after the required checks and golden eval evidence are accounted for. Verify that all PRs to
   ship are merged and required checks passed on the exact `main` commit to be tagged ([where the evidence is when the
   suite was left out](#merge)). Record the golden
   fixture results and the status of live agent runs. The [eval guide](../../template/agents/evals/README.md)
   explains what each kind of evidence covers.
2. Write the release notes in `release-notes/vX.Y.Z.md` (one file per tag, written before the tag exists). Put
   breaking changes first, with the affected paths and the exact manual steps. For a breaking release, run those steps on a project generated
   from the previous tag before tagging, and paste the result in the PR that adds the notes. From the template
   checkout, with `probe` set to a new directory outside it (the absolute `"$PWD"` matters: a relative source
   path is recorded in the probe and breaks `copier update` there):

   ```bash
   python -m copier copy --defaults --trust --vcs-ref <previous tag> --data project_name=Probe --data profile=full "$PWD" "$probe"
   git -C "$probe" init -q && git -C "$probe" add -A && git -C "$probe" commit -qm "Probe at <previous tag>"
   # add open items of the old shape with the old tools, and commit them
   (cd "$probe" && python -m copier update --defaults --trust --vcs-ref <release commit>)
   # follow the notes literally, then:
   (cd "$probe" && python -B tools/check.py --strict)
   ```

   A Copier migration is optional (ADR 0040): ship one only when it is cheap and safe, and then test
   that it updates a real generated project across the change.
3. Compare the pins in `template/.github/workflows/` with `.github/workflows/` and bump by hand where they differ.
   `workflow-lint` lints both sets. [Read what GitHub enforces](#ci-and-settings) for tag controls.
4. The owner creates and pushes the annotated tag on the verified merge commit. Treat a published tag as
   permanent. Keep its annotation to a summary line and one short paragraph. Set `release_sha` to the full
   verified commit SHA and substitute the release version for `vX.Y.Z`.

   ```bash
   git tag -a vX.Y.Z "$release_sha" -m "vX.Y.Z: short summary" -m "One short paragraph: what changed for generated projects."
   git push origin vX.Y.Z
   ```

5. The owner publishes the GitHub release with the notes from `release-notes/vX.Y.Z.md`, without its
   `## For the maintainer` section. Set `notes` to a new file path outside the checkout:

   ```bash
   sed '/^## For the maintainer/,$d' docs/maintainers/release-notes/vX.Y.Z.md > "$notes"
   gh release create vX.Y.Z --verify-tag --title "vX.Y.Z" --notes-file "$notes"
   ```

   `.github/release.yml` can draft notes from PR labels instead (`--generate-notes`). Keep the generated
   project's `template/CHANGELOG.md` seed pristine.
6. The root README's Quick start uses the latest release by default and names a tag only to show how to pin
   one. Keep `--vcs-ref HEAD` for branch probes, which belong in this runbook. If the Python floor or CI
   policy changed, update `CONTRIBUTING.md` and the notes in the same release.
