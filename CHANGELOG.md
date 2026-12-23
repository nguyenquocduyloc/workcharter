# Changelog

## [Unreleased]

### Breaking

- The advisor plan tool (`check` and `record`) refuses a plan with `status: done` when an `Advisor-decided` line does not end with where the user saw the choice, or, in a plan for a brief, names only the final report or message. The place is a reference such as `— shown: box 3 item 2`, `question Q7`, `message 4` or `final report`, several separated by commas. Free text is refused in every status, and so are a line without a choice and a second `touches` field. In every status it also refuses an `Advisor-decided` line without `— touches: nothing`: a choice about access, credentials, personal information, money or lost data is the user's and is asked. Add it to older plans before you check them or record into them again. It also refuses a `done` Brief or Implement plan without a line `- Fresh reader: <what it found, or why none ran>` in `Cases and evidence`.

- After `copier update`, a custom portable skill (one without `requires: work-tracker`) can fail `python3 tools/check.py --strict` for three reasons: a backticked outside path without an [optional-integration annotation](template/agents/skills/write-skill/references/checklist.md#optional-integrations), a [bare path in prose](template/docs/dev/reference/commands.md.jinja#bare-paths) (including paths inside the skill folder), or a `Normal-path read:` declaration that resolves outside the folder. These are warnings, so only `--strict` fails. A fourth cause also fails the plain `python3 tools/check.py`, and so the optional pre-commit hook blocks commits: a local Markdown link outside the skill folder is now an error in every Markdown file of a portable skill, including `assets/` and nested `references/` files, and in links with single-quoted or parenthesized titles, an angle-bracket destination, a query or fragment part, or a label wrapped across lines, at any length. Remedies: for a tracker-bound custom skill, add `requires: work-tracker` under `metadata:` in its `SKILL.md` front matter, which turns off these checks. To keep a skill portable, move required outside files into the skill folder and link to the local copies, or annotate an optional backticked outside path. Write file references as inline Markdown links or in backticks. Refresh adapters with `python3 tools/sync_agents.py` and rerun the strict check.

- The health check reads Markdown links in every Markdown file with one CommonMark-shaped scanner. It now also finds links with titles, angle-bracket destinations, balanced parentheses, labels wrapped across lines and links around images, and it skips fenced code nested in lists or quotes and indented code. A link written with a backslash before its opening bracket is plain text, so it is no longer checked; in a portable skill, a path in it is reported as a bare path. A broken link target it missed before now fails `python3 tools/check.py`. Fix the target, or put example links in code.

- The standalone `advisor-partner` now defaults to `long`. Install `advisor-associate` for everyday work and `normal`. Update saved invocations and remove the old standalone partner folder or replace it with `install_skills.py --force` in each configured skills directory. Keep existing private plans and point the new advisor at their paths when resuming.

- Limited delegation via the `grant` skill is retired. Use `grant-authority` for a confirmed, time-bound plan. An empty irreversible-action list still permits eligible reversible merges under owner policy. Standalone users must manually remove the old `grant` folder from each skill install directory.

### Added

- A `grant-authority` run now asks, as part of its fallback question, what to do with a defect that failed the same way on the default branch before the run (a closing-chat line, an issue, or a separate pull request inside the plan's area and the grant's limits); data-loss, security or authority details stay private, and such an older defect is changed only with consent to that defect.
- The confirmed quality level sets the review verdict, review-round backstop and fallback. From usable up, a fresh tester compares the result with the old workflow on real tasks.

- Shared skill components can ship as byte-identical copies inside each consuming skill. The generated project's health check detects drift.
- The health check reports backticked outside paths in portable skills and estimates skill size in tokens.

### Changed

- A pull request that depends on an unmerged one no longer always waits. When waiting would stall the work and the two edit different files, it uses a GitHub stack or a plain chain: see [parallel work](template/agents/protocols/parallel-work.md#dependent-pull-requests). Sessions on different topics each keep a draft pull request with a Coordination block, and two agents may edit `agents/` at once unless they touch the same file or rule.
- `orchestrate-work` now works when installed alone, so `install_skills.py --all` installs it again, with its own copies of the two review tools. If you edited `tools/review_tier.py` or `tools/reviewed_files.py`, run `python3 tools/sync_components.py` and then `python3 tools/sync_agents.py` after updating; the health check reports `component-drift` until you run the first.
- In `orchestrate-work`, finishing a review now has its own file, [finish-review.md](template/agents/skills/orchestrate-work/references/finish-review.md), and so does merging, [merge.md](template/agents/skills/orchestrate-work/references/merge.md). The rules are unchanged. The old headings in `references/review-tiers.md` stay for now and point to the new places; update your own links to them.
- The advisors now differ on purpose in how technical they get. `advisor-associate`, and `advisor-partner` at `long`, ask few technical questions. `advisor-partner` at `hardcore` and `extreme` asks as many as the work can use.
- At `long`, `advisor-partner` sorts every open point before it asks. It does not ask what a checked source or an earlier answer settles, lists easily reversed technical choices for veto, and asks only what belongs to the user. A point that comes up later, also after Confirm, is treated the same way before a brief is delivered.
- Both advisors ask separately about any choice that settles who can read your data, where credentials are kept, which personal information goes to whom, what costs money, or what is deleted for good. A brief tells its reader to bring such an open choice back to you. Such a choice no longer stands in the list you accept by silence. In Implement the check before the report also covers the finished work.
- Before a brief is delivered, and in Implement before the work starts and on the finished work, a small fresh agent compares the questions you were asked, and your answers, with the result. The advisor asks you about anything you never allowed and about ideas of yours that went missing. On finished work it also compares the final report with the work itself, such as defaults and the order of fallbacks. Without such an agent it compares itself and says so. A grant, an unattended run or an item held for you does not skip this. The plan tool prints a note while an Implement plan with finished items has no `- Fresh reader: finished work, ...` line with the number of findings. Every difference it finds between the report and the work goes into the report, or into the plan with the reason. You get the report or brief in the words that agent last read.
- Before Confirm and before delivery both advisors go through every place that keeps your data, every password or key and every limit that stops or erases something, and ask separately about each open choice. They list these in the plan with the answers or checked facts that settle them, including administrator passwords and logins of outside services that the result needs but does not name. A technical detail stays open until the version to be used was checked.
- At `hardcore` and `extreme`, when no comparison with the current way can run at all, the advisor says what it tried and asks whether to wait or go on without it.
- Both advisors ask before they replace or drop a tool, a way or an idea you named, even when the result looks the same.
- `sync_agents.py` replaces adapter files in one step and keeps their mode, and names each file it keeps or skips instead of removing or writing it: see [the manifest rules](template/agents/adapters/README.md#commands).
- The health check groups notes by code, with a count and example location. Use `--verbose` for every note. Token and size findings remain notes.

- Both advisors use one Markdown plan template with Resume first, a required weighted Todo, and byte-exact fenced answers. New plans use one private directory each, with plan.md and any attachments inside it. Each standalone advisor ships the checker and stdin recorder.
- Existing plans can be resumed at their current paths and in their current format. To migrate one, choose a private directory, move the existing file to plan.md inside it, and move its attachments there. Update path references, convert the sections using the shared template, preserve the recorded answer bytes, and run the new checker.

- Reviewers use `reviewed_files.py` to record and reconcile the reviewed paths. The merge procedure points to `grant-authority` for grant-run rules.
- `second-opinion`, `write-doc`, `case-breakdown`, `progress-report`, `record-decision`, `model-domain` and `research-question` work when installed alone, with fallbacks for project integrations. The default bulk installer now includes `research-question`.

### Fixed

- Both advisors complete Confirm only when every question of the round is answered, across boxes and chat, and ask for acceptance again when an answer changes what was accepted. Leaving out the advisor-decided list in a reply accepts it. Both also wait for a pending box, and give confidence only on recommended decision options.
- `advisor-partner` moves questions that do not fit to the next box and checks the builder and reviewer as a pair. With two reviews, only the landing reviewer gets the reviewer role and posts, after the second has returned its findings.
- When the user chooses an independent review, both advisors set the review tier to at least Tier 1, so a small change cannot finish on the builder's own check. A brief from `advisor-associate` also carries the confirmed quality level and any chosen reviewer.
- `tools/sync_indexes.py` keeps a `docs/<folder>/INDEX.md` it did not generate as it is, and lists that folder's docs in `docs/INDEX.md` without splitting it.
- Standalone skill installs refuse source symlinks before replacing a skill.
- Standalone skill installs also refuse symlinks in the destination path, including when replacing an existing bundle.
- `archive_item.py` reports a failed move as one error and leaves the item whole where it was. A sweep that stops part way lists what it archived and updates the indexes.
- `new_adr.py` leaves no new record and the older one unchanged when it fails, for example when the superseded record has broken front matter.
- `eval_harness.py --cmd` refuses a quoted `{id}`, `{role}` or `{prompt}` when the quotes would break its value, and says to write it without quotes.
- The Codex guide says how to turn on the question box outside Plan mode, and what happens without it.
- The README says the work record is self-declared, not proof of who built and reviewed. The contribution guide says who writes the body of `brief.md` and which tools write its front matter.

### Changed

- The escalation protocol focuses on routing, stops, the queue, recording answers, and pushback. The advisor skill carries the questioning method.
- Both advisors ask in the tool's native question box. Without a box, or when it fails, they ask in plain Markdown, never in a code block. The markers for single-choice and multi-select questions are gone, and every box or chat round ends with an open question. A bold notice says that AI leans toward safe, common answers.
- At Confirm in Brief and Implement, `advisor-partner` asks one question per choice: quality, builder, reviewer, number of reviews, how much runs at once, lenses and deadline. Each question names its default. Permission to merge, release or spend is never one of them and is asked afterwards. The plan template has separate `Workflow`, `Delivery way`, `Builder`, `Reviewer` and `Independent reviews` fields.
- With a question box, the advisors put every question in it, split a question with too many options, and show the notice only there.
- `advisor-partner` checks how broad a request is before the first round, also for a whole new product or a long spec. With two or more broad topics it asks whether to bring in other advisors: topic advisors that prepare one topic each in the same session, or an advisor session of its own per topic. In that case the first session only coordinates: it settles a short shared frame, opens the sessions in order of dependency and joins one short report from each, which says where every idea of yours went. No other advisor starts without your yes. The lead advisor still decides with you and keeps the overall plan.
- `advisor-partner` counts what sources can answer before its first question round, sends broad research to a subagent then, and prints one line that says so.
