---
when: The user wants more or less checking in the whole project, real users, payments, private data or a second person appear, or GitHub does not do what the project's lines say
checked: 2026-12-25
---
# How careful the project is

Five lines under the limits in `AGENTS.md` say it. A preset only fills them in. Afterwards the lines alone count, and the user can change each one by itself.

| Line | "Just me" (default) | "Real people use it" |
|---|---|---|
| Who may merge | `the user` or `agents`: a choice of its own, no preset changes it | the same |
| Red CI | `may be merged with a reason` | `must be green` |
| Second reader | where a mistake matters | every code change |
| Serious known fault | merged after a yes to that fault | the user merges it by hand |
| More authority for agents | ask again if it grew | yes to the finished text |

With a second person, also read "When a team answers for it" in `docs/dev/explanation/merge-policy.md`. Only the person whose project it is changes the limits.

**What holds a line:** the merge script reads the first two from the limits part on the default branch, so they need exactly the words above. If it cannot read "Who may merge", the user merges. If "Red CI" is missing, a reason is enough; if it says something else, CI must be green. Nothing checks the other three: they work only because agents read them.

An ordinary known fault is the same in both sets: the agent stops, says it once, and merges on the user's word, or on the tick they gave for it in a grant.

## Offer more, once
When you notice that real people use the project, somebody pays, it keeps other people's private data, or a second person works on it, finish your work and then say it in plain words, for example:

> "Other people use this now. At the moment a small change with a test goes in without a second reader, and a red check with a written reason. Shall I make it stricter? Then all checks must be green, somebody else reads every code change, and you merge by hand when a serious fault is known. Each change takes longer. You can also pick just one of these."

Go on with your work whatever the answer is. After a no, write it down as a fact (`memory/README.md`), so that the next session does not ask again. Never change a line on your own idea.

## Change a line
1. Edit it in `AGENTS.md`, not through a Copier answer: that conflicts with lines changed by hand.
2. If the project has `.github/rulesets/protect-default-branch.json`, make it match: `check` is required only for `must be green`, `agent-review` only for `agents`.
3. It counts once it is merged. A line that lets agents do more needs the user's own word for that line and its new value; a wish for "less fuss" does not name it. Where agents merge, a second agent looks at every change to the limits part, unless the user edited it with their own hands or it is an unchanged template update.
4. If the user imported the ruleset into GitHub, they import it again.

## GitHub does not match the lines
Look with `gh api repos/{owner}/{repo}/rules/branches/<default>`. It does not show the older "branch protection rules". Only the user changes these settings.

| What you see | Say |
|---|---|
| GitHub asks for more and holds a merge back | "I did not merge #12. Your line lets a red check pass with a reason, but GitHub still demands a green `check`. Either I repair the check, or you take `check` out under Settings, Rules, Rulesets, `protect-default-branch`." |
| GitHub asks for less | Once, when the line is set: "The merge script keeps to this line, but GitHub itself would still allow the merge. If GitHub should refuse too, import `.github/rulesets/protect-default-branch.json`." |
| You cannot read the settings | "I could not see what GitHub enforces." |

A difference that holds nothing back is no reason to stop.
