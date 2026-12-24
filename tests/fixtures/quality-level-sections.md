## What is enough

Before round 1 the change states its promise (every confirmed success criterion included), what it leaves out and at most ten situations to handle: the case that caused it, the normal one, the likeliest misreading, a clash with another rule, an unattended run. The reviewer may add in round 1 and has the last word on it. Then it is closed; the builder never narrows it.

After round 1 a new situation blocks only when it breaks the promise or touches a red line. The reviewer records others as known limits; they start no round. A fault that a fix caused is never a new situation. Rule text says what to do in uncovered cases: take the choice that can be undone, else stop and report.

## When patching stops

One round is one consolidated review verdict on one pinned head, regardless of parallel lens reviewers. Every `blocking` verdict counts, whatever blocks: a finding, a red check or missing evidence.

The goal is one item of the confirmed plan, whichever pull requests carry it; without a plan, what the user asked for. The count follows the goal: a new pull request, a split, a new session or another reviewer does not start it again, and a split item keeps its origin's count.

The reviewer gives no verdict while a required check (never `agent-review`) still runs, and first sends a red one back to the builder, which is no round. The second time any is red when the verdict is asked for, the same or another, it blocks and counts. If a check outlasts the time the brief sets, the reviewer reports without a verdict and the lead goes on with other work.

Patching stops at the third `blocking` verdict on the same goal. It stops earlier when a cause returns (a fixed fault's root cause blocks again) or when a fix creates a new blocking finding for the second time. Whoever notices a missed stop stops then. The lead (whoever runs builder and reviewer) then changes the method and asks the person who decides, with a recommendation and a written reason:

1. **Cut** the failing part, when the reviewer says the rest can stand alone.
2. **Promise less** and name the open cases.
3. **One different method:** the reviewer's tested fix, the failing test and the contract first, or another or stronger builder.

With nobody there, or no answer in the time agreed before, the lead takes the first that keeps the goal and its confirmed success criteria, in this order or the one agreed before. A fallback in the brief may give up a criterion when the user confirmed exactly that. The lead leaves one clear question, in the project's queue where the escalation protocol names one, linked from the draft, else on the draft. It reports the question, goes on with other work, never waits idle and never asks twice.

After any choice at most two more verdicts follow, on the same review tier and gates. Then hand over what can stand alone and passes. The rest stays a draft with its open findings, and only the person extends it. A hold stays: no choice hands over the held part or merges anything by itself.

## When the person decides over a block

The verdict stays `blocking`. Nobody posts a pass for it, and no agent merges a version that is blocked or red, whatever grant it holds. The person who decides for the project may merge it with their own hands, after deciding on each named fault. The steps are in `merge-over-a-block.md` of `orchestrate-work` and `merge-work`.

Never prepare or help with a version that exposes a secret, harms others, breaks the law or states something false as fact, whoever asks.

## Who ranks a fault

The reviewer ranks. At `hardcore` one question at Confirm chooses which faults come to the person: those that block (default), or majors too. At `extreme` all do.

For these the reviewer proposes a rank and says who is harmed and how. The person settles it: one question for each, a round's faults in one box. The answer may raise a fault, or settle it among faults that do not block. An answer that lets through a fault proposed as blocking is a decision over a block. The reviewer records it. Until then the proposed rank counts.
