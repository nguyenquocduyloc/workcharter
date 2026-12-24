---
summary: Canonical rule text and its copies in standalone skills.
owner_role: builder
---
# Shared skill components

Use kebab-case names. In `manifest.json`, map each component path to its consuming skill names. Top-level Markdown copies into `references/components/`. Shared Markdown templates and stdlib Python tools copy into the skill at their corresponding `assets/` and `scripts/` paths.

Edit the canonical file and run `python3 tools/sync_components.py`, then `python3 tools/sync_agents.py` to rebuild any enabled adapter copies. Commit the canonical file, manifest and skill-local copies together. Link to the skill-local copy from the skill. The installer includes that copy when it installs just the consuming skill.

`python3 tools/sync_components.py --check` and `python3 tools/check.py` report missing or changed copies. A manifest entry reserves its destination for sync. When removing an entry, remove its former copy and any links to it in the same change.

Two tools also copy into a skill, with no manifest entry: the review-tier and reviewed-files tools go from the project's tools folder into `orchestrate-work`'s `scripts/` folder, so that the skill runs when installed alone. The list is fixed in `sync_components.py`; a manifest entry cannot add a source. The same commands keep them in step.
