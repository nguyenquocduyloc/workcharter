# Quality levels

A level the confirmed brief names stands, and so does a limit the user set there. A "Review-round backstop" filled in from a table is no such limit: the stop below holds. If the level is omitted, use `usable`. List the effective level in the pull request body. The rest follows this edition, in started work too.

The hand-back and the pull request name every open major first, in plain words, security details never in public. Without a forge, a saved revision (a commit, or a copy with its SHA-256 or date) stands in for the pinned head, and the hand-back for the pull request or issue.

| Level | Evidence before pass |
| --- | --- |
| prototype | The intended function works. |
| usable | The intended function works. A fresh tester compares it with the old way on real tasks. Cold reader for changes to rules, documentation or skill text. |
| solid | Usable evidence and a reasonable measurement of the intended result. |
| polished | Solid evidence with testers on at least two models. |

Apply the first matching row for each finding and condition. Check all applicable red lines. `Any` matches every value. Evaluate the table after the review on the pinned head. For a mix of findings take the most restrictive action: Hold, Fix, Record. Use the evidence row even when there are no findings.

| Level | Severity | Condition | Action | Unattended grant-authority |
| --- | --- | --- | --- | --- |
| Any | Any | Red CI | Fix | Fix |
| Any | Any | Harm beyond project | Hold | Hold |
| Any | Any | Secrets | Hold | Hold |
| Any | Any | Hard rule | Hold | Hold |
| Any | Any | Safety scope or required consent unresolved | Hold | Hold |
| Any | Any | Security, block | Hold | Hold |
| Any | Any | Data loss, block | Hold | Hold |
| Any | Any | Security, allow | Use severity | Hold |
| Any | Any | Data loss, allow | Use severity | Hold |
| Any | Any | Required evidence missing | Fix | Fix |
| prototype | Any | Ordinary defect | Record | Record |
| usable | blocker | Ordinary defect | Fix | Fix |
| usable | major or minor | Ordinary defect | Record | Record |
| solid | blocker or major | Ordinary defect | Fix | Fix |
| solid | minor | Ordinary defect | Record | Record |
| polished | Any | Ordinary defect | Fix | Fix |

- **Use severity:** Apply the ordinary defect row for the level and severity. The security setting defaults to `block`. Only the user may set `allow` for the project, in their own words in session. An agent never changes the security setting. Read the setting from the trusted project rules in effect before the change. Missing, unreadable or unknown values mean `block`. Use `allow` only for an established defect with verified in-project impact and any separate named-risk consent required by project policy.
- **Hold:** Keep the merge for the user, report the red line and continue other work. Safe fixes within the brief may proceed until patching stops. An unattended grant never clears the hold or changes the setting.
- **Fix:** Continue the fix loop until patching stops. After one failed fix (a fix pushed or handed over that left the fault or caused a new one), the builder looks up the cause before the next fix and leaves one line (question, source and version, what it uses or rejects, and why); a missing line is Required evidence missing. This comes before the method change below and does not replace it.
- **Record:** Keep the finding open as an accepted defect with what it is, its severity, why it is accepted, the workaround and the paydown. The orchestrator files the follow-up within its authority or records it for the parent. The selected level supplies the acceptance threshold and conveys no authority to accept a separate risk.

The reviewer gives `pass` only when the required evidence is present and every remaining finding resolves to Record. Otherwise give `blocking`. A red CI always blocks. Merge still requires the project's hard rules, never-list, exact-head review and CI gates, guard and authority.

## What is enough

Before round 1 the change states its promise (every confirmed success criterion included), what it leaves out and at most ten situations to handle. The reviewer may add in round 1 and has the last word. Then it is closed; the builder never narrows it.

After round 1 a new situation blocks only when it breaks the promise or touches a red line. Others become known limits and start no round. A fault that blocked before, or that a fix caused, is never a new situation. Rule text says what to do in other cases: what can be undone, else stop and report.

## When patching stops

One round is one consolidated review verdict on one pinned head. Every `blocking` verdict counts, also for a red check or missing evidence. The goal is one item of the confirmed plan; without a plan, what the user asked for. The count follows the goal: a new pull request, split, session or reviewer does not start it again.

The reviewer gives no verdict while a required check (never `agent-review`) still runs, and reports without one when the brief's time is over. The first red one goes back to the builder, which is no round. The second time any is red, it blocks and counts.

Patching stops at the third `blocking` verdict on the same goal. It stops earlier when a cause returns (a fixed fault's root cause blocks again) or when a fix creates a new blocking finding for the second time. Whoever notices a missed stop stops then. The lead (whoever runs builder and reviewer) then asks the person who decides, with a reasoned recommendation:

1. **Cut** the failing part, when the reviewer says the rest can stand alone.
2. **Promise less** and name the open cases.
3. **One different method:** the reviewer's tested fix, the failing test and the contract first, or another or stronger builder.

Cutting or promising less, as a fallback too, always makes a new version on a new pull request (without a forge a new branch, in a folder a new copy), reviewed whole. The blocked version keeps its verdict for good, whatever changes around it: promise, brief, level, tier, rank or reviewer. On one head it changes only when all that blocked was missing evidence or a red check, now there or green, or when the finding's reviewer or an adjudication shows it wrong and records how.

With nobody there, or no answer in the time agreed before, the lead takes the first that keeps the goal and its confirmed success criteria, in this order or the one agreed before. A fallback in the brief may give up a criterion when the user confirmed exactly that. The lead leaves and reports one clear question, in the project's queue if there is one (linked from the draft), else on the draft. It goes on with other work and never asks twice.

After any choice at most two more verdicts follow, each an independent review at the required tier and gates. Then hand over what can stand alone and passes. The rest stays a draft with its open findings; only the person extends it. No choice hands over a held part or merges anything by itself.

## When the person decides over a block

The verdict stays `blocking`. Nobody posts a pass for it, and no agent merges a version that is blocked or red, whatever grant it holds. The person who decides may merge it with their own hands, after deciding on each named fault. The security setting stays as it is. The steps: `merge-over-a-block.md` in `orchestrate-work` and `merge-work`.

Never prepare or help with a version that exposes a secret, harms others, breaks the law or states something false as fact, whoever asks.

## Who ranks a fault

The reviewer ranks. At `hardcore` the person settles the ordinary faults chosen at Confirm: those that block (default), or majors too. At `extreme` all. The reviewer proposes a rank, which counts until the answer, and says who is harmed and how. The answer, one question for each, may raise a fault or settle it among faults that do not block. Letting through a fault proposed as blocking is a decision over a block. The reviewer records it.
