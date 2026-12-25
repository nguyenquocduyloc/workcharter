"""What Git does with a change that depends on another one: the facts behind the page on waiting changes."""
import subprocess


def test_a_squashed_parent_makes_its_old_child_undo_a_later_change(tmp_path):
    """Why only merge commits: the diff of the child shows nothing, the merge takes a change back."""
    def result(method: str) -> tuple[str, str]:
        repo = tmp_path / method
        repo.mkdir()

        def git(*args: str) -> str:
            done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                                  cwd=repo, capture_output=True, text=True, check=True)
            return done.stdout.strip()

        def commit(name: str, text: str) -> str:
            (repo / name).write_text(text, encoding="utf-8")
            git("add", name)
            git("commit", "-qm", name)
            return git("rev-parse", "HEAD")

        git("init", "-q", "-b", "main")
        commit("price", "100\n")
        git("switch", "-qc", "parent")
        rise = commit("price", "120\n")
        git("revert", "--no-edit", rise)
        commit("feature", "a\n")
        git("switch", "-qc", "child")
        commit("label", "b\n")
        git("switch", "-q", "main")
        if method == "squash":
            git("merge", "-q", "--squash", "parent")
            git("commit", "-qm", "parent")
        else:
            git("merge", "-q", "--no-ff", "-m", "parent", "parent")
        git("switch", "-q", "child")
        git("merge", "-q", "-m", "sync", "main")
        git("switch", "-q", "main")
        if method == "squash":
            git("merge", "-q", "--no-ff", "-m", "the rise lands on its own", rise)
        else:
            git("cherry-pick", rise)
        shown = git("diff", "--name-only", "main...child")
        git("merge", "-q", "--no-ff", "-m", "child", "child")
        return shown, (repo / "price").read_text(encoding="utf-8").strip()

    assert result("squash") == ("label", "100"), "Git no longer does this: the limit to merge commits can go"
    assert result("merge") == ("label", "120")


def test_parent_merge_check_requires_the_landed_commit_but_not_a_later_tip(tmp_path):
    from tests.test_template import git

    def commit(name):
        (tmp_path / name).write_text(name, encoding="utf-8")
        git(tmp_path, "add", name)
        git(tmp_path, "commit", "-qm", name)

    git(tmp_path, "init", "-q", "-b", "main")
    commit("base")
    git(tmp_path, "branch", "base-away")
    git(tmp_path, "switch", "-c", "parent")
    commit("parent.txt")
    git(tmp_path, "switch", "-c", "child")
    commit("child.txt")
    assert git(tmp_path, "diff", "--name-only", "main...child").splitlines() == ["child.txt", "parent.txt"]
    git(tmp_path, "switch", "main")
    git(tmp_path, "merge", "--no-ff", "parent", "-m", "land parent")
    landed = git(tmp_path, "rev-parse", "HEAD").strip()
    assert git(tmp_path, "diff", "--name-only", "main...child").splitlines() == ["child.txt"]
    # The unchanged child contains the parent's head, but lacks its merge.
    git(tmp_path, "merge-base", "--is-ancestor", "parent", "child")
    assert subprocess.run(["git", "merge-base", "--is-ancestor", landed, "child"], cwd=tmp_path).returncode == 1
    git(tmp_path, "switch", "child")
    git(tmp_path, "merge", "main", "-m", "sync child")
    # A child synced before retargeting needs a new head even when the next merge is a no-op.
    before = git(tmp_path, "rev-parse", "HEAD")
    git(tmp_path, "merge", "main")
    assert git(tmp_path, "rev-parse", "HEAD") == before
    git(tmp_path, "commit", "--allow-empty", "-m", "new head after retarget")
    assert git(tmp_path, "rev-parse", "HEAD") != before
    git(tmp_path, "branch", "partial")
    commit("second.txt")
    head = git(tmp_path, "rev-parse", "child")
    reviewed = git(tmp_path, "diff", "main...child")
    assert git(tmp_path, "diff", "--name-only", "main...child").splitlines() == ["child.txt", "second.txt"]
    assert git(tmp_path, "diff", "base-away...child") != reviewed
    assert git(tmp_path, "diff", "main...child") == reviewed
    git(tmp_path, "switch", "main")
    commit("unrelated.txt")
    git(tmp_path, "merge-base", "--is-ancestor", landed, "child")
    assert git(tmp_path, "diff", "main...child") == reviewed
    # While the PR targets another branch, main can take part of the child.
    git(tmp_path, "merge", "--no-ff", "partial", "-m", "land first change separately")
    assert git(tmp_path, "rev-parse", "child") == head
    git(tmp_path, "merge-base", "--is-ancestor", landed, "child")
    assert git(tmp_path, "merge-base", "main", "child") == git(tmp_path, "rev-parse", "partial")
    assert git(tmp_path, "diff", "--name-only", "main...child").splitlines() == ["second.txt"]
