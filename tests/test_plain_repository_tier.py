"""`review_tier.py --plain-repository`: four cases count differently outside template projects, and nowhere else."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "template/tools/review_tier.py"
LIST = ROOT / "template/agents/skills/orchestrate-work/assets/sensitive-paths.txt"
IMAGE = b"\x89PNG\r\n\x1a\n\x00\x00binary"


class Repo:
    def __init__(self, root):
        self.root = root
        self.git("init", "-q", "-b", "main")
        self.write("docs/old.md", "line\n" * 40)
        self.write("src/app.py", "a = 1\n" * 5)
        self.write("docs/long.md", "line\n" * 60)
        self.base()

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=self.root,
                              check=True, capture_output=True, text=True, timeout=30).stdout.strip()

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "x")

    def base(self):
        self.commit()
        self.git("branch", "-f", "start")

    def move(self, old, new):
        (self.root / new).parent.mkdir(parents=True, exist_ok=True)
        self.git("mv", old, new)

    def tool(self, *args):
        self.commit()
        return subprocess.run([sys.executable, "-I", "-B", str(TOOL), "--base", "start", "--sensitive", str(LIST), *args],
                              cwd=self.root, capture_output=True, text=True, timeout=30)

    def tier(self, *args):
        result = self.tool("--json", *args)
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)


@pytest.fixture
def repo(tmp_path):
    return Repo(tmp_path)


def rename(repo):
    repo.move("docs/old.md", "docs/new.md")


def rename_code(repo):
    repo.move("src/app.py", "src/main.py")


def rename_to_markdown(repo):
    repo.move("src/app.py", "docs/app.md")


def delete_markdown(repo):
    (repo.root / "docs/old.md").unlink()


def delete_long_markdown(repo):
    (repo.root / "docs/long.md").unlink()


def add_image(repo):
    repo.write("docs/shot.webp", IMAGE)


def long_markdown(repo):
    repo.write("docs/book.md", "line\n" * 301)


# case: the tier with the option, and the words that name it
CASES = {
    rename: (0, "rename without changed lines: docs/old.md -> docs/new.md"),
    rename_code: (1, "rename without changed lines: src/app.py -> src/main.py"),
    rename_to_markdown: (1, "rename without changed lines: src/app.py -> docs/app.md"),
    delete_markdown: (0, "deleted Markdown file: docs/old.md"),
    delete_long_markdown: (1, "deleted Markdown file: docs/long.md"),
    add_image: (1, "image: docs/shot.webp"),
    long_markdown: (1, "Markdown only: 301 changed lines"),
}


@pytest.mark.parametrize("change", CASES, ids=lambda change: change.__name__)
def test_each_case_gets_the_lower_tier_only_with_the_option_and_both_tiers_are_shown(repo, change):
    change(repo)
    tier, case = CASES[change]
    usual = repo.tier()
    assert usual["tier"] == 2
    assert not {"without_option", "cases", "default_branch"} & set(usual)
    found = repo.tier("--plain-repository")
    assert (found["tier"], found["cases"]) == (tier, [case])
    assert found["without_option"] == {"tier": 2, "reasons": usual["reasons"]}
    assert found["default_branch"] == "start"
    text = repo.tool("--plain-repository").stdout
    assert text.startswith(f"Tier {tier}:")
    assert "Taken as the default branch: start" in text.splitlines()
    assert "Taken as the default branch" not in repo.tool().stdout
    assert "Without --plain-repository: Tier 2" in text and f"Counted differently: {case}" in text
    assert "or deleted" not in text  # a counted case can be a deletion


@pytest.mark.parametrize("change", CASES, ids=lambda change: change.__name__)
def test_one_sensitive_path_cancels_every_case(repo, change):
    change(repo)
    repo.write("package.json", "{}\n")
    found = repo.tier("--plain-repository")
    assert (found["tier"], found["cases"], found["sensitive"]) == (2, [], ["package.json"])


def test_the_old_path_of_a_rename_can_be_the_sensitive_one(repo):
    repo.write("AGENTS.md", "rule\n" * 20)
    repo.base()
    repo.move("AGENTS.md", "docs/rules.md")
    assert repo.tier("--plain-repository")["tier"] == 2


def deleted_code(repo):
    (repo.root / "src/app.py").unlink()


def other_binary(repo):
    repo.write("docs/tool.bin", IMAGE)


def deleted_image(repo):
    repo.write("docs/shot.png", IMAGE)
    repo.base()
    (repo.root / "docs/shot.png").unlink()


def renamed_binary(repo):
    repo.write("docs/shot.png", IMAGE * 50)
    repo.base()
    repo.move("docs/shot.png", "docs/new.png")


def renamed_with_changes(repo):
    repo.move("docs/old.md", "docs/new.md")
    repo.write("docs/new.md", "line\n" * 40 + "one more\n")


def long_with_code(repo):
    repo.write("docs/book.md", "line\n" * 301)
    repo.write("src/app.py", "a = 2\n")


@pytest.mark.parametrize("change", (deleted_code, other_binary, deleted_image, renamed_binary, renamed_with_changes,
                                    long_with_code), ids=lambda change: change.__name__)
def test_everything_near_the_four_cases_stays_tier_two(repo, change):
    change(repo)
    assert repo.tier("--plain-repository")["tier"] == 2


MARKERS = (".github/sensitive-paths.txt", "agents/sensitive-paths.txt", "tools/review_tier.py", "tools/merge_guarded.py",
           ".github/scripts/merge_guarded.sh", ".copier-answers.yml")


def test_without_a_counted_case_the_report_still_says_that_nothing_was_deleted(repo):
    repo.write("docs/old.md", "line\n" * 41)
    for args in ((), ("--plain-repository",)):
        assert "Markdown only, nothing sensitive or deleted" in repo.tool(*args).stdout


@pytest.mark.parametrize("folder", ("", "app/", "services/one/"), ids=("top", "folder", "deeper"))
@pytest.mark.parametrize("marker", MARKERS)
def test_a_template_project_is_refused_also_when_the_change_removes_the_sign(repo, marker, folder):
    marker = folder + marker
    repo.write(marker, "x\n")
    repo.base()
    (repo.root / marker).unlink()
    rename(repo)
    result = repo.tool("--plain-repository")
    assert (result.returncode, result.stdout) == (2, "")
    assert f"--plain-repository does not apply: start has {marker}" in result.stderr
    assert repo.tier()["tier"] == 2


def test_a_file_with_a_similar_name_is_no_sign(repo):
    """The skill checked into a plain repository brings its own copies, and they do not make it a template project."""
    for name in ("skills/orchestrate-work/scripts/review_tier.py", "skills/orchestrate-work/assets/sensitive-paths.txt",
                 "mytools/review_tier.py", "docs/a.copier-answers.yml", "tools/review_tier.py.md"):
        repo.write(name, "x\n")
    repo.base()
    rename(repo)
    assert repo.tier("--plain-repository")["tier"] == 0


def test_a_sign_that_only_the_change_brings_does_not_count_as_the_default_branch(repo):
    repo.write(".copier-answers.yml", "x\n")
    found = repo.tier("--plain-repository")
    assert (found["tier"], found["sensitive"]) == (2, [".copier-answers.yml"])


def test_the_skill_sends_only_other_repositories_to_the_option():
    text = " ".join((ROOT / "template/agents/skills/orchestrate-work/references/review-tiers.md")
                    .read_text(encoding="utf-8").split("\n## A plain repository\n", 1)[1].split("\n## ", 1)[0].split())
    assert "If you cannot tell, treat the repository as one. In a template project the tool's result stands as it is." in text
    assert "it still raises the tier." in text
    assert "has on its default branch, at the top or in any folder, a review-tier tool" in text


def test_every_way_to_the_tool_names_the_option():
    skill = ROOT / "template/agents/skills/orchestrate-work"
    compute = (skill / "references/review-tiers.md").read_text(encoding="utf-8").split("\n## Compute it\n", 1)[1].split("\n## ", 1)[0]
    assert "In a repository that is not a template project, add `--plain-repository`, as [A plain repository]" in compute
    assert "`<orchestrate-work>/references/review-tiers.md` says for this kind of repository" in (
        skill / "assets/reviewer-brief.md").read_text(encoding="utf-8")
