---
when: CI is red, or the tests are slow
checked: 2026-12-25
---
# CI is red, or the tests are slow

A red check is a sign to look. The line `Red CI` in `AGENTS.md` says whether it stops a merge by itself: not when it says `may be merged with a reason` or is missing, but with `must be green` or any other words.

## Usual way
1. Open the log of the failed job and find the first error.
2. **A real fault** (something is broken, unsafe, or cannot be built): fix it before merging.
3. **Not a real fault** (wording, length, form, a time limit, a test that fails now and then): run it again once. If it stays red, write the name of the check and the reason in the pull request. With `must be green`, repair the check or tell the user; you do not merge.
4. To merge with such a check red, where the line allows it: `tools/merge_guarded.py … --accept-red "<check>=<reason>"`.

## Other cases
- **It fails on the default branch too, without your change:** not yours to repair here. Tell the user, and use step 3, with that as the reason.
- **GitHub itself refuses:** the repository requires that check. Fix it, or ask the user.
- **You cannot tell which kind it is:** treat it as real.
- **The tests are slow:** run the ones your change touches here, and the whole set in CI on a draft pull request.
