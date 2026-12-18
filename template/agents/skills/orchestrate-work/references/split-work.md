# Splitting work into pull requests and waves

Read this reference on demand when planning a confirmed brief across pull requests or contributors: by the orchestrator at step 2 of `orchestrate-work`, and by the advisor before Confirm. It applies the inter-role rules in `agents/protocols/parallel-work.md` and the quota rule in `SKILL.md` step 2.

## When to split

- Keep a small, cohesive change as one vertical pull request.
- Split when a confirmed brief spans independent vertical slices, mixes contract or shared-file changes with downstream consumers, or exceeds what one pull request or one builder should carry.
- Hard or blocked work runs sequentially, never speculatively in parallel.

## Core rules

- **Vertical slices in waves.** Default to vertical pull requests (code, tests, and docs together in one pull request), delivered in waves.
- **Contracts and shared files first (Wave 1).** Only work that depends on a contract or shared file (interfaces, schemas, shared configuration, shared indexes, or serialized decision-record restatements) waits for it to merge; disjoint slices may run beside Wave 1 (`agents/protocols/parallel-work.md`).
- **Serialize decision-record restatements and shared indexes.** Pull requests that restate decision records or edit the same shared index file never run at once: each starts after the previous one merges. Allocate record numbers only when each pull request is built, after checking existing records and open pull requests.
- **Split by declared boundary; sequence overlaps.** Dispatch builders in parallel only when their write scopes do not overlap. Never let two builders edit the same file and hope to resolve conflicts at merge: overlapping files are sequenced (when tracking items, mark the later item `blocked` waiting on the earlier merge).
- **One integrating builder per multi-contributor pull request.** Under `agents/protocols/parallel-work.md`, when several contributors work inside one pull request (for example across code, tests, and docs), each contributor works in its own worktree on its own contributor branch or returns a patch; only the integrating builder commits to the pull request's branch and writes shared or overlapping files (contributors supply changes to them as patches), holds the branch and work item (when tracked), integrates every contribution, and runs the full self-check before handing off to review.
- **One author per normative rule across files.** Under `agents/protocols/parallel-work.md`, each normative rule has one home, written by one author in one pull request; other files point to that home instead of restating it, while path ownership still decides who commits each file.
- **Quota-aware parallelism.** Follow `SKILL.md` step 2 for declared agent caps, stopping new agent launches at the 80% window threshold while running work finishes and is reported, reporting the reset time, and pausing strict review without substitution.

## Dispatch table

| Situation | Split and wave order | Parallel vs sequential | Ownership and self-check |
|---|---|---|---|
| Small cohesive change | One vertical pull request (code, tests, docs) | Sequential (one builder) | Builder runs full self-check |
| Contract or shared file plus downstream slices | Wave 1: contract and shared files PR; Wave 2+: dependent vertical PRs | Disjoint PRs may run beside Wave 1; dependent Wave 2 PRs run in parallel within quota after Wave 1 merges | Dependent slices start after Wave 1 merges; each PR checks its slice |
| Policy or rule-text change across files or decision-record restatements | One PR per topic; serialize decision-record restatements and shared index edits | Sequential (each starts after previous merges) for shared indexes and numbering; parallel only when files and rules are disjoint | One home and one author per normative rule (`parallel-work.md`); path ownership governs commits; check open PRs before allocating numbers |
| One vertical PR with several contributors | Shared and contract files first, then disjoint file contributors, then integration | Contributors use own worktrees/branches or send patches; shared/overlapping files via integrator | One integrating builder holds item and PR branch, commits to it, writes shared/overlapping files, runs full self-check |
| Overlapping files or hard or blocked work | Dependent slices wait for upstream merge | Sequential | Mark later work `blocked` on upstream merge |
| Independent PRs at different stages | Review of one PR while building a disjoint PR | Parallel within quota (`SKILL.md` step 2; one strict reviewer at a time) | Pause strict step on quota limit and report reset time |

## Worked examples

### Example 1: Code feature (shared schema plus two consumers)

A confirmed brief adds a new notification payload schema, updates two independent delivery adapters (`email` and `webhook`) with unit tests and user docs, and registers both in a shared adapter index.

- **Wave 1 (contract and shared registry PR).** One builder defines the notification payload schema, updates the shared adapter registry or hook contract, and adds contract tests and reference docs. Merge Wave 1 before starting dependent Wave 2 adapters (disjoint PRs elsewhere in the brief may run beside Wave 1).
- **Wave 2 (two vertical PRs in parallel).** In separate worktrees within quota limits, builder A delivers the `email` adapter, its tests, and its docs; builder B delivers the `webhook` adapter, its tests, and its docs. Their files do not overlap.
- **Inside one large PR (optional split).** If the `email` slice splits code and test/doc writing across two contributors inside one PR, each contributor works in its own worktree on its own contributor branch or sends a patch; one integrating builder holds the PR branch and item, commits to the PR branch, writes any shared fixture or config (from contributor patches), and runs the full self-check before review.

### Example 2: Policy or rule-text change across several files

A confirmed brief changes a governance rule across a protocol, a skill reference, contributor docs, and two decision-record restatements that both update the shared decisions index.

- **Single rule author.** Give the normative rule one home written by one author in one PR, and have the skill reference and contributor docs point to that home instead of restating it; path ownership still decides who commits each file.
- **Serialized decision-record restatements.** Never run the two decision-record restatement PRs at once, because both edit the shared decisions index and allocate record numbers: each starts after the previous one merges, checking existing records and open pull requests right before allocating its number.
