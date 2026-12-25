# Tool tests (template repo only)

These files are the unit tests for the tools in `template/tools/`. They live here, at the
repository root, so **generated projects do not ship them**. `tests/test_template.py` copies them
into a seeded generated project as `tools/tests/` and runs them through the pytest
shard items of `TOOL_TEST_SHARDS`: stable SHA-256 buckets for `EvalHarnessTests`, split `WorkLifecycleTests` and
`AdapterTests` items, dedicated `HealthTests`, `ModuleTests`/`WorktreeTests`, skills, review-tier and front-matter
class items, plus catch-all buckets for every other class. The project is shared read-only within each
xdist worker; unittest cases use their own disposable project copies.

`test_tool_test_shards_cover_every_discovered_case_once` uses the same runner and discovery logic
without executing cases. It checks that discovery is nonempty, every shard has cases, and every
discovered unittest ID appears exactly once. When adding a test, no shard-table edit is needed
unless its class makes a catch-all shard the slowest item of the run: then give the class its own shard.

Choosing a fixture for a golden-task test, cheapest first:

- `_solved`: one deviation from a passing solution. The solution is shared; each case gets a copy.
- `_seeded_sandbox`: the task's setup data without a solution.
- `eval_harness.seed_fixture` on `self.repo`: the test changes files of the project before seeding. The shared
  copies are made from the unchanged project, so they would miss the change.
- A generated full project in `tests/`: the result depends on the full skill text or the generated tool copies.

Put a loop that only rewords the run record or a question inside `_only_answer_text_changes`. A wording that should
trip another `check.py` rule, such as a broken link or a conflict marker, needs a whole check of its own.

`test_merge_guarded.py` tests `tools/merge_guarded.py`, which ships only with the `github` module.
`tests/test_generated_merge_guard.py` copies it into a generated full project and runs it there; in a
project without the guard it skips itself.

To run them by hand, generate a project and copy the files into it:

```bash
copier copy --defaults --trust --vcs-ref HEAD --data project_name=Probe --data profile=full . /tmp/probe
mkdir -p /tmp/probe/tools/tests
cp tool-tests/*.py /tmp/probe/tools/tests/
(cd /tmp/probe && python3 -m unittest discover -s tools/tests -q)
```

`test_eval_harness.py` needs the `evals` module: leave it out for a project without that module, such as a lean one. To run one root-suite shard locally, name its pytest item, for example:

```bash
python -m pytest 'tests/test_template.py::test_tool_tests_pass_in_a_project_with_its_own_data[eval-harness-0]' -q
```

The root suite runs every shard item; see `docs/maintainers/test-performance.md` for the
measured CI timings and baseline.
