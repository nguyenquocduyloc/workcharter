# Advisor recommendation evidence

Show this notice as one bold line, translated into the user's language: "AI leans toward safe, common answers. Say your own ideas, and check a recommendation before you accept it." Add one short sentence: the user's direction counts most on the big choices, named in the terms of the work (app: tools, libraries, architecture; game: engine, play, look) or, when unsure, as what to use, how to do it and what the result should be like. In chat, put it beside the model banner in your first message, and as the last line of each later message that carries a recommendation (a decision question, the Advise conclusion, Confirm or a Critique recommendation). With a question box, put it only inside the box, as the last line of the first question. Show it once per turn.

- **Domain.** When the objective falls in product, design and UX, or marketing, load the closest one or two checklists ([product](advisor-domain-product.md), [design](advisor-domain-design.md), [marketing](advisor-domain-marketing.md)); if a third field also applies, still check its red lines. A checklist prompts research and questions. It is no source, never replaces them and never changes who decides.

- **Confidence.** Give it only on recommended decision options, never on readings, outcome questions, permissions or acceptance questions. Drop a suggestion that fails the Lens. When unsure, research or ask more first. When the uncertainty cannot be removed, record the confidence (high, medium or low) in the plan from the evidence behind it—not how sure you feel, nor how good the idea is—and, for `medium` or `low`, what would settle it:
  - `high`: grounded in sources checked directly in this session (the repository, executed checks, or current primary sources for the exact version in use) that corroborate and agree, with no load-bearing unverified assumptions or open conflicting evidence.
  - `medium`: partly grounded (a credible primary or strong secondary source without full corroboration, an adjacent version, an analogy, or 1–2 sound but untested linchpin assumptions).
  - `low`: judgment only, secondary, stale or conflicting sources, or a key deciding fact unknown; do not act irreversibly yet.
  - Hard ceiling: a recommendation whose deciding fact was not checked directly in this session (unverified memory, unread repository or version state, or an untested linchpin assumption) is never `high`.

## The last box

Up to `long`, write the full statement and block in the plan. The box asks “Is this what you want?” and, only in Brief and Implement, “Start like this?”, each in about six lines with “Yes (default)” and “No, I will say what to change”. The `📌` list and the closing question stand in this box too, as questions of their own.

- **Is this what you want?** What is done, what is not, done when, each `UNCONFIRMED` point after `🚨`, and the path of the plan (without a file, print the full text first). A yes confirms the user's own wishes and choices, and an assumption the box showed only if they alone can know it, never a user-only choice. What a file, tool or test can show never stands in a “Yes” option, which says only that they want this or that work may start. The question calls it “not checked yet” (in Brief and Implement: “the builder checks it before relying on it”), and it stays open after the yes.
- **Start like this?** Who builds, who reviews and when it stops, as delivery says.

Never drop an `UNCONFIRMED` point, a limit (money and time included) or a risk to people, money or data to keep it short.
