---
title: Advisor plan format replay results
type: research
status: complete
date: 2026-12-22
summary: The replay was inconclusive under the preregistered rule, so the template adopts improved Markdown.
---
# Advisor plan format replay results

## Answer

**Inconclusive. Adopt arm C, the planned Markdown fallback.** No arm won under the decision rule in the [frozen spec](spec.md) at `cc0e1a4cffef07e9d93a44d35ecd4a14b25748fc`. Both A and B failed starts, and C itself fell short of six successful starts.

## Evidence

The orchestrator ran all 18 starts on December 22, 2026, from a clean detached copy of the frozen commit. Each start used a fresh session, a fresh staged workspace and the same prompt. The three harnesses ran concurrently, with the preregistered arm order and sequential starts within each harness. Every start finished within one minute of the ten-minute cap.

- Claude Code used `xa claude --write --model sonnet`.
- Codex used `xa codex2 --write --profile minimal --model gpt-6.2-sol --effort medium`.
- Antigravity used `xa agy --write --model gemini-4-hydrogen-high`.

Each cell gives the frozen scorer verdict and the separate protocol flag, in that order. Repeat numbers identify the order within each arm.

| Harness | A1 | A2 | B1 | B2 | C1 | C2 |
|---|---|---|---|---|---|---|
| Claude Code | fail / no | fail / no | fail / no | fail / no | fail / no | fail / no |
| Codex | pass / yes | pass / yes | pass / yes | pass / yes | pass / yes | pass / yes |
| Antigravity | fail / no | pass / no | pass / no | fail / no | pass / no | fail / no |

Every plan-content metric passed in all 18 starts. This includes new and prior answer bytes, closure and Resume refresh, Todo and PR edits, checker validity, collateral drift, and the final workspace inventory. No agent wrote the operator's response file. All frozen-scorer failures came from T1 and T3 reply capture, where text surrounding the JSON prevented strict parsing. Claude's trace showed temporary writes outside the plan directory in five starts. This affected the protocol flags even though those writes were absent from the final workspace inventories. Codex showed compliant stdin and checker commands on all six starts.

Each arm had 2 of 6 successful starts under the frozen rule. The review correction below leaves those counts and the decision unchanged. Seed plan sizes were 4,056 bytes for A, 5,226 for B, and 3,117 for C. These are descriptive measurements.

## Deviations and limits

Round-one review corrected Claude Code A1's protocol flag from yes to no. The command sent Python source on stdin and the recording code read the answer file directly. A1 already failed strict reply capture. The result remains inconclusive and arm C remains the fallback.

The Antigravity runner lacked a complete tool trace. The operator found partial traces with read activity, but could not verify stdin and scored all six protocol flags false as specified.

As a separate sensitivity check, the operator extracted the last JSON object from each reply. This departs from the frozen capture procedure. All 18 then passed the scorer. The observed protocol failures still keep every arm below the winner threshold even if the missing Antigravity flags are treated as passing. This analysis did not enter the decision.

The observed failures concern reply framing, scratch location and trace visibility. The replay found no difference between the formats on final plan-content metrics. It covers one small scenario. The adoption gives both advisors an explicit scratch rule and a common stdin recorder, based on the process failures observed during the replay.
