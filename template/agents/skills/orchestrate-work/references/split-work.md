# Splitting work into pull requests and waves

Read this reference on demand when planning a confirmed brief across pull requests or contributors: by the orchestrator at step 2 of `orchestrate-work`, and by the advisor before Confirm.

## When to split

- Keep a small, cohesive change as one vertical pull request.
- Split when a confirmed brief spans independent vertical slices, mixes contract or shared-file changes with downstream consumers, or exceeds what one pull request or one builder should carry.
- Hard or blocked work runs sequentially, never speculatively in parallel.

## Core rules

- **Vertical slices in waves.** Default to vertical pull requests (code, tests, and docs together in one pull request), delivered in waves.
- **Contracts and shared files first (Wave 1).** Interfaces, schemas, shared configuration, shared indexes, and serialized series land in an earlier wave before downstream slices that depend on them.
- **Serialize decision-record restatements and shared indexes.** Never run two pull requests that restate decision records or edit the same shared index in parallel. Allocate record numbers only when each pull request is built, after checking existing records and open pull requests.
- **Split by declared boundary; sequence overlaps.** Dispatch builders in parallel only when their write scopes do not overlap. Never let two builders edit the same file and hope to resolve conflicts at merge: overlapping files are sequenced (when tracking items, mark the later item `blocked` waiting on the earlier merge).
- **One integrating builder per multi-contributor pull request.** Several contributors inside one pull request (for example across code, tests, and docs) are allowed only under one integrating builder who holds the branch and work item (when tracked), owns shared or overlapping files, integrates every contribution, and runs the full self-check before handing off to review.
- **One author per normative rule across files.** Give every normative rule across all files in a wave or pull request a single author so no two builders reword or drift the same rule.
- **Quota-aware parallelism.** Run up to the maximum independent agents the user's declared quota limits allow (`SKILL.md` step 2). By default, start no new step once a declared quota window reaches 80%, and never substitute a different reviewer when the strict reviewer's quota runs out.

## Dispatch table

| Situation | Split and wave order | Parallel vs sequential | Ownership and self-check |
|---|---|---|---|
| Small cohesive change | One vertical pull request (code, tests, docs) | Sequential (one builder) | Builder runs full self-check |
| Contract or shared file plus downstream slices | Wave 1: contract and shared files PR; Wave 2+: vertical PRs | Wave 1 first; Wave 2 PRs in parallel within quota | Wave 2 starts after Wave 1 merges; each PR checks its slice |
| Policy or rule-text change across files or decision-record restatements | One PR per topic; serialize decision-record restatements and shared index edits | Sequential for shared indexes and numbering; parallel only when files and rules are disjoint | One author per normative rule across all files; check open PRs before allocating numbers |
| One vertical PR with several contributors | Shared and contract files first, then disjoint file contributors, then integration | Parallel on non-overlapping files; sequential on shared files | One integrating builder holds item and branch, owns shared files, integrates, runs full self-check |
| Overlapping files or hard or blocked work | Dependent slices wait for upstream merge | Sequential | Mark later work `blocked` on upstream merge |
| Independent PRs at different stages | Review of one PR while building a disjoint PR | Parallel within quota (one strict reviewer at a time) | Pause strict step on quota limit and report reset time |

## Worked examples

### Example 1: Code feature (shared schema plus two consumers)

A confirmed brief adds a new notification payload schema, updates two independent delivery adapters (`email` and `webhook`) with unit tests and user docs, and registers both in a shared adapter index.

- **Wave 1 (contract and shared registry PR).** One builder defines the notification payload schema, updates the shared adapter registry or hook contract, and adds contract tests and reference docs. Merge Wave 1 before starting Wave 2.
- **Wave 2 (two vertical PRs in parallel).** In separate worktrees within quota limits, builder A delivers the `email` adapter, its tests, and its docs; builder B delivers the `webhook` adapter, its tests, and its docs. Their files do not overlap.
- **Inside one large PR (optional split).** If the `email` slice splits code and test/doc writing across two contributors inside one PR, one integrating builder holds the branch and item, owns any shared fixture or config, merges the contributors' patches, and runs the full self-check before review.

### Example 2: Policy or rule-text change across several files

A confirmed brief changes a governance rule across a protocol, a skill reference, contributor docs, and two decision-record restatements that both update the shared decisions index.

- **Single rule author.** Assign one author to write the normative rule text in the protocol and its pointer in the skill reference and contributor docs, or run those edits sequentially under one PR so two builders never write conflicting prose for the same rule.
- **Serialized decision-record restatements.** Do not dispatch the two decision-record restatement PRs in parallel, because both edit the shared decisions index and allocate record numbers. Run them in sequential waves, checking existing records and open pull requests right before allocating each PR's number.
