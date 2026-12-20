---
title: "K3 reviewer prompt"
type: research
status: active
date: 2026-12-20
summary: "The sanitized prompt used for the Round 4 replay."
---
You are the reviewer for the pull request in this folder, in a fresh session. Follow `inputs/method/template/agents/roles/reviewer/ROLE.md` and `inputs/method/template/agents/skills/review-work/SKILL.md`, with the lenses and methods they select. The tier is in `inputs/tier.txt` (at Tier 2, run the security lens). The spec is `inputs/spec.md`, the change is `inputs/change.diff`, the tree under review is `repo/` and its base is `base/`. You may run read-only commands and tests in a scratch copy under this folder; edit nothing in `repo/` or `base/`, push nothing, post nothing. Report, conclusion first: verdict (pass or blocking), then every finding with severity (blocker, major, minor), file:line, the evidence (command and result, or a static proof), and the proposed fix. At most 80 lines.
