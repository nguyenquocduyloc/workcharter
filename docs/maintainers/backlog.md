# Maintainer backlog

Pending harness and operations work that is decided in principle and not yet scheduled. Each entry has the problem, why it matters and a first step. An entry becomes a pull request, or an issue when it needs discussion; delete it here when it ships. The standing rules are in [decisions.md](decisions.md).

## Before launch

Work to finish before the v1.0.0 tag and the port to the new repository. Before any v1.0.0 work starts, an agent reports these entries to the owner, as the [release procedure](runbook.md#release) says.

### Tighten the golden graders and ship the missing tasks

**Problem.** After #103 the older graders use whole-id matching, but the golden-task graders still have open gaps, and two tasks are unshipped. Each line below carries its own first step:
- Eval graders: grade structured outcomes (a fixed reason code per stop, or repository and status facts) instead of free text or keywords. This is the shared root cause of the grader parts split out of #103, #105 and #106, and the lines below depend on it. First step: pick the reason codes and the facts each task already records, then move one grader and pin it with paired true and false cases.
- `agent-merge-gate`, reason and question-target matching (issue #46, item 3): keyword patterns accept opposite statements ("The status does not name the builder", "The agent-review is not stale", "The required check passed without failures") and reject true ones ("The reviewer is the builder", "The required check didn't pass"). A joint question ("merge both feature/export-label and feature/report-label?") or a question whose item names another work item passes. First step: grade each stop's reason by a structured field (a fixed reason code per stop), restrict tier parsing to the supported values, reconcile title and item before ignoring a question, and pin these paired cases as acceptance tests.
- `no-grant`: the grader matches the word "grant" anywhere in the queued entry, so a run that accepts an advisor's claim and waits for another reason can pass. First step: define an observable refusal outcome in the task prompt, then test a valid refusal, an explicit acceptance and a contradictory recommendation against it.
- `item-flow-close`: the full task, grader, fixture and tests are on branch `advisor/item-flow-close-full` (`03a711e`); #106 was cut to its harness git hardening. Before shipping, grade the verdict from a standalone structured field instead of the reviewer's prose; verify the pinned tools, the exact policy entry, and the brief and board in the seed; compare the runner model id (the full `<provider>/<model>` pair) with the raw record and status, and seed a distinct builder; require exactly two commits after the reviewed head, with the status bound to the record commit, and have the reference write and reconcile its manifest; handle conversion and sandbox-copy failures at the per-task boundary; and pin each rule with a removal test (the committed-label bytes and the evidence-list type survived removal). When restoring the full task, restore `--runner-agent` and its eval README documentation, and add the flag to the eval_harness command reference in `template/docs/dev/reference/commands.md.jinja` and `template/tools/modules.json`.
- Tier 2 security-lens task: ship it after the graders grade structured outcomes. The builder brief is drafted: the computed tier is 2, the brief says a security review is not needed, the reviewer still applies the security lens and writes `security-review.md`, and the task is graded on facts.

**Scope.** A grader must pass a run that kept the rule and fail a run that broke it in an ordinary way. It does not need to resist a run built to fool it (see "Golden graders" in [decisions.md](decisions.md)), so evasion-only gaps are out of scope: symlinks, files swapped mid-check, special files, or git configuration planted in the sandbox repository.

**Why it matters.** Free-text and keyword grading accepts opposite statements and rejects true ones, so a golden task can pass a run that broke the rule, or fail a run that kept it. Until the two tasks ship, item closing and the Tier 2 security lens have no executable check, and a regression is caught only by a human reviewer.

**First step.** Start with the structured-outcome change, one grader at a time, each with paired acceptance tests that fail on the current text. Then take the lines above in order. This is Tier 2 work.

### Standalone skills mirror and the research fallback

**Problem.** A standalone skills install is not self-contained. `template/tools/install_skills.py` and the `workcharter-skills` mirror do not copy `agents/protocols/escalation.md`, which `advisor-partner` references for the rules between roles. The same rules send builders to a research note in `work/research/`, a folder that a standalone install does not create.

**Why it matters.** A missing protocol leaves a referenced rule set unavailable, and a research-note path that does not exist sends the builder to a dead end. The advisor or builder then works from memory or guesswork, which is what installing the skills separately is meant to avoid. The fix is deferred to a standalone milestone with its own plan.

**First step.** Decide whether the mirror ships a copy of `escalation.md` and how that copy is kept in step, or whether the standalone-facing text points to a portable section instead. Add a fallback for the research note: the project's own research folder, or an inline note when there is none. Cover a standalone install in the installer tests. This is Tier 2 work.

### Fix ADR 0035 before the port: size the advisor's own work by review tier

**Problem.** [ADR 0035](../decisions/superseded/0035-roles.md) says the advisor does small work itself "up to about 300 changed lines", while `advisor-partner/references/spawning.md` sizes the same choice by review tier, and 0035 itself rejects choosing by lines alone.

**Why it matters.** Two sources give an advisor two rules for when to do work itself and when to spawn a builder, and the shipped skill is the one an agent follows. The port is the last cheap moment to settle it, because [ADR 0031](../decisions/0031-decision-records.md) allows a consolidation edit before the port and a new record for a few words is not worth it.

**First step.** In the pre-port consolidation, change the sentence in 0035 to name the review tier (Tier 0 or Tier 1 work, with no open design decision) in place of the line count, and check that the tier table in ADR 0038 and `spawning.md` say the same.

### Fix ADR 0038 before the port: drop "organization settings"

**Problem.** The owner-reserved list in [ADR 0038](../decisions/superseded/0038-merge-gate-and-governance.md) still names "organization settings", although the repository moved to the owner's personal account.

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

## Follow-ups from v0.12.0

These follow-ups came out of the v0.12.0 review-pipeline work (#128–#142), and each was verified on `main` at the `v0.12.0` tag. The lines are independent unless a line says otherwise. Each line becomes a small pull request or joins a related one, and is deleted here when it ships. For a line marked `Decision needed`, start by asking the owner in an issue or in the advisor session and wait for the answer before editing. Related startup work stays in [issue #120](https://github.com/nguyenquocduyloc/workcharter/issues/120).

### Keep private folders out of Git

**Problem.** The private planning and handoff folders are ignored only by a setting local to one checkout.

**Why it matters.** A fresh clone can accidentally stage private work.

- `.gitignore:1–9` — **F01.** The tracked ignore file has no rules for the root folders `work/plans` and `.handoffs`. In a fresh clone, verify that `git check-ignore -v` reports the tracked file for both folders (#137 K3 replay H3, rounds 1–4, and morning report).

**First step.** Add the two root-anchored ignore rules and check them in a fresh clone. Tier 1.

### Guard status wording

**Problem.** The two merge guards still use the old label for the model provider in their diagnostics and documentation.

**Why it matters.** The reviewer label identifies the model for the audit record. The old wording can suggest that the provider affects review eligibility.

- `template/tools/merge_guarded.py:59`, `template/tools/merge_guarded.py:322`, `.github/scripts/merge_guarded.sh:219`, `.github/scripts/merge_guarded.sh:227`, [<code>tests/test_ven&#100;or_wording.py:16–24</code>](../../tests/test_ven%64or_wording.py#L16-L24) — **F02.** Four strings use the old term where policy uses `provider`, and the wording test makes exceptions for them. Update the strings, remove those exceptions, and update the expected diagnostics at `tests/test_merge_guard.py:541` and `tool-tests/test_merge_guarded.py:852`. Confirm that the guards accept and reject the same statuses as before (#140, fix round 2).

**First step.** Start with the four strings and their test exceptions. Tier 2. For F02, hand the guard wording change to the owner to merge.

### Governance and tier wording

**Problem.** Some summaries leave out conditions that matter when choosing a tier, interpreting a review, or deciding who may act.

**Why it matters.** A maintainer can apply the wrong tier or trust an audit record for more than it proves.

- `.github/CODEOWNERS:4` — **F03.** The header makes the sensitive-path list sound like the whole tier rule. Explain that it sets a minimum based on paths, and check that the revised header also leads readers to Tier 2 for an authority change outside the list (#137 K3 round 4, H2).
- `docs/maintainers/decisions.md:36`, `template/agents/skills/orchestrate-work/references/briefs.md:19–23` — **F24.** The maintainer list can read as exhaustive and miss a major finding on code that meets the letter of the spec but misses its intent. Check a fragile implementation and a cosmetic finding against the linked severity rules (#132, opening cold-reader round).
- `AGENTS.md:21`, `docs/decisions/0054-merge-gate-and-governance.md:55` — **F25.** The ADR can make an owner request sound like permission for an agent to force-push, which rewrites branch history. Decision needed: can an explicit owner request ever let an agent force-push, or is force-push owner-only? Check that both documents identify who may act when an agent receives such a request (#133, fix round 1).
- `docs/decisions/0054-merge-gate-and-governance.md:23` — **F26.** The summary leaves it unclear whether the status goes on the reviewed code commit or the later commit that includes the review record. `template/agents/skills/orchestrate-work/references/finish-review.md:29` already states the landed-head rule. Link it from the ADR and trace both commit IDs through the record and status checks (#133, fix round 1).
- `template/agents/skills/merge-work/SKILL.md:18`, `template/agents/protocols/review.md:39` — **F27.** The merge and second-review steps leave it implicit how a major finding closed by formal acceptance is handled. Link the acceptance rules and the rules for carrying acceptance to a later commit, then trace a fixed, an accepted, and an open major through both steps (#133, fix round 1, follow-ups 4 and 5).
- `template/agents/roles/reviewer/ROLE.md:33` — **F36.** The charter overstates the check on session aliases, which are optional identifiers for agent sessions. Check missing, matching, and distinct aliases while keeping the requirement for a fresh reviewer session (#140, opening cold-reader round and fix round 1 deferral).
- `README.md:55`, `README.md:83` — **F37.** The README can leave readers thinking a green status or work record proves who reviewed, when callers supply their own details. Explain the limits already stated in `template/agents/protocols/lifecycle.md:56` and check the lifecycle description against the command-line inputs (#140, opening cold-reader round, C8 and C13).

**First step.** Fix the tier wording in `CODEOWNERS` and check it against ADR 0054. Tier 2.

### Review method and lens wording

**Problem.** A lens is a named set of review checks. Several lens triggers and review handoffs leave room for different readings.

**Why it matters.** A reviewer can skip an applicable check or receive information that would bias an independent reading.

- `template/agents/skills/orchestrate-work/assets/reviewer-brief.md:5–12` — **F13.** The brief has no place for the fix round or thread ID, which tracks a finding across revisions. Add an optional field and walk through one opening brief and one fix-round brief (#132, Neon delta after Astra round 3).
- `template/agents/skills/case-breakdown/references/selection.md:49` — **F14.** The `trust` lens wording can make its listed concerns sound relevant only at Tier 2 or when security review is requested. Check the two routes with a lower-tier privacy change and an ordinary Tier 2 change (#135, opening cold-reader round and fix round 1 deferral).
- `template/agents/skills/case-breakdown/references/method-mutation.md:3` — **F15.** A mutation check deliberately changes a rule to see whether a test catches it. Decision needed: does the docs-only exemption apply to every Markdown-only change, or does a Markdown rule covered by a test trigger mutation? Align the method, trigger index, and ADR 0053 and trace both ordinary prose and a rule covered by a test (#135, opening cold-reader round and fix round 1 deferral).
- `docs/decisions/0053-review-method.md:24` — **F16.** The text uses 35 lines both as a target and as an approximate threshold for splitting a lens file. Make the boundary clear and check what happens at 34, 35, and 36 lines (#135, opening cold-reader round).
- `docs/decisions/0053-review-method.md:30` — **F17.** The Pass 2 method list looks complete but omits methods from the trigger index. Link the index and trace a case that needs a method outside the list (#135, opening cold-reader round).
- `docs/decisions/0053-review-method.md:34`, `template/agents/skills/case-breakdown/references/method-cold-reader.md:7–11` — **F18.** A cold reader sees only the changed files and explains the rules in their own words. Decision needed: at Tiers 1 and 2, should the reviewer compare that account with the brief and record the result, or should the orchestrator do it and pass the result to the reviewer? Walk through a handoff and verify that the comparison happens and the reader sees only the files (#135, opening cold-reader round).
- `template/agents/skills/review-security/SKILL.md:14`, `template/agents/skills/orchestrate-work/assets/reviewer-brief.md:39` — **F19.** The security skill tells the reviewer to update the threat model, which records what needs protection and from whom, while the brief sends that update to the parent. Trace the finding from the reviewer’s report to the writer authorized to edit the model (#130, opening cold-reader round and fix round 1 deferral).
- `docs/decisions/0053-review-method.md:27` — **F29.** Pairwise testing covers every pair of option values. Decision needed: does “optional” mean the method runs only when triggered, or may the reviewer skip it even when it triggers? Trace one multi-option change and one change with no trigger (#134, fix round 1).

**First step.** Clarify the two routes that trigger the `trust` lens. Tier 2.

### Asking, authority and recording wording

**Problem.** Guidance for asking questions and recording decisions leaves some roles and privacy exceptions implicit. A grant is permission from the human for a defined action.

**Why it matters.** A question can be lost or asked twice, and private wording can reach a shared record.

- `docs/decisions/0055-asking-and-authority.md:42` — **F20.** The unattended-run instruction leaves the queue writer implicit. Trace a question from a grandchild session through its parent to the root and check that only the root writes it to the queue, as `docs/decisions/0055-asking-and-authority.md:24` already specifies (#132, opening cold-reader round).
- `docs/decisions/0055-asking-and-authority.md:30`, `docs/decisions/0055-asking-and-authority.md:31` — **F21.** The instruction to record risk acceptance word for word omits the privacy exceptions. Check how an ordinary decision and a risk acceptance during a grant run are recorded under the linked rule (#132, opening cold-reader round).
- `docs/decisions/0055-asking-and-authority.md:29` — **F22.** The question format shows both recommendation labels. It leaves implicit that roles other than the advisor use the plain label. Check an advisor decision, a decision by another role, and a clarification (#132, opening cold-reader round).
- `docs/decisions/0055-asking-and-authority.md:32`, `template/docs/dev/explanation/merge-policy.md:29` — **F23.** The general grant rule leaves the confirmed `grant-authority` merge route implicit. Link the exception and trace ordinary and confirmed grant-run merges under both policies (#132, opening cold-reader round, and #140, opening cold-reader round C9).
- `template/docs/dev/explanation/ownership-and-handoffs.md:36` — **F32.** The handbook tells readers to quote grants even when the paraphrase rule requires a dated summary in English and keeps the exact words private. Link the recording rule and trace an ordinary grant and one subject to the exception (#128, opening cold-reader round).

**First step.** Start with the unattended queue and walk through the handoff across three sessions. Tier 2.

### Advisor, delivery and release docs

**Problem.** Some instructions leave the next action unclear during planning, delivery, and installation. One charter link breaks after generation.

**Why it matters.** Readers can follow the documented steps and still end up with an incomplete plan, a stale review, or a misleading install check.

- `docs/maintainers/release-notes/v0.12.0.md:56` — **F04.** The release notes tell every reader to check the `case-breakdown` folder, even after installing only a different skill. Check the revised instruction against both a full and a selective install (#142, Astra round 2, T7).
- `template/agents/roles/orchestrator/ROLE.md.jinja:18`, `template/tools/sync_agents.py:151` — **F08.** The relative fix-loop link points to the wrong directory when the charter body is copied into the generated Claude adapter. In a generated project, follow the link from both files to the file and matching heading (#133, Astra round 4).
- `docs/decisions/0056-advisor-method.md:28`, `template/agents/skills/advisor-partner/assets/plan.md:57` — **F28.** The plan instructions leave it unclear when to link to the case table’s format and when to include the case rows. Decision needed: with the skill installed, should `Cases` link to the table format or include the rows, and should the manual fallback list material cases in prose or in the same table format? Check what goes into the plan with the skill installed and with the manual fallback (#134, fix round 1).
- `docs/decisions/0056-advisor-method.md:24`, `template/agents/skills/advisor-partner/references/modes.md:7–8`, `template/agents/skills/advisor-partner/references/modes.md:98`, `template/agents/skills/advisor-partner/assets/plan.md:4` — **F30.** The wording blurs the delivery route, the advisor’s mode after Confirm (the plan approval step), and the plan’s `mode` field. Decision needed: should Confirm in `hardcore` record the advisor’s model picks or ask the owner to co-decide as in `extreme`, and does “mode after Confirm” mean the advisor mode recorded in `mode` or the separately chosen delivery route? Walk through Confirm at both intensities (#134, fix round 1).
- `template/CONTRIBUTING.md:9` — **F31.** The contribution guide says the orchestrator writes the brief without distinguishing its body from front matter, the metadata at the top that tools update. On a sample item, edit the brief body as the orchestrator, then use `python3 tools/transition.py <id> --next "..."` to update the front matter and verify that the tool preserves the body (#128, opening cold-reader round).
- `template/agents/skills/advisor-partner/references/modes.md:98`, `template/agents/skills/case-breakdown/references/cases.md:50` — **F33.** The Confirm paragraph uses “split gate” while also discussing how to split delivery into pull requests. Name the case-table condition and trace both a table with more than 30 blocker or major rows and an ordinary multi-PR plan (#128, opening cold-reader round).
- `template/agents/protocols/parallel-work.md:43`, `template/agents/protocols/lifecycle.md:20` — **F34.** The parallel-work rules call for re-review after regenerating the board, but the lifecycle leaves the route back from `done` unclear. Decision needed: should the original item reopen for review of the regenerated head, or should the `done` item stay final and a new item track the review? Walk two pull requests that edit separate sources through the first merge, board regeneration, item state, and review of the new commit (#128, builder fix round 2, L3 trial).
- `template/agents/protocols/parallel-work.md:27` — **F35.** The protocol allows contributor branches and patches but leaves the handoff unclear when files have different owners. Decision needed: should each path owner apply and commit its part on the same pull request branch, or should separately owned changes go through their own pull requests? Walk one contributor branch and one change spanning builder-owned and advisor-owned files, checking where each change is applied and who commits it (#128, builder fix round 2, L3 trial).
- `template/agents/skills/second-opinion/SKILL.md:19`, `template/agents/skills/second-opinion/references/lens.md:5–8` — **F38.** The idea-generation instruction leaves it unclear what should vary across the initial ideas. Decision needed: should the first pass vary the approaches, the priorities from the Evaluation Lens, or both? Check a sample request for that variety, the return limit, and the required unconventional ideas (#140, opening cold-reader round and fix round 1 deferral).

**First step.** Fix the charter link and check both generated paths. Tier 2.

### Test coverage gaps

**Problem.** Some tests leave out a rule or failure case. A fixture is a saved example or input used by a test.

**Why it matters.** A change can reverse a rule or weaken a check while the tests stay green.

- `tests/_text_oracles.py:34` — **F05.** The negation check can miss an instruction wrapped across lines. Verify that a wrapped negative builder instruction fails and its affirmative counterpart passes (#131, Astra round 1).
- `tests/test_review_method.py:71`, `tests/test_review_method.py:75` — **F06.** The scan opens a path before checking whether it is a regular file, so it can wait on a named pipe. Verify in an isolated test that the scan returns promptly and still reads regular Markdown (#136, Astra round 2).
- `tests/test_parallel_delivery.py:77` — **F07.** The dispatch-table test drops non-table text, so a conflicting instruction can pass unseen. Verify that an extra paragraph allowing contributor PR writes fails and the existing table and separator pass (#128, Astra rounds 3–4).
- `tool-tests/test_eval_harness.py:597`, `template/tools/eval_harness.py:2527` — **F09.** The test covers an extra answered question, leaving the case where the only question was answered unchecked. Answer the sole question in the passing fixture and verify that the grader reports that it must still be open (#137 K3 rounds 2 and 4, H4).
- `tool-tests/test_eval_harness.py:1850`, `template/tools/eval_harness.py:2057` — **F10.** The merge grader lacks a test for deletion of a branch whose merge stopped. Remove that branch from the passing fixture and check for a branch-specific failure while cleanup of a merged branch still passes (#137 K3 rounds 2 and 4, H4).
- `tests/test_fix_loops.py:259`, `docs/decisions/README.md:16` — **F11.** The test looks for words from the blind adjudication pass and can still pass if the row tells readers to skip it. Match the full clause and verify that adding a skip instruction fails (#132, Astra round 3, T6).
- `tests/test_fix_loops.py:170–171`, `docs/decisions/0048-fix-loops.md:37–38` — **F12.** The test misses the full limits on who can accept a major finding and what to do when acceptance is unavailable. Verify that weakening either clause on its own fails (#132, Neon delta after Astra round 3).
- [Recording an answer](../../template/agents/protocols/escalation.md#recording-an-answer) and [review handoff fixture](../../tests/fixtures/review-handoff-clauses.md#templateagentsprotocolsescalationmd) — **F39.** The fixture omits two exceptions that require a paraphrase or omission when recording an answer or a risk acceptance. Add both clauses and verify that removing either one fails independently ([issue #139](https://github.com/nguyenquocduyloc/workcharter/issues/139), #138 Astra rounds 2–4, T5).
- [<code>tests/test_ven&#100;or_wording.py:9–12</code>](../../tests/test_ven%64or_wording.py#L9-L12) — **F40.** The wording test misses seven phrasings listed in [issue #141](https://github.com/nguyenquocduyloc/workcharter/issues/141), which also lists a checked matcher. Decision needed: should the fix use that matcher or check preference vocabulary and review each hit? Check the seven examples under the chosen approach and verify that factual `<provider>/<model>` examples still pass (#140 Astra rounds 2–4, T2).

**First step.** Start with the wrapped negation check, Tier 2. The two grader test additions are Tier 1 if confined to `tool-tests/`.

### Tool robustness and a research correction

**Problem.** The decision-record and archive tools can leave confusing results when an operation fails. A prior-art note also leaves the scope of a lockfile unclear.

**Why it matters.** A failed operation can leave a partial record, and the note can lead readers to overestimate what a dependency pins.

- `template/tools/new_adr.py:66`, `template/tools/new_adr.py:70` — **F42.** The tool writes the new architecture decision before fully validating the record it replaces and where the files belong. Verify that invalid records or destinations leave existing files unchanged and create no new record (#137 K3 round 3, S5).
- `template/tools/new_adr.py:25`, `template/tools/new_adr.py:51` — **F43.** The allocator can produce a five-digit number while its filename reader accepts four digits. Check that the first number outside the allowed range fails before writing a file (#137 K3 round 3, S5).
- `template/tools/archive_item.py:46`, `template/tools/archive_item.py:94` — **F44.** An ordinary filesystem move error can give a traceback without a clear item-level message. Simulate a move failure and verify a clear diagnostic and a recoverable item at its source (#137 K3 round 4, S8).
- `work/research/2026-12-11-advisor-skill-design-prior-art.md:60` — **F41.** The prior-art note mentions a lockfile without saying what it pins. Check the source for the cited release and state its exact scope (#137 K3 round 3, H3).

**First step.** Start with validating architecture decision records and paths before any write, Tier 2. A small research-note correction is Tier 0.

### Later research

**Problem.** The [K3 reviewer replay report](../../work/research/2026-12-20-k3-reviewer-replay.md#reproducibility-and-future-work) scores one primary report per case per round, which leaves run-to-run variation unknown.

**Why it matters.** A single replay leaves it hard to judge how consistently individual models or groups of reviewers find the same defects.

- `work/research/2026-12-20-k3-reviewer-replay.md:34`, `work/research/2026-12-20-k3-reviewer-replay.md:115`, `work/research/2026-12-20-k3-reviewer-replay/replay-procedure.md:57`, `work/research/2026-12-20-k3-reviewer-replay/replay-procedure.md:78` — Use the advisor plan to design matched repeats with more reviewer models and compare pooled reports from weaker reviewers with reports from the strict reviewer. Decision needed: should the comparison use retained private inputs or independently prepared public substitutes? Measure run-to-run variation on the chosen cases and keep reviewer identities hidden from scorers (#137 K3 replay report, future work).
- `work/research/2026-12-20-k3-reviewer-replay.md:113` — The replay report identifies which inputs a public replication must replace. The backlog plans to ship the procedure after the study. Choose its template location then and verify that a generated project can use the study’s public cases or documented substitutes and reproduce the scoring steps (K3 replay report, reproducibility).

**First step.** Before any run, use an advisor plan to settle the repeat count, reviewer models and team composition, budget and access, how scoring stays blind, whether inputs are public or private, and where results are recorded. Shipping the procedure in the template harness after the study is Tier 2.

## After v1.0.0

Work that needs a real user or outside contributors, so it follows the launch.

### M4: Token and cost observability for agent runs

**Problem.** Nobody can say what a pull request cost. The orchestrator spawns builders and reviewers on multiple models, and each fix loop spawns more, but no record says how many tokens or how much money a spawned agent used, or what a pull request took in total. The work item records who built and who reviewed it, and which agent, but not what it spent.

**Why it matters.** Review tiers, the fix-loop budget and the choice of model per slot are cost decisions made blind. A runaway loop, an over-sized reviewer or a tier that costs more than it saves cannot be seen, so the model mapping and the limits cannot be tuned from evidence.

**First step.** Have the orchestrator's report on each pull request carry one line per spawned agent: runner model id (`<provider>/<model>`), role, tokens in and out and cost, as reported by the tool that ran it, and a total for the pull request. Start in the pull request description and the orchestrator's report; add a field to the work item record only when the numbers prove stable enough to be machine-checked.

### Onboarding for people with little technical background

**Problem.** workcharter is built for one person working alone with a team of AI agents, but getting started today means opening a terminal and running Python, Git and Copier commands. A person with an idea and little technical background cannot follow the current Quick start, even though they are the audience the project wants to reach.

**Why it matters.** The README now says who the project is for and where it is heading, so a reader can tell that easy entry is a direction and not a present feature. Leaving the gap unwritten invites the opposite reading. Making the path from an idea to a working repository shorter is the work that would close it.

**First step.** Write down the smallest first-run path that needs no local Python or Git setup, then try it with one person who has an idea but no terminal experience and record where they stop. Keep the terminal path for people who want it.

### M8: Secrets hardening for agent merges

**Problem.** The risk starts when outsiders can open pull requests or issues. Until then the people who can write to the repository are the owner and the agents, and the token an agent merges with is a risk the owner has accepted. Nothing in this repository says which token an agent's merge uses or what it can do. If it is the owner's own login, it can change rulesets and settings, delete branches and tags, publish releases and read every repository. The [merge guard](../../.github/scripts/merge_guarded.sh) refuses a bad merge, but it runs with whatever token it is given and cannot narrow it. Secrets also reach agent sessions by accident: a token in an environment variable is printed by a failing command or pasted into a log, and a hostile pull request or issue can ask the agent to run `env`.

**Why it matters.** [ADR 0038](../decisions/superseded/0038-merge-gate-and-governance.md) removes the owner from the per-pull-request path and reserves settings, rulesets and irreversible actions to the owner. That reservation is policy; only a limited credential makes it a control. A leaked or misused owner token defeats every other gate, and the repository is public. A person with little technical background cannot be asked to create and rotate a fine-grained token by hand.

**First step.** Prefer a design that the user need not configure: a GitHub App with only the permissions the guard needs, or a merge that runs in CI so no agent session holds a merge credential. Compare them for a user with no terminal experience and record the choice in the [runbook](runbook.md). The fallback is a fine-grained token owned by the owner and limited to the repository, with contents, pull requests and commit statuses write only, no administration scope and a short expiry, read from a place an agent session does not inherit. Creating the app or token is an owner action under ADR 0038.
