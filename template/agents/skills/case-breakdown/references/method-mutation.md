# Method: mutation

**Trigger:** A change adds or modifies a rule, check, or test that a test can pin (validators, classifiers, rule assertions, or testable specifications). For docs-only changes or projects without a test suite, mutation is not loaded, so it can never block one.

## Procedure

1. Identify each new or changed rule, branch condition, threshold, or pinned assertion in the diff.
2. In a disposable scratch copy outside the worktree (never in the working tree), mutate one rule or assertion at a time: negate a condition, shift a threshold by 1, or delete a required check.
3. Confirm the unmutated scratch baseline passes first.
4. Run the targeted test command against each mutant and record whether at least one test fails.
5. For every new or changed test check (an individual assertion or grader check), mutate or reverse the rule it guards and confirm that specific check fails.
6. Delete the scratch copy afterwards; builders add missing negative/boundary assertions for any surviving mutant, while reviewers remain read-only and report each surviving mutant as a failing regression case without editing tracked files.

## Evidence

List of tested mutants (what was changed), baseline pass, and the failing test name for each mutant.

## Failure signal

Any valid mutant of a new rule or pinned assertion that still leaves the test suite passing (a surviving mutant).
