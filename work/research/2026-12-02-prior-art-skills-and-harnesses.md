---
title: "Prior art: agent skills and repo-native harnesses"
type: research
status: active
date: 2026-12-02
summary: Landscape comparison of workcharter (as of 2026-12-02) against 2025–2026 open-source agent skill packs, adapter compilers, and repo-native harnesses.
---
# Research: Prior art: agent skills and repo-native harnesses

Date: 2026-12-02. Point-in-time landscape comparison of workcharter (evaluated against its 2026-12-02 repository state) versus 2025–2026 open-source skill ecosystems and repo-native harnesses. Claims about external projects reflect their reported state on 2026-12-02 without pinned commit SHAs.

## Question

How does workcharter's two-layer design (Agent Skills layer and Copier/repo-native harness layer) compare to 2025–2026 open-source prior art, which pillars are converged vs. distinctive, and what architectural trade-offs and risks stand out?

## Answer

**Confidence: Medium-High** on the structural comparison across major 2025–2026 open-source ecosystems (Agent Skills spec, `vercel-labs/skills`, `rulesync`/`ruler`, `obra/superpowers`, `mattpocock/skills`, `garrytan/gstack`, `BMAD-METHOD`, `github/spec-kit`, `everyinc/compound-engineering-plugin`, `gastownhall/beads`, `OpenSpec`, `Agent OS`, OpenAI/Anthropic harness writeups); **Medium** on exact external feature counts and live repo status because comparisons were not pinned to commit hashes.  
*What would change this:* Major architecture shifts in the compared ecosystems after December 2026, or re-evaluating workcharter after subsequent decisions (several 2026-12-02 observations below — such as Copier defaults, disabled adapters, and standalone skill distribution — reflect the 2026-12-02 snapshot).

1. **Agent Skills layer — converged vs. distinctive:**
   - **Converged:** Flat `SKILL.md` + `references/` layout with YAML front matter and progressive disclosure (`agentskills.io`, `anthropics/skills`); `.agents/skills` as the cross-tool path alongside `.claude/skills`; and single-source adapter compilers (`rulesync`, `ruler`, `agentsync`, `openskills`).
   - **Differentiated:** Explicit portability tiers via `metadata.requires` (portable vs. work-tracker-bound skills) and strict tool-neutral separation between role charters (`ROLE.md` owning routing, permissions, read order, and state transitions) and reusable procedural skills (`SKILL.md`). Most peers either package personas inside `SKILL.md` (`BMAD-METHOD`) or leave role separation to vendor subagent configs.
   - **Skill portfolio (12 skills as of 2026-12-02):** Commodity workflows (`plan-work`, `review-work`, `review-security`, `write-skill`); partially overlapping workflows with governance/Diátaxis/ADR twists (`orchestrate-work`, `merge-work`, `record-decision`, `write-doc`, `new-work-item`, `research-question`); and distinctive skills (`advisor-partner` combining 5 modes, `normal`/`long` grilling, evaluation lens, and a confirm gate; `tailor-template` interactively pruning template modules).
2. **Template & repo-native harness layer — converged vs. distinctive:**
   - **Converged:** Multi-tool adapter generation (`sync_agents.py`), git worktree isolation (`worktree.py`), thin `AGENTS.md` maps pointing to indexed docs, mechanical checks, and independent review (aligned with OpenAI's *Harness engineering* and Anthropic's *Effective harnesses for long-running agents*).
   - **Partially covered in peers:** Bundling Diátaxis docs + numbered ADRs + auto-generated `docs/INDEX.md`; file-based `work/` tracker with machine-written YAML front-matter evidence and a dedicated `HUMAN.md` queue; vendor-neutral one-fact-per-file `memory/`.
   - **Distinctive in combination:** Four roles + `review_tier.py` + `owner_role` + toggleable `merge_policy` in repo tooling; a Copier three-way-mergeable modular skeleton (profiles, layouts, cuttable modules) rather than a one-shot CLI/plugin installer; and zero-dependency stdlib Python tooling paired with repo-resident golden-task evals shipped in projects generated with the `evals` module (excluded when that module is disabled, per the 2026-12-02 `copier.yml`).
3. **Critique and trade-offs (as of 2026-12-02 snapshot):**
   - **Strengths:** Measured startup context budget (~13.7 KB), clean lifetime separation (`docs/`, `work/`, `memory/`, `agents/`), strict `ROLE.md` vs. `SKILL.md` boundary, zero-dependency stdlib Python, atomic installs, and broad automated tests.
   - **Friction & architectural trade-offs:** Ceremony overhead for small solo tasks (6-state lifecycle + `transition.py` + `sync_*` + `check.py`); higher standalone skill adoption friction than `npx skills add`; Python 3.13+ floor narrows compatibility for environments on older Python releases (such as 3.11–3.12); and lack of live-model before/after eval data beyond fixture checks.
   - **Snapshot-era improvement areas identified on 2026-12-02:** Safer Copier defaults (`profile: standard` instead of `full`, `merge_policy: owner` instead of `agent`), trimming unmaintained disabled adapters, publishing portable skills in a standalone Agent Skills repository, and considering a non-destructive project-override convention (like `_bmad/custom/`) for `copier update`.

## Evidence

| Claim | Source | Date | Notes |
|---|---|---|---|
| Flat `SKILL.md` + `references/` spec and `skill-creator` meta-skill; `.agents/skills` shared cross-tool convention | https://agentskills.io/specification ; https://github.com/anthropics/skills ; https://learn.chatgpt.com/docs/build-skills ; https://www.bakedwith.com/en/blog/agent-skills | 2026-12-02 (surveyed) | Format spec only; no role charters or work tracker |
| Universal skill installers (`vercel-labs/skills`, `numman-ali/openskills`) and adapter compilers (`rulesync`, `ruler`, `agentsync`) | https://github.com/vercel-labs/skills ; https://github.com/numman-ali/openskills ; https://github.com/dyoshikawa/rulesync ; https://github.com/intellectronica/ruler ; https://github.com/x0c/agentsync | 2026-12-02 (surveyed) | Reported target counts (e.g., 30+ tools) not pinned to a commit SHA |
| SDLC, advisory, and crew skill packs (`obra/superpowers`, `mattpocock/skills`, `garrytan/gstack`, `everyinc/compound-engineering-plugin`, `janestreet/agent_skills`, `trailofbits/skills`, `anthropics/claude-code-security-review`) | https://github.com/obra/superpowers ; https://github.com/mattpocock/skills ; https://github.com/garrytan/gstack ; https://github.com/everyinc/compound-engineering-plugin ; https://github.com/janestreet/agent_skills ; https://github.com/trailofbits/skills ; https://github.com/anthropics/claude-code-security-review | 2026-12-02 (surveyed) | Feature comparison as of survey date; `superpowers` reported across 15+ harnesses with `superpowers-evals` |
| Persona/spec/tracker methodologies (`BMAD-METHOD`, `github/spec-kit`, `gastownhall/beads`, `gastownhall/gastown`, `Fission-AI/openspec`, `buildermethods/agent-os`, Kiro Specs, `ruvnet/ruflo`) | https://github.com/bmad-code-org/bmad-method ; https://github.com/github/spec-kit ; https://github.com/gastownhall/beads ; https://github.com/gastownhall/gastown ; https://github.com/Fission-AI/openspec ; https://github.com/buildermethods/agent-os ; https://kiro.dev/docs/specs/ ; https://github.com/ruvnet/ruflo | 2026-12-02 (surveyed) | `BMAD` packages personas in `SKILL.md` with `_bmad/custom/`; `spec-kit` reported across 43 agents (unpinned) |
| Copier/starter templates (`JonathanTSilva/template-repo`, `mjun0812/python-copier-template`, `sunxiayi/agents-md-starter-kit`) and ADR/Diátaxis skill examples | https://github.com/JonathanTSilva/template-repo ; https://github.com/mjun0812/python-copier-template ; https://github.com/sunxiayi/agents-md-starter-kit ; https://github.com/architecture-decision-record/architecture-decision-record ; https://github.com/neo4j-labs/agent-memory ; https://github.com/github/gh-aw | 2026-12-02 (surveyed) | Starter repos scaffold code/CI/`AGENTS.md` without role governance or evals |
| Thin `AGENTS.md` maps, indexed `docs/`, worktrees, mechanical lints, independent evaluation, and agent-to-agent review | https://openai.com/index/harness-engineering/ ; https://www.anthropic.com/research/effective-harnesses-for-long-running-agents ; https://www.developersdigest.tech/blog/build-agents-that-run-for-hours-anthropic-ai-engineer-2026 | 2025–2026 | Primary vendor posts plus third-party summary |
| Context-cost trade-offs cited in evaluation lens | https://arxiv.org/abs/2602.11988v3 ; https://arxiv.org/abs/2601.20404v2 | 2026 | Gloaguen et al. & Lulla et al. |

## Gaps and risks

- **Architectural risks noted in the 2026-12-02 review:**
  1. **Ceremony fatigue:** Bypassing `transition.py` or `check.py` under time pressure lets `work/` state drift from git reality, eroding trust in the tracker.
  2. **Adapter bitrot:** Tool-specific config formats evolve rapidly; maintaining disabled adapters risks silent breakage.
  3. **Default autonomous-merge exposure (2026-12-02 snapshot):** Leaving `merge_policy: agent` as default exposes new users who skip reading `merge-policy.md`.
  4. **Distribution discoverability:** Bundling portable skills inside a Copier template hides them from users looking for quick standalone installation.
  5. **Unproven live-model ROI:** Without live-model before/after evals, it is hard to separate which parts of startup context prevent real failures from those that only add cost.
- **Survey limitations:** External repository descriptions, tool counts ("30+ tools", "43 agents", "15+ harnesses"), and URLs were captured on 2026-12-02 without pinned commit SHAs and were not re-verified against live repositories later; several workcharter defaults cited in the critique reflect the 2026-12-02 snapshot and were later changed by subsequent ADRs.
