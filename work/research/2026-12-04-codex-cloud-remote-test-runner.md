---
title: Codex Cloud as a remote test runner (Dec 2026)
type: research
status: active
date: 2026-12-04
summary: Observed capabilities and CLI limits of Codex Cloud (codex-cli 0.173.0) and gh workflow-run commands for remote test execution and CI result retrieval.
---
# Research: Codex Cloud as a remote test runner (Dec 2026)

Date: 2026-12-04. Point-in-time notes on using Codex Cloud (`codex-cli 0.173.0`) and GitHub Actions (`gh` CLI) for remote test execution and result retrieval. Unconfirmed items and design inferences are marked explicitly.

## Question

As of December 2026, can `codex cloud` (`codex-cli 0.173.0`) run tests remotely and return reports non-interactively, and which `gh` CLI commands reliably retrieve CI test results for a pushed commit?

## Answer

**Confidence: Medium-High** on subcommands and exit codes observed with `codex-cli 0.173.0` and the `gh` CLI; **Low** on reported CLI environment-discovery issues (`#50182`, `#56350`, issue repository not recorded in the 2026-12-04 notes), which were not confirmed in direct end-to-end testing.  
*What would change this:* A newer `codex-cli` release adding non-interactive log/report retrieval and fixing new-generation environment discovery, or direct verification of issues `#50182`/`#56350`.

1. **Codex Cloud (`codex-cli 0.173.0`) limitations for non-interactive test runs:**
   - Standard cloud environments carry no separate VM charge; model runs count against Codex limits. Docs list public VM sizes at 4 vCPU, 16 GiB RAM, 32 GiB disk (Pro/Business/Enterprise) and 2 vCPU, 8 GiB RAM, 8 GiB disk (Plus/Edu Plus).
   - Tasks execute against a pushed git ref/branch on GitHub, not the local working tree (uncommitted local changes are not included).
   - `codex cloud exec --env <ENV_ID> [--branch <BRANCH>] [--attempts 1-4] <QUERY>` submits a task and prints a task URL without waiting for completion.
   - `codex cloud status <TASK_ID>` prints title, environment, relative time, and diff summary, exiting `1` unless status is `READY`; it does **not** print assistant messages or test output. `codex cloud diff` and `codex cloud apply` show or apply diffs only.
   - Because `0.173.0` has **no non-interactive command to read assistant messages or test reports** (requiring the web UI or TUI) and had two reported open issues on new-generation environment discovery (`#50182`, `#56350`; issue repository not recorded in the 2026-12-04 notes, **unconfirmed**), non-interactive test reporting is not available through the CLI alone and CLI reliability must be verified directly before depending on it.
2. **CI result retrieval via `gh` CLI:**
   - Verified commands for watching and inspecting a workflow run on a pushed commit:
     - `gh run list --workflow test.yml --commit <sha> --json databaseId,headSha,status,conclusion`
     - `gh run watch <run-id> --exit-status` (exits non-zero on failure)
     - `gh run view <run-id> --log-failed` (prints failed step logs)
   - `gh pr checks` exits `8` while checks are pending; `gh pr checks --watch --fail-fast` exits on the first failing check.
   - **Design inference:** `gh pr checks --watch` waits on every check on the pull request, which can include `agent-review` that a builder cannot supply during its test loop; watching the workflow run for the exact head SHA (or `ci-gate` specifically) avoids waiting on review statuses (confirm against the repository's ruleset).

## Evidence

| Claim | Source | Date | Notes |
|---|---|---|---|
| Codex Cloud public VM sizes: 4 vCPU / 16 GiB RAM / 32 GiB disk (Pro/Business/Enterprise) and 2 vCPU / 8 GiB / 8 GiB (Plus/Edu Plus); standard environments have no separate VM charge while model runs count against Codex limits | Codex Cloud documentation table (URL not recorded in 2026-12-04 notes) | 2026-12-04 | Public docs table; URL not recorded in source notes |
| `codex cloud exec` / `status` / `diff` / `apply` behavior, exit `1` unless `READY`, runs on GitHub git ref/branch only, and no non-interactive command for assistant messages or test output | Observed with `codex-cli 0.173.0` | 2026-12-04 | Direct CLI inspection |
| Open issues `#50182` (`codex cloud` reads legacy environment catalogue) and `#56350` (new-generation environments invisible to CLI; model/reasoning-effort overrides silently ignored) | Reported issues `#50182` and `#56350` (issue repository unknown — not recorded in 2026-12-04 notes) | 2026-12-04 | Reported only (**unconfirmed** in direct testing) |
| `gh run list`, `gh run watch --exit-status`, `gh run view --log-failed`, `gh pr checks` exit `8` when pending, `gh pr checks --watch --fail-fast` | Observed with the `gh` CLI | 2026-12-04 | Direct CLI verification; `gh pr checks --watch` `agent-review` caveat is a **design inference** |

## Gaps and risks

- **Missing URLs and issue repository:** The 2026-12-04 notes did not record direct URLs for the Codex Cloud docs table or the repository (unknown — not recorded in the source notes) for issues `#50182` and `#56350`.
- **Unconfirmed behaviors:** Whether `#50182` and `#56350` reproduce in live `codex-cli` runs was unconfirmed and must be tested directly before relying on `codex cloud`.
- **Ruleset verification:** The caveat that `gh pr checks --watch` blocks on `agent-review` was recorded as a design inference to confirm against the repository's live ruleset.
- **Version drift:** Observations are pinned to `codex-cli 0.173.0` on 2026-12-04 and may change in later CLI releases.
