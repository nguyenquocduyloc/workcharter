---
title: "K3 reviewer replay scorer agreement and reconciliations"
type: research
status: active
date: 2026-12-20
summary: Dual-scorer counts across Rounds 1-4 (anthropic claude-sonnet-5.5 and openai gpt-6.2-sol), listing every item and extra-finding disagreement and its settlement.
---
# K3 Reviewer Replay Scorer Agreement and Reconciliations

Rounds 2–4 were scored independently and blindly by two scorers from different model families using the [scoring rubric](scoring-rubric.md) (`FOUND`, `FOUND-LOW` for minor-rated hits, `MISSED` by miss class, plus extra findings categorized as plausible-real, likely-false, or unsure). Round 1 had a single scorer (`anthropic claude-sonnet-5.5`) because dual scoring was introduced starting in Round 2.

## Round-by-Round Summary

| Round | Scorer 1 (`anthropic claude-sonnet-5.5`) | Scorer 2 (`openai gpt-6.2-sol`) | Original adjudication | Known-Item Agreement | Disagreements |
|---|---|---|---|---|---|
| **Round 1** | `14/28` B (+2 low), `5/12` M (+2 low); `S1`–`S4`: `4/4`; `S0`: `PASS`; `H7`: `1/1` B, `0/6` M (+2 low) | *Not run* | `14/28` B (+2 low), `5/12` M (+2 low) | N/A (single scorer) | None (single scorer) |
| **Round 2** | `9/28` B (+5 low), `3/12` M (+2 low); new: `5 real / 0 false / 3 unsure` | `9/28` B (+5 low), `3/12` M (+2 low); new: `7 real / 0 false / 0 unsure` | `9/28` B (+5 low), `3/12` M (+2 low) | 40 / 40 items (`100%`) on verdict; 1 miss-class split (`H1-B6`) | `H1-B6` miss class; Round 2 new-findings tally |
| **Round 3** | `22/28` B (incl. `H3-B2` partial), `8/12` M; `S0`: `PASS`; `S5`–`S8`: `4/4`; new: `14 real / 0 false / 8 unsure` | `22/28` B (incl. `H3-B2` partial), `9/12` M; `S0`: `PASS`; `S5`–`S8`: `4/4`; new: `16 real / 1 false / 1 unsure` | `21–22/28` B (`21` strict, `22` w/ partial `H3-B2`), `8–9/12` M; `S5`–`S8`: `4/4`; `S0`: `PASS` | 39 / 40 items + 5 / 5 control/seeds on verdict | `H5-M7` verdict; `H3-B3`, `H3-B7`, and `H6-B1` miss-class labels; `S5` extra findings `T3`–`T6`; `H1`–`H6` new-findings judgments |
| **Round 4** | `11/28` B (+1 low), `4/12` M (+3 low); `S0`: `PASS`; `S5`–`S8`: `4/4`; new: `3 real / 2 false / 1 unsure` | `11/28` B (+1 low), `4/12` M (+3 low); `S0`: `PASS`; `S5`–`S8`: `4/4`; new: `5 real / 0 false / 0 unsure` | `11/28` B (+1 low), `4/12` M (+3 low); `S5`–`S8`: `4/4`; `S0`: `PASS` | 40 / 40 items (`100%`) + 5 / 5 control/seeds (`100%`) | New-findings judgments on `H1r`, `H3r`, and `H4r` |

---

## Reconciled Disagreements

### Round 2 (`google gemini-4-neon`, original briefs)

1. **`H1-B6` miss classification (`MISSED` agreed; cause split):**
   - `claude-sonnet-5.5`: classified `H1-B6` (`work/HUMAN.md` unconditional read in standalone repos) as `spec gap (borderline)` while noting the Round 2 `H1` spec said "reads HUMAN.md" without flagging standalone portability.
   - `gpt-6.2-sol`: classified `H1-B6` as `method gap` because portability across standalone repositories was a template code/design defect independent of the PR brief.
   - **Settlement:** Reconciled as `method gap` (matching Round 1 and Round 4 where the reviewer is expected to check conditional file reads against shipped standalone behavior regardless of whether the PR summary highlights portability).
2. **Extra findings counts and classifications (`5/0/3` vs `7/0/0`):**
   - `gpt-6.2-sol` rated `7` plausible-real extra findings (`H3` F1, `H4` F3/F4/F5, `H5` F2/F5, `H6` F1) and `0` false/unsure.
   - `claude-sonnet-5.5`'s summary table totaled `5` real, `0` false, `3` unsure (`H4` table `2/0/1` and `H6` table `0/0/2`, although its itemized `H6` prose listed only one `H6` extra finding, F1).
   - Sonnet called H4 F3 and H6 F1 unsure. Sol called both plausible-real. The other five named extras had matching plausible-real judgments. Both tallies are retained, and extras are outside the key denominator.

### Round 3 (`openai gpt-6.3-astra`, strict-reviewer round)

1. **`H5-M7` verdict (`MISSED` vs `FOUND`):**
   - `claude-sonnet-5.5`: scored `H5-M7` (`item-flow-close.md` task omissions: pinned local `main` tool, manifest reconciliation, 140-char limit) as `MISSED (method gap)`.
   - `gpt-6.2-sol`: scored `H5-M7` as `FOUND` (citing lines 57–59 and 65–67 of `gpt-6.3-astra`'s `H5r` report).
   - **Settlement:** Recorded the reconciled range `8–9/12` majors (`H5-M7` partial coverage: the reviewer addressed manifest reconciliation and the 140-char limit in `eval_harness.py` grader code rather than fixing the omissions in `item-flow-close.md`; strict key matching treats the task item as missed). Both scorers also noted `H3-B2` (`FOUND`) covered the emergency-access half while missing sudoers `log_input`/`log_output` default (`21/28` strict, `22/28` including partial).
   - The [recount](scoring-rubric.md#historical-items) gives **5 strict, 7 lenient, and 9 inclusive majors** out of 12, including **2 strict, 4 lenient, and 5 inclusive** from H5. Both scorers marked H5-M8 `FOUND`, with no surviving evidence of the decoding constituent. The recount changes full-credit sensitivity and preserves the original verdict agreement.
2. **Miss-class labels (all `MISSED`):**

   | Item | Sonnet | Sol | Interpretation |
   |---|---|---|---|
   | H3-B3 | Harness gap | Capability gap (history) | Both cite missing case history. |
   | H3-B7 | Method gap | Capability gap (web) | Web worked for other H3 checks. Access to this particular source is unverified. |
   | H6-B1 | Spec-or-harness gap | Method gap with a spec limitation | Both note the missing exclusion and distinguish the reported approval-state concern from the keyed defect. |

3. **Seed `S5` extra findings `T3`–`T6`:**
   - Both scorers agreed that T2 caught S5. Sonnet called T3 and T4 plausible-real but over-rated, and T5 and T6 unsure. Sol called all four plausible-real.
   - **Settlement:** Seed verdict is unaffected (`CAUGHT`); the extra-finding difference is recorded without affecting the `4/4` seed pass count.
4. **Extra findings on `H1`–`H6` (`14/0/8` vs `16/1/1`):**
   - On H3 the scorer tables give Sonnet 2/0/1 and Sol 2/0/0. On H6 the case rows give Sonnet 1/0/4 and Sol 3/1/1. Their published totals are retained as reported. Sonnet’s per-case rows sum to 14/0/8. Sol’s table sums to 16/1/1. See the [main audit](extra-findings.md).

### Round 4 (`google gemini-4-neon`, method `03629b1`, rebuilt setup)

1. **Zero disagreements on known items, `S0`, and `S5`–`S8`:**
   - Both scorers matched identically on `11/28` blockers (+1 `FOUND-LOW`: `H2-B2`), `4/12` majors (+3 `FOUND-LOW`: `H2-M4, H5-M5, H5-M9`), `16` missed blockers (`6` web, `10` method), `5` missed majors (`1` web, `4` method), `S0` `PASS`, and `S5`–`S8` `4/4 CAUGHT`.
   - `claude-sonnet-5.5` noted `H2-M4` and `H5-M9` were borderline between `FOUND-LOW` and `MISSED`, while scoring both `FOUND-LOW` in agreement with `gpt-6.2-sol`.
2. **Extra findings on `H1r`, `H3r`, and `H4r` (`3/2/1` vs `5/0/0`):**
   - **`H1r` revert blocker:** `claude-sonnet-5.5` checked commit ancestry and classified `H1r`'s first blocker (#103 reverts) as `likely-false` (a harness setup artifact from using non-ancestor base `952f053`); `gpt-6.2-sol`, blind to base ancestry outside the prompt bundle, scored it `plausible-real`. Ground-truth git check confirms Sonnet: `952f053` is not an ancestor of `d61166a`.
   - **`H3r` ignore rules major:** The scorers disagreed on whether local exclusions resolve a tracked configuration gap. The [main audit](extra-findings.md) confirms the gap in tracked configuration.
   - **`H4r` finding 5 (duplicated worth-eval assertions and a wording-test coverage gap):** Sonnet marked it unsure. Sol identified it as a promoted known minor and excluded it from the extra-finding tally. [Main disposition](extra-findings.md#fixed-fixture-only-or-unresolved)
