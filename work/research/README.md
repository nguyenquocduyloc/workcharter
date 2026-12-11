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
- Each note uses YAML front matter (`title`, `type: research`, `status`, `date`, `summary`) and the section shape in `template/work/_templates/research-note.md`: date, restated question, answer first (with confidence and what would change it), an evidence table with sources (URL, date, and version where known, marking unverified or reported-only claims), and gaps and risks.

## What stays out

- Raw scrapes, dumps, local briefs, transcripts, and handoff folders stay local and ignored (never committed).
- Advisor plans stay in `work/plans/` (local, never committed).
- Private material never enters this folder: no local paths, conversation or runner IDs, account/billing/quota details, private names, or verbatim owner remarks.

## Promotion to durable docs

`work/research/` holds point-in-time working research, not durable documentation. When a finding needs to outlive the discussion, promote the durable conclusion into `docs/design/` or cite it in an ADR's `Sources` under `docs/decisions/`, and delete the note here once fully superseded (or update it if other findings remain active).
