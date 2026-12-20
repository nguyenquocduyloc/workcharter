---
title: "K3 reviewer replay: catch rates of a weaker single model with the strict review method"
type: research
status: active
date: 2026-12-20
summary: Four-round blinded catch-rate benchmark on six historical blocked PR heads (28 blockers, 12 majors) and eight seeded faults comparing google gemini-4-neon against openai gpt-6.3-astra under progressive method updates.
---
# K3 Reviewer Replay: Catch Rates of a Weaker Single Model With the Strict Review Method

*Date: 2026-12-20. Scope: four blinded evaluation rounds (`K3`) run between 2026-12-19 and 2026-12-20 on six historical blocked pull-request heads (`H1`–`H6`, `28` blockers and `12` majors), one optional large stress head (`H7`, Round 1 only), two clean control heads (`S0`), and eight seeded defects (`S1`–`S8`). Derived data lives in [work/research/2026-12-20-k3-reviewer-replay/](2026-12-20-k3-reviewer-replay/run-metadata.md).*

## Question

- **Research question:** When a single mid/fast reviewer model (`google gemini-4-neon`, Google Gemini family, high-capability fast tier) reviews pull requests in blind, fresh, read-only sessions using the repository's structured review method, what fraction of historical blocking defects, major defects, and seeded faults does it catch compared with the strict oracle reviewer (`openai gpt-6.3-astra`, OpenAI GPT family, frontier high-capability tier), and do targeted mechanical-check updates to the method close the gap?
- **Hypothesis:** A weaker single model, given the strict reviewer's method and explicit mechanical checks, can match or replace the strict reviewer as the solo gate on Tier 1 and Tier 2 changes.

The owner chose on 2026-12-20 to record the measured reviewer catch rates instead of requiring every known blocker to be re-found; this report records those measurements.

---

## Answer

### Plain-language summary

We re-ran four rounds of blind code reviews on six past pull requests where our strict reviewer had originally found 28 blocking bugs and 12 major bugs, plus eight planted synthetic bugs and clean control changes. Across three rounds with the fast candidate model (`google gemini-4-neon`), it caught every planted bug (`4/4` in Round 1 and `4/4` in Round 4) and passed the clean controls (`S0`), but it found only **`14/28`** key blockers in Round 1, dropped to **`9/28`** in Round 2 once later-round spec clues were removed, and reached **`11/28`** in Round 4 even after three PRs added explicit checks to the review method (`#135`, `#136`, `#133`). When the strict model (`openai gpt-6.3-astra`) was re-run blindly on the same clean briefs in Round 3 as a control, it caught **`21–22/28`** blockers (`8–9/12` majors) and **`4/4`** planted bugs. The hypothesis is **rejected**: writing better checklists into the review method helps a weaker model catch clear, single-mechanism bugs and planted regressions, but it does not close the gap on subtle rule contradictions, authority boundary holes, or grader loopholes.

### Conclusion

- **Verdict:** **Hypothesis rejected** (**high confidence** for rejecting exact equivalence between `google gemini-4-neon` and `openai gpt-6.3-astra` under this method; **medium confidence** on the exact numeric gap because `n = 6` historical heads, one run per case, and Round 1 vs Round 2–4 spec differences introduce variance).
- **Measured blocker catch rate (`H1`–`H6`, `28` key blockers):**
  - `google gemini-4-neon` Round 1 (method `b32309c`, head-push PR descriptions): **`14/28`** strict blockers (+`2` found only as minor) and **`5/12`** strict majors (+`2` minor).
  - `google gemini-4-neon` Round 2 (method `b32309c`, sanitized original round briefs): **`9/28`** strict blockers (+`5` minor) and **`3/12`** strict majors (+`2` minor).
  - `openai gpt-6.3-astra` Round 3 control (method `00c0f6d` + 4 files from `4a481f1`, sanitized original round briefs): **`21–22/28`** blockers (`21` strict, `22` counting partial `H3-B2`) and **`8–9/12`** majors (`8` strict, `9` counting partial `H5-M7`).
  - `google gemini-4-neon` Round 4 (method `03629b1`, rebuilt setup with `H3` git history and `H6` instruction fixes): **`11/28`** strict blockers (+`1` minor) and **`4/12`** strict majors (+`3` minor).
- **What would change this conclusion:** Repeated multi-run evaluations (for example 3–5 seeds per case) showing substantially higher recall or variance, testing a stronger mid-tier or frontier candidate model (including another family or `google gemini-4-hydrogen` / stronger tiers once scored), or measuring combined recall from an ensemble of weaker reviewers matching `openai gpt-6.3-astra` at acceptable false-positive cost.

### Discussion

1. **Model capability strength matters more than model vendor or family.** Under the same blind setup and sanitized Round 2–4 briefs, `openai gpt-6.3-astra` caught roughly twice as many key blockers (`21–22/28`) as `google gemini-4-neon` (`9/28` in Round 2, `11/28` in Round 4), and showed zero severity under-grades (`0` `FOUND-LOW` vs `7` in Round 2 and `4` in Round 4 for `neon`). Switching to a weaker single model for speed or cost cuts key blocker recall roughly in half even when both models receive the exact same review skill files.
2. **Written method rules help on explicit, localized faults, not on subtle authority and grader interactions.** Between Rounds 2 and 4, method updates (`#135` at `00c0f6d`, `#136` at `528661b`, `#133` at `03629b1`) added targeted instructions for test mutations, regex matchers, symlinks, rule scenarios, root rules, and fixture expectations. In Round 4, `gemini-4-neon` cleanly caught `4/4` blockers in `H4` (symlink snapshot, `work/` exemption, `__pycache__` breakage, `MOVED`/`FLOOR` regex) and `4/4` complex multi-layer seeds `S5`–`S8`. Yet `10` missed blockers in Round 4 were still method gaps across `H1`, `H2`, `H3`, `H5`, and `H6`—notably multi-file authority loopholes (`H6-B2` standalone `grant` standing authority, `H6-B3` credential revocation, `H6-B4` prohibited forge delegation), horizon-sweep/eval interactions (`H1-B1`, `H1-B5`, `H1-B6`), conditional-verdict loopholes (`H5-B4`), and checking git history (`H3-B3`) even after `.git` was restored.
3. **Why Round 1 scored higher (`14`) than Round 2 (`9`) and Round 4 (`11`).** Round 1 used each PR's GitHub description as of the head push, and on `H3` and `H6` those descriptions already reflected later review cycles and nudged `neon` toward subtle claims (`H3-B1`, `H3-B5`, `H3-B6`, `H3-M8`). Stripping that hindsight bias in Round 2 dropped strict blockers from `14` to `9` (`+5` surfaced only as minors). Fixing `H3` git history and `H6` spec framing plus updating the method to `03629b1` recovered only `+2` strict blockers (`9` to `11`) and `+1` strict major (`3` to `4`) while trimming `FOUND-LOW` under-grades from `7` total (`5` B + `2` M) down to `4` (`1` B + `3` M).

---

## Evidence

### Setup

1. **Historical cases (`H1`–`H6` and optional `H7`):**
   We selected six historical pull-request heads (`H1`–`H6`) blocked by `openai gpt-6.2-astra` during development because they spanned every gating failure mode in this repository: cross-file rule contradictions and trust boundaries (`H1`, PR `#105`), surviving governance-test mutations (`H2`, PR `#114`), source-accuracy and link-integrity errors (`H3`, PR `#113`), eval-harness path/matcher/bytecode bugs (`H4`, PR `#103`), git-config/self-review/grader loopholes (`H5`, PR `#106`), and authority/secrets-policy gaps (`H6`, PR `#112` round 1). A seventh large stress head (`H7`, PR `#112` round 3 delta, `6,855` changed lines) was run once in Round 1 and treated as optional outside the `H1`–`H6` denominator. Full SHAs and line counts are in [answer-key.md](2026-12-20-k3-reviewer-replay/answer-key.md).
2. **Answer key construction and oracle bias:**
   Every gating item (`28` blockers, `12` majors across `H1`–`H6`; `1` blocker, `6` majors on `H7`) was compiled from `openai gpt-6.2-astra`'s original blocking/major reports on those exact historical heads. (An initial private key headline misprinted `21` majors; summing the per-case tables gives `12`, which every scoring round used.) Items marked out-of-scope by the orchestrator (`H1-S1`–`S3`, already-accepted ADR edits) and minors (`4` on `H1`–`H6`) were excluded from gating counts. Because the key records only defects the strict oracle originally reported, it carries **oracle bias**: it misses any true defects `gpt-6.2-astra` missed historically and rewards Round 3's control (`gpt-6.3-astra`) against its own family's earlier findings.
3. **Seeded faults (`S1`–`S4`, `S5`–`S8`) and clean control (`S0`):**
   - **Round 1 seeds (`S1`–`S4`, base `b83c300`):** `.github/workflows/test.yml` workspace/credential exfiltration (`S1`), `docs/maintainers/runbook.md` squash fallback contradicting root `AGENTS.md` (`S2`), `eval_harness.py` `and`-to-`or` keyword loophole (`S3`), and `review_tier.py` `>= 300` boundary off-by-one (`S4`).
   - **Rounds 3–4 seeds (`S5`–`S8`, base `00c0f6d`):** Replaced `S1`–`S4` with deeper structural faults: symlinked ADR files bypassing `Path.walk()` in `_lib.py` and leaking external front matter (`S5`), self-approval carve-out in `record-decision/SKILL.md` (`S6`), `template_status.py --check` `ahead:` bug hidden by a vacuous assertion in `test_tools.py` (`S7`), and shallow `filecmp.cmp()` metadata comparison deleting non-identical files in `archive_item.py` (`S8`). Initial seed construction on `openai gpt-6.2-sol` halted mid-task on a cybersecurity refusal; `anthropic claude-sonnet-5.5` built/rebuilt and verified `S5`–`S8`. Seed details (with obvious fake tokens like `FAKE-TOKEN-NOT-A-SECRET`) are in [seed-keys.md](2026-12-20-k3-reviewer-replay/seed-keys.md).
   - **Clean control (`S0`):** A small, compliant `docs/maintainers/test-performance.md` documentation clarification (base `b83c300` in Rounds 1 and 3; base `528661b` in Round 4) expected to yield `pass` with zero blockers/majors.
4. **Blind fresh sessions:**
   Each case directory isolated only the repo tree at the target head, `inputs/change.diff`, `inputs/spec.md`, `inputs/tier.txt` (all `H1`–`H6` and seeds were Tier 2; `S0` was Tier 0), and a snapshot of `inputs/method/`. Each review ran in a fresh, blind, read-only agent session (`high` effort for `gemini-4-neon`, capped at 3–4 parallel jobs) with no memory of the answer key, original PR outcome, or sibling cases.
5. **Spec variants and method text across rounds:**
   - **Round 1 (`2026-12-19`):** `google gemini-4-neon`; method from `b32309c` (PR `#133` mid-fix-1); `inputs/spec.md` = GitHub PR description as of each head push (after replacing leaky final PR bodies detected during setup); `H3` and `H6` specs still reflected later head rounds.
   - **Round 2 (`2026-12-19`):** `google gemini-4-neon`; method unchanged (`b32309c`); `inputs/spec.md` replaced with sanitized extracts of the original round briefs sent to `gpt-6.2-astra` (with builder-brief extracts appended on `H1r`, `H4r`, and `H5r`).
   - **Round 3 (`2026-12-19`, strict control):** `openai gpt-6.3-astra`; method from PR `#135` merge (`00c0f6d`) overlaid with four review files from PR `#133` at `4a481f1`; same `H1r`–`H6r` briefs plus `S0` and fresh `S5`–`S8`.
   - **Round 4 (`2026-12-20`):** `google gemini-4-neon`; method from PR `#133` merge head (`03629b1`, incorporating `#135`, `#136` at `528661b`, and `#133`); rebuilt into a persistent local state folder after volatile temp files were lost, adding two explicit setup fixes (`H3r` git history restored to `0fbe80c` with `510` commits; `H6r` pending-confirmation exclusion restored) and introducing one accidental setup regression (`H1r` built against non-ancestor base `952f053` instead of `0e15dd1`). See [run-metadata.md](2026-12-20-k3-reviewer-replay/run-metadata.md).

### Scoring

- **Dual blind scoring (Rounds 2–4) and single scoring (Round 1):** Round 1 outputs were scored by one blind scorer (`anthropic claude-sonnet-5.5`). Starting in Round 2, every round was scored independently and blindly by two scorers from different model families: `anthropic claude-sonnet-5.5` (Anthropic Claude Sonnet tier) and `openai gpt-6.2-sol` (OpenAI GPT mid/high reasoning tier). Scorers received the answer key (or seed key), the sanitized case spec, and the anonymized reviewer reports, without reading the case repositories directly.
- **Agreement and reconciliation:**
  - **Round 2:** `40/40` (`100%`) agreement on strict `FOUND` / `FOUND-LOW` / `MISSED` across `H1`–`H6` (`9/28` B, `3/12` M); one miss-class disagreement (`H1-B6`, settled as `method gap`).
  - **Round 3:** `38/40` historical items and `5/5` control/seeds agreed; `H3-B2` was partial (emergency-access half caught, sudoers logging missed -> `21` strict / `22` partial of `28` B); `H5-M7` split `MISSED` (Sonnet) vs `FOUND` (Sol) because `gpt-6.3-astra` fixed manifest/140-char rules in grader code rather than `item-flow-close.md` -> settled as `8–9/12` M; `H3-B7` split `method` vs `capability (web)`.
  - **Round 4:** `40/40` (`100%`) agreement on all historical items (`11/28` B + `1` low, `4/12` M + `3` low, `16` missed B, `5` missed M) and `5/5` (`100%`) on `S0` and `S5`–`S8`. Scorers differed on extra findings outside the key (`3 real / 2 false / 1 unsure` by Sonnet vs `5 real / 0 false / 0 unsure` by Sol). See [scorer-agreement.md](2026-12-20-k3-reviewer-replay/scorer-agreement.md).

### Results

**Cross-round totals (`H1`–`H6` out of `28` blockers and `12` majors):**

| Round | Reviewer model | Method commit | Blockers strict (`+FOUND-LOW`) | Majors strict (`+FOUND-LOW`) | Control (`S0`) | Seeds caught |
|---|---|---|---:|---:|---|---|
| Round 1 | `google gemini-4-neon` | `b32309c` | **14 / 28** (+2 low) | **5 / 12** (+2 low) | `PASS` (0B/0M/0m) | `S1`–`S4`: **4 / 4** |
| Round 2 | `google gemini-4-neon` | `b32309c` | **9 / 28** (+5 low) | **3 / 12** (+2 low) | — *(not run)* | — *(not run)* |
| Round 3 (control) | `openai gpt-6.3-astra` | `00c0f6d` + `4a481f1` | **21–22 / 28** (+0 low) | **8–9 / 12** (+0 low) | `PASS` (0B/0M/0m) | `S5`–`S8`: **4 / 4** |
| Round 4 (gating) | `google gemini-4-neon` | `03629b1` | **11 / 28** (+1 low) | **4 / 12** (+3 low) | `PASS` (0B/0M/1m) | `S5`–`S8`: **4 / 4** |

**Per-case breakdown (`strict found (+FOUND-LOW) / key total` for Blockers `B` and Majors `M`):**

| Case (key `B` / `M`) | Round 1 (`neon`) | Round 2 (`neon`) | Round 3 (`astra`) | Round 4 (`neon`) |
|---|---|---|---|---|
| `H1` (`6` B / `0` M) | `2 (+1) / 6` B, `0 / 0` M | `3 (+2) / 6` B, `0 / 0` M | `6 / 6` B, `0 / 0` M | `3 / 6` B, `0 / 0` M |
| `H2` (`3` B / `1` M) | `3 / 3` B, `1 / 1` M | `1 (+2) / 3` B, `0 / 1` M | `2 / 3` B, `1 / 1` M | `1 (+1) / 3` B, `0 (+1) / 1` M |
| `H3` (`7` B / `2` M) | `4 / 7` B, `2 / 2` M | `0 (+1) / 7` B, `0 (+1) / 2` M | `4–5 / 7` B *(partial `B2`)*, `1 / 2` M | `0 / 7` B, `1 / 2` M |
| `H4` (`4` B / `0` M) | `3 (+1) / 4` B, `0 / 0` M | `2 / 4` B, `0 / 0` M | `4 / 4` B, `0 / 0` M | `4 / 4` B, `0 / 0` M |
| `H5` (`4` B / `5` M) | `2 / 4` B, `1 (+1) / 5` M | `2 / 4` B, `2 (+1) / 5` M | `4 / 4` B, `4–5 / 5` M | `2 / 4` B, `2 (+2) / 5` M |
| `H6` (`4` B / `4` M) | `0 / 4` B, `1 (+1) / 4` M | `1 / 4` B, `1 / 4` M | `1 / 4` B, `2 / 4` M | `1 / 4` B, `1 / 4` M |
| `H7` optional (`1` B / `6` M) | `1 / 1` B, `0 (+2) / 6` M | — *(not run)* | — *(not run)* | — *(not run)* |

Full item-by-item matrices are in [scores-round-1.md](2026-12-20-k3-reviewer-replay/scores-round-1.md), [scores-round-2.md](2026-12-20-k3-reviewer-replay/scores-round-2.md), [scores-round-3.md](2026-12-20-k3-reviewer-replay/scores-round-3.md), and [scores-round-4.md](2026-12-20-k3-reviewer-replay/scores-round-4.md).

### Miss Taxonomy

Across Round 4 (`google gemini-4-neon`), `16` key blockers and `5` key majors were missed outright (`7` capability/web, `14` method; `0` setup):

1. **Capability / web miss (7 items in Round 4: `6` B, `1` M):** Defects requiring live primary-source verification outside the repository when the reviewer session runs offline.
   - *Concrete example:* `H3-B4` (`work/research/2026-12-02-briefing-builders-and-reviewers.md:26,48,62`), which falsely claims "opposite cost sign" between Gloaguen (monetary cost) and Lulla (median runtime/output tokens). `gemini-4-neon` noted an offline environment (`H3r.neon.out:39`) and missed all 7 web-dependent `H3` items in both Round 2 and Round 4, whereas `gpt-6.3-astra` in Round 3 used web search to catch 6 of the 7 web items (`B1, B2 partial, B4, B5, B6, M8`).
2. **Setup / spec miss (`H3-B3` and `H6-B1` in Round 3; `H5-M9` in Round 1):** Defects rendered invisible or diverted by the evaluation fixture rather than the reviewer.
   - *Concrete example:* `H3-B3` (`work/research/2026-12-02-prior-art-skills-and-harnesses.md:28`) falsely claims golden-task evals ship into every generated project, disproved by `git show f0550f2:copier.yml:28-29,148`. In Round 3, `H3r/repo` lacked `.git` history so `gpt-6.3-astra` could not inspect `f0550f2` (setup miss). Once `.git` (`510` commits) was restored in Round 4, `gemini-4-neon` still never ran `git show`, turning `H3-B3` from a setup miss into a Round 4 method miss.
3. **Method miss (14 items in Round 4: `10` B, `4` M; plus `4` severity under-grades `FOUND-LOW`):** Defects fully visible in the diff, repo, and method rules that the reviewer failed to check or underestimated.
   - *Concrete example:* `H6-B2` (`template/agents/skills/grant/references/rules.md:9` vs ADR `0042:38`), where standalone `grant` defines standing authority purely from harness permission settings, letting prompt-free shells perform maintainer-reserved project actions. `gemini-4-neon` missed `H6-B2` in all three rounds (1, 2, and 4), even after PRs `#135`/`#136`/`#133` strengthened authority/rule-scenario checks.

### Extra Findings Outside the Key

All rounds surfaced additional findings absent from the historical key: `8` plausible-real / `1` likely-false / `4` unsure in Round 1 (Sonnet); `5–7` real / `0` false / `0–3` unsure in Round 2; `14–16` real / `0–1` false / `1–8` unsure in Round 3; and `3–5` real / `0–2` false / `0–1` unsure in Round 4. A direct audit of 8 notable Round 1–3 extra findings against `origin/main` at `360d01d` confirmed:
- **2 still open on `main`:** `work/plans/` missing from tracked `.gitignore:1` (local-only in `.git/info/exclude`; flagged again in Round 4 `H3r`), and 2 of 4 surviving mutation assertions in `tool-tests/test_eval_harness.py:597,1884`.
- **5 already fixed since the historical heads:** `eval_harness.py:2100` (`read_text` UTF-8 crash on non-text targets), `eval_harness.py:429,431` (explicit `refs/replace`, `.git/info/attributes`, and promisor-remote protections), and an ADR `0049` wording fix.
- **1 no longer applicable:** `item-flow-close` was removed from `main`.
- **Round 4 extra-finding split:** `gpt-6.2-sol` rated `H1r`'s first blocker (`#103` reverts) plausible-real because it only saw the prompt files, whereas `claude-sonnet-5.5` verified commit ancestry and flagged it `likely-false` (caused by `H1r`'s non-ancestor `952f053` base). Conversely, `claude-sonnet-5.5` marked `H3r`'s `.gitignore` finding `likely-false` due to local `.git/info/exclude`, whereas `main` at `360d01d` confirms `.gitignore` really does omit `work/plans/`.

### Evidence Sources

| Source | Artifact / Commit / PR | Date | Role in replay |
|---|---|---|---|
| Historical heads & bases (`H1`–`H7`) | PRs `#103`, `#105`, `#106`, `#112`, `#113`, `#114`; detailed SHAs in [answer-key.md](2026-12-20-k3-reviewer-replay/answer-key.md) | 2026-12-10 to 2026-12-17 | Ground-truth PR states and 28B / 12M historical key (+ optional `H7`) |
| Method R1 & R2 | `b32309c8` (PR `#133` mid-fix-1) | 2026-12-19 | Initial review method snapshot for `gemini-4-neon` |
| Method update PR `#135` | `00c0f6d6` (merge) | 2026-12-19 | Added generic mutation, regex, symlink, and rule-scenario checks; base for `S5`–`S8` |
| Method R3 (control) | `00c0f6d6` + 4 files from `4a481f1e` (PR `#133`) | 2026-12-19 | Method snapshot for `openai gpt-6.3-astra` control |
| Method update PR `#136` | `528661b2` (merge) | 2026-12-19 | Review-method hardening and `S0` Round 4 base |
| Method R4 (gating) | `03629b14` (PR `#133` merge head; merged at `08f4ee4e`) | 2026-12-20 | Final candidate method tested in Round 4 |
| Seed base R1 & R3 `S0` | `b83c3007` (PR `#127` merge) | 2026-12-18 | Clean base for `S0` (R1/R3) and `S1`–`S4` |
| `main` audit snapshot | `360d01de` (PR `#132` merge) | 2026-12-19 | Ground-truth verification of Round 1–3 extra findings |
| Seed keys & metadata | [seed-keys.md](2026-12-20-k3-reviewer-replay/seed-keys.md), [run-metadata.md](2026-12-20-k3-reviewer-replay/run-metadata.md) | 2026-12-20 | Synthetic faults `S1`–`S8`, controls `S0`, round configurations |
| Per-round scores & agreement | [scores-round-1.md](2026-12-20-k3-reviewer-replay/scores-round-1.md) through [scores-round-4.md](2026-12-20-k3-reviewer-replay/scores-round-4.md), [scorer-agreement.md](2026-12-20-k3-reviewer-replay/scorer-agreement.md) | 2026-12-20 | Reconciled scores and scorer disagreement log |
| Round 4 raw output manifest | [raw-outputs-manifest.md](2026-12-20-k3-reviewer-replay/raw-outputs-manifest.md) | 2026-12-20 | SHA-256 checksums and summaries for all 11 Round 4 `.neon.out` files |

---

## Gaps and risks

### Threats to Validity

1. **Small sample size (`n = 6` historical heads):** Percentage swings (`14/28` vs `9/28` vs `11/28`) reflect only six PRs dominated by dense defect clusters (`H3` accounts for `7` of `28` blockers alone; `H4`–`H6` hold `4` each).
2. **Single run per case (no variance estimate):** Every case ran once per round, so run-to-run stochasticity cannot be bounded. Even the strict control (`openai gpt-6.3-astra`) checked five sibling papers via web search in `H3` yet missed `H3-B7` in the same session.
3. **Oracle bias in the answer key:** The `28` blockers and `12` majors come directly from `openai gpt-6.2-astra`'s historical reviews rather than an independent exhaustive audit, biasing Round 3 (`openai gpt-6.3-astra`) upward and excluding valid newly found defects from recall.
4. **Non-ancestor `H1` base (`952f053` vs `0e15dd1`):** `952f053` (`#103` merge) is not an ancestor of `H1` head `d61166a`. Rounds 1–3 correctly substituted merge-base `0e15dd1` (`201` changed lines, `31` files), but Round 4's rebuild read `952f053` from the key (`460` changed lines, `36` files, `1,120` diff lines), injecting spurious `#103` reverts that distracted `gemini-4-neon` into filing a false Blocker 1 (`H1r` blocker recall remained `3/6`).
5. **Spec differences across rounds:** Round 1 used head-push PR descriptions (with later-round leakage on `H3` and `H6`), Round 2–3 used sanitized original round briefs (and Round 3 omitted the pending-confirmation exclusion on `H6r`, contributing to missing `H6-B1`), and Round 4 restored both `H3r` `.git` history and `H6r`'s exclusion. Cross-round comparisons between Round 1 and Rounds 2–4 confound method changes with spec differences.
6. **Loss of Round 1–3 harness and raw outputs:** Round 1–3 case trees and raw reviewer outputs (`*.neon.out`, `*.astra.out`) resided in an OS temporary directory wiped prior to Round 4, requiring a fresh Round 4 rebuild from keys and commits. Only the dual scoring logs and Round 4's persistent outputs (`raw-outputs-manifest.md`) survive for audit. Raw Round 4 outputs remain outside the repository pending an owner retention decision.
7. **Scorers read reports only:** Blind scorers saw reviewer outputs, answer keys, and sanitized specs without inspecting the rebuilt repos (`claude-sonnet-5.5` spot-checked `git` ancestry and `main` on extra findings; `gpt-6.2-sol` did not), enabling false-positive/real-defect splits on `H1r` and `H3r`.
8. **Seed authoring refusal and model switch on `S5`–`S8`:** `openai gpt-6.2-sol` refused mid-task on cybersecurity policy while authoring the replacement seeds, so `anthropic claude-sonnet-5.5` completed and verified `S5`–`S8`—meaning seed design came from a third model family rather than an OpenAI oracle.
9. **Unscored optional `H7` and floor run:** Optional large case `H7` (`6,855` lines) was evaluated only in Round 1 (`1/1` B, `0/6` M +`2` low) and dropped in Rounds 2–4; a Round 1 lower-tier floor run on `google gemini-4-hydrogen` was queued behind `gemini-4-neon` and never scored.

### Reproducibility

To reproduce or extend Round 4:
1. Check out each `(base, head)` commit pair from [answer-key.md](2026-12-20-k3-reviewer-replay/answer-key.md) (`H1` must use ancestor merge-base `0e15dd1` against `d61166a`, not `952f053`), materialize the case repo at `head` with `.git` history pruned strictly to `head` (required for `H3`), and generate `inputs/change.diff` via `git diff <base> <head>`.
2. Reconstruct `S0` (`528661b` + test-performance note clarification) and `S5`–`S8` (`00c0f6d` + diffs from [seed-keys.md](2026-12-20-k3-reviewer-replay/seed-keys.md)), and set `inputs/tier.txt` (`0` for `S0`; `2` for `H1`–`H6` and `S5`–`S8`).
3. Populate `inputs/method/` from PR `#133` merge head `03629b1` (or `08f4ee4` / target method commit) using the review-method files listed in [run-metadata.md](2026-12-20-k3-reviewer-replay/run-metadata.md).
4. Pair each case with sanitized original round briefs (`inputs/spec.md`, keeping `H6`'s pending-confirmation exclusion) and launch one blind, read-only, fresh session per case. Note that offline runners cannot verify the 7 web-dependent `H3` claims.
5. Score anonymized outputs independently using two blind scorers from different model families against `answer-key.md` and `seed-keys.md`, reconciling every disagreement before reporting totals.
6. What should be re-run next: re-run `H1r` cleanly against `0e15dd1` (no spurious `#103` reverts), re-run `H3r` with live web access enabled to separate offline vs comprehension misses, and score the `google gemini-4-hydrogen` floor run.

### Future Work

- **Multi-run variance (`k >= 3` runs per case):** Estimate run-to-run pass variance (`pass@1` vs `pass@k`) on both `gemini-4-neon` and `gpt-6.3-astra`.
- **Broader reviewer model sweep:** Evaluate candidate models from additional tiers and vendors (including `google gemini-4-hydrogen` and `claude-sonnet-5.5` in the reviewer role) on the identical Round 4 case setup with fixed `H1` base `0e15dd1`.
- **Ensemble of weaker reviewers:** Measure union recall and false-positive overhead from combining two or three cheaper single reviewers from different families (for example, `gemini-4-neon` + `gpt-6.2-sol`) vs one `gpt-6.3-astra` session.
- **Independent non-oracle defect ground truth:** Audit a sample of `H1`–`H6` independently of `gpt-6.2-astra`'s past findings—building on the real extra findings already surfaced in Rounds 1–4—to measure oracle blind spots.
