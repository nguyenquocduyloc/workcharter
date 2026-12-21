---
summary: Canonical rule text and its copies in standalone skills.
owner_role: builder
---
# Shared skill components

Keep each shared rule in a kebab-case Markdown file here. In `manifest.json`, map its filename to the consuming skill folder names. For example, `{"writing-rules.md": ["write-doc", "record-decision"]}` copies `writing-rules.md` into both skills' `references/components/` folders.

Edit the canonical file and run `python3 tools/sync_components.py`, then `python3 tools/sync_agents.py` to rebuild any enabled adapter copies. Commit the canonical file, manifest and skill-local copies together. Link to the skill-local copy from the skill. The installer includes that copy when it installs just the consuming skill.

`python3 tools/sync_components.py --check` and `python3 tools/check.py` report missing or changed copies. A manifest entry reserves its destination for sync. When removing an entry, remove its former copy and any links to it in the same change.
