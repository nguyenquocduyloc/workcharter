---
summary: Canonical rule text and its copies in standalone skills.
owner_role: builder
---
# Shared skill components

Use kebab-case names. In `manifest.json`, map each component path to its consuming skill names. Top-level Markdown copies into `references/components/`. Shared Markdown templates and stdlib Python tools copy into the skill at their corresponding `assets/` and `scripts/` paths.

Edit the canonical file and run `python3 tools/check.py`: it writes the copies in the skills and the adapter copies. A copy that somebody edited is kept and named: move the change to the canonical file, then delete the copy. Commit the canonical file, manifest and skill-local copies together. Link to the skill-local copy from the skill. The installer includes that copy when it installs just the consuming skill.

`python3 tools/sync_components.py --check` reports missing or changed copies without writing. A manifest entry reserves its destination for sync. When removing an entry, remove its former copy and any links to it in the same change.

