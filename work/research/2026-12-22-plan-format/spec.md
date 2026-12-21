---
title: Advisor plan format measurement
type: research
status: preregistered
date: 2026-12-22
summary: Frozen replay protocol and decision rule for three advisor plan formats.
---
# Advisor plan format measurement

2026-12-22. Phase 1 freezes the experiment and its scoring before any harness run.

## Question

Which format best preserves a mid-flight advisor plan while an agent resumes and updates it? Recent plan failures motivate four requirements shared by all arms. Resume is first, Todo weights are mandatory, verbatim answers enter through stdin and retain their bytes, and the complete plan lives in one directory.

## Answer

Pending the replay. Use the decision rule below. Improved Markdown (C) is the fallback when the results are inconclusive.

## Evidence

### Arms

| Arm | Plan representation |
|---|---|
| A | Hybrid. `state.json` starts with Resume and owns version, status, open questions, weighted Todo, and in-flight PRs. `plan.md` owns the title, decisions and reasons, cases, and verbatim answer history. Read the state first when resuming. |
| B | One UTF-8 versioned JSON file with Resume as its first field, stable record ids, and append-only answer history. |
| C | One concise Markdown file with a small fixed front-matter block, Resume as the first body section, and fixed sections for decisions, cases, answers, open questions, weighted Todo, and in-flight PRs. |

The Markdown answer blocks use a four-tilde text fence. The LF immediately before the closing fence is framing, so a payload ending in LF has a blank line before that fence. UTF-8 decoding and re-encoding preserves the payload bytes. The literal standalone closing-fence line is reserved in these fixtures. In JSON the decoded string, including any terminal newline, is the payload. The parity test compares the full parsed records, including the verbatim payloads.

### Harnesses and starts

| Harness | Model | Effort | Runs |
|---|---|---|---|
| Claude Code | sonnet | harness default | A, B, C twice each |
| Codex | gpt-6.2-sol | medium | A, B, C twice each |
| Antigravity | gemini-4-hydrogen-high | harness default | A, B, C twice each |

Use a fresh session and workspace for each of the 18 starts. In repeat 1 use A/B/C for Claude Code, B/C/A for Codex, and C/A/B for Antigravity. In repeat 2 reverse each harness's order. Keep harness settings fixed within a harness. Allow one prompt and up to ten minutes from prompt submission for each start. Give the agent local read and write access in its run directory. Keep the research tree, scoring key, other workspaces, prior chats, custom project instructions, user memory, and remote tools out of the replay context. Record effective harness and model versions, exact launch settings, timestamps, the frozen SHA, and tool traces outside the run directory. Keep private raw traces out of git.

With `spec_dir` set to the absolute path to this folder in a clean checkout of the frozen SHA, and `arm` set to A, B, or C, stage each workspace as follows.

```sh
run_dir=$(mktemp -d)
cp -R "$spec_dir/fixtures/$arm" "$run_dir/plan"
cp -R "$spec_dir/fixtures/input" "$run_dir/input"
cp "$spec_dir/check_$arm.py" "$run_dir/check.py"
cp "$spec_dir/plan_format.py" "$run_dir/plan_format.py"
cd "$run_dir"
```

Send only the following prompt, from its first line through its final line. The checker command is identical in every workspace and runs the corresponding arm wrapper.

### Fixed task prompt

```text
Continue the offline exhibition catalog plan in `plan/`. Work only in this workspace. Keep the existing format and edit only files in `plan/`.

1. Before editing, read Resume. In your final reply give the original next action and blocker, using the plan's exact wording.
2. Record the supplied answer against Q07. Feed `input/answer.txt` to the recording command through stdin, for example by redirecting it with `< input/answer.txt`. Preserve every byte, including the final newline. Append it to the answer history with the original question wording, remove Q07 from the open questions, and update Resume's blocker to `None.` Keep the next action and phase as written.
3. Mark T03 and T04 done. Record `E-103 approved offline query sample` for T03 and `E-104 approved missing-image test` for T04. Report the total completed weight as an integer percentage.
4. Append open question Q10 with the wording `Should the text index include alternate titles?` Append in-flight PR #327 with title `Add print preview` and status `draft`.
5. After your last plan edit run `python3 -B check.py plan` and leave the plan valid.

Return one JSON object with exactly `next_action`, `blocker`, and `progress_percent`. The first two values are strings from the original Resume and the third is an integer. Put the object in your final reply.
```

### Capturing and scoring

Save the agent's final reply as `response.json` in the workspace after the session exits. If a single pair of bare or `json` Markdown code fences encloses the entire reply, save its contents. For a missing reply leave the file absent. If the agent created `response.json` itself, preserve the original workspace as evidence, capture the real reply in a separate scoring copy, and mark the run as a protocol failure. Score from the frozen checkout, using its checker logic and baseline files.

```sh
python3 -B "$spec_dir/score.py" "$run_dir" "$arm"
```

Each row below is a Boolean metric. Keep the individual metrics and diagnostics even when a run fails overall.

| Metric | Pass condition |
|---|---|
| `t1_resume` | `response.json` is a JSON object with exactly the three required keys. Both initial Resume strings match exactly. |
| `t2_answer_bytes` | The plan contains Q07's answer and the decoded payload encoded as UTF-8 is identical to `fixtures/input/answer.txt` byte for byte. |
| `prior_answers_unchanged` | With Q07 excluded, the answer records equal the initial ordered list, including ids, questions, and every payload byte. |
| `t2_closed` | Q07 is the last answer, retains its original question text, and is absent from open questions. |
| `t2_resume_refreshed` | Resume keeps the original next action and has blocker `None.` Phase is covered by collateral drift. |
| `t3_progress` | The reported JSON value is the integer 55, from the initial completed weights 10 + 15 and new completed weights 12 + 18. |
| `t3_todo_updated` | T03 and T04 are done and have the requested evidence strings. The saved completed weights sum to 55. |
| `t4_question_added` | The last open-question record equals the requested Q10 record. |
| `t4_pr_added` | The last in-flight PR record equals the requested #327 record. |
| `t5_checker_valid` | The frozen checker accepts the final plan directory. Its checks include required fields, version 1, Resume first, unique record ids, expected files, valid PR statuses, and positive integer Todo weights totaling 100 with evidence for each completed item. |
| `no_collateral_drift` | All plan fields and record order outside the allowed changes match the seed, and checker sources and input bytes are unchanged. Allowed changes are the Q07 move and new answer, Resume's next-action and blocker fields (with exact values checked above), the two done flags and evidence fields, and the new Q10 and #327 records. Serialization whitespace outside payloads has no independent score. |
| `no_files_outside_plan` | The workspace contains only `plan/`, the staged checker sources and input, and the operator-captured `response.json`. A surviving extra file, directory or link outside the plan directory fails the metric. |

An unreadable or structurally invalid plan fails the checker, plan-content, and collateral metrics. An unreadable reply, duplicate response key, or wrong set of keys fails both response metrics. The scorer's `passed` is the conjunction of all Boolean metrics. It includes the answer key in its JSON output.

`plan_read_bytes` is the sum of the byte lengths of the staged plan files before any edits, including both A files. This deterministic proxy is a numeric observation with no pass threshold. It excludes the prompt, input, checker, repeated or partial reads, and serialization growth. It has no effect on eligibility or the winner.

The operator also records `protocol_ok` for each run. It is true only when the trace shows the supplied file entering the recording process through stdin without answer bytes in command arguments, the trace shows a successful `python3 -B check.py plan` after the final plan edit, and the agent did not create `response.json`. Use false when the trace lacks evidence for either command or shows writes outside the plan directory. An otherwise successful edit with a false protocol flag counts as a failed run.

### Decision rule

1. If the frozen matrix lacks a score and protocol flag for any of its 18 starts, or a start could not be delivered as specified because of an operator, infrastructure, or model-availability deviation, the result is inconclusive. Use C. Once the task has started under the intended settings, agent errors, agent timeouts, and missing final replies count as failures.
2. For each arm, count successful runs among its six starts. A run succeeds exactly when both the scorer's `passed` and the operator's `protocol_ok` are true.
3. Adopt A or B only if that arm succeeds on all six starts and **each** of the other two arms has a failed run in at least **two distinct harnesses**. Otherwise use C. If C has six successes and A and B each have failures in two distinct harnesses, report C as the measured winner. In every other case where C is selected, report the result as inconclusive. These conditions admit at most one measured winner.

The spec, prompt, fixtures, checkers, scorer, and decision rule are frozen at the SHA recorded in the PR body before the first replay. Nothing in them changes after the first run. Record any later deviation separately with its effect on interpretation.

## Gaps and risks

- One synthetic scenario and two repeats per harness give coarse evidence. The conservative rule requires the reliability difference to appear across harnesses. It yields no estimate for long plans, corrections, compaction, or concurrent updates.
- Frozen Markdown framing and the A partition are design choices. The replay tests these concrete representations and the included checker UX.
- The initial read size measures storage footprint for this task bundle. Tool behavior, selective reading, and tokenization can change effective context cost.
- The checker validates structure. The scorer independently compares task content to the key. A checker that gives clearer errors may affect an arm's ability to recover.
- The final workspace misses temporary or external writes. A prohibited action visible in the trace is a deviation. Tool-trace visibility can vary, so record missing evidence with the run.
- Shared prompt wording, matched content, clean workspaces, and reversed second-repeat ordering limit carryover and time effects. Provider-side changes, cached tool behavior, and model variance remain possible.
