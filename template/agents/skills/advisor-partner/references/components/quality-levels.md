# Quality levels

Use the level in the confirmed brief. If it is omitted, use `solid` and list the effective level in the pull request body. Count completed review rounds from 1 across heads, fix batches and reviewers. The backstop is a limit on review rounds for the pull request.

| Level | Review-round backstop | Evidence before pass |
| --- | --- | --- |
| prototype | 2 | The intended function works. |
| usable | 3 | The intended function works. A fresh tester compares it with the old way on real tasks. |
| solid | 6 | Usable evidence and a reasonable measurement of the intended result. Cold reader for changes to rules, documentation or skill text. |
| polished | 10 | Solid evidence with testers on at least two models. |

Apply the first matching row for each finding and condition. Check all applicable red lines. `Any` matches every value. Evaluate the table after the review on the pinned head. For a mix of findings take the most restrictive action: Hold and fall back, Fall back, Hold, Fix, Record. Use the evidence row even when there are no findings.

| Level | Severity | Condition | Below backstop | At backstop | Unattended grant-authority, below | Unattended grant-authority, at |
| --- | --- | --- | --- | --- | --- | --- |
| Any | Any | Red CI | Fix | Fall back | Fix | Fall back |
| Any | Any | Harm beyond project | Hold | Hold and fall back | Hold | Hold and fall back |
| Any | Any | Secrets | Hold | Hold and fall back | Hold | Hold and fall back |
| Any | Any | Hard rule | Hold | Hold and fall back | Hold | Hold and fall back |
| Any | Any | Security, block | Hold | Hold and fall back | Hold | Hold and fall back |
| Any | Any | Data loss, block | Hold | Hold and fall back | Hold | Hold and fall back |
| Any | Any | Security, allow | Use severity | Use severity | Hold | Hold and fall back |
| Any | Any | Data loss, allow | Use severity | Use severity | Hold | Hold and fall back |
| Any | Any | Required evidence missing | Fix | Fall back | Fix | Fall back |
| prototype | Any | Ordinary defect | Record | Record | Record | Record |
| usable | blocker | Ordinary defect | Fix | Fall back | Fix | Fall back |
| usable | major or minor | Ordinary defect | Record | Record | Record | Record |
| solid | blocker or major | Ordinary defect | Fix | Fall back | Fix | Fall back |
| solid | minor | Ordinary defect | Record | Record | Record | Record |
| polished | Any | Ordinary defect | Fix | Fall back | Fix | Fall back |

- **Use severity:** Apply the ordinary defect row for the level and severity. The security setting defaults to `block`. Only the user may set `allow` for the project, in their own words in session. An agent never changes the security setting. Read the setting from the trusted project rules in effect before the change. Missing, unreadable or unknown values mean `block`. `allow` covers only harm within the project and all hard rules still apply.
- **Hold:** Keep the merge for the user, report the red line and continue other work. Safe fixes within the brief may proceed below the backstop. An unattended grant never clears the hold or changes the setting.
- **Fix:** Continue the fix loop. After two rounds with blocking findings introduced by fixes, change method (use the reviewer's tested fix or a stronger model). If that attempt fails, fall back. At the backstop, fall back without another round.
- **Fall back:** Run the item's pre-set fallback from Confirm or the brief. With none, split only if the reviewer says the finished part is safe to merge alone. Otherwise leave the pull request draft, continue other work and report it. Any changed scope needs its own review and gates. A fallback never merges automatically. **Hold and fall back** keeps the red-line hold while running the fallback.
- **Record:** Keep the finding open as an accepted defect with what it is, its severity, why it is accepted, the workaround and the paydown. The orchestrator files the follow-up within its authority or records it for the parent. The selected level supplies the acceptance threshold and conveys no authority to accept a separate risk.

The reviewer gives `pass` only when the required evidence is present and every remaining finding resolves to Record. Otherwise give `blocking`. A red CI always blocks. Merge still requires the project's hard rules, never-list, exact-head review and CI gates, guard and authority.
