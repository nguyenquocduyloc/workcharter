# Method: adversarial-inputs

**Trigger:** A change adds or modifies parsers, graders, validators, path matchers, or untrusted-input handlers.

## Procedure

1. Write a concise threat model first: name the untrusted input source, attacker capabilities (odd types, path traversal, symlinks, newlines, metacharacters, injection), and what the component must refuse.
2. Construct concrete adversarial inputs targeting each threat: wrong types (list/bool/number/null), empty or whitespace strings, `../` or absolute paths, NUL/newline/control chars, and disguised or instruction-like payloads.
3. Run the same odd inputs on the base commit first if testing a regression to distinguish pre-existing behavior from new gaps.
4. Execute the changed parser, grader, or validator against every adversarial input and assert it refuses cleanly rather than passing or crashing uncontrollably.
5. When the project has a test suite, builders retain durable adversarial cases as regression tests; reviewers experiment in a disposable copy only and report failing inputs as regression cases without editing tracked files.

## Evidence

Threat-model summary plus adversarial input cases and observed refusal/failure behavior.

## Failure signal

Any adversarial input that bypasses validation, alters control flow, writes outside target boundaries, or passes a grader it should fail.
