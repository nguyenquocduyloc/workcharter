# Skill checklist

A skill follows the open Agent Skills format. Only the fields below are allowed in `SKILL.md`; a tool-specific field is generated into that tool's copy, never written here.

## Front matter

| Field | Rule |
|---|---|
| `name` | Required. 1 to 64 characters: lowercase letters, digits, single hyphens, no leading or trailing hyphen. Equals the folder name and is unique across all skills. |
| `description` | Required. 1 to 1024 characters: what it does and when to use it. |
| `compatibility` | Optional. 1 to 500 characters: environment requirements only. |
| `metadata.invocation` | Optional, `user` or absent. `user` means only the user starts it (shared state, spend, approval). Absent means any agent may. |
| `requires` under `metadata:` | Optional, `work-tracker`. Set it when the steps create, read or move work items, or need this template's tools. `--all` skips tracker-bound skills unless paired with `--include-tracker-bound`. Use `--skill NAME` to install a specific skill, including a tracker-bound one. |
| `license` | Optional. Only for an imported skill: the upstream license. |
| `allowed-tools` | Optional, experimental. Space-separated; no commas. |

`metadata` is a map of strings, one level deep.

## Body

- [ ] Opens with what the skill does and when it applies.
- [ ] Steps are ordered and concrete; verification is a command, a check or an observable result.
- [ ] Stop conditions are explicit.
- [ ] Aim for 1,000 estimated tokens in the body and 2,000 in each reference. Workcharter's checker reports notes above those budgets. Put detail in `references/`.
- [ ] File references follow the [file path rules](#file-paths).
- [ ] Each routine local read has one `Normal-path read:` line in `SKILL.md` followed by its backticked path from the skill root. Include routine reads reached through references.
- [ ] No `TODO` placeholders.
- [ ] No secret, personal path or machine-specific assumption.
- [ ] No tool's invocation syntax. A portable skill avoids project-specific commands. A tracker-bound skill names the commands it needs.
- [ ] Routing (who owns an item, which status it moves to) is in the role charter, not here; a fact lives in one place.

## File paths

Write each file reference as an inline Markdown link or in backticks. Use one literal path per code span. A relative Markdown link resolves from the file containing it.

Keep a portable skill's required files inside its folder. Workcharter reports an error for a local Markdown link that points outside that folder. Backticked paths outside the folder without the [optional-integration annotation](#optional-integrations) and recognizable bare paths in prose produce warnings. The bare-path warning also covers paths inside the skill folder. Errors always fail the health check. Warnings fail with `--strict`.

## Optional integrations

After the closing backtick of an optional outside path, add one space and `(optional integration: NAME)`. Replace `NAME` with a lowercase kebab-case name. The annotation covers only that code span. Provide a fallback that works with the skill folder alone. For example, read `work/ACTIVE.md` (optional integration: work-tracker) when available and use the item list supplied by the user otherwise.

## Imported skills

- [ ] A `PROVENANCE.md` beside it holds the source URL, commit, author, license, what changed and the date.
- [ ] The upstream license allows redistribution with this template.
