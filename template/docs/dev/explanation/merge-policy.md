---
title: How careful agents are, and who merges
type: explanation
status: active
summary: The five lines that say how much is checked before a change goes in, who merges, what the merge script cannot see, and what a team adds.
---
# How careful agents are, and who merges

Five lines under the limits in `AGENTS.md` say it. You get them filled in and can change each one at any time, or tell an agent to. `agents/cases/how-careful.md` shows both ready-made sets side by side:

- **Just me** (default): few stops. A small code change needs no second reader when its test was seen failing without it and an ordinary case was tried, and a red check may pass with a written reason.
- **Real people use it:** all checks green, a second reader for every code change, and you merge by hand when a serious fault is known.

This is about the whole project. How good one result has to be, and how much an agent asks you, you choose for each piece of work.

## Who merges

| | `the user` (default) | `agents` |
|---|---|---|
| An agent may | build, push its branch, open the pull request, and merge that one when you say so | also merge its own work once the check that the change needs has passed |
| Your yes | one sentence, also at the start: "fix it and merge it". At the levels that ask more, you choose once which changes you see first. An agent may pass it on to the agents it starts | not needed for ordinary work |
| Still needs your yes | everything under the limits: what cannot be undone, secrets, money, access, releasing or deploying. A yes to the merge does not include them | the same |

A known fault stops an agent once, whoever merges: it tells you who the fault hits, and merges if you still want it. When you leave an agent working alone, you can allow beforehand that a part with an ordinary fault goes in. A serious one, which can lose data or open a security hole, needs a yes that names it, and with "Real people use it" you merge that one by hand.

Undo a merge with `git revert -m 1 <merge commit>`. A deployment, a published package or a leaked secret cannot be taken back this way.

When agents merge, you no longer read each change first. What the review and CI both miss reaches the default branch. Keep merging yourself when a merge deploys or publishes, when CI holds production secrets, when strangers send pull requests, or when you want to read everything.

## What really holds
- **The merge script** (`tools/merge_guarded.py`, module `github`) reads "Who may merge" and "Red CI" from the default branch. It merges exactly the reviewed commit and refuses a fork, a running check, a red check that the line does not allow, and a review below what `agents/sensitive-paths.txt` asks for. Where agents merge, it also wants a second agent's look at every change to the limits part of `AGENTS.md`, CI, the check tools and itself. That stops mistakes, not an agent that means harm. It cannot see whether a review was honest or whether you really said yes. Anybody who can post a status can post `agent-review`.
- **The other three lines** are text. They work because agents read them.
- **GitHub** refuses only what you switch on there: `docs/dev/how-to/protect-the-repo.md`. An agent could leave the script out, but not that.

## When a team answers for it
There is no ready-made set for this yet. Take "Real people use it" and add:
- a person merges every change: `the user` in the first line, and under the limits "**Merging:** a person presses the button, never an agent";
- a second person approves risky work, and the branch is up to date with the default branch: both are GitHub settings, see "A stricter variant" in `docs/dev/how-to/protect-the-repo.md`;
- agents take nothing back by themselves: "**A merge broke something:** prepare the revert and wait."

Agents need an account of their own for this, else GitHub takes them for the person.
