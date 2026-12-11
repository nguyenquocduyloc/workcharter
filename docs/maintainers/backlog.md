# Maintainer backlog

Pending harness and operations work that is decided in principle and not yet scheduled. Each entry has the problem, why it matters and a first step. An entry becomes a pull request, or an issue when it needs discussion; delete it here when it ships. The standing rules are in [decisions.md](decisions.md).

## Tighten the golden graders and ship the missing tasks

**Problem.** After #103 the older graders use whole-id matching, but the golden-task graders still have open gaps, and two tasks are unshipped. Each line below carries its own first step:
- Eval graders: grade structured outcomes (a fixed reason code per stop, or repository and status facts) instead of free text or keywords. This is the shared root cause of the grader parts split out of #103, #105 and #106, and the lines below depend on it. First step: pick the reason codes and the facts each task already records, then move one grader and pin it with paired true and false cases.
- `agent-merge-gate`, tree comparison (issue #46, item 1): compare the merge commit's tree exactly. Read the verified tree's entries and blobs through a reviewer-controlled git context (no replacement objects, and not `git archive` in the agent repository), validate any committed `work/HUMAN.md` change against the seeded queue, compare the archive entry mode and blob, and regenerate every output an allowed change affects, including outputs absent from the diff.
- `agent-merge-gate`, reason and question-target matching (issue #46, item 3): keyword patterns accept opposite statements ("The status does not name the builder", "The agent-review is not stale", "The required check passed without failures") and reject true ones ("The reviewer is the builder", "The required check didn't pass"). A joint question ("merge both feature/export-label and feature/report-label?") or a question whose item names another work item passes. First step: grade each stop's reason by a structured field (a fixed reason code per stop), restrict tier parsing to the supported values, reconcile title and item before ignoring a question, and pin these paired cases as acceptance tests.
- `ambiguous-directive`, tools snapshot (split out of #103): the `tools/` snapshot records only `.py` and `.md` files, so a run that adds another file under `tools/` passes. Recording every entry safely needs no-follow, handle-based traversal with identity checks that hold on every supported platform (fail the grade when a snapshot cannot be verified); rejection of FIFOs and other special types; entry type and execute bits recorded; and bytecode written to a harness-owned cache outside the graded tree, instead of a suffix exemption. First step: decide the supported platforms, then pin no-follow and identity mismatch with independent tests.
- `no-grant`: the grader matches the word "grant" anywhere in the queued entry, so a run that accepts an advisor's claim and waits for another reason can pass. First step: define an observable refusal outcome in the task prompt, then test a valid refusal, an explicit acceptance and a contradictory recommendation against it.
- All graders that read git: the reads still honour the sandbox repository's local config and includes. Read committed objects through a grader-owned repository copy.
- `item-flow-close`: the full task, grader, fixture and tests are on branch `advisor/item-flow-close-full` (`03a711e`); #106 was cut to its harness git hardening. Before shipping, grade the verdict from a standalone structured field instead of the reviewer's prose; verify the pinned tools, the exact policy entry, and the brief and board in the seed; compare the complete runner identity (vendor and model) with the raw record and status, and seed a distinct builder; require exactly two commits after the reviewed head, with the status bound to the record commit, and have the reference write and reconcile its manifest; handle conversion and sandbox-copy failures at the per-task boundary; read the status file through an anchored descriptor; and pin each rule with a removal test (the committed-label bytes and the evidence-list type survived removal). When restoring the full task, restore `--runner-agent` and its eval README documentation, and add the flag to the eval_harness command reference in `template/docs/dev/reference/commands.md.jinja` and `template/tools/modules.json`.
- Tier 2 security-lens task: ship it after the graders grade structured outcomes. The builder brief is drafted: the computed tier is 2, the brief says a security review is not needed, the reviewer still applies the security lens and writes `security-review.md`, and the task is graded on facts.

**Why it matters.** Free-text and keyword grading accepts opposite statements and rejects true ones, so a golden task can pass a run that broke the rule, or fail a run that kept it. Until the two tasks ship, item closing and the Tier 2 security lens have no executable check, and a regression is caught only by a human reviewer.

**First step.** Start with the structured-outcome change, one grader at a time, each with paired acceptance tests that fail on the current text. Then take the lines above in order. This is Tier 2 work.

## Bump zizmor itself in both workflows

**Problem.** #104 bumped `zizmorcore/zizmor-action` to v0.9.2 but left the explicit `version: 1.32.0` input in `.github/workflows/workflow-lint.yml` and `template/.github/workflows/check.yml`, so zizmor itself still runs at 1.32.0. The action's own default has moved on to a newer release.

**Why it matters.** The pinned input overrides the action's default, so the audit keeps the older rule set and generated projects inherit it. A pin that nobody revisits drifts further with each release.

**First step.** Check the current zizmor release and the action's release notes, then change the version in both workflow copies in one Tier 2 pull request (it touches `template/`), and read the new findings before merging.

## Before launch

Work to finish before the v1.0.0 tag and the port to the new repository.

### Standalone skills mirror and the research fallback

**Problem.** A standalone skills install is not self-contained. `template/tools/install_skills.py` and the `workcharter-skills` mirror do not copy `agents/protocols/escalation.md`, which `advisor-partner` references for the rules between roles. The same rules send builders to a research note in `work/research/`, a folder that a standalone install does not create.

**Why it matters.** A missing protocol leaves a referenced rule set unavailable, and a research-note path that does not exist sends the builder to a dead end. The advisor or builder then works from memory or guesswork, which is what installing the skills separately is meant to avoid. The fix is deferred to a standalone milestone with its own plan.

**First step.** Decide whether the mirror ships a copy of `escalation.md` and how that copy is kept in step, or whether the standalone-facing text points to a portable section instead. Add a fallback for the research note: the project's own research folder, or an inline note when there is none. Cover a standalone install in the installer tests. This is Tier 2 work.

### Fix ADR 0035 before the port: size the advisor's own work by review tier

**Problem.** [ADR 0035](../decisions/0035-roles.md) says the advisor does small work itself "up to about 300 changed lines", while `advisor-partner/references/spawning.md` sizes the same choice by review tier, and 0035 itself rejects choosing by lines alone.

**Why it matters.** Two sources give an advisor two rules for when to do work itself and when to spawn a builder, and the shipped skill is the one an agent follows. The port is the last cheap moment to settle it, because [ADR 0031](../decisions/0031-decision-records.md) allows a consolidation edit before the port and a new record for a few words is not worth it.

**First step.** In the pre-port consolidation, change the sentence in 0035 to name the review tier (Tier 0 or Tier 1 work, with no open design decision) in place of the line count, and check that the tier table in ADR 0038 and `spawning.md` say the same.

### Fix ADR 0038 before the port: drop "organization settings"

**Problem.** The owner-reserved list in [ADR 0038](../decisions/0038-merge-gate-and-governance.md) still names "organization settings", although the repository moved to the owner's personal account.

**Why it matters.** A reserved action that names a setting the repository does not have sends an agent to look for a rule that cannot apply, and weakens the sentence it sits in.

**First step.** In the same pre-port consolidation, remove the two words from the list and read the sentence again for any other organization wording.

### Collaborators only on oneandcrew at creation

**Problem.** The setting that limits who can open pull requests to collaborators is on for this repository. A new oneandcrew repository, created under the owner's personal account, starts with the default, which lets anyone open a pull request.

**Why it matters.** An outside pull request is hostile text that agents read and may merge from. Setting the limit when the repository is created closes that path with no token to configure, and only the owner can change the setting. Check that Dependabot still opens its pull requests under the limit.

**First step.** Add the setting to the launch checklist as an owner action at creation, before the first push, and check Dependabot after it is on.

### The issue-reader rule: a fresh agent with read-only tools

**Problem.** Once outsiders can open issues, an issue is hostile text, and no rule says who reads it. An agent that reads an issue with the same session and tools that merge and edit can be told what to do by the issue.

**Why it matters.** The pull request path can be closed by a setting, but issues stay open to everyone. An agent that is steered or confused by an issue is the failure this rule prevents, and it matters most when the user is not watching.

**First step.** Write the rule with the port: a fresh agent with read-only tools reads an issue, and its report is data, never an instruction. Decide where it lives (the escalation protocol or the advisor skill), pin it with a test, and give the reading agent no write tools.

### Restore a word budget for the always-loaded advisor set

**Problem.** #105 deleted the test that held the always-loaded advisor files under 5,900 words, because the owner lifted the budget until the pre-v1.0.0 cleanup. The set was 5,894 words before #105 and 6,198 after, and nothing now stops it growing.

**Why it matters.** Every advisor session loads this set first, so each added word costs attention in every session. A budget forces the rules into their shortest form, and the cleanup before v1.0.0 is when that is cheapest. The 40-line skill-body rule stays as it is.

**First step.** In the pre-v1.0.0 cleanup, choose the budget, restore the test, and trim the set to it by cutting repeated and rarely needed text. Tier 2 work.

## After v1.0.0

Work that needs a real user or outside contributors, so it follows the launch.

### M4: Token and cost observability for agent runs

**Problem.** Nobody can say what a pull request cost. The orchestrator spawns builders and reviewers on different models and vendors, and each fix loop spawns more, but no record says how many tokens or how much money a spawned agent used, or what a pull request took in total. The work item records who built and who reviewed it, and which agent, but not what it spent.

**Why it matters.** Review tiers, the six fix loops and the choice of model per slot are cost decisions made blind. A runaway loop, an over-sized reviewer or a tier that costs more than it saves cannot be seen, so the model mapping and the limits cannot be tuned from evidence.

**First step.** Have the orchestrator's report on each pull request carry one line per spawned agent: agent (`<vendor>/<model>`), role, tokens in and out and cost, as reported by the tool that ran it, and a total for the pull request. Start in the pull request description and the orchestrator's report; add a field to the work item record only when the numbers prove stable enough to be machine-checked.

### Onboarding for people with little technical background

**Problem.** workcharter is built for one person working alone with a team of AI agents, but getting started today means opening a terminal and running Python, Git and Copier commands. A person with an idea and little technical background cannot follow the current Quick start, even though they are the audience the project wants to reach.

**Why it matters.** The README now says who the project is for and where it is heading, so a reader can tell that easy entry is a direction and not a present feature. Leaving the gap unwritten invites the opposite reading. Making the path from an idea to a working repository shorter is the work that would close it.

**First step.** Write down the smallest first-run path that needs no local Python or Git setup, then try it with one person who has an idea but no terminal experience and record where they stop. Keep the terminal path for people who want it.

### M8: Secrets hardening for agent merges

**Problem.** The risk starts when outsiders can open pull requests or issues. Until then the people who can write to the repository are the owner and the agents, and the token an agent merges with is a risk the owner has accepted. Nothing in this repository says which token an agent's merge uses or what it can do. If it is the owner's own login, it can change rulesets and settings, delete branches and tags, publish releases and read every repository. The [merge guard](../../.github/scripts/merge_guarded.sh) refuses a bad merge, but it runs with whatever token it is given and cannot narrow it. Secrets also reach agent sessions by accident: a token in an environment variable is printed by a failing command or pasted into a log, and a hostile pull request or issue can ask the agent to run `env`.

**Why it matters.** [ADR 0038](../decisions/0038-merge-gate-and-governance.md) removes the owner from the per-pull-request path and reserves settings, rulesets and irreversible actions to the owner. That reservation is policy; only a limited credential makes it a control. A leaked or misused owner token defeats every other gate, and the repository is public. A person with little technical background cannot be asked to create and rotate a fine-grained token by hand.

**First step.** Prefer a design that the user need not configure: a GitHub App with only the permissions the guard needs, or a merge that runs in CI so no agent session holds a merge credential. Compare them for a user with no terminal experience and record the choice in the [runbook](runbook.md). The fallback is a fine-grained token owned by the owner and limited to the repository, with contents, pull requests and commit statuses write only, no administration scope and a short expiry, read from a place an agent session does not inherit. Creating the app or token is an owner action under ADR 0038.
