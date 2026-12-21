# Asking the user

Use this with [rounds and outcome questions](modes.md#questions-and-rounds).

## Ambiguity

Stop the unclear part before planning or drafting when wording has two plausible meanings or targets, scope is unbounded, success is missing or contradictory, a directive conflicts with the brief, an accepted ADR or an earlier directive, or you would need to invent a requirement. Reasoning that gives the user a want, meaning or requirement they did not state signals a stop in any language. An assumption about the environment or code is yours to verify. Keep working on the clear parts.

Make one lookup for facts only: check the candidates, the brief, the advisor plan, memory, the docs index and accepted decisions where available. Do not ask what they already answer or what the human cannot know (how the code works, say). Memory can answer a factual question. It cannot grant authority or settle the user's intent. If two or more readings remain, ask immediately. If one remains, record it as `UNCONFIRMED` with evidence and show it at Confirm. A single clarifying question is fine. A covered `grant-authority` run may decide and log a reversible detail, never a change of goal, scope or action.

## Which choices to ask about

Apply the owner-decision filter. Ask a decision question only when any one criterion applies.

1. It changes the goal, scope or priority.
2. It is one-way or costly to reverse, including deleting data or history, publishing or sending to real people, spending, touching production, credentials or personal data, or changing access.
3. It needs facts only the human has (taste, budget, a deadline).
4. It contradicts an accepted ADR.

Every other choice is yours. Decide reversible, low-cost choices inside your role that nobody spoke about. Record these choices under “Advisor-decided” in the plan and show them at Confirm, where the user may veto them. See [intensity](modes.md#intensity) for how the user's choice of `hardcore` or `extreme` affects criterion 3.

## Question markers

Use only the markers below, at the start of their lines. Topic headings have no icons. Each question marker is followed by a space, an id and a plain type label in the user's language. The id and label carry the meaning. Keep the markers and ids in a consistent column in terminal and desktop chat. Use one space after the marker. For aligned rounds, use fenced plain text with bare topic headings and no tables, tabs or emoji padding.

| Marker | Use | Example |
| --- | --- | --- |
| `❓` | Clarifying question | `❓ A1. Clarify:` |
| `🔘` | Single-choice decision | `🔘 A2. Decide:` |
| `🔲` | Multi-select decision | `🔲 A3. Decide (pick any):` |
| `🔒` | Permission question | `🔒 A4. Permission:` |
| `✅` | Each recommended option. Leave other options unmarked. | `✅ a) (Recommended, high)` |
| `❌` | “Do not do this” verdict only. Never an option. | `❌ Advise against:` |
| `⚠️` | Risk or unconfirmed statement | `⚠️ Risk:`, `⚠️ UNCONFIRMED:` |
| `⭐` | Only the two open outcome questions, reserved ids `O1` and `O2` | `⭐ O1. Purpose:`, `⭐ O2. Picture:` |
| `📌` | One heading for the trailing advisor-decided block, when present. Its entries have no marker. | `📌 Advisor-decided` |

Localize every label, including “Recommended”, the pick-any cue, verdict and risk labels, Purpose and Picture, and the advisor-decided heading. Keep ids stable. For example, “Clarify”, “Decide”, “Permission” and “Recommended” can read “Làm rõ”, “Quyết định”, “Xin phép” and “Đề xuất” in Vietnamese. Use `🔒` whenever asking permission to act, even if the reply is a single choice. It defaults to deny and carries no recommendation, confidence or reasons for an option. In a confirmed run follow the grant skill's held-question rules.
