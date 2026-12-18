# Method: fault-injection-io

**Trigger:** A change adds or edits shell scripts, CI helpers, or tools invoking subprocesses, pipes, filesystem I/O, or network APIs.

## Procedure

1. List every external command, pipe stage, environment variable, file read/write, or network call invoked by the changed code.
2. Using monkeypatching, fake PATH shims, or temporary fixtures, inject 4–6 realistic faults: non-zero upstream exit code, empty/malformed output, missing/read-only file, timeout, or unexpected API status.
3. Assert the tool returns its documented non-zero exit code, avoids partial or corrupt writes, and emits an actionable error message.
4. Specifically test shell pipelines and error-handling flags so upstream failures cannot be masked by trailing filters or counters.

## Evidence

Fault-injection test cases with injected fault, observed exit code, and error output per case.

## Failure signal

Exit code 0 on an injected failure, unhandled crash where a clean refusal is required, partial corrupt output, or silent fallback to permissive behavior.
