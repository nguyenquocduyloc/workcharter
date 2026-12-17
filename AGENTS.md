# workcharter

A Copier template for agent-ready repositories (one human, several AI agents). This file is for agents working on the template itself. It is not copied into generated projects: Copier copies only `template/`, and a generated project's own root file comes from `template/AGENTS.md.jinja`.

The human owner sets direction and policy. Agents implement, review and merge under the hard rules below.

## Commands
- Set up: `python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt`
- The full suite runs in CI, never on the owner's machine. Open a draft PR early, push per logical step, and read the result for the pushed head with `.github/scripts/ci_result.sh` (exit 0 pass, 1 fail with the failing tests and log, 2 cancelled, 3 no run); never `gh pr checks --watch`, which also waits for the review status. The reviewer posts that status (a builder only at Tier 0). `tests/conftest.py` refuses a whole-suite run (a directory, or every test module) outside GitHub Actions. Locally run only named tests: one file or test, serial or `-n 2`, each command under about a minute, e.g. `python -m pytest tests/test_repo_governance.py -q`. The suite generates real projects and runs each one's `check.py --strict`, the shipped unit tests once, and a `copier update`.
- When CI fails: read the script's output, fix, push, run it again. After three failures in a row on one topic, stop and report the failing tests and the run link. A known flake (a timeout, or one matrix leg only) gets one `gh run rerun <id> --failed` that does not count.
- Try the template by hand: `copier copy --trust --vcs-ref HEAD . <dir>`. Always pass `--vcs-ref HEAD`: without it Copier builds from the latest release tag, so you would test the tag, not your branch.

## Where things are
- `template/`: everything generated into projects. Nested rules load when you work there: `template/agents/AGENTS.md`, `template/tools/AGENTS.md`, `template/docs/AGENTS.md`, `template/work/AGENTS.md`.
- `copier.yml`: questions, exclusions, post-generation tasks. `tests/`: template-level tests. `.github/`: this repo's own CI, not copied.
- Why it is built this way: the ADRs in `docs/decisions/` and `README.md`.
- Maintainer notes (standing rules and decisions, how to review, merge and release): `docs/maintainers/decisions.md` and `docs/maintainers/runbook.md`. Not copied into generated projects.
- Research notes (sanitized evidence behind design discussions; not copied into generated projects): `work/research/`.

## Hard rules
1. Never push to `main`, never force-push. An agent merges only through `.github/scripts/merge_guarded.sh`, and only when `ci-gate` and the `agent-review` commit status on the exact head are green, using a merge commit pinned to that head (no squash, no rebase). Only a head branch in this repository is eligible; a fork never is. The policy and its review tiers are [ADR 0043](docs/decisions/0043-merge-gate-and-governance.md). The owner changes rulesets and other settings; when the guard refuses (exit 2), fix the cause and retry, or leave the merge to the owner when the cause is the owner's (rulesets, settings). On any other non-zero exit, do not retry blindly: follow the runbook's Merge section.
   - Irreversible actions need the owner's explicit request. The owner's request may be in the session or in any record the owner wrote themselves (including their own pull request comment); an agent never copies the owner's verbatim words into a committed file, a commit message, or any pull request or issue text it writes, and records only the one-line dated English paraphrase there (the action, its scope and the date of the owner's approval); the verbatim words stay in the session, the owner's own record, or a private, git-ignored record. An ordinary merge is not irreversible: a merge commit can be reverted, and the merge gate (`ci-gate` and `agent-review` at the PR's computed tier) covers it.
2. One topic per PR, branched from `main`, not stacked. The description lists what changed, the evidence (commands and results) and the decisions only the owner can make.
3. Changes to the agent harness are Tier 2: `template/agents/`, `template/AGENTS.md.jinja`, this file, `CLAUDE.md`, `.github/CODEOWNERS`, `.github/scripts/merge_guarded.sh`, `.github/workflows/` (all workflows) and `.github/dependabot.yml`.
   - Tier 2 needs a reviewer from a different vendor than the builder, plus a security lens. The reviewer posts `agent-review` on the exact head with the tier and the reviewer's vendor/model named; see ADR 0043.
   - The paths above are the agent harness part of `.github/sensitive-paths.txt`. That file, which the guard reads from trusted `main`, decides which paths are sensitive; it also lists, for example, `copier.yml`, `tests/` and `docs/decisions/`. The tier also follows deleted or renamed files, binary files and size (rule 4).
   - `.github/CODEOWNERS` names the accounts, but required approvals are zero and no Code Owner review is required (ADR 0043): the gate is `ci-gate` plus `agent-review`.
   - A push after `agent-review` makes it stale: the reviewer posts a new status for the new head before a merge.
4. Any other PR gets the review its computed tier requires (ADR 0043). `template/tools/review_tier.py` computes the tier from the diff, with `.github/sensitive-paths.txt`. To decide a review, run the tool with the default branch's copies of both, not the PR's own, and `--head` set to the PR's head sha. Tier 2 is any sensitive path, any deleted or renamed file, any binary file or more than 300 changed lines: a reviewer from a different vendor plus a security lens. Tier 1 (at most 300 changed lines, no Tier 2 trigger) is any non-Markdown file or more than 50 changed lines: an independent reviewer in a fresh context, of the same vendor as the builder. Tier 0 is everything else (a Markdown-only change of at most 50 changed lines with no sensitive path and no deleted or renamed file): the builder's self-check. The reviewer posts the `agent-review` commit status on the exact head. A builder never reviews its own work above Tier 0. The tier comes from the diff; the orchestrator may raise it, never lower it.
5. Everything under `template/` ships to every generated project: keep this repo's own notes out of it. This repo's ADRs live in `docs/decisions/` and never ship: take the next number as ADR 0031 says (the largest in `docs/decisions/` and `docs/decisions/superseded/`, plus one) and check open PRs for the same number first.
6. New workflows set `permissions` and pin actions to commit SHAs.

## Gotchas
- Do not trust a check that ends in a counting pipe (`grep -c`, `wc -l`): if the first command fails it still prints 0. Use a command with an exit code.
