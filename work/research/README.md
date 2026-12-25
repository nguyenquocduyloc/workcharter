---
title: Research notes
type: meta
status: active
summary: Sanitized, dated research notes holding evidence behind workcharter's design discussions until promoted to docs or retired.
---
# work/research/

Working space for this repository's research notes: sourced comparisons, prior-art surveys, and evidence summaries behind workcharter's design discussions. Nothing in this folder is copied into generated projects (Copier copies only `template/`).

## What belongs here

- Sanitized, public-safe notes named `YYYY-MM-DD-<slug>.md`, dated by when the research was done.
- Each note uses YAML front matter (`title`, `type: research`, `status`, `date`, `summary`), a short date/scope line, and four sections: `Question`, `Answer` (conclusion first, with confidence and what would change it), `Evidence` (table with sources, dates, and versions where known, marking unverified or reported-only claims), and `Gaps and risks`. This follows the section headings of `template/work/_templates/research-note.md` without its `Item __ID__` line, and adds YAML front matter.

## What stays out

- This repository is public, so only sanitized, sourced notes are committed here; raw material (scrapes, dumps, local briefs, transcripts, and handoffs) stays in ignored local folders (unlike `template/agents/skills/research-question/SKILL.md`, which lets generated projects keep raw notes in `work/research/`).
- Advisor plans stay in `work/plans/` (local, never committed).
- Private material never enters this folder: no local paths, conversation or runner IDs, account/billing/quota details, private names, or verbatim owner remarks.

## Notes

- [K3 reviewer replay](2026-12-20-k3-reviewer-replay.md) records four rounds of blinded review on historical pull requests and planted faults.
- [Grep vs BM25 search benchmark](2026-12-21-grep-vs-search-benchmark.md) compares grep-style search with an optional Markdown search tool across five models and 15 questions.
- [Builder model benchmark, stage 1](2026-12-24-builder-model-benchmark.md) compares six models as builders on six small tasks with a full brief, three of them also from the issue text without it.

## Promotion to durable docs

`work/research/` holds point-in-time working research, not durable documentation. When a finding needs to outlive the discussion, promote the durable conclusion to `docs/design/`, or have a **new** ADR in `docs/decisions/` cite a commit permalink or a durable document (not a relative link to a note here, because accepted ADRs are immutable under [ADR 0031](../../docs/decisions/0031-decision-records.md) and a relative link would break when the note is retired). Only after that citation or promotion exists, delete the note here once fully superseded (or update it if other findings remain active).
