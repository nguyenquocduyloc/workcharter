# Lens: use — Use and wording

Load only when triggered in [selection](selection.md). Record blocker/major cases per [cases](cases.md).
Triggers: [cold-reader](method-cold-reader.md), [scenario-tracing](method-scenario-tracing.md), [rule-consistency-audit](method-rule-consistency-audit.md).

## Plan-time cases

- `use.comprehension`: clear entry point, unambiguous wording (one meaning per sentence), concrete failure states/next actions, retired terms replaced across consumers, fresh-session executability.
- `use.accessibility`: keyboard/screen-reader/plain-terminal navigation, no color/padding-only meaning, clean tables/headings/escaped delimiters, text alternatives.
- `use.exclusion`: non-users affected, constrained/offline/no-test environments, appeal/fallback paths, concrete runnable user task.

## Builder self-check

- Reread every sentence written for a single unambiguous meaning and zero contradictions with other docs or rules.
- Grep across the repository for retired terms and verify instructions work in a fresh session without hidden context.

## Reviewer verification

- Run the [cold-reader](method-cold-reader.md) teach-back once before review on rule, doc, or skill text changes; mismatches with the plan are findings.
- Trace realistic user/agent scenarios against changed prose to catch ambiguous conditionals or dead links.

## Mechanical checks

- Run deterministic retired-term grep and link/format checks across changed docs and templates.
- Run [scenario-tracing](method-scenario-tracing.md) and [rule-consistency-audit](method-rule-consistency-audit.md) on rule/doc/skill edits.
