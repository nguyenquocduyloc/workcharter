---
title: Human decision queue
type: meta
status: active
summary: The single queue of decisions only the human can make, each with a recommendation (none for a grant question), a default and the cost of guessing wrong.
owner_role: orchestrator
---
# Human decision queue

The advisor asks these in chat at the start of a session. Each entry except a grant question has a recommendation, and answering "go with the recommendation" is a valid answer; grant questions carry no recommendation and default to "not granted".
Agents add entries with `python3 tools/question.py ask`. The orchestrator records the human's answer with `python3 tools/question.py answer --by <role>`; an agent's transcription never uses the `human` default. In a `grant-authority` run, an entry gets a dated one-line English paraphrase of the answer, never the exact words. Outside those runs, use that paraphrase format for a decision over a block, the owner's confirmation to merge changes to authority-bearing rule text reviewed at Tier 2 with reduced assurance, the user's acceptance of a below-strength reviewer, or a whole grant containing either decision. Otherwise record the human's words, subject to the sensitive-content rule in `agents/protocols/escalation.md`. Follow `agents/protocols/escalation.md` for the record and its authority. Do not edit entries by hand.

## Open

_None._

## Answered
