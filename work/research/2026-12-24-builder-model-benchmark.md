---
title: "Builder model benchmark, stage 1"
type: research
status: active
date: 2026-12-24
summary: Six models build the same six small tasks, one run each; nearly all hidden tests pass for every model, Sonnet matches Opus for roughly half to three quarters of the list price, and one incomplete statement in a brief goes with a faulty change from four of the six.
---
# Builder model benchmark, stage 1

*2026-12-24. Six models, six tasks with a full brief, and three of those tasks again from the public issue text without our brief: 54 scored runs, one per cell. Sanitized: briefs, hidden tests and run records stay in ignored local folders. Claude models prepared the tasks, and one of the compared models (Claude Opus 5.6) wrote this note.*

## Question

Is a stronger, more expensive model worth it as the builder of a small, well-described change?

## Answer

1. **On clear tasks of this size, all six models deliver.** With a brief, each passed at least 241 of 247 hidden tests. *Confidence: medium.*
2. **Sonnet 5.6 reached the same test results as Opus 5.6 for about half to three quarters of the list price** with our brief (66% over five tasks), and for half over the three tasks with the issue text alone. It needed about as long on the three small public tasks and at least about twice as long on the three larger ones. *Confidence: medium for the result, low for the exact ratios.*
3. **An incomplete statement in a brief may do more harm than a cheaper model does.** One brief allowed for two forms of a client library's result. The installed version returns only one, and the brief left out that its content needs the library's own conversion. All six builders opened the library. Opus and Sonnet ran its real response type, noticed the gap and built a change that passed all four real-client cases; Hy4 tried, but its test object was rejected. The four others, Hy4 included, used a helper already in the repository, and three of four real-client cases failed. With the issue text alone, those four passed three or four. *Confidence: low; one task, and the helper may be part of the cause.*

**What we recommend:**

- Use Sonnet as the usual builder. The cheaper models did about as well on clear tasks; we prefer Sonnet because it noticed the gap in one brief, a single case.
- Use Opus where time counts.
- Where access, network and cost allow, test once against the real library instead of a stand-in. Opening the library was not enough for four builders; a run with a real response can show the gap.

**Would a rule for brief writers help?** Six new Claude Opus 5.6 sessions wrote a brief for this task: three with the instructions in pull request #210 at commit b3d0c30, three with a rule on facts about outside tools and a stricter heading for decisions added. All six ran the library first and named the gap, so the trial could not show a benefit, and no rule was added. A blind grader (also Opus) found one false and one overstated claim in one brief without the rule, and one overstated claim in each of two briefs with it. Limits: one task, and it named the installed library.

*What would change this:* repeated runs in which Sonnet fails where Opus passes, or harder tasks that separate the models. For point 3: several tasks with a planted gap or false statement, run several times.

## Evidence

**Models.** Claude Opus 5.6, Claude Sonnet 5.6 and Claude Haiku 5.5 ran in Claude Code; DeepSeek V4.1 Flash, Hy4 Flash and SubQ Savant 1.4 ran in OpenCode. All ran on 2026-12-23 and 2026-12-24 at effort `high`, with a limit of 60 minutes per run.

**Tasks.** Three come from this repository: a checker for the files an unattended agent run leaves behind (the largest), a scanner for Markdown links, and a cleanup of skill texts and documents. Three are public issues, picked by a rule written down beforehand from the [SWE-rebench July 2026 tasks](https://hub.harborframework.com/datasets/ibragim-badertdinov/swe-rebench-07-2026/latest) (packaged by Ibragim Badertdinov from Nebius's SWE-rebench dataset, CC BY 4.0), whose images we used for scoring: [pydantic-ai #5829](https://github.com/pydantic/pydantic-ai/issues/5829), [any-llm #1110](https://github.com/mozilla-ai/any-llm/issues/1110) and [deepagents #3867](https://github.com/langchain-ai/deepagents/issues/3867). Without our brief, the prompt was the issue text plus five short lines: where to work, how to run tests, do not look for a solution, decide alone, add tests.

**Scoring.** Each result was scored by tests the builder never saw, run without network. For the any-llm task we later added four cases that use the real client library over a faked network connection.

**With our brief, six tasks**

| Model | Hidden tests, of 247 | Minutes, six tasks | List price, five tasks | any-llm on the real client, of 4 |
|---|---|---|---|---|
| Opus 5.6 | 247 | 82 | $8.64 | 4 |
| Sonnet 5.6 | 247 | at least 139 | $5.69 | 4 |
| Haiku 5.5 | 247 | at least 161 | $3.54 | 1 |
| DeepSeek V4.1 Flash | 246 | 107 | $0.72 | 1 |
| Hy4 Flash | 244 | 134 | $0.25 | 1 |
| SubQ Savant 1.4 | 241 | 126 | $0.41 | 1 |

Gaps: Sonnet and Haiku reached the time limit on the largest task. Their work passed as it stood, but their times are minimums and there is no final token count, so the price column leaves that task out for everyone.

**The three public tasks, issue text / our brief**

| Model | pydantic-ai and deepagents, fair hidden tests, of 9 | any-llm on the real client, of 4 | Minutes | List price |
|---|---|---|---|---|
| Opus 5.6 | 9 / 9 | 4 / 4 | 15 / 17 | $2.81 / $3.24 |
| Sonnet 5.6 | 9 / 9 | 4 / 4 | 16 / 15 | $1.41 / $1.74 |
| Haiku 5.5 | 9 / 9 | 4 / 1 | 39 / 30 | $0.28 / $0.25 |
| DeepSeek V4.1 Flash | 9 / 9 | 3 / 1 | 24 / 20 | $0.41 / $0.23 |
| Hy4 Flash | 9 / 9 | 4 / 1 | at least 85 / 31 | $0.12 / $0.10 |
| SubQ Savant 1.4 | 9 / 9 | 4 / 1 | 30 / 30 | $0.16 / $0.12 |

"Fair" tests ask only for what the issue or the repository states. The other 11 tests of these two tasks ask for details that were in our brief, so they do not count against a run without it. Hy4 reached the time limit on pydantic-ai with the issue text only.

**Prices.** US dollars at list price for the counted tokens, not an actual bill. Claude prices are from [Anthropic's pricing page](https://platform.claude.com/docs/en/about-claude/pricing), with cache writes at the one-hour rate the logs show and Haiku's higher rate for requests over 100,000 tokens. The others are from [models.dev](https://models.dev) (Novita AI for DeepSeek and Hy4, SubQ for its own model); the runs themselves used OpenCode's hosted versions. All prices were read on 2026-12-24.

**What was wrong with our own measure**

- The hidden tests of the any-llm task shared the brief's gap: a stand-in that returns a plain dict replaced the client library's method. With the brief, all six models passed them, including the four whose change fails on the real client. With the issue text only, they failed Haiku and Sonnet, whose changes pass the real-client cases but do not fit the stand-in. The seven faulty tests are still in the 247.
- We planted faults to see whether each builder's own tests catch them. On some tasks those tests were cut off or did not run as intended, so we report no counts.
- Two to four runs shared the machine, so times depend on the load.

## Gaps and risks

- One run per cell: small differences, including the 241 to 247 spread, may be chance.
- Six small tasks, most at the ceiling, say nothing about large or unclear work.
- The Claude models ran in one harness, the others in another.
- Haiku and Opus did the skill-text task twice; the first runs were trials of the test setup, and we count the second. Opus took 25 minutes in the trial and 8 in the counted run, so single times are weak evidence. Three Hy4 runs that stopped early with an error were started again.
- Only for any-llm do we report real-client results for every model under both prompts. The other two tasks may still hide similar faults.
- The public issues were already fixed, so a model may have seen the fix.
- A second stage was designed, not run.
