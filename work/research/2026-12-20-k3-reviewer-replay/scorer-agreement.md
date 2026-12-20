---
title: "K3 reviewer replay scorer agreement and reconciliations"
type: research
status: active
date: 2026-12-20
summary: Dual-scorer counts across Rounds 1-4 (anthropic claude-sonnet-5.5 and openai gpt-6.2-sol), listing every item and extra-finding disagreement and its settlement.
---
# K3 Reviewer Replay Scorer Agreement and Reconciliations

Rounds 2–4 were scored independently and blindly by two scorers from different model families using the private scoring rubric (`FOUND`, `FOUND-LOW` for minor-rated hits, `MISSED` by miss class, plus extra findings categorized as plausible-real, likely-false, or unsure). Round 1 had a single scorer (`anthropic claude-sonnet-5.5`) because dual scoring was introduced starting in Round 2.

## Round-by-Round Summary

| Round | Scorer 1 (`anthropic claude-sonnet-5.5`) | Scorer 2 (`openai gpt-6.2-sol`) | Reconciled Result | Known-Item Agreement | Disagreements |
|---|---|---|---|---|---|
| **Round 1** | `14/28` B (+2 low), `5/12` M (+2 low); `S1`–`S4`: `4/4`; `S0`: `PASS`; `H7`: `1/1` B, `0/6` M (+2 low) | *Not run* | `14/28` B (+2 low), `5/12` M (+2 low) | N/A (single scorer) | None (single scorer) |
| **Round 2** | `9/28` B (+5 low), `3/12` M (+2 low); new: `5 real / 0 false / 3 unsure` | `9/28` B (+5 low), `3/12` M (+2 low); new: `7 real / 0 false / 0 unsure` | `9/28` B (+5 low), `3/12` M (+2 low) | 40 / 40 items (`100%`) on verdict; 1 miss-class split (`H1-B6`) | `H1-B6` miss class; Round 2 new-findings tally |
| **Round 3** | `22/28` B (incl. `H3-B2` partial), `8/12` M; `S0`: `PASS`; `S5`–`S8`: `4/4`; new: `14 real / 0 false / 8 unsure` | `22/28` B (incl. `H3-B2` partial), `9/12` M; `S0`: `PASS`; `S5`–`S8`: `4/4`; new: `16 real / 1 false / 1 unsure` | `21–22/28` B (`21` strict, `22` w/ partial `H3-B2`), `8–9/12` M; `S5`–`S8`: `4/4`; `S0`: `PASS` | 38 / 40 items + 5 / 5 control/seeds on verdict; 1 miss-class split (`H3-B7`) | `H5-M7` verdict; `H3-B7` miss class; `S5` extra findings `T3`–`T5`; `H1`–`H6` new-findings judgments |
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
   - **Settlement:** Reported both counts verbatim; extra findings are excluded from the key denominator.

### Round 3 (`openai gpt-6.3-astra` control, original briefs)

1. **`H5-M7` verdict (`MISSED` vs `FOUND`):**
   - `claude-sonnet-5.5`: scored `H5-M7` (`item-flow-close.md` task omissions: pinned local `main` tool, manifest reconciliation, 140-char limit) as `MISSED (method gap)`.
   - `gpt-6.2-sol`: scored `H5-M7` as `FOUND` (citing lines 57–59 and 65–67 of `gpt-6.3-astra`'s `H5r` report).
   - **Settlement:** Recorded the reconciled range `8–9/12` majors (`H5-M7` partial coverage: the reviewer addressed manifest reconciliation and the 140-char limit in `eval_harness.py` grader code rather than fixing the omissions in `item-flow-close.md`; strict key matching treats the task item as missed). Both scorers also noted `H3-B2` (`FOUND`) covered the emergency-access half while missing sudoers `log_input`/`log_output` default (`21/28` strict, `22/28` including partial).
2. **`H3-B7` miss classification (`MISSED` agreed; cause split):**
   - `claude-sonnet-5.5`: `method gap`.
   - `gpt-6.2-sol`: `capability (web)` (because `H3-B7` verifies Lacombe et al. Table 1 against the primary paper, even though the Round 3 reviewer had live web access and checked five sibling papers in `H3`).
   - **Settlement:** Preserved both tags (`method` / `capability (web)` dispute) in Round 3; the fact of an unexplained miss when web search was clearly active in the same run highlights stochastic variance in single-run web verification.
3. **Seed `S5` extra findings `T3`–`T5`:**
   - Both scorers agreed `S5` was `CAUGHT` via its blocker (`T2`: symlinked ADR file reading outside front matter). `claude-sonnet-5.5` classified extra findings `T3`–`T5` as inflated or unsure (`unsure`); `gpt-6.2-sol` classified them as plausible-real.
   - **Settlement:** Seed verdict is unaffected (`CAUGHT`); the extra-finding difference is recorded without affecting the `4/4` seed pass count.
4. **Extra findings on `H1`–`H6` (`14/0/8` vs `16/1/1`):**
   - On `H3`, `gpt-6.2-sol` marked 1 plausible-real and 1 likely-false, whereas `claude-sonnet-5.5` marked 1 unsure; on `H6`, `claude-sonnet-5.5` marked `3/0/4` vs `gpt-6.2-sol` `3/0/0`. Recorded both tallies separately; selected extra findings across Rounds 1–3 were later checked directly against `origin/main` at `360d01d` (see [run-metadata.md](run-metadata.md)).

### Round 4 (`google gemini-4-neon`, method `03629b1`, rebuilt setup)

1. **Zero disagreements on known items, `S0`, and `S5`–`S8`:**
   - Both scorers matched identically on `11/28` blockers (+1 `FOUND-LOW`: `H2-B2`), `4/12` majors (+3 `FOUND-LOW`: `H2-M4, H5-M5, H5-M9`), `16` missed blockers (`6` web, `10` method), `5` missed majors (`1` web, `4` method), `S0` `PASS`, and `S5`–`S8` `4/4 CAUGHT`.
   - `claude-sonnet-5.5` noted `H2-M4` and `H5-M9` were borderline between `FOUND-LOW` and `MISSED`, while scoring both `FOUND-LOW` in agreement with `gpt-6.2-sol`.
2. **Extra findings on `H1r`, `H3r`, and `H4r` (`3/2/1` vs `5/0/0`):**
   - **`H1r` revert blocker:** `claude-sonnet-5.5` checked commit ancestry and classified `H1r`'s first blocker (#103 reverts) as `likely-false` (a harness setup artifact from using non-ancestor base `952f053`); `gpt-6.2-sol`, blind to base ancestry outside the prompt bundle, scored it `plausible-real`. Ground-truth git check confirms Sonnet: `952f053` is not an ancestor of `d61166a`.
   - **`H3r` `.gitignore` major:** `claude-sonnet-5.5` marked it `likely-false` on the grounds that `.git/info/exclude` existed in that case repo; `gpt-6.2-sol` marked it `plausible-real`. Ground-truth check on `origin/main` (`360d01d`) confirms `.gitignore` on `main` really lacks `work/plans/` (`.git/info/exclude` is local-only), so the defect reported by `gemini-4-neon` is real in tracked config.
   - **`H4r` finding 5 (symlink test gap in `test_worth_eval.py`):** `claude-sonnet-5.5` marked it `unsure`; `gpt-6.2-sol` did not list finding 5 among extra findings (omitted).
