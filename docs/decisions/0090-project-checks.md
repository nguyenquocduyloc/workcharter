---
title: Project checks
type: decision
status: accepted
summary: The project check turns red only for a real fault, makes generated copies again by itself without touching what a person wrote, and looks for clear forms of secrets before each push.
date: 2026-12-26
decision_makers: human
---
# 0090: Project checks

## Context

`check.py` had three levels, and `--strict` in CI turned the middle one red. In a trial 22 single faults were put into a generated project. All 22 turned the strict check red, and only three of them stopped a tool. The others were about form: a missing summary, a folder without a README, a page that nobody had verified for a while. Some turned red through time alone. An agent that repairs form in order to get a green status spends the user's time on nothing.

The sync tools wrote over a generated copy that somebody had edited, without a word. Nothing looked for secrets, and a token removed by a later commit still leaves with the push.

## Decision

The owner decided these points by 2026-12-25 (paraphrase). The details follow from them.

- **Red means a real fault:** something stops working, a person or an agent reaches a dead end, or something private becomes public. Everything else is a note, and a note stops nobody. There are only these two levels. `--strict` is still accepted and changes nothing.
- **Nothing turns red through time alone,** and a file that the user added or left out in their own project is no fault.
- **Generated copies make themselves.** On a person's or an agent's machine the check runs the sync tools. In CI it writes nothing and only notes an old copy.
- **An edit stays.** A generated file that differs from what the tool wrote last and from the last commit is somebody's edit. It is kept and named together with its source. The check never writes into a source page.
- **Secrets:** the check looks for private keys, GitHub tokens, AWS keys and `.env` files, in files and in commits that were not pushed yet. It names the place and the kind, never the value, and says that nothing found is no proof. An example is marked on its line.
- **Before each push:** the first check in a clone adds a hook that looks only for secrets, and says so once. Hooks that a person has already stay as they are. The hook stops a push only for a clear hit, never because the check could not run.
- **Sizes** are counted in words and are notes.
- **A page nobody names** in the cases, the protocols or a skill is a note, because no agent will open it.

## Considered and rejected

- Keeping a strict mode as a choice: every page and workflow then has to say which one it means.
- A hook that runs the whole check before each commit: it stops work for form.
- Setting `core.hooksPath`: it switches off the hooks a person has.
- Searching for passwords and every service's tokens: many false reports, and people then learn to ignore the check. GitHub's own push protection knows more forms.

## Consequences

- A page can stay without a summary or with an old date. The index then shows its heading and first sentence.
- A copy that somebody edited stays different until they move the change to the source.
- The path checks for skills that are installed alone run only in this repository: [ADR 0091](0091-shared-skill-components-and-explicit-paths.md).

## Where it runs

- [The check](../../template/tools/check.py), [the search for secrets](../../template/tools/secret_scan.py) and [what counts as an edited copy](../../template/tools/_generated.py)
- [Command reference](../../template/docs/dev/reference/commands.md.jinja), with every finding and its level
