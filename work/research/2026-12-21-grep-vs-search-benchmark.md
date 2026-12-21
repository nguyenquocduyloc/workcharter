---
title: "Grep vs BM25 search benchmark"
type: research
status: active
date: 2026-12-21
summary: Ten headless sessions compare grep-style search with an optional stdlib BM25 Markdown search tool for finding the section that answers a question; grep scored equal or slightly better on accuracy and search cost more tokens and time for most models.
---
# Grep vs BM25 search benchmark

*2026-12-21. Five tester models, two conditions, one run per cell, 15 questions over a 252-file generated project. Sanitized: harness scripts are described by role, and run artifacts stay in ignored local folders.*

## Question

Does an optional stdlib BM25 Markdown search tool (`tools/search.py`, in the closed pull request #145) beat grep-style search for agents that must find the one section answering a question?

## Answer

**Search showed no advantage in accuracy, and cost more tokens and time for most models. Confidence: Medium** for this corpus and these models, **Low** for large projects.

- File-level accuracy: grep scored 75/75 (15/15 for all five models) and search 73/75 (14/15 for Savant and Sonnet, 15/15 for the others). Grep was equal or slightly better. One run per cell cannot separate a two-answer difference from chance. The two search misses were both on Q13 ("what does a reviewer check") and picked other defensible files (a reviewer skill and a reviewer brief) instead of the review protocol.
- Strict heading accuracy was low on both sides: 28/75 with grep and 27/75 with search (4 to 5 of 15 for four models, 11 of 15 for Sonnet 5.5 in both conditions). Testers often picked a subsection such as "Steps", while the key names the document title.
- Search used more input plus cache tokens for three of five models (+34% to +87%), about half as many for Savant, and about the same for Sol. Search was slower in wall time for four of five models and 1 s faster for Sol (38 s vs 39 s).
- The owner dropped the search module on 2026-12-21 (paraphrase of the owner's decision, no quote). The branch `advisor/search-module` is kept for a project that outgrows grep.
*What would change this:* repeated runs on a much larger corpus, or a search condition that also allows grep, showing a consistent accuracy or cost gain.

## Evidence

**Setup.** One project generated from the template at commit `ddcf372` (the head of #145) with profile `full`: 252 Markdown files, one isolated copy per session. The 15 questions are the relevance fixture from #145. Five tester models, each run once per condition, give 10 headless sessions run in parallel on 2026-12-21. The two briefs are identical except for the tool rule. In the GREP condition testers used grep, rg, find, cat or their native Grep, Glob and Read tools, and `tools/search.py` was forbidden. In the SEARCH condition testers could only run `search.py` (a ranked query, and `--section` to print a file or line range). Each answered `Qn | path | heading | line`. A scoring script compared answers with an answer key: file-level means the path matches, strict means path and heading text both match. A second script summed tokens from each session's event log.

**Results** (G = grep, S = search; tokens are input plus cache reads and writes; seconds per whole run, all runs exited 0):

| Model | File-level G / S | Strict G / S | Tokens in+cache G / S | Output tokens G / S | Seconds G / S |
|---|---|---|---|---|---|
| `subq/subq-savant-1.4` | 15 / 14 | 4 / 4 | 650,404 / 327,670 | 7,814 / 9,681 | 113 / 138 |
| `opencode/deepseek-v4.1-flash-free` | 15 / 15 | 5 / 4 | 205,494 / 383,277 | 4,554 / 17,335 | 30 / 102 |
| `gpt-6.2-sol` | 15 / 15 | 4 / 4 | 184,145 / 178,161 | 1,264 / 1,191 | 39 / 38 |
| Claude Sonnet 5.5 | 15 / 14 | 11 / 11 | 230,401 / 308,511 | 2,125 / 2,552 | 20 / 25 |
| `gemini-4-hydrogen-high` | 15 / 15 | 4 / 4 | 501,277 / 676,910 | 10,819 / 10,238 | 74 / 77 |

Search to grep token ratio: Savant 0.50, DeepSeek 1.87, Sol 0.97, Sonnet 1.34, Hydrogen 1.35.

**Compliance.** For the Sonnet and Hydrogen sessions the transcripts were read and each condition used only its allowed tools (reported by the orchestrating session; the event logs kept for the run hold only the final answer and usage, so this note could not re-check it). For the other three models only command-name counts (`search.py`, `grep` or `rg`) were checked. Those counts include the brief text itself, so they cannot establish which tools were executed, and compliance for those three is unverified. Only the Sonnet and Hydrogen transcripts were checked. For reference only, as text matches that include the brief, `search.py` appeared 64 to 94 times in the Savant, DeepSeek and Sol search logs, and `grep` or `rg` appeared 11 to 58 times in their grep logs.

## Gaps and risks

- One run per model per condition: no variance estimate, so a two-answer difference in 150 cannot be separated from chance.
- The 15 questions and their heading-based answer key were written by the builder of #145, so they may not be neutral. This run cannot tell which condition such bias would favour.
- The SEARCH condition forbade grep and file reads. Real use would let an agent mix both, so this tests search alone, not search as an addition.
- Small corpus (252 files, with well-named headings and files): grep scales poorly with size, and this benchmark does not reach that regime.
- Token totals include the harness's per-turn overhead and differ by harness, so compare within a model, not across models. Output tokens for some harnesses include reasoning.
- Strict heading scoring penalises subsection picks that a reader would accept. File-level accuracy is the fairer comparison.
- Wall-clock seconds include model latency and parallel load from running all 10 sessions at once.
