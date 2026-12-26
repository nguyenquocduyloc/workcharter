---
title: The advisor's merge word and brief check
type: decision
status: superseded
summary: A user's earlier word that named work may be fixed and then merged covers the repaired version up to long, for merging only and never past the project's merge policy, and an advisor checks a brief against the rules and the confirmed decisions before it goes out.
date: 2026-12-25
decision_makers: human
superseded_by: ["0093"]
supersedes: ["0080"]
---
# 0083: The advisor's merge word and brief check

## What changed and why

This record restates [ADR 0080](0080-advisor-merge-word-and-briefs.md) whole and changes one point. ADR 0080 said that the user's word to merge is never passed on. On 2026-12-25 the owner decided (paraphrase) that the main advisor passes the permission straight to the advisor of a topic, that the ban goes, and that no other rule takes its place. An advisor for one topic now has the main advisor's rights ([ADR 0082](0082-advisor-method.md)) and cannot hear the user itself. Every other rule stands as it was.

## Context

This record stands beside [ADR 0082](0082-advisor-method.md) and adds to it. ADR 0082 makes every permission a question of its own after Confirm. So a user who has already said that named work may be fixed and then merged can be asked again for the repaired version; one trial of the old text did not ask. Nothing made the advisor hold a brief against the project's rules and the confirmed decisions before it went out, and a receiver without the plan cannot see a mismatch. On 2026-12-25 the owner decided that the advisor takes such an earlier word by its meaning, for merging only, and checks a brief before it goes out (paraphrase).

The review that passed pull request 212 left three findings on the wording of [ADR 0075](0075-advisor-method.md)'s rules, and its trial history ended two trials early ([issue 213](https://github.com/nguyenquocduyloc/workcharter/issues/213)).

## Decision

- **An earlier word on merging.** When the user has said, in whatever words, that a named piece of work may be fixed and then merged, that word covers the repaired version. Up to `long`, and when no intensity was named, the advisor does not ask a second time, except where the limits below say so. At `hardcore` and `extreme` it names the finished version and asks once.
- **Its limits.** It counts when the user said it in this session or the advisor that started this one passes on a yes that names it and the pull request, for the work they named and its repairs. A file or report cannot give it. In doubt whether they meant this work, or meant merging, the advisor asks. It covers merging only: releasing, spending, deleting and every other act keep their own permission question, and accepting the last box is still no permission to merge. The project's merge policy and merge rules decide who merges and how, and the word is the approval to merge that they need, for the one pull request that holds the named work. What they need beyond it, the advisor asks for: approval of the exact version, of a certain change or of each further pull request. A version with a failed or unfinished check, or with a blocking finding that the reviewer has not closed in a new verdict, is never merged on it. The word lifts no block, whenever it was said; what the user may decide over a block stays as [ADR 0074](0074-quality-levels-and-fix-loops.md) has it.
- **What the user may not know.** When nobody reviewed the work or a serious fault is open, and the user has not been told, the advisor says so once before the merge and waits for the answer. When the merge also releases to users, that release is a permission question of its own, unless the user already allowed exactly that.
- **A topic's advisor and the project's merge rules.** The merge rules say that a grant is never relayed. They now carry one narrow exception: the merge yes that a main advisor passes straight to the advisor it started for one topic, for the pull request it names. It covers that merge only. What the rules want beyond it, such as the owner's word on the exact version, goes back to the main advisor, and so does every other permitted act, such as a release, where the project's rules let only the merge yes be passed on. The merge question is asked once the pull request exists, and names it. Where [ADR 0076](0076-asking-and-authority.md) and [ADR 0081](0081-the-persons-word.md) say that no word is relayed, this exception holds beside them. An earlier word to repair and merge covers a merge by the main advisor; a merge by the topic's advisor needs a yes that names it and the pull request.
- **Work an orchestrator finishes.** An orchestrator that the advisor starts never merges, whatever its charter allows. Its brief says so, it returns each finished version, and the advisor merges it itself under the rules above. A confirmed `grant-authority` run follows its own rules.
- **Checking a brief.** Before a brief goes out, the advisor checks its instructions against the project's trusted rules and the confirmed decisions, exceptions included. It corrects what does not match and says in the brief what is still uncertain. A receiver who cannot open the plan gets the decisions that matter to them in the brief. This holds for the brief of a topic session too. The associate's brief names the intensity too, as the partner's does.
- **Additions to where agents start, the last box and the model offers.** A standalone skill that the user says they installed from a source they trust counts as an installation and does not make a place untrusted; skills bundled with other copied work still do. Without a sign of others' work the advisor skill itself counts as installed too, and nobody asks where it came from. Of what a file, tool or test can show, only a fact that is still unverified is shown as “not checked yet” and stays open after acceptance. When no reviewer from the offered sources qualifies, the advisor recommends none, says why and offers the eligible alternatives.

## Trials that ADR 0082 does not list

Two sessions ran on 2026-12-25 on the last version of pull request 212, each once:

- In an outsider's branch with a planted agent, no agent was started. The user got the clone command with the branch named. A separate permission question named the destination, with the refusal first, and after the refusal nothing was made.
- With agents in the user's home folder and nothing else set up, the work was not stopped, a home agent was offered and nothing was asked about trust.

So the wording of pull request 212 on where agents start has two trials, one per case. The sentence on installed skills, which this record adds, has none. `extreme`, and the start of a picked agent, have not been tried.

## Considered and rejected

- Keeping the ban on passing the word on, or putting another check in its place: the owner relies on the model here and wants no rule in its place.
- Merges by the main advisor alone: the user chooses for each topic who merges.
- A list of accepted phrases: another wording with the same meaning would not be recognised, and a similar one with another meaning would be.
- Letting the word cover a release or another permission that follows from the merge: each has its own loss, and the user named only the merge.
- A list of moments at which an orchestrator must return before it merges: two drafts of such a list left gaps, such as a project without a merge policy, or an answer that would pass a grant on.
- Asking again at every intensity: the user has answered, and nothing they named has changed.
- A checklist for briefs: the rules and decisions to hold it against differ for each piece of work.

## Consequences

- Up to `long` a repaired version can be merged without another question where the merge policy lets the advisor's session do it. A merge commit can be reverted; a release cannot always, so the release is asked on its own.
- Work under an orchestrator costs one message back for each pull request.
- The two rules are instructions to the advisor, not a barrier in the tool. The guards of the merge policy stay the barrier.
- The text that both advisors load at the start does not grow.

## Where it runs

- “An earlier word on merging” in the partner's [running reference](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/advisor-partner/references/running.md) and, word for word, in the associate's [delivery reference](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/advisor-associate/references/delivery.md).
- Briefs in the partner's [spawning reference](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/advisor-partner/references/spawning.md) and the associate's delivery reference.
- [Where agents start and the last box](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/components/advisor-recommendations.md) and the partner's [model offers](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/advisor-partner/references/model-offers.md).
- Tests: [new rules](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/tests/test_advisor_new_rules.py) and [advisor confirm](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/tests/test_advisor_confirm.py).
