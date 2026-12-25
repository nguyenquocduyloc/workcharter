"""Keep the full root suite off maintainers' machines.

The whole suite runs in CI (`.github/workflows/test.yml`) on every pull request; locally, name the
test files or tests you need. A directory argument, or a bare `pytest` (which falls back to
`testpaths = tests`), means the whole suite, so this guard stops it before collection unless it runs
on GitHub Actions or the escape variable is set. Naming every test module counts as the whole suite too.
The guard catches accidents, not a deliberate opt-out: `--noconftest` skips it like the escape does.
See AGENTS.md (Commands) and the runbook.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from tool_test_fixtures import install_tool_tests

# In CI `check.py` writes nothing. The tests look at what it does on a person's machine, and set CI where they need it.
os.environ.pop("CI", None)

ESCAPE = "WORKCHARTER_ALLOW_FULL_SUITE"
REPO = Path(__file__).resolve().parents[1]


def _generate_project(dest: Path, **answers: str) -> Path:
    answers.setdefault("project_name", "Test Project")
    data = [item for key, value in answers.items() for item in ("--data", f"{key}={value}")]
    result = subprocess.run(
        [sys.executable, "-B", "-m", "copier", "copy", "--defaults", "--trust", "-q", *data,
         "--vcs-ref", "HEAD", str(REPO), str(dest)],
        capture_output=True, text=True, timeout=300,
    )
    assert result.returncode == 0, f"copier copy failed:\n{result.stdout}\n{result.stderr}"
    return dest


@pytest.fixture(scope="session")
def full(tmp_path_factory) -> Path:
    """One read-only full/agent project per xdist worker."""
    return _generate_project(tmp_path_factory.mktemp("shared-full") / "p", profile="full", merge_policy="agent")


@pytest.fixture(scope="session")
def full_owner(tmp_path_factory) -> Path:
    """One read-only full/owner project per xdist worker."""
    return _generate_project(tmp_path_factory.mktemp("shared-full-owner") / "p", profile="full", merge_policy="owner")


@pytest.fixture(scope="session")
def agent_project(full) -> Path:
    return full


@pytest.fixture(scope="session")
def owner_project(full_owner) -> Path:
    return full_owner


@pytest.fixture(scope="session")
def default_project(tmp_path_factory) -> Path:
    """A read-only default project shared by checks with identical Copier answers."""
    return _generate_project(tmp_path_factory.mktemp("shared-default") / "p")


@pytest.fixture(scope="session")
def seeded_tool_project(tmp_path_factory, full_owner) -> Path:
    """A read-only full project with the same realistic data used by the tool-test suite."""
    project = shutil.copytree(full_owner, tmp_path_factory.mktemp("seeded-tools") / "p")
    env = {**os.environ, "REPO_ROOT": str(project)}

    def run(*args: str) -> None:
        result = subprocess.run([sys.executable, "-B", *args], cwd=project, env=env,
                                capture_output=True, text=True, timeout=300)
        assert result.returncode == 0, f"{args}:\n{result.stdout}\n{result.stderr}"

    run("tools/question.py", "ask", "Real question?", "--asked-by", "builder", "--why", "The seed needs one",
        "--recommended", "yes", "--on-hold", "nothing",
        "--if-no-answer", "nothing changes", "--cost", "high: data")
    run("tools/new_item.py", "real-work", "--title", "Real work")
    (project / "src" / "big.txt").write_text("x" * 1_000_000, encoding="utf-8")

    install_tool_tests(project)
    return project


# The shared projects that Copier generates. A test that uses one depends on the Copier version, and so does every test
# of a module that runs Copier: its text calls `generate(` or `copier(`, or names "copier" in a command. The tool-test
# shards do not: they test the shipped standard-library tools.
GENERATED = {"full", "full_owner", "default_project"}
RUNS_COPIER = re.compile(r'"copier"|\b(?:generate|copier)\(')
TOOL_SHARDS = "test_tool_tests_pass_in_a_project_with_its_own_data"


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--part", metavar="K/N", help="run part K of N of the collected tests (CI splits the suite over "
                     "machines), or `copier-floor`: only the tests that depend on what Copier generates")


def _depends_on_copier(item: pytest.Item) -> bool:
    if getattr(item, "originalname", None) == TOOL_SHARDS:
        return False
    return bool(GENERATED & set(getattr(item, "fixturenames", ()))) or \
        RUNS_COPIER.search(Path(item.path).read_text(encoding="utf-8")) is not None


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    part = config.getoption("--part")
    if part is None:
        return
    if part == "copier-floor":
        kept = [item for item in items if _depends_on_copier(item)]
    else:
        match = re.fullmatch(r"([1-9]\d*)/([1-9]\d*)", part)
        if not match or int(match[1]) > int(match[2]):
            raise pytest.UsageError(f"--part {part!r}: use K/N with 1 <= K <= N, or copier-floor")
        # Every N-th test. The tool-test shards, the heaviest tests, stand together, so the parts share them out. The N
        # parts hold every collected test exactly once as long as each machine collects in the same order, which xdist
        # needs from its workers too: never parametrize over a set or an unsorted directory listing.
        kept = items[int(match[1]) - 1::int(match[2])]
    chosen = set(kept)
    config.hook.pytest_deselected(items=[item for item in items if item not in chosen])
    items[:] = kept


def _whole_suite_args(config: pytest.Config) -> list[str]:
    """Directory arguments, or file arguments that together name every test module."""
    base = Path(config.invocation_params.dir)
    found, files = [], set()
    for arg in config.args:
        path = (base / arg.split("::", 1)[0]).resolve()
        if path.is_dir():
            found.append(arg)
        elif "::" not in arg:
            files.add(path)
    every_module = set(Path(__file__).resolve().parent.glob("test_*.py"))
    if every_module and every_module <= files:
        found.append("every tests/test_*.py module")
    return found


def pytest_configure(config: pytest.Config) -> None:
    if os.environ.get("GITHUB_ACTIONS") == "true" or os.environ.get(ESCAPE) == "1":
        return
    if hasattr(config, "workerinput"):
        return  # an xdist worker: its controller already decided
    whole = _whole_suite_args(config)
    if whole:
        pytest.exit(
            f"refusing to run the whole suite locally ({', '.join(whole)}): the full suite runs in CI. "
            "Name test files or tests instead (e.g. tests/test_repo_governance.py or "
            "tests/test_template.py::<name>), push to the draft PR and read the result with "
            f".github/scripts/ci_result.sh. Set {ESCAPE}=1 only when the owner asks for a local full run.",
            returncode=pytest.ExitCode.USAGE_ERROR,
        )
