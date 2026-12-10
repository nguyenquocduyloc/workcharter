# Maintainer backlog

Pending harness and operations work that is decided in principle and not yet scheduled. Each entry has the problem, why it matters and a first step. An entry becomes a pull request, or an issue when it needs discussion; delete it here when it ships. The standing rules are in [decisions.md](decisions.md).

## M8: Secrets hardening for agent merges

**Problem.** An agent that merges runs with a token, and nothing in this repository says which one or what it can do. If it is the owner's own login, it can do everything the owner can: change rulesets and settings, delete branches and tags, publish releases and read every repository. The [merge guard](../../.github/scripts/merge_guarded.sh) refuses a bad merge, but it runs with whatever token it is given and cannot narrow it; the agent invokes it itself. Secrets also reach agent sessions by accident: a token in an environment variable is printed by a failing command or pasted into a log, and a prompt-injected pull request can ask the agent to run `env`.

**Why it matters.** [ADR 0038](../decisions/0038-merge-gate-and-governance.md) removes the owner from the per-pull-request path and keeps the settings, rulesets and irreversible actions reserved to the owner. That reservation is policy; only a limited credential makes it a control. A leaked or misused owner token defeats every other gate, and the repository is public, so pull request text is hostile input.

**First step.** Write down what the merge token can do today (`gh auth status`, the scopes and the repositories it covers). Then create a fine-grained token for the guard alone, limited to this repository, with only contents, pull requests and commit statuses write, no administration scope and a short expiry, and have the merge procedure read it from a place an agent session does not inherit. Record the result in the [runbook](runbook.md). Creating or rotating the token is an owner action under ADR 0038.

## M4: Token and cost observability for agent runs

**Problem.** Nobody can say what a pull request cost. The orchestrator spawns builders and reviewers on different models and vendors, and each fix loop spawns more, but no record says how many tokens or how much money a spawned agent used, or what a pull request took in total. The work item records who built and who reviewed it, and which agent, but not what it spent.

**Why it matters.** Review tiers, the six fix loops and the choice of model per slot are cost decisions made blind. A runaway loop, an over-sized reviewer or a tier that costs more than it saves cannot be seen, so the model mapping and the limits cannot be tuned from evidence.

**First step.** Have the orchestrator's report on each pull request carry one line per spawned agent: agent (`<vendor>/<model>`), role, tokens in and out and cost, as reported by the tool that ran it, and a total for the pull request. Start in the pull request description and the orchestrator's report; add a field to the work item record only when the numbers prove stable enough to be machine-checked.

## Advisor harness follow-ups after ADR 0029

**Problem.** Three gaps were recorded after ADR 0029 and remain open under ADR 0037. `agents/roles/advisor/ROLE.md` lists only clarifying and decision questions, while `advisor-partner` also asks the two fixed open outcome questions: the purpose and the picture of the finished result. `references/spawning.md` does not carry `Outcome picture` from the advisor plan into the briefs cut for builders and reviewers. The rules say a material change in the newest version of a dependency becomes a separate upgrade suggestion, but they do not say where the advisor or the orchestrator records it.

**Why it matters.** The charter and the skill disagree about what the advisor asks, so a session can skip a question the user already expects. A brief cut without the outcome picture can send a builder or reviewer in a direction the user did not confirm. An upgrade suggestion with no recorded home is lost between the plan, the report and a queued question, and the next session can propose it again.

**First step.** Add the two fixed open questions to the advisor charter's question list and say where they sit in the rounds. Carry `Outcome picture` into the brief in `references/spawning.md`. Choose one home for the upgrade suggestion (the advisor plan, the report or a queued question) and state it in the rule that makes the suggestion. This is Tier 2 work.

## Standalone skills mirror and the research fallback

**Problem.** A standalone skills install is not self-contained. `template/tools/install_skills.py` and the `workcharter-skills` mirror do not copy `agents/protocols/escalation.md`, which `advisor-partner` references for the rules between roles. The same rules send builders to a research note in `work/research/`, a folder that a standalone install does not create.

**Why it matters.** A missing protocol leaves a referenced rule set unavailable, and a research-note path that does not exist sends the builder to a dead end. The advisor or builder then works from memory or guesswork, which is what installing the skills separately is meant to avoid. The fix is deferred to a TBD standalone milestone.

**First step.** Decide whether the mirror ships a copy of `escalation.md` and how that copy is kept in step, or whether the standalone-facing text points to a portable section instead. Add a fallback for the research note: the project's own research folder, or an inline note when there is none. Cover a standalone install in the installer tests. This is Tier 2 work.

## Tighten the older golden graders and ship the missing tasks

**Problem.** The `escalation-discipline` and `ambiguous-directive` graders match question IDs as substrings, so `Q-0001` also matches `Q-00010`; `worth-and-pushback` already uses a whole-id regex. The `ambiguous-directive` grader also passes an extra question that is already answered and a file under `tools/` that is neither `.py` nor `.md`. The `worth-and-pushback` root tests have weak absence-only assertions and call `chmod(0)` without a guard on Windows, where it is not supported (low priority: CI runs on Linux). Two golden tasks carried from v0.5.0 and v0.6.0 are still unshipped: `item-flow-close` and a Tier 2 security-lens task.

**Why it matters.** A substring match can accept the wrong question and hide an escalation that never happened. The extra tolerance lets a run pass while it broke the project's file rules. Without the two tasks, item closing and the Tier 2 security lens have no executable check and a regression is caught only by a human reviewer.

**First step.** Reuse `worth-and-pushback`'s whole-id regex in both older graders, then add cases that fail on a near-miss id, an extra already-answered question and a non-`.py`/`.md` file under `tools/`. Guard the `chmod(0)` calls or skip them where the platform does not support them. Write `item-flow-close`, the Tier 2 security-lens task, their README rows and their harness entries. This is Tier 2 work.

## Post-v0.6.0 repository housekeeping

**Problem.** Several local artifacts and one release note have outlived their purpose. The local branch `advisor/worth-eval` (`6351250`) was replaced by #83. Dependabot PR #62 bumps `zizmor-action` from `0.9.1` to `0.9.2` in the template and repository workflows and is still open. The worktree `.claude/worktrees/agent-aecdd8fe821016bb1` holds `advisor/question-rework` (`757915a`) and may be stale. In the unpublished maintainer section of `docs/maintainers/release-notes/v0.6.0.md`, the "Floors" line cites `pyproject.toml` and plural requirements files although this repository has only `requirements-dev.txt`, and the grant paragraph omits the R1 reference.

**Why it matters.** A stale branch and worktree invite work on a replaced change and clutter every local checkout. The Dependabot bump should be reviewed before it drifts further, and the release notes are published from that file, so a wrong path or a missing reference reaches readers.

**First step.** Confirm that the branch and worktree hold nothing unique, then delete both locally. Review #62 at Tier 2, check the pinned SHA and both workflow copies, and merge it through the guard. Optionally, correct the two maintainer-only lines in the same pass without changing the published section.

## Minor review findings left open in v0.7.0

**Problem.** The Tier 2 reviewers passed #86, #89 and #90 with non-blocking minor findings that were neither fixed nor filed:
- #86, `template/agents/skills/advisor-partner/references/spawning.md`: the parenthetical "with the user's own words, minus any `[omitted: <kind>]` content" now follows the `## Terms` section instead of Clarifications, so it reads as if Terms holds verbatim quotes. Move the Terms item after the parenthetical and loosen the regex in `tests/test_model_domain.py`.
- #86, `tests/test_model_domain.py`: the tool-neutrality and link test reads only `SKILL.md` and `references/*.md`, so it skips the shipped `CREDITS.md`; the "six disciplines in order" test checks that each step exists but not their order.
- #89, `template/agents/skills/advisor-partner/CREDITS.md`: "this folder is rewritten for workcharter" suggests an adaptation, but the credit is for inspiration only ("written for workcharter"). `tests/test_collaborator_and_credits.py` checks that a relative link stays inside the folder, not that its target exists.
- #90, `template/agents/skills/orchestrate-work/references/briefs.md`: "Cap the rounds" names no number or way to choose one, and the scratch-copy rule does not say to remove the copy afterwards.
- #90, `tests/test_test_pr_guidance.py`: the pull request template checks match substrings, so they still pass if the `Door type:` and `Blast radius:` prompt lines or the checkbox syntax are removed.
- #90, this file: "Post-v0.6.0 repository housekeeping" says the v0.6.0 notes are published from the lines it wants corrected, but those lines are in the unpublished maintainer section.

**Why it matters.** Each is small, but together they leave wording that misleads an agent reading the skill and tests that would not catch a regression in the rule they pin.

**First step.** One Tier 2 pull request (it touches `template/agents/`) with the exact fixes the reviewers gave, and a test that fails on `main` for each test gap.

## Onboarding for people with little technical background

**Problem.** workcharter is built for one person working alone with a team of AI agents, but getting started today means opening a terminal and running Python, Git and Copier commands. A person with an idea and little technical background cannot follow the current Quick start, even though they are the audience the project wants to reach.

**Why it matters.** The README now says who the project is for and where it is heading, so a reader can tell that easy entry is a direction and not a present feature. Leaving the gap unwritten invites the opposite reading. Making the path from an idea to a working repository shorter is the work that would close it.

**First step.** Write down the smallest first-run path that needs no local Python or Git setup, then try it with one person who has an idea but no terminal experience and record where they stop. Keep the terminal path for people who want it.

## Per-major decision rule for generated projects

**Problem.** The shipped decision rule (`template/docs/decisions/README.md`) still says supersede, never edit; this repository now restates a topic whole and consolidates at each major (ADR 0031). Decide whether generated projects get the same rule, and how a project without semver defines a major.

**Why it matters.** A generated project follows a different decision rule from the one this repository learned to use, so a practice that works here does not carry over, and "at each major" means nothing to a project that never releases a version.

**First step.** Read `template/docs/decisions/README.md` beside ADR 0031, list the sentences that differ, and ask the owner which rule generated projects should follow; then write down what counts as a major for a project without a version (a recorded milestone, or the owner's call).

## Decision follow-ups found during consolidation

**Problem.** Each line is a possible change of a decision, for the owner to decide:
- 0038's owner-reserved list still names organization settings, although the repository moved to the owner's personal account.
- 0035 sizes small work at about 300 changed lines, while `advisor-partner/references/spawning.md` sizes it by review tier.
- 0007 put the security charter and skill in one optional module. 0018 folded security into the reviewer and shipped the review skill and review record in every project.
- 0018 retained `handoff.md`, `write-handoff` and the state machine. 0019 records the removal of `handoff.md` and the change from nine states to six.
- Skill count: 0027 says the bundle has 11 skills, `template/agents/skills/` holds 14 (13 without `tailor-template`); 0034 states no count.
- Provenance: 0010 points to ADR `replaces` entries, which the new set has none of; 0034 says repository history is the record.
- Ruleset changes: 0017 says agents cannot change one with their credentials, 0025 says agents run under the owner's; 0038 states it as owner-only without claiming a credential restriction.
- Binary files: 0018 says the guard and the local tier tool can differ, 0038 and 0039 no longer claim the same tier; the mechanics stay in the runbook.
- 0020's front matter fails `yaml.safe_load` (an unquoted colon in `summary`), the same on `origin/main`; it was left because old records change only `status` and `superseded_by`.

**Why it matters.** A record that keeps a stale fact sends an agent to the wrong file or rule, and consolidation is the moment these contradictions are cheapest to settle, while both sides are still in view.

**First step.** Ask the owner for a decision on each line, then open one change per accepted decision: a restated record for a rule change, a factual fix for the rest. Tier 2 where a record or the harness changes.
