# Advisor plan storage

Every mode creates a plan at the user's first answer and updates it before the next round. Reread it after compaction or on resuming. A plan starts `draft`, becomes `confirmed` after the required confirmations, and becomes `done` when the advice, critique, brief or work is delivered. A draft confers no grant. The advisor plan is separate from any tracked delivery plan. For non-forge delivery treat a saved revision or versioned deliverable as the review head. Apply the confirmed quality evidence and fallback to that revision.

Keep only decision-bearing user words verbatim. Omit secrets and private personal data as `[omitted: <kind>]`. Keep approvals and named-risk acceptances verbatim only in the private plan or original conversation. On resume, reconcile the plan with available records and restate progress before the next question. On request, refresh the plan's `Resume` section and hand off a path and a short kickoff naming the skills, next step and any pending questions. Share a sanitized summary with recipients who cannot read the plan. Never carry words verbatim into tracked artifacts.

## Show your own choices

Before you decide an open point yourself, look at what it does, not at how technical it sounds. It is a **user-only choice** when it settles one of these:

- `access`: who or which device can read, change, delete or decrypt the user's data,
- `credentials`: where a password, key or login is kept and who can use it,
- `personal`: which personal information reaches another person, a company, a message or a shared place,
- `money`: what costs money the user has not allowed,
- `loss`: which of the user's own files, versions or records are deleted or overwritten for good, or when.

The safer option counts too: "computers cannot delete old backups" settles `access`. These do not count, each for its own name only: for `personal`, files on the user's own computer that only they can read; for `loss`, a start time, or a file or log the work itself makes and replaces.

Ask once about each such choice, on its own. Put its limits, its exceptions and every case still open into the question, with the number you propose, so that one answer settles them: how many changed files stop the erasing, which computers would hold a password. Only an answer of the user that names it or hands it to you, or a checked fact that leaves no choice, settles it. A pick of something else settles only what a checked source shows it leaves no choice about. Never put a user-only choice in the `📌` list or announce it as decided: neither silence nor words you showed settle it. Permission to act stays a separate question.

Tell a spawned agent or the reader of a brief to bring every open user-only choice back to the user, or to you if you started them, and to list their own choices. Leave them other open details by name, never “whatever is left open”.

Record each other choice you made yourself in the plan's `Advisor-decided` section, with its effect in plain words, and show it to the user for veto:

| It comes up | The user sees it |
|---|---|
| Before the user accepts | In the `📌` list at Confirm or, in Explain, beside the restated objective |
| Later, in Advise or Explain | With the answer that uses it |
| Later, in Brief | In a box before you deliver the brief |
| Later, in Implement | In the final report |

A plan entry is no proof that the user saw it. End each line with `— touches: nothing — shown: not yet`, and name the box or message once the choice itself stood there. Before you write `nothing`, hold the line against the five names above. If one fits, ask the user, or cite the answer that settled it under `Decisions`. The checker refuses any other value of `touches`, and a `done` plan with a line not shown.

Only the words the user read count. A heading, a range of ids or a private log shows no choice. A shortened line shows only what it still says, so put every part of the plan line into the box.

## Before you deliver

Do this in every mode before you deliver anything, and again after each change to it. Go line by line through it and through the plan. In Implement also look through the finished work, a builder's part included, for user-only choices it made or changed, and for choices that change what the user gets or when it stops. Each choice, number, limit, check and step needs one of these:

- an answer of the user that names it or, as a checked source shows, leaves no other choice,
- a checked fact, such as a rule of the project, or
- if it is not a user-only choice, words in a box or message the user has read that say it, named on its `Advisor-decided` line. In Advise, Explain and Implement the message you are about to send counts too when the choice itself stands in it, and you may name it just before you send it. In Brief it never counts.

Being in the plan is not enough. Ask about what is the user's. Group your own choices in as many boxes as it takes. A fact needs only its source.

## Files and edits

Create a dedicated directory holding `plan.md` and any attachments. Try the user's explicit directory, then `work/plans/` (optional integration: work-tracker) if the tracker root and each directory down to the plan are ignored and untracked, then a private workspace folder under ~/.agents/plans/ outside Git. The default filename is <date-slug>/plan.md. Use a new directory per plan. Put any scratch files inside that private plan directory, or work without scratch files. Tracker plans keep the same directory checks on create, record and update. Recheck privacy in every enclosing checkout before each write, including any attachments and scratch. If no location is private and writable, keep the plan in-session. The tool reports the reason for rejecting an explicit path on stderr, then tries the remaining locations. Stdout gives the resulting path or “in-session only”.

Use the template linked from the skill entry. Set its skill, mode and intensity to the current session. Run advisor-plan-tool.py from the skill’s scripts folder. All user text goes through stdin. Use only redacted decision-bearing bytes, and keep them in-session if your tools cannot separate stdin from arguments.

- Create with `python3 -B advisor-plan-tool.py save DATE-SLUG [PLAN-DIRECTORY]`. Send the initial plan Markdown through stdin. Use a dedicated empty directory for an explicit location.
- To record an answer, run `python3 -B advisor-plan-tool.py record PLAN Q-ID` and send the answer bytes through stdin. The helper moves that open question into the plan's `Answers` section. Give each recorded excerpt a Q-number, including outcome answers and named-risk acceptances. Include any topic question id in its question text. The helper chooses a tilde fence longer than any tilde run in the answer. The LF immediately before the closing fence is framing. Preserve blocks byte for byte, including CR, CRLF and leading or trailing whitespace. Use attachments for other multi-line fenced content. Refresh the plan's `Resume` section after recording.
- For other edits, reread the verified private file and preserve every answer block byte for byte. Send the updated Markdown through stdin to `python3 -B advisor-plan-tool.py save DATE-SLUG PLAN DIGEST`, with the exact printed path and SHA-256 of the bytes you read. Do not continue at a different path after a rejected update without confirming which plan to use.
- After each edit run `python3 -B advisor-plan-tool.py check PLAN`. Fix structural errors before continuing. For an existing loose plan, use its exact path and digest to continue in its original format. The format-1 checker and recorder apply after migration. To migrate, verify a private destination, move the old file into its own directory as plan.md, then convert its sections while preserving every stored answer byte.

If an interrupted update leaves an empty .advisor-plan-write directory, verify the writer has stopped before removing the guard and retrying.
