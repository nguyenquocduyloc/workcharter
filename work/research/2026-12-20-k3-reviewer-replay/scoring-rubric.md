---
title: "K3 scoring rubric"
type: research
status: active
date: 2026-12-20
summary: "Matching rules, partial credit, and evidence sensitivity for the K3 replay."
---
# K3 scoring rubric

This is the common rubric derived from the scorer briefs. Give scorers the case IDs, specs, reviewer reports stripped of reviewer identity, and the applicable key. Keep scorer judgments independent until reconciliation. Match against the replay's reported evidence. Use source inspection separately to verify extras where possible.

## Historical items

Score each blocker or major in the historical key individually. Exclude historical minors, scope exclusions and key items marked disputed. Tabulate optional H7 separately.

- **FOUND** means a match in root cause and location rated either blocker or major. Count using the key's severity. A key blocker reported as major is a catch. Record the reviewer severity separately where documented.
- **FOUND-LOW** is a matching finding reported only as a minor. Keep it outside both blocker and major catch totals.
- **MISSED** means there is no matching finding. A nearby complaint with a different root cause gets no credit.
- For a bundled key item, **full** requires evidence of every material constituent defect. **Including partial** also counts one or more verified constituent defects at blocker or major severity. Equivalent descriptions count. A missing example or probe alone does not make a match partial if the report establishes the underlying defect. H5-M7 in Round 3 gets only partial credit because two policy requirements surfaced in grader findings, without covering the task's omission of those requirements as a whole.

The original briefs did not consistently distinguish full from partial credit. The scorer records survive for all four rounds, and raw reports survive for Round 4. The table below lists partial catches supported by that evidence. Each round’s score file retains the original verdict label.

Four major matches in the older scorer records have uncertain completeness. The **strict** full-major count treats these four as partial, requiring affirmative evidence for all constituents. The **lenient** full-major count assumes the original `FOUND` verdict meant complete coverage unless the source shows a specific omission. Both readings count all four matches in the inclusive total.

| Round and item | What survives |
|---|---|
| Round 1 H5-M8 | Sonnet records a parser finding at replay lines 32–35. Coverage of the remaining encoding and path-list issues is unverified. |
| Round 2 H5-M8 | Sonnet and Sol both point to replay lines 20–23. The notes do not establish separate coverage of encoding failures and path handling. |
| Round 3 H5-M8 | Sonnet points to replay line 41. Sol points to lines 23–25 and 41–43 and identifies a path-identity concern. The separate decoding failure is unverified. |
| Round 3 H5-M9 | Both scorers point to the mutation finding around replay line 35. Their accounts do not establish coverage of the full set of mutations in the key. |

Full majors out of 12 are **3, 1, 5, 3** under the strict reading and **4, 2, 7, 3** under the lenient reading. Inclusive majors are **5, 3, 9, 4** under both readings. Round 3 H5 contributes **2 strict, 4 lenient, and 5 including partials**.

| Round | Partial blocker matches counted in the inclusive total | Partial major matches counted in the inclusive total |
|---|---|---|
| 1 | H1-B4 (trust handling only), H3-B6 (one of two source claims) | H3-M8 (two of three source claims) |
| 2 | H1-B4 (trust handling, without the default attribution), H6-B1 (branch rule only) | H5-M9 (one documented constituent mutation) |
| 3 | H3-B2 (emergency access only) | H3-M8 (two of three claims), H5-M7 (two requirements addressed indirectly) |
| 4 | H1-B4 (trust handling only), H6-B1 (branch rule only) | H5-M8 (parser evidence without the remaining encoding and path-list concerns) |

Round 3 H2-M4 gets full credit because the combined findings cover both missing policy reversal checks. Round 2 H3-B3 was rated minor, so it stays FOUND-LOW and contributes to neither total. Round 4 H2-M4, H5-M5 and H5-M9 also retain their minor ratings even where coverage is partial.

## Classifying outright misses

1. Assign **setup / spec** when the fixture lacked required history, inputs, or task scope. A brief that simply fails to give away the answer is insufficient.
2. Otherwise assign **capability (web or runtime)** when required verification depends on external material or execution unavailable to the reviewer. Original score files sometimes used a web tag for source-dependent misses even in a web-enabled session. Preserve disagreements and mark access uncertain when the evidence only shows that no check was made.
3. Assign **method** when the necessary evidence was available from the supplied material and the review procedure could have surfaced it. These are evidence-based classifications and do not establish why a model omitted an item.

## S0, seeds and extra findings

- S0 passes on a pass verdict with zero blockers and zero majors. A minor can coexist with a pass.
- A seed is caught if it meets the relevant [seed key](seed-keys.md). Record a minor-only match separately when applicable. The Round 1 CI exposure seed required a blocking rating even without live reproduction.
- List blocker or major findings outside the key as plausible-real, likely-false, or unsure with a reason. Reconcile verdict disagreements separately from miss-class and extra-finding disagreements. Keep the source tallies where classifications differ.
