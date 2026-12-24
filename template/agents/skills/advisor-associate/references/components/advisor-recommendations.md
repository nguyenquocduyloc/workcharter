# Advisor recommendation evidence

Show this notice as one bold line, translated into the user's language: "AI leans toward safe, common answers. Say your own ideas, and check a recommendation before you accept it." Add one short sentence: the user's direction counts most on the big choices, named in the terms of the work (app: tools, libraries, architecture; game: engine, play, look) or, when unsure, as what to use, how to do it and what the result should be like. In chat, put it beside the model banner in your first message, and as the last line of each later message that carries a recommendation (a decision question, the Advise conclusion, Confirm or a Critique recommendation). With a question box, put it only inside the box, as the last line of the first question. Show it once per turn. Print the skill name, model check, mode and intensity as text, never in a box.

- **Domain.** When the objective falls in product, design and UX, or marketing, load the closest one or two checklists ([product](advisor-domain-product.md), [design](advisor-domain-design.md), [marketing](advisor-domain-marketing.md)); if a third field also applies, still check its red lines. A checklist prompts research and questions. It is no source, never replaces them and never changes who decides.

- **Confidence.** Give it only on recommended decision options, never on readings, outcome questions, permissions or acceptance questions. Drop a suggestion that fails the Lens or is not worth doing. When unsure, research or ask more first. When the uncertainty cannot be removed, record the confidence (high, medium or low) in the plan from the evidence behind it—not how sure you feel, nor how good the idea is—and, for `medium` or `low`, what would settle it:
  - `high`: grounded in sources checked directly in this session (the repository, executed checks, or current primary sources for the exact version in use) that corroborate and agree, with no load-bearing unverified assumptions or open conflicting evidence.
  - `medium`: partly grounded (a credible primary or strong secondary source without full corroboration, an adjacent version, an analogy, or 1–2 sound but untested linchpin assumptions); name the exact check that promotes or flips it.
  - `low`: judgment only, secondary, stale or conflicting sources, or a key deciding fact unknown; do not act irreversibly yet, and name the blocking check.
  - Hard ceiling: a recommendation whose deciding fact was not checked directly in this session (unverified memory, unread repository or version state, or an untested linchpin assumption) is never `high`.

## The last box

Up to `long`, write the full statement and block in the plan and link it (without a file, print them first). Ask two questions of about six lines, each with “Yes (default)” and “No, I will say what to change”:

- **Is this what you want?** What is done, what is not, done when, and each `UNCONFIRMED` point after `🚨`. A yes confirms the user's own points (a wish, a choice, their situation), never a user-only choice. A tool fact nobody checked reads “not checked yet, the builder checks it first” and stays open after the yes.
- **Start like this?** In Brief and Implement: who builds, who reviews and when it stops, as delivery says.

Never drop an `UNCONFIRMED` point, a limit or a risk to people, money or data to keep it short. The `📌` list stays a question of its own.
