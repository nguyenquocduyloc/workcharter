# Splitting work into pull requests and waves

Read this reference on demand when planning a brief across pull requests or contributors: by the orchestrator at step 2 of `orchestrate-work` (`SKILL.md`), and by the advisor before Confirm.

- Inter-role delivery boundaries, integrating-builder scoping, single-home rule authoring, and the generated-output exception live in `agents/protocols/parallel-work.md`; this reference does not redefine them.
- Quota limits, concurrency caps, the stop threshold, and strict-reviewer handling live in `SKILL.md` step 2; follow them rather than repeating thresholds here.
- **Standalone guidance (when `agents/protocols/parallel-work.md` is absent):** split into vertical pull requests (code, tests, and docs together) in waves with contracts and hand-maintained shared files before dependent work; let disjoint work run beside contracts and regenerate disjoint generated outputs after syncing with `main`; allow several contributors inside one pull request only under one integrating builder on builder-owned paths during the building phase (contributors use their own worktrees/branches or return patches with no item moves or PR writes); give each normative rule one home written by one author; keep overlapping files and hard or blocked work sequential; serialize PRs touching hand-maintained shared indexes or decision-record numbering.

## When to split and procedure

1. **Check Confirm coverage first.** Verify the Confirm pull request plan maps every confirmed decision and case id to a pull request and its planned consumer files (seed **the orchestrator's task coverage map** in `SKILL.md` step 2).
2. **Keep small cohesive changes whole.** Ship one vertical pull request (one topic, code + tests + docs together) when files and rules are cohesive.
3. **Partition waves and dependencies.** Place interfaces, contracts, and hand-maintained shared files before slices that depend on them; let disjoint work run beside Wave 1. Never run two pull requests that restate decision records or edit the same hand-maintained shared file at once, and allocate decision-record numbers only when each pull request is built after checking existing records and open pull requests. Disjoint tracked items that only collide on generated outputs (such as `work/ACTIVE.md`) run in parallel; the later merge syncs `main`, regenerates outputs, and gets review on the regenerated head.
4. **Sequence overlaps and bound concurrency.** Keep hard, blocked, or overlapping-file work sequential (marking later tracked items `blocked` on upstream merge). Dispatch maximum disjoint pull requests and agents in parallel within `SKILL.md` step 2's declared quota rule.
5. **Split inside one large PR only with one integrating builder.** Follow `agents/protocols/parallel-work.md` (integrating builder holds item and commits builder-owned paths during the building phase; contributors use own worktrees/branches or send patches without item moves or PR writes; normal orchestrator handoffs and reviewer commits follow `agents/protocols/lifecycle.md` and `references/review-tiers.md`).

## Dispatch table

| Situation | Split and wave order | Parallel vs sequential | Ownership, handoffs, and self-check |
|---|---|---|---|
| Small cohesive change | One vertical pull request (one topic: code, tests, docs) | Sequential (one builder) | Builder runs full self-check; normal orchestrator/reviewer handoffs (`lifecycle.md`, `review-tiers.md`) |
| Contract or hand-maintained shared file plus slices | Wave 1: contract/shared file PR; Wave 2+: dependent PRs; disjoint PRs beside Wave 1 | Dependent slices wait for Wave 1 merge; disjoint slices run beside Wave 1 within `SKILL.md` step 2 quota limits | Sync and regenerate disjoint generated outputs (such as `work/ACTIVE.md`) after merge and review the regenerated head (`parallel-work.md`) |
| Policy/rule-text change or decision-record restatements | One PR per topic; serialize hand-maintained shared indexes, changelogs, and decision-record restatements | Sequential (each starts after previous merges) for shared indexes/numbering; parallel only when files and rules are disjoint | One home written by one author (`parallel-work.md`); path ownership governs commits; check open PRs right before allocating record numbers |
| One vertical PR with several contributors | Contract/shared files first, disjoint contributor slices, then integration | Contributors in own worktrees/branches or sending patches; shared/overlapping files integrated sequentially | Follow `parallel-work.md`: contributors only contribute (no item moves, no PR writes); integrating builder commits builder-owned paths in building phase and runs self-check; orchestrator/reviewer keep normal handoffs |
| Overlapping non-generated files or hard/blocked work | Dependent slices wait for upstream merge | Sequential | Mark later tracked work `blocked` on upstream merge |
| Independent PRs at different stages | Review of one PR while building disjoint PRs | Parallel within `SKILL.md` step 2 quota limits (one strict reviewer at a time) | Follow `SKILL.md` step 2 on quota stops and strict-reviewer exhaustion |

## Worked examples

### Example 1: Code feature (shared schema, two consumers, tracked work items, and optional multi-contributor PR)

A confirmed brief adds a notification payload schema, updates two independent adapters (`email` and `webhook`) with tests and docs, and tracks each PR with work items that register entries in generated `work/ACTIVE.md`.

- **Wave 1 (contract PR).** One builder delivers the notification payload schema contract, contract tests, and reference docs. Disjoint PRs elsewhere in the series may run beside Wave 1.
- **Wave 2 (two vertical tracked PRs in parallel).** In separate worktrees within `SKILL.md` step 2's quota limits, builder A delivers the `email` item and vertical PR and builder B delivers the `webhook` item and vertical PR. Creating both items updates generated `work/ACTIVE.md` from their disjoint item folders: that generated file does not serialize `email` and `webhook`. Whichever PR merges second syncs with `main`, regenerates `work/ACTIVE.md`, and gets review on the regenerated head.
- **Multi-contributor split inside one PR.** If the `email` PR uses separate code and test/doc contributors, each works in its own worktree on its own contributor branch or sends a patch, with no work-item moves and no PR writes. During the building phase on builder-owned paths, only the integrating builder writes shared fixtures/configs (from patches), commits to the PR branch, integrates, and runs the full self-check before handing off (`lifecycle.md` and `review-tiers.md` still govern orchestrator docs hand-offs and reviewer record commits).

### Example 2: Policy or rule-text change across several files

A confirmed brief changes a governance rule across a protocol, a skill reference, contributor docs, and two decision-record restatements that both update the hand-maintained decisions index.

- **Single rule author.** Place the normative rule in one home written by one author in one PR, and have the skill reference and contributor docs point to that home instead of restating it; path ownership still decides who commits each file (`parallel-work.md`).
- **Serialized decision-record restatements.** Never run the two decision-record restatement PRs at once because both edit the hand-maintained decisions index and allocate record numbers: each starts after the previous one merges, checking existing records and open pull requests right before allocating its number.
