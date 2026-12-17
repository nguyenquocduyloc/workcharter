---
name: case-breakdown
description: Breaks a plan into material cases, maps each to an enforcing rule and independent check, and flags coverage gaps before Confirm. Use when planning or stress-testing a consequential change.
---
# Case breakdown

List every material case a change must handle before Confirm, map each to what enforces and checks it, and flag unmapped gaps early.

1. Open [selection](references/selection.md) and sweep every pack's observable trigger against the change. Never open a pack file just to check whether it applies, never cap the number of packs, and never skip an applicable pack for budget.
2. Record one disposition line per pack above the case table using the three dispositions in [selection](references/selection.md).
3. Open [cases](references/cases.md) for the case table contract, risk levels, statuses, coverage bar, keyed notes, freeze rules, split gate and measurement.
4. Investigate all five core areas in [selection](references/selection.md) and every triggered pack (loading only the triggered `references/pack-*.md` files). Follow the core/pack seams in [selection](references/selection.md) so each concern yields one row.
5. Enter only blocker or major cases into the table, verify cited rules, files and tests against the source before claiming coverage, and end with one cross-pack interaction check on the most consequential outcome.
6. Check the split exit gate at Confirm and freeze the table; after Confirm, handle new cases only as [cases](references/cases.md) allows.

## Verify

- Every pack has a disposition line above the table, and one cross-pack interaction check is recorded.
- Every row meets the table format, risk coverage bar, swap test and keyed-note rules in [cases](references/cases.md).
- Every cited rule, file and test was verified against the source.

## Stop and ask

- A row triggers a blocking status or exceeds the split gate in [cases](references/cases.md).
- A proposed exclusion would waive a hard rule or close a real blocker ([cases](references/cases.md)).
