# Changelog

## [Unreleased]

### Breaking

- After `copier update`, a custom portable skill (one without `requires: work-tracker`) can fail `python3 tools/check.py --strict` for three reasons: a backticked outside path without an [optional-integration annotation](template/agents/skills/write-skill/references/checklist.md#optional-integrations), a [bare path in prose](template/docs/dev/reference/commands.md.jinja#bare-paths) (including paths inside the skill folder), or a `Normal-path read:` declaration that resolves outside the folder. These are warnings, so only `--strict` fails. A fourth cause also fails the plain `python3 tools/check.py`, and so the optional pre-commit hook blocks commits: a local Markdown link outside the skill folder is now an error in every Markdown file of a portable skill, including `assets/` and nested `references/` files, and in links with single-quoted or parenthesized titles, an angle-bracket destination, a query or fragment part, or a label wrapped across lines, at any length. Remedies: for a tracker-bound custom skill, add `requires: work-tracker` under `metadata:` in its `SKILL.md` front matter, which turns off these checks. To keep a skill portable, move required outside files into the skill folder and link to the local copies, or annotate an optional backticked outside path. Write file references as inline Markdown links or in backticks. Refresh adapters with `python3 tools/sync_agents.py` and rerun the strict check. To include the now tracker-bound `orchestrate-work` in a bulk install, pair `--all` with `--include-tracker-bound`. To install it individually, use `--skill orchestrate-work`.

- The health check reads Markdown links in every Markdown file with one CommonMark-shaped scanner. It now also finds links with titles, angle-bracket destinations, balanced parentheses, labels wrapped across lines and links around images, and it skips fenced code nested in lists or quotes and indented code. A link written with a backslash before its opening bracket is plain text, so it is no longer checked; in a portable skill, a path in it is reported as a bare path. A broken link target it missed before now fails `python3 tools/check.py`. Fix the target, or put example links in code.

- The standalone `advisor-partner` now defaults to `long`. Install `advisor-associate` for everyday work and `normal`. Update saved invocations and remove the old standalone partner folder or replace it with `install_skills.py --force` in each configured skills directory. Keep existing private plans and point the new advisor at their paths when resuming.

- `sync_agents.py`, `check.py` and `remove_module.py --apply` refuse before any change when the adapter manifest is a symlink or cannot be read, when skill metadata is malformed, when a generated file has a file or folder in its way, when a symlinked folder leads to a foreign manifest or to a file that does not hold what the sync generated, or when a write would reach a source of the sync. A symlink at the place of a generated file is not refused: when it has to change, the link itself is replaced or removed, and what it points to is left alone. A generated file that is no longer wanted is removed only when it is unchanged and not behind a symlinked folder; otherwise it stays, is named and leaves the manifest. `remove_module.py --apply` also checks that no generated file, manifest or adapter settings lie inside the module, that the files it edits are regular files inside the repository and that the indexes it rewrites are generated ones; a symlinked module folder loses only the link, and a removal that stopped is finished by running it again.

- Limited delegation via the `grant` skill is retired. Use `grant-authority` for a confirmed, time-bound plan. An empty irreversible-action list still permits eligible reversible merges under owner policy. Standalone users must manually remove the old `grant` folder from each skill install directory.

### Added

- The confirmed quality level sets the review verdict, review-round backstop and fallback. From usable up, a fresh tester compares the result with the old workflow on real tasks.

- Shared skill components can ship as byte-identical copies inside each consuming skill. The generated project's health check detects drift.
- The health check reports backticked outside paths in portable skills and estimates skill size in tokens.

### Changed

- Adapter files and other files these tools write are replaced in one step and keep their mode.
- The health check groups notes by code, with a count and example location. Use `--verbose` for every note. Token and size findings remain notes.

- Both advisors use one Markdown plan template with Resume first, a required weighted Todo, and byte-exact fenced answers. New plans use one private directory each, with plan.md and any attachments inside it. Each standalone advisor ships the checker and stdin recorder.
- Existing plans can be resumed at their current paths and in their current format. To migrate one, choose a private directory, move the existing file to plan.md inside it, and move its attachments there. Update path references, convert the sections using the shared template, preserve the recorded answer bytes, and run the new checker.

- Reviewers use `reviewed_files.py` to record and reconcile the reviewed paths. The merge procedure points to `grant-authority` for grant-run rules.
- `second-opinion`, `write-doc`, `case-breakdown`, `progress-report`, `record-decision`, `model-domain` and `research-question` work when installed alone, with fallbacks for project integrations. The default bulk installer now includes `research-question`.

### Fixed

- Standalone skill installs refuse source symlinks before replacing a skill.
- Standalone skill installs also refuse symlinks in the destination path, including when replacing an existing bundle.

### Changed

- The escalation protocol focuses on routing, stops, the queue, recording answers, and pushback. The advisor skill carries the questioning method.
- Both advisors ask in the tool's native question box. Without a box, or when it fails, they ask in plain Markdown, never in a code block. The markers for single-choice and multi-select questions are gone, and every box or chat round ends with an open question. A bold notice says that AI leans toward safe, common answers.
- At Confirm in Brief and Implement, `advisor-partner` asks one question per choice: quality, builder, reviewer, number of reviews, how much runs at once, lenses and deadline. Each question names its default. Permission to merge, release or spend is never one of them and is asked afterwards. The plan template has separate `Workflow`, `Delivery way`, `Builder`, `Reviewer` and `Independent reviews` fields.
- With a question box, the advisors put every question in it, split a question with too many options, and show the notice only there.
