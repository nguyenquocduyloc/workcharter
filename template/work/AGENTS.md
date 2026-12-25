# work/ rules

- This folder is volatile state, not knowledge. Anything that must stay true belongs in `docs/` (promote it, then delete it here).
- Create and move work only with the tools: `new_item.py`, `transition.py`, `archive_item.py`. They enforce the lifecycle and refresh `ACTIVE.md`.
- One item, one folder: `items/<date>-<slug>/`; a light item is one file, `items/<id>.md`. Each role writes only its own files (see `agents/ROSTER.md`, column "Item files").
- The front matter of `brief.md` is the single source of truth for an item's state and its machine record (a light item's single file is both). `transition.py` writes it; never edit it by hand. Decisions and dead ends go in the pull request description, not in the item.
- Per-item scratch notes go in `items/<id>/scratch/`. They are git-ignored and invisible to the checks.
- Questions for the human follow `agents/protocols/escalation.md` ("Who asks the human"). The queue (`python3 tools/question.py ask`, `HUMAN.md`) is storage for work with no human-facing session in the chain. The file is private, ignored by Git, and exists only while a question waits; the next advisor or orchestrator session shows what waits. Never put a question only into an item. Every queued question carries why it came up, a recommendation (for a clarifying question, the reading you lean to), what is on hold, the safe choice that holds meanwhile, and the cost of guessing wrong, except a grant question (one that asks to allow an action): it carries `--recommended "none: grant question, default deny"`, `--if-no-answer "not granted"` and still its own cost.
- Advisor plans may live in `plans/` when Git ignores the destination. See the plan storage guidance in `advisor-associate` or `advisor-partner`. Plans hold what the owner confirmed. A plan with status `draft` is not a grant. An advisor plan is not an item's `plan.md`, the orchestrator's plan for that item.
- Never edit `ACTIVE.md` by hand; it is generated.
