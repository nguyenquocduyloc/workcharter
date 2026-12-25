"""Tests for tools/merge_guarded.py. Standard library only.

In this repository the file lives in root-level `tool-tests/`; the root suite copies it into a generated
project that has the `github` module, as `tools/tests/`, and runs it there. Every test drives the guard
with a fake `gh` (the guard's one call wrapper), so no test reaches GitHub and none can merge anything.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
# In a generated project this file is copied to tools/tests/; in this repo it lives in tool-tests/.
ROOT = HERE.parents[1] if HERE.parent.name == "tools" else HERE.parent
if not (ROOT / "tools" / "merge_guarded.py").is_file():
    raise unittest.SkipTest("this project has no tools/merge_guarded.py (the github module is not installed)")
sys.path.insert(0, str(ROOT / "tools"))

import merge_guarded  # noqa: E402
from merge_guarded import GhResult, Guard  # noqa: E402

REPO = "acme/widget"
API = f"repos/{REPO}"
HEAD = "0123456789abcdef0123456789abcdef01234567"
OTHER = "9999999999999999999999999999999999999999"
MERGE = "fedcba9876543210fedcba9876543210fedcba98"
DEFAULT_SHA = "1234567890abcdef1234567890abcdef12345678"
BRANCH = "feature/x"
SENSITIVE = (ROOT / "agents" / "sensitive-paths.txt").read_text(encoding="utf-8")
RULES = """# Widget

## Limits
1. Never publish a secret.
- **Who may merge:** {who}
- **Red CI:** {red}

## Commands
- Test: `make test`
"""
WHO, REASON, GREEN = "the user", "may be merged with a reason", "must be green"
BASE = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"  # where the pull request left the default branch
RULE_FILE = "AGENTS.md"
NOT_FOUND = {"__status__": 1, "__stderr__": "gh: Not Found (HTTP 404)\n"}
WRITE_FLAGS = ("-X", "--method", "-f", "-F", "--field", "--raw-field", "--input")


def blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def self_files() -> dict[str, bytes]:
    """The guard's own three files as this process loaded them: the default branch must hold the same bytes."""
    return {rel: path.read_bytes() for rel, path in merge_guarded.loaded_self_files().items()}


def rules(who: str = "agents", red: str = REASON) -> str:
    return RULES.format(who=who, red=red)


def default_files(who: str = "agents", red: str = REASON) -> dict:
    """The default branch's files the guard reads: path -> text, bytes, or (mode, bytes)."""
    return {RULE_FILE: rules(who, red), "agents/sensitive-paths.txt": SENSITIVE, **self_files()}


def tree_routes(files: dict, commit: str = DEFAULT_SHA) -> dict[str, list]:
    """Fake `git/trees` and `git/blobs` routes for a commit holding `files`, also for the whole tree in one answer.
    A value is text, bytes or (mode, bytes); None leaves the path out."""
    root: dict = {}
    for path, value in files.items():
        if value is None:
            continue
        mode, data = value if isinstance(value, tuple) else ("100644", value)
        data = data.encode("utf-8") if isinstance(data, str) else data
        node = root
        *dirs, name = path.split("/")
        for d in dirs:
            node = node.setdefault(d, {})
        node[name] = (mode, data)
    routes: dict[str, list] = {}
    whole: list[dict] = []

    def build(prefix: str, node: dict) -> str:
        entries = []
        for name, child in sorted(node.items()):
            if isinstance(child, dict):
                entries.append({"path": name, "mode": "040000", "type": "tree", "sha": build(prefix + name + "/", child)})
            else:
                mode, data = child
                sha = blob_sha(data)
                entries.append({"path": name, "mode": mode, "type": "commit" if mode == "160000" else "blob", "sha": sha})
                whole.append({**entries[-1], "path": prefix + name})
                routes[f"{API}/git/blobs/{sha}"] = [{"sha": sha, "encoding": "base64",
                                                      "content": base64.encodebytes(data).decode("ascii")}]
        sha = commit if not prefix else hashlib.sha1((commit + prefix).encode()).hexdigest()
        routes[f"{API}/git/trees/{sha}"] = [{"sha": sha, "tree": entries, "truncated": False}]
        return sha

    build("", root)
    routes[f"{API}/git/trees/{commit}?recursive=1"] = [{"sha": commit, "tree": whole, "truncated": False}]
    return routes


def change_routes(files: list, before: dict, after: dict) -> dict[str, list]:
    """The change as the trees of the common commit and of the reviewed commit. `before` and `after` add files to them."""
    old, new = {"kept.txt": "x\n"}, {"kept.txt": "x\n"}
    for f in files:
        name, status, previous = f["filename"], f["status"], f.get("previous_filename")
        if status != "added":
            old[previous or name] = "old\n"
        if status != "removed":
            new[name] = "old\n" if previous else "new\n"
        if status == "copied":
            new[previous] = "old\n"
    return {**tree_routes({**old, **before}, BASE), **tree_routes({**new, **after}, HEAD),
            **comparison(DEFAULT_SHA, HEAD, BASE)}


def comparison(one: str, two: str, base: str, commits: dict | None = None) -> dict[str, list]:
    """GitHub's two answers on one...two: the common commit it names, and the commits with their parents."""
    listed = [{"sha": sha, "parents": [{"sha": p} for p in parents]} for sha, parents in (commits or {two: [base]}).items()]
    return {f"{API}/compare/{one}...{two}?per_page=1": [{"base_commit": {"sha": one}, "merge_base_commit": {"sha": base}}],
            f"{API}/compare/{one}...{two}?per_page=100": [[{"total_commits": len(listed), "commits": listed}]]}


def pull_request(**over) -> dict:
    value = {"number": 7, "state": "open", "draft": False, "title": "Add the widget",
             "base": {"ref": "main", "sha": DEFAULT_SHA, "repo": {"full_name": REPO}},
             "head": {"sha": HEAD, "ref": BRANCH, "label": f"acme:{BRANCH}", "repo": {"full_name": REPO}},
             "mergeable_state": "clean"}
    value.update(over)
    return value


def changed(name: str = "README.md", additions: int = 1, deletions: int = 0, status: str = "modified",
            previous: str | None = None) -> dict:
    value = {"filename": name, "additions": additions, "deletions": deletions, "status": status}
    if previous is not None:
        value["previous_filename"] = previous
    return value


def run(name: str = "check", status: str = "completed", conclusion: str | None = "success", run_id: int = 1,
        app: int = 15368) -> dict:
    return {"name": name, "status": status, "conclusion": conclusion, "id": run_id, "app": {"id": app}}


def review(state: str = "success", description: str = "tier=2 reviewer=openai/gpt-5", status_id: int = 1,
           context: str = "agent-review") -> dict:
    return {"id": status_id, "context": context, "state": state, "description": description}


class FakeGh:
    """Answers `gh` calls from routes keyed by the exact call; records every call."""

    def __init__(self, routes: dict[str, list]):
        self.routes = routes
        self.calls: list[list[str]] = []
        self.counts: dict[str, int] = {}

    @staticmethod
    def key(args: list[str]) -> str:
        if args[:2] == ["repo", "view"]:
            return "repo view"
        return next((a for a in args if a.startswith("repos/")), " ".join(args))

    def __call__(self, args: list[str]) -> GhResult:
        self.calls.append(list(args))
        key = self.key(args)
        if key not in self.routes:
            return GhResult(1, "", f"fake gh: no route for {key}\n")
        responses = self.routes[key]
        index = self.counts.get(key, 0)
        self.counts[key] = index + 1
        item = responses[min(index, len(responses) - 1)]
        if isinstance(item, dict) and "__status__" in item:
            return GhResult(item["__status__"], item.get("__stdout__", ""), item.get("__stderr__", ""))
        if isinstance(item, dict) and "__raw__" in item:
            return GhResult(0, item["__raw__"], "")
        if "--paginate" in args:
            return GhResult(0, "".join(json.dumps(page) for page in item), "")
        return GhResult(0, json.dumps(item), "")

    @property
    def writes(self) -> list[list[str]]:
        out = []
        for call in self.calls:
            if call[:1] != ["api"] or any(t == f or t.startswith(f + "=") for t in call for f in WRITE_FLAGS):
                if call[:2] != ["repo", "view"]:
                    out.append(call)
        return out


def scenario(*, who: str = "agents", red: str = REASON, prs=None, recheck_pr=None, recheck_prs=None, after_pr=None, files=None, checks=None,
             statuses=None, merge=None, commit=None, main_checks=None, branch=None, trusted: dict | None = None,
             default_ref=None, default_branch: str = "main", before: dict | None = None,
             after: dict | None = None) -> dict[str, list]:
    """Fake GitHub. `pulls/7` answers the polls (`prs`), then the re-read right before the merge (`recheck_pr`,
    default the last poll), then the read after the merge (`after_pr`). `files` is the change, `before` and `after`
    more files at the common commit and at the reviewed one."""
    files = files if files is not None else [changed()]
    polls = prs if prs is not None else [pull_request()]
    merged_pr = after_pr if after_pr is not None else pull_request(state="closed", merged=True, merge_commit_sha=MERGE)
    ref = default_ref if default_ref is not None else {
        "ref": f"refs/heads/{default_branch}", "object": {"sha": DEFAULT_SHA, "type": "commit"}}
    return {
        "repo view": [{"nameWithOwner": REPO, "defaultBranchRef": {"name": default_branch}}],
        f"{API}/pulls/7": polls + (recheck_prs if recheck_prs is not None else
                                       [recheck_pr if recheck_pr is not None else polls[-1]]) + [merged_pr],
        **change_routes(files, before or {}, after or {}),
        f"{API}/git/ref/heads/{default_branch}": [ref],
        **tree_routes({**default_files(who, red), **(trusted or {})}),
        f"{API}/commits/{HEAD}/check-runs?per_page=100": [[{"total_count": 1, "check_runs": checks or [run()]}]],
        f"{API}/commits/{HEAD}/statuses?per_page=100": [[statuses if statuses is not None else [review()]]],
        f"{API}/pulls/7/merge": [merge if merge is not None else {"merged": True, "sha": MERGE, "message": "merged"}],
        f"{API}/commits/{MERGE}": [commit if commit is not None else {"parents": [{"sha": OTHER}, {"sha": HEAD}]}],
        f"{API}/git/ref/heads/{BRANCH}": branch if branch is not None else [NOT_FOUND],
        f"{API}/commits/{MERGE}/check-runs?per_page=100": [[{"check_runs": main_checks or [run()]}]],
    }


class GuardTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="guard-"))
        self.addCleanup(lambda: __import__("shutil").rmtree(self.tmp, ignore_errors=True))

    def guard(self, routes: dict | None = None, *args: str, env: dict | None = None, granted: bool = False):
        routes = routes if routes is not None else scenario()
        argv = ["7", HEAD, *(["--owner-granted"] if granted else []), *args]
        fake = FakeGh(routes)
        out, err = io.StringIO(), io.StringIO()
        knobs = {"MERGEABLE_POLLS": "2", "MERGEABLE_SLEEP": "0", "MAIN_CI_POLLS": "2", "MAIN_CI_SLEEP": "0",
                 "BRANCH_DELETE_POLLS": "2", "BRANCH_DELETE_SLEEP": "0", **(env or {})}
        code = Guard(gh=fake, sleep=lambda seconds: None, environ=knobs, out=out, err=err).run(argv)
        return code, out.getvalue(), err.getvalue(), fake

    def assertMerged(self, result):
        code, out, err, fake = result
        self.assertEqual(code, 0, err)
        self.assertIn("DONE: #7 merged", out)
        self.assertEqual(len(fake.writes), 1, fake.writes)
        return fake.writes[0]

    def assertRefused(self, result, needle: str):
        code, out, err, fake = result
        self.assertEqual(code, 2, f"exit {code}\n{out}\n{err}")
        self.assertIn("REFUSE:", err)
        self.assertIn(needle, err)
        self.assertEqual(fake.writes, [], "a refused merge must not write anything")

    def assertExit(self, result, code: int, needle: str, *, merged: bool):
        got, out, err, fake = result
        self.assertEqual(got, code, f"{out}\n{err}")
        self.assertIn(needle, err)
        self.assertEqual(len(fake.writes), 1 if merged else 0, fake.writes)
        if merged:
            self.assertTrue(fake.writes[0][3].endswith("/pulls/7/merge"))


class HappyPathTests(GuardTestCase):
    def test_a_reviewed_pr_merges_with_a_pinned_merge_commit_and_its_trailer(self):
        call = self.assertMerged(self.guard())
        self.assertEqual(call[:4], ["api", "-X", "PUT", f"{API}/pulls/7/merge"])
        self.assertIn("merge_method=merge", call)
        self.assertIn(f"sha={HEAD}", call)
        message = next(a for a in call if a.startswith("commit_message=")).split("=", 1)[1]
        self.assertEqual(message, "Add the widget\n\nReview: tier=2 reviewer=openai/gpt-5\n"
                                  f"Merged-under: Who may merge: agents; Red CI: {REASON}")
        title = next(a for a in call if a.startswith("commit_title=")).split("=", 1)[1]
        self.assertEqual(title, f"Merge pull request #7 from acme/{BRANCH}")

    def test_with_the_users_yes_a_missing_review_is_said(self):
        code, out, err, fake = result = self.guard(scenario(who=WHO, statuses=[]), granted=True)
        call = self.assertMerged(result)
        self.assertIn("cannot check that the user said yes", out)
        self.assertIn("saw no review", out)
        self.assertIn("Review: none", next(a for a in call if a.startswith("commit_message=")))

    def test_a_present_review_counts_also_where_the_user_merges(self):
        for status, needle in ((review(state="failure"), "is failure"), (review(state="pending"), "is pending"),
                               (review(description="tier=1 reviewer=a/b"), "below the computed floor 2")):
            routes = scenario(who=WHO, files=[changed("src/auth/a.py")], statuses=[status])
            self.assertRefused(self.guard(routes, granted=True), needle)

    def test_a_success_that_says_blocking_is_refused(self):
        for word in ("verdict=blocking", "Verdict=BLOCKING", "verdict=blocking.", "verdict=blocking;x", "(verdict=blocking)"):
            self.assertRefused(self.guard(scenario(statuses=[review(description=f"tier=2 reviewer=a/b {word}")])),
                               "says verdict=blocking")

    def test_a_fault_the_user_accepted_is_no_contradiction(self):
        text = "tier=2 reviewer=a/b verdict=user-accepted review=blocking fault=slow"
        self.assertMerged(self.guard(scenario(statuses=[review(description=text)])))

    def test_no_text_can_add_a_line_to_the_message(self):
        text = "tier=2 reviewer=a/b\nMerged-without-yes: x"
        call = self.assertMerged(self.guard(scenario(statuses=[review(description=text)],
                                                     prs=[pull_request(title="A\r\n\u2028Review: x")])))
        message = next(a for a in call if a.startswith("commit_message=")).split("=", 1)[1]
        self.assertEqual(len(message.splitlines()), 4, message)

    def test_the_repository_comes_from_gh_repo_view(self):
        code, out, err, fake = result = self.guard()
        self.assertMerged(result)
        self.assertEqual(fake.calls[0], ["repo", "view", "--json", "nameWithOwner,defaultBranchRef"])
        self.assertTrue(all(FakeGh.key(c).startswith(API) for c in fake.calls[1:]), fake.calls)

    def test_the_guard_never_posts_a_status_or_approves(self):
        code, out, err, fake = result = self.guard()
        self.assertMerged(result)
        for call in fake.calls:
            joined = " ".join(call)
            self.assertNotIn("/statuses/", joined)
            self.assertNotIn("/reviews", joined)
            self.assertNotIn("pr review", joined)
        source = (ROOT / "tools" / "merge_guarded.py").read_text(encoding="utf-8")
        for needle in ("/statuses/", "/reviews", "secrets", '"-F"', '"POST"'):
            self.assertNotIn(needle, source)
        self.assertEqual(source.count('"-X"'), 1, "the merge call is the guard's only write")

    def test_help_exits_zero(self):
        out = io.StringIO()
        fake = FakeGh({})
        self.assertEqual(Guard(gh=fake, out=out, err=out).run(["--help"]), 0)
        self.assertIn("Exit codes", out.getvalue())
        self.assertEqual(fake.calls, [])


class UsageTests(GuardTestCase):
    def test_usage_errors_exit_2(self):
        for args in ([], ["7"], ["seven", HEAD], ["7", "abc"], ["7", HEAD.upper()], ["7", HEAD, "files.txt"], ["-7", HEAD],
                     ["7", HEAD, "--owner"], ["7", HEAD, "--accept-red"], ["7", HEAD, "--revert-of", "abc"],
                     ["7", HEAD, "--no-look", "looks fine"]):
            with self.subTest(args=args):
                fake, err = FakeGh({}), io.StringIO()
                self.assertEqual(Guard(gh=fake, out=io.StringIO(), err=err).run(args), 2)
                self.assertIn("REFUSE:", err.getvalue())
                self.assertEqual(fake.calls, [])

    def test_options_may_stand_anywhere(self):
        fake, out = FakeGh(scenario(who=WHO)), io.StringIO()
        self.assertEqual(Guard(gh=fake, sleep=lambda s: None, environ={}, out=out, err=out).run(
            ["--owner-granted", "7", HEAD]), 0, out.getvalue())

    def test_a_bad_poll_setting_is_refused(self):
        for name, value in (("MERGEABLE_POLLS", "0"), ("MAIN_CI_POLLS", "x"), ("BRANCH_DELETE_POLLS", "-1"),
                            ("MERGEABLE_SLEEP", "soon")):
            self.assertRefused(self.guard(env={name: value}), name)


class PullRequestTests(GuardTestCase):
    def test_a_closed_pr_is_refused(self):
        self.assertRefused(self.guard(scenario(prs=[pull_request(state="closed")])), "the PR is not open")

    def test_a_draft_is_refused(self):
        self.assertRefused(self.guard(scenario(prs=[pull_request(draft=True)])), "the PR is a draft")

    def test_a_fork_head_is_refused(self):
        pr = pull_request(head={"sha": HEAD, "ref": BRANCH, "label": f"evil:{BRANCH}", "repo": {"full_name": "evil/widget"}})
        self.assertRefused(self.guard(scenario(prs=[pr])), "not a branch of acme/widget")

    def test_a_deleted_head_repository_is_refused(self):
        pr = pull_request(head={"sha": HEAD, "ref": BRANCH, "repo": None})
        self.assertRefused(self.guard(scenario(prs=[pr])), "<deleted>")

    def test_the_repository_name_is_compared_without_case(self):
        pr = pull_request(head={"sha": HEAD, "ref": BRANCH, "label": f"acme:{BRANCH}", "repo": {"full_name": "ACME/Widget"}})
        self.assertMerged(self.guard(scenario(prs=[pr])))

    def test_a_base_other_than_the_default_branch_is_refused(self):
        self.assertRefused(self.guard(scenario(prs=[pull_request(base={"ref": "develop"})])), "not the default branch main")

    def test_a_default_branch_with_another_name_merges_and_says_what_it_did_not_check(self):
        after = pull_request(state="closed", merged=True, merge_commit_sha=MERGE, base={"ref": "trunk"})
        routes = scenario(default_branch="trunk", prs=[pull_request(base={"ref": "trunk"})], after_pr=after,
                          main_checks=[run(conclusion="failure")])
        code, out, err, fake = result = self.guard(routes)
        self.assertMerged(result)
        self.assertIn("CI after the merge was not checked", out)
        self.assertNotIn("green on trunk", out)

    def test_a_moved_head_is_refused(self):
        pr = pull_request(head={"sha": OTHER, "ref": BRANCH, "repo": {"full_name": REPO}})
        self.assertRefused(self.guard(scenario(prs=[pr])), f"not the reviewed {HEAD}")

    def test_mergeable_state_is_polled_until_clean(self):
        code, out, err, fake = result = self.guard(scenario(prs=[pull_request(mergeable_state="unknown"),
                                                                 pull_request(mergeable_state="clean")]))
        self.assertMerged(result)
        self.assertEqual(fake.counts[f"{API}/pulls/7"], 4)  # two polls, the re-read before the merge, the read after

    def test_mergeable_state_that_stays_unknown_is_refused(self):
        self.assertRefused(self.guard(scenario(prs=[pull_request(mergeable_state=None)] * 2)), "mergeable_state is null")

    def test_a_dirty_or_blocked_mergeable_state_is_refused(self):
        for state in ("dirty", "blocked", "behind", "unstable"):
            self.assertRefused(self.guard(scenario(prs=[pull_request(mergeable_state=state)])),
                               f"mergeable_state is {state}, not clean")


class FileListTests(GuardTestCase):
    LOW = [review(description="tier=1 reviewer=a/b")]

    def test_a_repository_too_big_for_one_listing_needs_tier_two(self):
        for commit in (BASE, HEAD):
            with self.subTest(commit=commit):
                routes = scenario()
                routes[f"{API}/git/trees/{commit}?recursive=1"][0]["truncated"] = True
                self.assertMerged(self.guard(routes))
                routes = scenario(statuses=self.LOW)
                routes[f"{API}/git/trees/{commit}?recursive=1"][0]["truncated"] = True
                self.assertRefused(self.guard(routes), "below the computed floor 2")

    def test_what_the_branch_holds_for_a_moment_plays_no_part(self):
        # GitHub's file list follows the branch: a push there and back during the run would show other files.
        routes = scenario(files=[changed("src/auth/b.py")], statuses=self.LOW)
        routes[f"{API}/pulls/7/files?per_page=100"] = [[[changed("README.md")]]]
        self.assertRefused(self.guard(routes), "src/auth/b.py")

    TOOK_IN, FIRST = "d" * 40, "e" * 40

    def crossed(self, before, other, after, *, older=False, **over):
        """The pull request took in the commit TOOK_IN, which is on the default branch too: a second common commit, or,
        when `older`, an ancestor of the one that GitHub names."""
        routes = scenario(before=before, after=after, **over)
        routes.update(tree_routes(other, self.TOOK_IN))
        routes.update(comparison(DEFAULT_SHA, HEAD, BASE, {HEAD: [self.FIRST], self.FIRST: [BASE, self.TOOK_IN]}))
        routes.update(comparison(self.TOOK_IN, BASE, self.TOOK_IN if older else OTHER))
        return routes

    def test_every_common_commit_counts(self):
        # The pull request took the fix in and put the old text back: only the second common commit shows it.
        old, fixed = {"src/auth/a.py": "hole\n"}, {"src/auth/a.py": "fixed\n"}
        self.assertRefused(self.guard(self.crossed(old, fixed, old, statuses=self.LOW)), "src/auth/a.py")
        self.assertMerged(self.guard(self.crossed(old, fixed, old)))
        self.assertMerged(self.guard(self.crossed(old, fixed, old, older=True, statuses=self.LOW)))
        loose, strict = {RULE_FILE: rules()}, {RULE_FILE: rules().replace("a secret", "secrets")}
        zero = [review(description="tier=0 reviewer=a/b")]
        self.assertRefused(self.guard(self.crossed(loose, strict, loose, statuses=zero)), "steer agents")
        self.assertMerged(self.guard(self.crossed(loose, strict, loose, older=True, statuses=zero)))

    def test_an_incomplete_list_of_commits_needs_tier_two(self):
        key = f"{API}/compare/{DEFAULT_SHA}...{HEAD}?per_page=100"
        one = {"sha": HEAD, "parents": [{"sha": BASE}]}
        for pages in ([], [{"total_commits": 2, "commits": [one]}],
                      [{"total_commits": 2, "commits": [one]}, {"total_commits": 2, "commits": [one]}],
                      [{"total_commits": 1, "commits": [one]}, {"total_commits": 2, "commits": []}]):
            with self.subTest(pages=pages):
                routes = scenario(statuses=self.LOW)
                routes[key] = [pages]
                self.assertRefused(self.guard(routes), "below the computed floor 2")
                routes = scenario()
                routes[key] = [pages]
                self.assertMerged(self.guard(routes))
        for page in ({}, {"total_commits": 1}, {"total_commits": 1, "commits": [{"sha": HEAD}]}, [],
                     {"total_commits": True, "commits": [one]}, {"total_commits": 1, "commits": [{"sha": HEAD, "parents": [None]}]}):
            with self.subTest(page=page):
                routes = scenario()
                routes[key] = [[page]]
                self.assertExit(self.guard(routes), 1, "cannot parse the commits", merged=False)

    def test_a_malformed_tree_never_merges(self):
        for broken in ({}, {"tree": None, "truncated": False}, {"tree": [{"path": "a"}], "truncated": False}, {"tree": []},
                       {"tree": [{"path": "a", "mode": "100644", "type": "blob", "sha": OTHER}] * 2, "truncated": False}):
            with self.subTest(broken=broken):
                routes = scenario()
                routes[f"{API}/git/trees/{HEAD}?recursive=1"] = [broken]
                self.assertRefused(self.guard(routes), "the git tree of")


class TrustedSourceTests(GuardTestCase):
    def test_the_lines_and_the_list_come_from_the_default_branch(self):
        # The local checkout holds a broken copy of each file; the guard reads neither.
        local = self.tmp / "checkout"
        (local / "agents").mkdir(parents=True)
        (local / RULE_FILE).write_text(rules(WHO, GREEN))
        (local / "agents" / "sensitive-paths.txt").write_text("[nonsense]\n")
        cwd = os.getcwd()
        os.chdir(local)
        try:
            code, out, err, fake = result = self.guard()
        finally:
            os.chdir(cwd)
        self.assertMerged(result)
        keys = [FakeGh.key(c) for c in fake.calls]
        trees = [k for k in keys if "/git/trees/" in k]
        self.assertEqual(trees[0], f"{API}/git/trees/{DEFAULT_SHA}", trees)
        self.assertFalse(any("/contents/" in k for k in keys), keys)
        self.assertEqual([k for k in keys if HEAD in k and "/git/" in k], [f"{API}/git/trees/{HEAD}?recursive=1"])

    def test_a_list_weakened_by_the_pr_still_counts_in_full(self):
        listed = "agents/sensitive-paths.txt\n"
        files = [changed("agents/sensitive-paths.txt", 0, 40)]
        self.assertRefused(self.guard(scenario(files=files, trusted={"agents/sensitive-paths.txt": listed},
                                               statuses=[review(description="tier=1 reviewer=a/b")])),
                           "below the computed floor 2")

    def test_a_symlink_is_refused(self):
        self.assertRefused(self.guard(scenario(trusted={RULE_FILE: ("120000", b"CLAUDE.md")})),
                           "AGENTS.md on the default branch is not a regular file (mode 120000)")

    def test_a_trusted_path_that_is_not_a_regular_file_is_refused(self):
        for trusted, needle in (({RULE_FILE: None, "AGENTS.md/x": "y"}, "mode 040000"),
                                ({RULE_FILE: ("160000", b"sub")}, "mode 160000"),
                                ({"agents/sensitive-paths.txt": ("120000", b"tools/\n")}, "mode 120000"),
                                ({"agents/sensitive-paths.txt": None, "agents": ("120000", b"elsewhere")},
                                 "agents is mode 120000")):
            with self.subTest(needle=needle):
                self.assertRefused(self.guard(scenario(trusted=trusted)), needle)

    def test_a_directory_entry_with_another_mode_is_refused(self):
        routes = scenario()
        root = routes[f"{API}/git/trees/{DEFAULT_SHA}"][0]["tree"]
        next(e for e in root if e["path"] == "agents")["mode"] = "120000"
        self.assertRefused(self.guard(routes), "agents is mode 120000")

    def test_an_executable_trusted_file_is_a_regular_file(self):
        self.assertMerged(self.guard(scenario(trusted={RULE_FILE: ("100755", rules().encode())})))

    def test_a_blob_that_does_not_match_its_sha_is_refused(self):
        routes = scenario(who=WHO)
        blob = next(k for k in routes if k.startswith(f"{API}/git/blobs/")
                    and base64.b64decode(routes[k][0]["content"]) == rules(WHO).encode())
        routes[blob] = [{"encoding": "base64", "content": base64.encodebytes(rules().encode()).decode()}]
        self.assertRefused(self.guard(routes), "does not match its blob sha")

    def test_a_truncated_tree_is_refused(self):
        routes = scenario()
        routes[f"{API}/git/trees/{DEFAULT_SHA}"][0]["truncated"] = True
        self.assertRefused(self.guard(routes), "is truncated")

    def test_an_empty_list_means_no_floor(self):
        for text in ("", "# only a comment\n\n"):
            self.assertMerged(self.guard(scenario(files=[changed("src/auth/a.py")], trusted={"agents/sensitive-paths.txt": text},
                                                  statuses=[review(description="tier=0 reviewer=a/b")])))

    def test_a_list_with_an_unknown_part_is_refused(self):
        self.assertRefused(self.guard(scenario(trusted={"agents/sensitive-paths.txt": "a.md\n[one-look]\nb.md\n"})),
                           "unknown part")

    def test_a_missing_sensitive_list_is_refused(self):
        self.assertRefused(self.guard(scenario(trusted={"agents/sensitive-paths.txt": None})), "no sensitive-path list")

    def test_plain_spacing_comments_and_crlf_are_accepted(self):
        text = "# comment\r\n\r\n  tools/ \t\r\nagents/  # trailing comment\r\n\t\n./docs/\n"
        files = [changed("tools/check.py")]
        routes = scenario(files=files, trusted={"agents/sensitive-paths.txt": text},
                          statuses=[review(description="tier=1 reviewer=a/b")])
        self.assertRefused(self.guard(routes), "below the computed floor 2")
        self.assertMerged(self.guard(scenario(files=[changed("docs/a.md")], trusted={"agents/sensitive-paths.txt": text},
                                              statuses=[review(description="tier=0 reviewer=a/b")])))

    def test_a_github_sensitive_list_wins_as_in_review_tier(self):
        routes = scenario(files=[changed("docs/x.md")], statuses=[review(description="tier=0 reviewer=a/b")],
                          trusted={".github/sensitive-paths.txt": "docs/\n"})
        self.assertRefused(self.guard(routes), "below the computed floor 2")

    def test_a_failed_trusted_read_exits_1(self):
        failure = [{"__status__": 1, "__stderr__": "gh: Server Error (HTTP 500)\n"}]
        routes = scenario()
        routes[f"{API}/git/trees/{DEFAULT_SHA}"] = failure
        code, out, err, fake = self.guard(routes)
        self.assertEqual((code, fake.writes), (1, []), err)
        routes = scenario()
        for key in [k for k in routes if "/git/blobs/" in k]:
            routes[key] = failure
        code, out, err, fake = self.guard(routes)
        self.assertEqual((code, fake.writes), (1, []), err)
        self.assertIn("HTTP 500", err)

    def test_an_unresolvable_default_branch_exits_1(self):
        code, out, err, fake = self.guard(scenario(default_ref={"object": {"sha": "nope"}}))
        self.assertEqual(code, 1, err)
        self.assertEqual(fake.writes, [])


class SelfIntegrityTests(GuardTestCase):
    """The guard runs only as the default branch's code: a pull request cannot edit the guard that judges it."""

    def test_the_guard_compares_its_three_files_before_it_reads_the_pr(self):
        code, out, err, fake = result = self.guard()
        self.assertMerged(result)
        self.assertIn("guard source: consistent with the default branch", out)
        keys = [FakeGh.key(c) for c in fake.calls]
        before = keys[:keys.index(f"{API}/pulls/7")]
        self.assertEqual(sum("/git/blobs/" in k for k in before), len(merge_guarded.SELF_FILES), before)

    def test_a_changed_guard_file_is_refused(self):
        for rel in merge_guarded.SELF_FILES:
            with self.subTest(rel=rel):
                code, out, err, fake = result = self.guard(scenario(trusted={rel: self_files()[rel] + b"# edited\n"}))
                self.assertRefused(result, f"differs from {rel} on the default branch")
                self.assertNotIn(f"{API}/pulls/7", [FakeGh.key(c) for c in fake.calls])

    def test_a_guard_file_missing_on_the_default_branch_is_refused(self):
        for rel in merge_guarded.SELF_FILES:
            with self.subTest(rel=rel):
                self.assertRefused(self.guard(scenario(trusted={rel: None})), f"{rel} is not on the default branch")

    def test_a_guard_file_that_is_a_symlink_on_the_default_branch_is_refused(self):
        rel = "tools/review_tier.py"
        self.assertRefused(self.guard(scenario(trusted={rel: ("120000", self_files()[rel])})), "mode 120000")


class OwnerGrantTests(GuardTestCase):
    def test_owner_without_the_grant_flag_is_refused(self):
        self.assertRefused(self.guard(scenario(who=WHO)), "get the user's yes")

    def test_the_grant_flag_changes_nothing_where_agents_merge(self):
        code, out, err, fake = result = self.guard(granted=True)
        self.assertMerged(result)
        self.assertIn("changes nothing", out)
        self.assertRefused(self.guard(scenario(statuses=[]), granted=True), "is missing")


class CheckTests(GuardTestCase):
    def test_a_pending_required_check_is_refused(self):
        self.assertRefused(self.guard(scenario(checks=[run(status="in_progress", conclusion=None)])), "not completed")

    def test_a_failed_required_check_is_refused(self):
        self.assertRefused(self.guard(scenario(checks=[run(conclusion="failure")])), "check (completed failure)")

    def test_a_failed_other_check_is_refused(self):
        self.assertRefused(self.guard(scenario(checks=[run(), run("workflow-lint", conclusion="failure", run_id=2)])),
                           "workflow-lint")

    def test_a_missing_required_check_is_refused(self):
        self.assertRefused(self.guard(scenario(checks=[run("workflow-lint")])), "check on the head is none")

    def test_a_required_check_from_another_app_is_refused(self):
        self.assertRefused(self.guard(scenario(checks=[run(app=999)])), "check on the head is none")

    def test_a_neutral_required_check_is_refused(self):
        self.assertRefused(self.guard(scenario(checks=[run(conclusion="neutral")])), "not completed success")

    def test_neutral_and_skipped_other_checks_merge(self):
        checks = [run(), run("lint", conclusion="neutral", run_id=2), run("docs", conclusion="skipped", run_id=3)]
        self.assertMerged(self.guard(scenario(checks=checks)))

    def test_an_older_failed_run_of_a_green_rerun_is_ignored(self):
        self.assertMerged(self.guard(scenario(checks=[run(conclusion="failure", run_id=1), run(run_id=2)])))

    def test_a_newer_failed_rerun_is_refused(self):
        self.assertRefused(self.guard(scenario(checks=[run(run_id=1), run(conclusion="failure", run_id=2)])),
                           "not completed green")

    def test_paginated_checks_are_all_read(self):
        routes = scenario()
        routes[f"{API}/commits/{HEAD}/check-runs?per_page=100"] = [[
            {"check_runs": [run()]}, {"check_runs": [run("e2e", conclusion="failure", run_id=5)]}]]
        self.assertRefused(self.guard(routes), "e2e")


class RedCheckTests(GuardTestCase):
    LINT = run("lint", conclusion="failure", run_id=2)
    WHY = "lint=the word list is outdated"
    UNSTABLE = pull_request(mergeable_state="unstable")

    def scene(self, *extra, state: str = "unstable", statuses=None, **over):
        return scenario(prs=[pull_request(mergeable_state=state)], checks=[run(), *extra],
                        statuses=[review(), *(statuses or [])], **over)

    def test_a_red_check_needs_its_name_and_a_reason(self):
        lint, e2e = self.LINT, run("e2e", conclusion="timed_out", run_id=3)
        call = self.assertMerged(self.guard(self.scene(lint), "--accept-red", self.WHY))
        self.assertIn("\nRed-check-accepted: lint: the word list is outdated\n", " ".join(call))
        self.assertMerged(self.guard(self.scene(lint, e2e), "--accept-red", self.WHY, "--accept-red", "e2e=only a time limit"))
        running = run("e2e", status="in_progress", conclusion=None, run_id=3)
        cancelled = run("e2e", conclusion="cancelled", run_id=3)
        for name, routes, args, needle in (
                ("no flag", self.scene(lint), [], "lint (completed failure)"),
                ("unknown name", self.scene(lint), ["lnit=the word list is outdated"], "names no check"),
                ("no name", self.scene(lint), ["the word list is outdated"], "names no check"),
                ("green check", self.scene(lint), [self.WHY, "check=the word list is outdated"], "'check', which is not red"),
                ("running check", self.scene(running), ["e2e=the word list is outdated"], "'e2e', which is not red"),
                ("another one runs", self.scene(lint, running), [self.WHY], "e2e (in_progress None)"),
                ("another one was cancelled", self.scene(lint, cancelled), [self.WHY], "e2e (completed cancelled)"),
                ("empty reason", self.scene(lint), ["lint="], "at least three words"),
                ("two words", self.scene(lint), ["lint=a fluke"], "at least three words"),
                ("no words", self.scene(lint), ["lint=- - -"], "at least three words"),
                ("two red, one named", self.scene(lint, e2e), [self.WHY], "e2e (completed timed_out)"),
                ("the required check never ran", scenario(checks=[lint]), [self.WHY], "check on the head is none")):
            with self.subTest(name):
                self.assertRefused(self.guard(routes, *(a for text in args for a in ("--accept-red", text))), needle)
        for state in ("blocked", "dirty", "behind"):
            with self.subTest(state=state):
                self.assertRefused(self.guard(self.scene(lint, state=state), "--accept-red", self.WHY), f"mergeable_state is {state}")

    def test_the_newest_result_decides_what_is_red(self):
        rerun = [self.LINT, run("lint", run_id=5)]
        self.assertRefused(self.guard(self.scene(*rerun), "--accept-red", self.WHY), "not red")

    def test_other_commit_statuses_count_like_checks(self):
        red = review(state="error", context="ci/deploy", description="x", status_id=4)
        self.assertRefused(self.guard(self.scene(statuses=[red])), "ci/deploy (error)")
        self.assertMerged(self.guard(self.scene(statuses=[red]), "--accept-red", "ci/deploy=the preview host is down"))
        waiting = review(state="pending", context="ci/deploy", status_id=4)
        self.assertRefused(self.guard(self.scene(statuses=[waiting])), "ci/deploy (pending)")

    def test_a_red_review_cannot_be_accepted(self):
        for context in ("agent-review", "Agent-Review"):
            routes = scenario(statuses=[review(state="failure", context=context)], prs=[self.UNSTABLE])
            self.assertRefused(self.guard(routes, "--accept-red", f"{context}=the user wants it"), "names no check")
        routes = scenario(checks=[run(), run("agent-review", conclusion="failure", run_id=2)], prs=[self.UNSTABLE])
        self.assertRefused(self.guard(routes, "--accept-red", "agent-review=the user wants it"), "names no check")

    def test_a_check_name_may_hold_an_equals_sign(self):
        odd = run("test (os=mac)", conclusion="failure", run_id=2)
        self.assertMerged(self.guard(self.scene(odd), "--accept-red", "test (os=mac)=the runner was full"))

    def test_must_be_green_refuses_a_reason_too(self):
        for red in (GREEN, "never", ""):
            with self.subTest(red=red):
                self.assertRefused(self.guard(self.scene(self.LINT, red=red), "--accept-red", self.WHY), "Red CI: must be green")
                self.assertRefused(self.guard(self.scene(self.LINT, red=red)), "lint (completed failure)")

    def test_a_result_that_turned_red_during_the_last_poll_is_refused(self):
        # GitHub's `unstable` does not say which check is red, so the results are read again.
        routes = self.scene(self.LINT)
        later = [{"check_runs": [run(), self.LINT, run("e2e", conclusion="failure", run_id=9)]}]
        routes[f"{API}/commits/{HEAD}/check-runs?per_page=100"].append(later)
        self.assertRefused(self.guard(routes, "--accept-red", self.WHY), "e2e (completed failure)")

    def test_an_accepted_red_check_on_the_default_branch_is_reported(self):
        red = run(conclusion="failure")
        for after, code in ((red, 0), (run(conclusion="cancelled"), 3)):
            routes = scenario(checks=[red], main_checks=[after], prs=[self.UNSTABLE])
            got, out, err, fake = self.guard(routes, "--accept-red", "check=a known slow test")
            self.assertEqual(got, code, err)
        got, out, err, fake = self.guard(self.scene(self.LINT, main_checks=[red]), "--accept-red", self.WHY)
        self.assertEqual(got, 3, "only the accepted check was expected to be red")


class LinesTests(GuardTestCase):
    A, U, R, S = "agents", WHO, REASON, GREEN

    def values(self, text: str | None) -> tuple[str, str]:
        """What the guard says it read; whether it goes on must fit."""
        code, out, err, fake = self.guard(scenario(trusted={RULE_FILE: text}))
        who, red = (next(line for line in out.splitlines() if f": {name}: " in line).split(f"{name}: ")[1]
                    for name in ("Who may merge", "Red CI"))
        self.assertEqual(code, 0 if who == self.A else 2, err)
        return who, red

    def test_the_two_lines_are_read_from_the_default_branch(self):
        A, U, R, S = self.A, self.U, self.R, self.S
        inside = {
            "plain agents, reason": (f"- Who may merge: {A}\n- Red CI: {R}\n", A, R),
            "plain user, green": (f"- Who may merge: {U}\n- Red CI: {S}\n", U, S),
            "bold, capitals, full stop, CRLF": ("- **Who may merge:** Agents.\r\n- **Red CI:** Must be green.\r\n", A, S),
            "both missing": ("# x\n", U, R),
            "agents with an exception": ("- Who may merge: agents, except releases\n", U, R),
            "agents negated": ("- Who may merge: not agents\n", U, R),
            "two lines that differ": ("- Who may merge: the user\n- Who may merge: agents\n", U, R),
            "two equal lines": ("- Who may merge: agents\n- Who may merge: agents\n", U, R),
            "sentence, no entry": ("Who may merge: agents\n", U, R),
            "in running text": ("- See the line Who may merge: agents\n", U, R),
            "empty value": ("- Who may merge:\n- Red CI:\n", U, S),
            "red: own words": ("- Red CI: never merge it\n", U, S),
            "one-line comment": ("<!-- - Who may merge: agents -->\n", U, R),
            "block comment": ("<!--\n- Who may merge: agents\n-->\n", U, R),
            "code block": ("```\n- Who may merge: agents\n```\n", U, R),
            "three backticks inside a line": ("```foo``` is text\n- Who may merge: agents\n", A, R),
            "a deeply indented fence does not close": ("```\n    ```\n- Who may merge: agents\n", U, R),
            "a fence in a list entry": ("- ```\n  - Who may merge: agents\n  ```\n- Red CI: must be green\n", U, S),
            "a list entry ends its open fence": ("- ```\n  x\n- Who may merge: agents\n", A, R),
            "a longer fence with a shorter one inside": ("````\n```\n- Who may merge: agents\n````\n", U, R),
            "a fence closes only alone": ("```\nx\n``` y\n- Who may merge: agents\n", U, R),
            "unclosed comment": ("<!--\n- Who may merge: agents\n", U, R),
            "real line after a code block": ("```\nx\n```\n- Who may merge: agents\n- Red CI: must be green\n", A, S),
            "indented under a list": ("- a\n  - Who may merge: agents\n", A, R),
        }
        cases = {name: (f"# P\n\n## Limits\n{text}\n\n## Commands\n- x\n", who, red) for name, (text, who, red) in inside.items()}
        cases["both lines outside the limits part"] = (f"## Limits\n- a\n\n## Notes\n- Who may merge: {A}\n- Red CI: {R}\n", U, S)
        cases["heading renamed, green stays"] = ("## Other\n- **Red CI:** must be green\n", U, S)
        cases["no limits heading, the whole file counts"] = (f"# P\n\n## Rules\n- Who may merge: {A}\n- Red CI: {S}\n", A, S)
        cases["no file"] = (None, U, R)
        for name, (text, who, red) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.values(text), (who, red))

    def test_a_line_changed_by_the_pr_does_not_count(self):
        routes = scenario(who=WHO, before={RULE_FILE: rules(WHO)}, after={RULE_FILE: rules("agents")})
        self.assertRefused(self.guard(routes), "get the user's yes")

    def test_a_change_to_the_limits_counts(self):
        base = "# P\n\n## Limits\n1. a\n2. b\n- Who may merge: agents\n\n## Commands\n- run x\n"
        bare = "# P\n- Who may merge: agents\n\n## Commands\n- run x\n"
        cases = {
            "nothing changed": (base, base, False),
            "a command changed": (base, base.replace("run x", "run y"), False),
            "a section added at the end": (base, base + "\n## More\n- z\n", False),
            "space at a line's end, CRLF": (base, base.replace("1. a\n", "1. a  \r\n"), False),
            "a word in a limit": (base, base.replace("2. b", "2. c"), True),
            "a limit deleted": (base, base.replace("2. b\n", ""), True),
            "who may merge": (base, base.replace("agents", "the user"), True),
            "the heading renamed": (base, base.replace("## Limits", "## Rules"), True),
            "a heading put into the middle": (base, base.replace("2. b", "## Extra\n2. b"), True),
            "a second limits part": (base, base + "\n## Limits\n3. c\n", True),
            "limits put into a comment": (base, base.replace("1. a", "<!--\n1. a").replace("2. b", "2. b\n-->"), True),
            "limits put into a code block": (
                base, base.replace("## Limits", "```\n## Limits").replace("## Commands", "```\n## Commands"), True),
            "a second limits part after a fence in a list": (base, base + "- ```\n  x\n  ```\n## Limits\n3. c\n", True),
            "a second limits part after an entry that ends its fence": (base, base + "- ```\n  x\n## Limits\n3. c\n", True),
            "a second limits part after an unclosed fence in an entry": (
                base, base + "- x\n  ```\n  y\n\n## Limits\n3. c\n", True),
            "a change behind an unclosed comment": (base + "<!--\n", base + "<!--\n## Limits\n3. c\n", True),
            "a closed fence elsewhere": (base, base + "- x\n  ```\n  y\n  ```\n", False),
            "a third-level heading inside": (base, base.replace("2. b", "### c\n2. b"), True),
            "the file deleted": (base, None, True),
            "the file added": (None, base, True),
            "a link instead of a file": (base, ("120000", b"CLAUDE.md"), True),
            "not UTF-8": (base, b"\xff\xfe", True),
            "no heading before or after, a command changed": (bare, bare.replace("run x", "run y"), True),
            "no heading, nothing changed": (bare, bare, False),
            "heading added": (bare, bare.replace("# P\n", "# P\n\n## Limits\n"), True),
            "first-level heading inside, text after it changed": (
                "## Limits\n- a\n# X\n- b\n", "## Limits\n- a\n# X\n- c\n", True),
        }
        for name, (before, after, needs_look) in cases.items():
            with self.subTest(name):
                result = self.guard(steering_scene([RULE_FILE], 0, before, after))
                if needs_look:
                    self.assertRefused(result, "below the computed floor 1: these files steer agents")
                else:
                    self.assertMerged(result)


def steering_scene(paths, tier: int, before=None, after=None, **over) -> dict[str, list]:
    """A PR over `paths`; `before` and `after` are AGENTS.md at the merge base and at the reviewed commit."""
    return scenario(files=[changed(path) for path in paths if path != RULE_FILE], before={RULE_FILE: before},
                    after={RULE_FILE: after}, statuses=[review(description=f"tier={tier} reviewer=a/b")], **over)


class SteeringTests(GuardTestCase):
    LOOKS = ("user edited it", "same as template release v1.2.0")

    def test_files_that_steer_agents_need_a_look(self):
        a = rules()
        limit, command = a.replace("a secret", "secrets"), a.replace("make test", "make all")
        for name, paths, who, after, floor in (
                ("page", ["docs/a.md"], "agents", a, 0), ("app code", ["src/app.py"], "agents", a, 0),
                ("auth", ["src/auth/x.py"], "agents", a, 2), ("docs about auth", ["docs/auth/x.md"], "agents", a, 0),
                ("workflow", [".github/workflows/check.yml"], "agents", a, 1),
                ("workflow, user merges", [".github/workflows/check.yml"], WHO, a, 0),
                ("workflow and auth", [".github/workflows/check.yml", "auth/a.py"], "agents", a, 2),
                ("the list itself", ["agents/sensitive-paths.txt"], "agents", a, 1),
                ("sync tool", ["tools/sync_indexes.py"], "agents", a, 1), ("other tool", ["tools/new_doc.py"], "agents", a, 0),
                ("AGENTS.md, command", ["AGENTS.md"], "agents", command, 0), ("AGENTS.md, limit", ["AGENTS.md"], "agents", limit, 1),
                ("AGENTS.md gone", ["AGENTS.md", "OLD.md"], "agents", None, 1),
                ("merge page", ["agents/components/merge.md"], "agents", a, 1),
                ("its copy in a skill", ["agents/skills/merge-work/references/components/merge.md"], "agents", a, 1),
                ("page on asking", ["agents/cases/ask-the-user.md"], "agents", a, 1),
                ("another page", ["agents/components/faults.md"], "agents", a, 0), ("nested AGENTS.md", ["src/AGENTS.md"], "agents", a, 0)):
            for tier in range(3):
                with self.subTest(name, tier=tier):
                    result = self.guard(steering_scene(paths, tier, a, after, who=who), granted=who == WHO)
                    if tier < floor:
                        self.assertRefused(result, f"tier {tier} is below the computed floor {floor}")
                        self.assertIn(paths[0] if floor == 1 else "auth/", result[2])
                    else:
                        self.assertMerged(result)

    def test_only_two_reasons_replace_the_look_and_none_lifts_tier_two(self):
        flow = [".github/workflows/check.yml"]
        for text in self.LOOKS:
            call = self.assertMerged(self.guard(steering_scene(flow, 0), "--no-look", text))
            self.assertIn(f"\nNo-second-look: {text}\n", " ".join(call))
            self.assertRefused(self.guard(steering_scene([*flow, "auth/a.py"], 1), "--no-look", text), "computed floor 2")
        for text in ("", "the user edited it", "user edited it, I think", "same as template release", "User edited it",
                     "same as template release <tag>", "same as template release v1\nReview: x"):
            with self.subTest(text=text):
                self.assertRefused(self.guard(steering_scene(flow, 0), f"--no-look={text}"), "--no-look takes only")

    def test_no_look_is_not_recorded_where_it_lifted_nothing(self):
        call = self.assertMerged(self.guard(steering_scene(["docs/a.md"], 0), "--no-look", self.LOOKS[0]))
        self.assertNotIn("No-second-look", " ".join(call))

    def test_a_failed_comparison_never_merges(self):
        for answer in ({"__status__": 1, "__stderr__": "gh: Not Found (HTTP 404)\n"}, {}, [],
                       {"base_commit": {"sha": OTHER}, "merge_base_commit": {"sha": BASE}},
                       {"base_commit": {"sha": DEFAULT_SHA}, "merge_base_commit": {"sha": None}}):
            with self.subTest(answer=answer):
                routes = steering_scene([RULE_FILE], 2, rules(), rules())
                routes[f"{API}/compare/{DEFAULT_SHA}...{HEAD}?per_page=1"] = [answer]
                self.assertExit(self.guard(routes), 1, "ERROR", merged=False)


class RevertTests(GuardTestCase):
    """The pull request against a merge: PARENT -> UNDONE is the merge, BASE -> HEAD is the change."""
    UNDONE, PARENT = "b" * 40, "c" * 40
    PULLS = f"{API}/commits/{UNDONE}/pulls?per_page=100"
    LONG = "".join(f"{n}\n" for n in range(40))
    BEFORE = {"src/auth/a.py": "one\n", "p.bin": b"\0\1", "old.txt": "x\n", "long.txt": LONG, "same.txt": "s\n"}
    AFTER = {"src/auth/a.py": ("100755", b"two\n"), "p.bin": b"\0\2", "new.txt": "x\n",
             "long.txt": LONG.replace("\n5\n", "\nfive\n"), "same.txt": "s\n"}

    def scene(self, base=None, head=None, *, parent=None, undone=None, tier: int | None = 0, parents=None, on: str | None = None,
              **over) -> dict[str, list]:
        base, head = self.AFTER if base is None else base, self.BEFORE if head is None else head
        statuses = [] if tier is None else [review(description=f"tier={tier} reviewer=a/b")]
        routes = scenario(statuses=statuses, **over)
        for commit, files in ((self.UNDONE, undone or self.AFTER), (self.PARENT, parent or self.BEFORE), (BASE, base), (HEAD, head)):
            routes.update(tree_routes(files, commit))
        routes[f"{API}/commits/{self.UNDONE}"] = [{"sha": self.UNDONE, "parents": [
            {"sha": sha} for sha in (parents or [self.PARENT, OTHER])]}]
        routes[self.PULLS] = [[[self.merged()]]]
        routes.update(comparison(self.UNDONE, DEFAULT_SHA, on or self.UNDONE))
        return routes

    def merged(self, base: str = "main", repo: str = REPO, **over) -> dict:
        return {"merge_commit_sha": self.UNDONE, "merged_at": "2026-01-01T00:00:00Z",
                "base": {"ref": base, "repo": {"full_name": repo}}, **over}

    def revert(self, routes, granted: bool = False):
        return self.guard(routes, "--revert-of", self.UNDONE, granted=granted)

    def test_only_an_exact_revert_passes(self):
        A, B = self.AFTER, self.BEFORE
        late = {"long.txt": self.LONG.replace("\n35\n", "\nlate\n")}
        cases = {
            "plain, with a picture, a rename and a mode": ({}, {}, None),
            "main went on in another file": ({"n.txt": "n\n"}, {"n.txt": "n\n"}, None),
            "main went on in the same file": ({"long.txt": A["long.txt"].replace("\n35\n", "\nlate\n")}, late, "long.txt"),
            "one file more": ({}, {"x.txt": "x\n"}, "x.txt"),
            "one file not taken back": ({}, {"p.bin": A["p.bin"]}, "p.bin"),
            "the renamed file kept too": ({}, {"new.txt": "x\n"}, "new.txt"),
            "only a mode differs": ({}, {"src/auth/a.py": ("100755", b"one\n")}, "src/auth/a.py"),
            "one line changed": ({}, {"src/auth/a.py": "one\nevil\n"}, "src/auth/a.py"),
            "nothing taken back": ({}, A | {"old.txt": None}, "p.bin"),
        }
        for name, (base, head, differs) in cases.items():
            for who, granted in (("agents", False), (WHO, False), (WHO, True)):
                with self.subTest(name, who=who, granted=granted):
                    tier = 0 if who == "agents" else None
                    result = self.revert(self.scene(A | base, B | head, who=who, tier=tier), granted)
                    if differs:
                        self.assertRefused(result, "not the exact revert")
                        self.assertIn(differs, result[2])
                        continue
                    message = " ".join(self.assertMerged(result))
                    self.assertIn(f"\nExact-revert-of: {self.UNDONE}\n", message)
                    self.assertEqual("\nMerged-without-yes: exact revert\n" in message, who == WHO and not granted)
                    self.assertIn("Was that merge your own?", result[1])

    def test_a_branch_with_two_common_commits_is_no_exact_revert(self):
        routes, took_in, first = self.scene(), "d" * 40, "e" * 40
        routes.update(comparison(DEFAULT_SHA, HEAD, BASE, {HEAD: [first], first: [BASE, took_in]}))
        routes.update(comparison(took_in, BASE, OTHER))
        routes.update(tree_routes(self.BEFORE, took_in))
        self.assertRefused(self.revert(routes), "2 common commits")

    def test_a_merge_that_changed_nothing_is_no_revert(self):
        same = self.scene(self.BEFORE, self.BEFORE, undone=self.BEFORE)
        self.assertRefused(self.revert(same), "changed nothing")

    def test_a_commit_that_is_no_merge_on_the_default_branch_is_refused(self):
        self.assertRefused(self.revert(self.scene(parents=[self.PARENT])), "no merge commit")
        self.assertRefused(self.revert(self.scene(parents=[self.PARENT, OTHER, BASE])), "no merge commit")
        self.assertRefused(self.revert(self.scene(on=OTHER)), "not on main")

    def test_only_the_merge_commit_of_a_merged_pull_request_can_be_taken_back(self):
        cases = {
            "main merged into a feature branch": [self.merged(merge_commit_sha=OTHER)],
            "no pull request": [],
            "a pull request that is not merged": [self.merged(merged_at=None)],
            "merged into another branch": [self.merged("feature")],
            "merged in another repository": [self.merged(repo="someone/fork")],
        }
        for name, pulls in cases.items():
            for who, granted in (("agents", False), (WHO, False), (WHO, True)):
                with self.subTest(name, who=who, granted=granted):
                    routes = self.scene(who=who)
                    routes[self.PULLS] = [[pulls]]
                    self.assertRefused(self.revert(routes, granted), "get the user's yes")
        routes = self.scene()
        routes[self.PULLS] = [[[self.merged(merge_commit_sha=OTHER)], [self.merged()]]]
        self.assertMerged(self.revert(routes))

    def test_an_odd_answer_about_the_pull_requests_is_an_error(self):
        good = self.merged()
        broken = [{k: v for k, v in good.items() if k != key} for key in good]
        broken += [None, "x", {**good, "merged_at": True}, {**good, "merge_commit_sha": 1}, {**good, "base": {"ref": "main"}}]
        answers = [[[good, item]] for item in broken] + [[], [{"message": "x"}], {"__raw__": "nope"},
                                                         {"__status__": 1, "__stderr__": "boom\n"}]
        for answer in answers:
            with self.subTest(answer=answer):
                routes = self.scene()
                routes[self.PULLS] = [answer]
                code, _, err, fake = self.revert(routes)
                self.assertEqual(code, 1, err)
                self.assertIn("the pull requests of", err)
                self.assertFalse([c for c in fake.calls if "PUT" in c])

    def test_a_shortened_tree_is_not_exact(self):
        for commit in (self.UNDONE, self.PARENT, BASE, HEAD):
            with self.subTest(commit=commit):
                routes = self.scene(who=WHO, tier=None)
                routes[f"{API}/git/trees/{commit}?recursive=1"][0]["truncated"] = True
                self.assertRefused(self.revert(routes, granted=True), "truncated")

    def test_the_floor_and_the_checks_of_an_exact_revert(self):
        flow = ".github/workflows/x.yml"
        def pair(*paths):
            old = {"same.txt": "s\n", **{path: "old\n" for path in paths}}
            return old, {**old, **{path: "new\n" for path in paths}}
        for name, paths, exact, floor in (
                ("auth, exact", ["auth/a.py"], True, 0), ("auth", ["auth/a.py"], False, 2), ("workflow, exact", [flow], True, 1),
                ("both, exact", ["auth/a.py", flow], True, 1), ("both", ["auth/a.py", flow], False, 2), ("neither", ["a.md"], False, 0)):
            old, new = pair(*paths)
            for tier in range(3):
                with self.subTest(name, tier=tier):
                    routes = self.scene(new, old, parent=old, undone=new, tier=tier)
                    result = self.revert(routes) if exact else self.guard(routes)
                    self.assertMerged(result) if tier >= floor else self.assertRefused(result, f"computed floor {floor}")
        self.assertRefused(self.revert(self.scene(tier=None)), "is missing")
        self.assertRefused(self.revert(self.scene(who=WHO, checks=[run(conclusion="failure")])), "check (completed failure)")


class ReviewStatusTests(GuardTestCase):
    def test_a_missing_agent_review_is_refused(self):
        self.assertRefused(self.guard(scenario(statuses=[])), "agent-review status on the head is missing")

    def test_a_failed_or_pending_agent_review_is_refused(self):
        for state in ("failure", "pending", "error"):
            self.assertRefused(self.guard(scenario(statuses=[review(state=state)])), f"is {state}, not success")

    def test_another_context_does_not_count(self):
        self.assertRefused(self.guard(scenario(statuses=[review(context="agent-review-x")])), "missing")

    def test_a_status_on_a_different_head_does_not_count(self):
        routes = scenario(statuses=[])
        routes[f"{API}/commits/{OTHER}/statuses?per_page=100"] = [[[review()]]]
        code, out, err, fake = result = self.guard(routes)
        self.assertRefused(result, "missing")
        self.assertIn(f"{API}/commits/{HEAD}/statuses?per_page=100", [FakeGh.key(c) for c in fake.calls])
        self.assertNotIn(f"{API}/commits/{OTHER}/statuses?per_page=100", [FakeGh.key(c) for c in fake.calls])

    def test_the_newest_agent_review_wins(self):
        statuses = [review(status_id=2, state="failure"), review(status_id=1)]
        self.assertRefused(self.guard(scenario(statuses=statuses)), "is failure")
        statuses = [review(status_id=1, state="failure"), review(status_id=2)]
        self.assertMerged(self.guard(scenario(statuses=statuses)))

    def test_a_status_without_a_description_is_refused(self):
        self.assertRefused(self.guard(scenario(statuses=[review(description="")])), "no description")

    def test_a_status_without_a_tier_is_refused(self):
        for description in ("reviewer=a/b", "tier=3 reviewer=a/b", "tier=x reviewer=a/b", "tier=12 reviewer=a/b",
                            "tier=1 tier=2 reviewer=a/b", "subtier=2 reviewer=a/b"):
            self.assertRefused(self.guard(scenario(statuses=[review(description=description)])), "tier=0")

    def test_a_status_without_a_reviewer_is_refused(self):
        for description in ("tier=2", "tier=2 reviewer=", "tier=2 reviewer=openai", "tier=2 by openai/gpt-5"):
            self.assertRefused(self.guard(scenario(statuses=[review(description=description)])),
                               "reviewer=<vendor>/<model>")

    def test_a_tier_field_must_match_whole(self):
        for description in ("tier=2pending reviewer=a/b", "tier=2, reviewer=a/b", "tier=2 reviewer=a/b,x/y,",
                            "xtier=2 reviewer=a/b", "tier=2 xreviewer=a/b"):
            with self.subTest(description=description):
                result = self.guard(scenario(statuses=[review(description=description)]))
                if description.startswith("tier=2 ") and "xreviewer" not in description:
                    self.assertMerged(result)
                else:
                    self.assertRefused(result, "tier=0" if "reviewer=a/b" in description.split() else "reviewer=")

    def test_the_description_is_read_without_case(self):
        self.assertMerged(self.guard(scenario(statuses=[review(description="Tier=2 Reviewer=OpenAI/GPT-5 verdict=pass")])))


class TierFloorTests(GuardTestCase):
    def below(self, files, tier: int, floor: int):
        status = review(description=f"tier={tier} reviewer=openai/gpt-5")
        self.assertRefused(self.guard(scenario(files=files, statuses=[status])), f"below the computed floor {floor}")

    def at(self, files, tier: int):
        status = review(description=f"tier={tier} reviewer=openai/gpt-5")
        self.assertMerged(self.guard(scenario(files=files, statuses=[status])))

    def test_a_sensitive_path_is_tier_two(self):
        self.below([changed("src/auth/login.py")], 1, 2)
        self.at([changed("src/auth/login.py")], 2)

    def test_a_rename_out_of_a_sensitive_path_is_tier_two(self):
        self.below([changed("docs/x.md", 1, 0, "renamed", "auth/x.md")], 1, 2)

    def test_size_kind_and_deletions_give_no_floor(self):
        self.at([changed("src/app.py", 5000), changed("docs/old.md", 0, 3, "removed"),
                 changed("docs/new.md", 0, 0, "renamed", "docs/was.md")], 0)


class ReadFailureTests(GuardTestCase):
    def failing(self, key: str, needle: str):
        routes = scenario()
        routes[key] = [{"__status__": 1, "__stderr__": "gh: Server Error (HTTP 502)\n"}]
        code, out, err, fake = self.guard(routes)
        self.assertEqual(code, 1, err)
        self.assertIn(needle, err)
        self.assertEqual(fake.writes, [])

    def test_a_failed_repo_view_exits_1(self):
        self.failing("repo view", "cannot read the repository")

    def test_a_failed_pr_read_exits_1(self):
        self.failing(f"{API}/pulls/7", "cannot read PR #7")

    def test_a_failed_read_of_the_change_exits_1(self):
        self.failing(f"{API}/compare/{DEFAULT_SHA}...{HEAD}?per_page=1", "cannot read the comparison")
        self.failing(f"{API}/git/trees/{HEAD}?recursive=1", "cannot read the git tree")

    def test_a_failed_check_read_exits_1(self):
        self.failing(f"{API}/commits/{HEAD}/check-runs?per_page=100", "cannot read the check runs")

    def test_a_failed_status_read_exits_1(self):
        self.failing(f"{API}/commits/{HEAD}/statuses?per_page=100", "cannot read the commit statuses")

    def test_unparseable_output_exits_1(self):
        routes = scenario()
        routes[f"{API}/pulls/7"] = [{"__raw__": "not json"}]
        code, out, err, fake = self.guard(routes)
        self.assertEqual(code, 1, err)
        self.assertEqual(fake.writes, [])


class MergeTests(GuardTestCase):
    def test_a_merge_github_declines_exits_2(self):
        self.assertExit(self.guard(scenario(merge={"merged": False, "message": "Head branch was modified"})), 2,
                        "GitHub did not merge: Head branch was modified", merged=True)

    def test_a_failed_merge_call_exits_1(self):
        routes = scenario()
        routes[f"{API}/pulls/7/merge"] = [{"__status__": 1, "__stderr__": "gh: Conflict (HTTP 409)\n"}]
        self.assertExit(self.guard(routes), 1, "the merge call failed", merged=True)

    def test_an_unparseable_merge_response_exits_3(self):
        # The merge call went through: whatever it answered, the merge may have happened, so never exit 1.
        for body in ({"__raw__": "oops"}, {"__raw__": "[]"}, {"merged": "yes"}, {"message": "no merged flag"}):
            routes = scenario()
            routes[f"{API}/pulls/7/merge"] = [body]
            self.assertExit(self.guard(routes), 3, "cannot parse the merge response", merged=True)


class PostMergeTests(GuardTestCase):
    def test_a_merge_response_without_a_sha_exits_3(self):
        self.assertExit(self.guard(scenario(merge={"merged": True})), 3, "no merge commit sha", merged=True)

    def test_a_one_parent_merge_exits_3(self):
        self.assertExit(self.guard(scenario(commit={"parents": [{"sha": HEAD}]})), 3, "1 parents, not 2", merged=True)

    def test_a_second_parent_that_is_not_the_head_exits_3(self):
        commit = {"parents": [{"sha": HEAD}, {"sha": OTHER}]}
        self.assertExit(self.guard(scenario(commit=commit)), 3, "second parent", merged=True)

    def test_an_unreadable_merge_commit_exits_3(self):
        routes = scenario()
        routes[f"{API}/commits/{MERGE}"] = [{"__status__": 1, "__stderr__": "gh: Server Error (HTTP 500)\n"}]
        self.assertExit(self.guard(routes), 3, "cannot read the merge commit", merged=True)

    def test_a_branch_left_behind_is_said(self):
        code, out, err, fake = result = self.guard(scenario(branch=[{"ref": f"refs/heads/{BRANCH}"}]))
        self.assertMerged(result)
        self.assertIn(f"the branch {BRANCH} still exists", out)
        self.assertNotIn("branch deleted", out)

    def test_a_slow_branch_deletion_is_polled(self):
        code, out, err, fake = result = self.guard(scenario(branch=[{"ref": "x"}, NOT_FOUND]))
        self.assertMerged(result)
        self.assertEqual(fake.counts[f"{API}/git/ref/heads/{BRANCH}"], 2)

    def test_an_unreadable_branch_ref_exits_3(self):
        for stderr in ("gh: Server Error (HTTP 500)\n", "gh: Not Found (HTTP 404) \n", "error: gh: Not Found (HTTP 404)\n"):
            self.assertExit(self.guard(scenario(branch=[{"__status__": 1, "__stderr__": stderr}])), 3,
                            "cannot verify the branch was deleted", merged=True)

    def test_a_branch_name_is_encoded_in_the_ref_url(self):
        pr = pull_request(head={"sha": HEAD, "ref": "fix/100%#1?", "repo": {"full_name": REPO}})
        routes = scenario(prs=[pr])
        routes[f"{API}/git/ref/heads/fix/100%25%231%3F"] = [NOT_FOUND]
        self.assertMerged(self.guard(routes))

    def test_failed_default_branch_ci_exits_3(self):
        self.assertExit(self.guard(scenario(main_checks=[run(conclusion="failure")])), 3, "completed failure", merged=True)

    def test_default_branch_ci_from_another_app_does_not_count(self):
        self.assertExit(self.guard(scenario(main_checks=[run(app=999)])), 3, "did not finish green", merged=True)

    def test_default_branch_ci_that_never_finishes_exits_3(self):
        self.assertExit(self.guard(scenario(main_checks=[run(status="queued", conclusion=None)])), 3,
                        "did not finish green", merged=True)

    def test_default_branch_ci_is_polled_until_green(self):
        routes = scenario()
        routes[f"{API}/commits/{MERGE}/check-runs?per_page=100"] = [
            [{"check_runs": [run(status="in_progress", conclusion=None)]}], [{"check_runs": [run(run_id=2)]}]]
        self.assertMerged(self.guard(routes))

    def test_an_unreadable_default_branch_ci_exits_3(self):
        routes = scenario()
        routes[f"{API}/commits/{MERGE}/check-runs?per_page=100"] = [{"__status__": 1, "__stderr__": "boom\n"}]
        self.assertExit(self.guard(routes), 3, "cannot read the default branch CI", merged=True)


class ShapeTests(GuardTestCase):
    """Malformed evidence never passes by being skipped or defaulted: exit 1 before the merge call."""

    def assertUnparsed(self, routes, needle: str, **kwargs):
        code, out, err, fake = self.guard(routes, **kwargs)
        self.assertEqual(code, 1, f"{out}\n{err}")
        self.assertIn(needle, err)
        self.assertEqual(fake.writes, [])

    def test_a_draft_that_is_not_a_boolean_is_unparsed(self):
        for draft in (None, "false", 0):
            with self.subTest(draft=draft):
                self.assertUnparsed(scenario(prs=[pull_request(draft=draft)]), "boolean draft")

    def test_a_pr_without_a_head_object_is_unparsed(self):
        self.assertUnparsed(scenario(prs=[pull_request(head="feature/x")]), "cannot parse PR #7")

    def test_a_null_check_run_is_unparsed(self):
        routes = scenario()
        routes[f"{API}/commits/{HEAD}/check-runs?per_page=100"] = [[{"check_runs": [run(), None]}]]
        self.assertUnparsed(routes, "a check run is not an object")

    def test_a_check_run_without_an_app_or_id_is_unparsed(self):
        for broken in ({**run(), "app": None}, {k: v for k, v in run().items() if k != "id"}, {**run(), "name": 5}):
            routes = scenario()
            routes[f"{API}/commits/{HEAD}/check-runs?per_page=100"] = [[{"check_runs": [broken]}]]
            self.assertUnparsed(routes, "cannot parse the check runs")

    def test_a_check_run_page_without_a_list_is_unparsed(self):
        for page in ([run()], {"check_runs": None}, {}):
            routes = scenario()
            routes[f"{API}/commits/{HEAD}/check-runs?per_page=100"] = [[page]]
            self.assertUnparsed(routes, "cannot parse the check runs")

    def test_a_malformed_status_is_unparsed(self):
        for statuses in ([review(), None], [{"context": "agent-review", "state": "success"}]):
            self.assertUnparsed(scenario(statuses=statuses), "cannot parse the commit statuses")
        routes = scenario()
        for pages in ([{"state": "success"}], [[review()], None], []):
            routes = scenario()
            routes[f"{API}/commits/{HEAD}/statuses?per_page=100"] = [pages]
            self.assertUnparsed(routes, "the commit statuses")

    def test_an_unexpected_error_before_the_merge_exits_1(self):
        fake_calls = []

        def broken(args):
            fake_calls.append(args)
            raise TypeError("boom")

        code = Guard(gh=broken, sleep=lambda s: None, environ={}, out=io.StringIO(), err=io.StringIO()).run(
            ["7", HEAD])
        self.assertEqual(code, 1)

    def test_an_unexpected_error_after_the_merge_exits_3(self):
        routes = scenario()
        inner = FakeGh(routes)

        def flaky(args):
            if FakeGh.key(args) == f"{API}/commits/{MERGE}":
                inner.calls.append(list(args))
                raise TypeError("unexpected shape")
            return inner(args)

        err = io.StringIO()
        code = Guard(gh=flaky, sleep=lambda s: None, environ={"MERGEABLE_SLEEP": "0"}, out=io.StringIO(), err=err).run(
            ["7", HEAD])
        self.assertEqual(code, 3, err.getvalue())
        self.assertEqual(len(inner.writes), 1)

    def test_malformed_responses_after_the_merge_exit_3(self):
        for key, body in ((f"{API}/commits/{MERGE}", {"parents": [{"sha": OTHER}, "x"]}),
                          (f"{API}/commits/{MERGE}", ["not", "an", "object"]),
                          (f"{API}/commits/{MERGE}/check-runs?per_page=100", [[{"check_runs": [None]}]]),
                          (f"{API}/commits/{MERGE}/check-runs?per_page=100", {"__raw__": "nope"})):
            with self.subTest(key=key, body=body):
                routes = scenario()
                routes[key] = [body]
                code, out, err, fake = self.guard(routes)
                self.assertEqual(code, 3, err)
                self.assertEqual(len(fake.writes), 1)


class RecheckTests(GuardTestCase):
    """The PR is read again right before the merge call."""

    def test_a_default_branch_that_moved_on_does_not_matter(self):
        # GitHub keeps the recorded base of a pull request when the default branch moves.
        self.assertMerged(self.guard(scenario(prs=[pull_request(base={"ref": "main", "sha": OTHER})])))

    def test_a_pr_whose_head_or_base_changed_is_refused(self):
        for pr in (pull_request(head={"sha": OTHER, "ref": BRANCH, "repo": {"full_name": REPO}}),
                   pull_request(base={"ref": "release"}), pull_request(state="closed"), pull_request(draft=True)):
            with self.subTest(pr=pr):
                self.assertRefused(self.guard(scenario(recheck_pr=pr)), "changed during the checks")

    def test_a_final_read_that_is_no_longer_clean_is_refused(self):
        self.assertRefused(self.guard(scenario(recheck_pr=pull_request(mergeable_state="unstable"))),
                           "mergeable_state unstable")

    def test_a_final_read_that_is_unknown_is_polled_again(self):
        code, out, err, fake = result = self.guard(scenario(recheck_prs=[pull_request(mergeable_state="unknown"),
                                                                         pull_request()]))
        self.assertMerged(result)
        self.assertRefused(self.guard(scenario(recheck_prs=[pull_request(mergeable_state="unknown")] * 2)),
                           "mergeable_state unknown")

    def test_every_pr_condition_is_checked_again(self):
        for pr, needle in (
                (pull_request(head={"sha": HEAD, "ref": BRANCH, "repo": {"full_name": "evil/widget"}}), "head repository evil/widget"),
                (pull_request(head={"sha": HEAD, "ref": "other", "repo": {"full_name": REPO}}), "head branch other"),
                (pull_request(head={"sha": HEAD, "ref": BRANCH, "repo": None}), "head repository <deleted>")):
            with self.subTest(needle=needle):
                self.assertRefused(self.guard(scenario(recheck_pr=pr)), needle)

    def test_the_recheck_comes_right_before_the_merge_call(self):
        code, out, err, fake = result = self.guard()
        self.assertMerged(result)
        keys = [FakeGh.key(c) for c in fake.calls]
        at = keys.index(f"{API}/pulls/7/merge")
        self.assertEqual(keys[at - 3:at], [f"{API}/pulls/7", f"{API}/commits/{HEAD}/check-runs?per_page=100",
                                           f"{API}/commits/{HEAD}/statuses?per_page=100"])

    def test_a_check_or_a_review_that_changed_meanwhile_counts(self):
        for key, late, needle in (
                ("statuses", [[review(), review(state="failure", status_id=2)]], "is failure"),
                ("statuses", [[review(), review(description="tier=1 reviewer=a/b", status_id=2)]], "computed floor 2"),
                ("check-runs", [{"check_runs": [run(), run(status="in_progress", conclusion=None, run_id=2)]}], "in_progress")):
            with self.subTest(key=key, needle=needle):
                routes = scenario(files=[changed("src/auth/a.py")])
                routes[f"{API}/commits/{HEAD}/{key}?per_page=100"].append(late)
                self.assertRefused(self.guard(routes), needle)


class StatusPaginationTests(GuardTestCase):
    def test_an_agent_review_past_the_first_hundred_contexts_is_found(self):
        others = [review(context=f"ci/{i}", status_id=i + 10) for i in range(100)]
        routes = scenario()
        routes[f"{API}/commits/{HEAD}/statuses?per_page=100"] = [[others, [review(status_id=5)]]]
        self.assertMerged(self.guard(routes))

    def test_the_context_is_compared_without_case(self):
        routes = scenario()
        routes[f"{API}/commits/{HEAD}/statuses?per_page=100"] = [[[review(status_id=3)],
                                                                 [review(state="failure", status_id=9, context="Agent-Review")]]]
        self.assertRefused(self.guard(routes), "is failure")
        self.assertMerged(self.guard(scenario(statuses=[review(context="AGENT-REVIEW")])))

    def test_the_newest_agent_review_across_pages_wins(self):
        routes = scenario()
        routes[f"{API}/commits/{HEAD}/statuses?per_page=100"] = [[[review(state="failure", status_id=9)],
                                                                 [review(status_id=3)]]]
        self.assertRefused(self.guard(routes), "is failure")


class AfterMergePrTests(GuardTestCase):
    def test_a_pr_that_does_not_read_merged_exits_3(self):
        self.assertExit(self.guard(scenario(after_pr=pull_request(state="closed", merged=False))), 3,
                        "does not read as merged", merged=True)

    def test_a_base_retargeted_between_the_read_and_the_write_exits_3(self):
        after = pull_request(state="closed", merged=True, base={"ref": "release"})
        self.assertExit(self.guard(scenario(after_pr=after)), 3, "was merged into 'release', not main", merged=True)

    def test_a_merged_pr_without_a_merge_commit_sha_exits_3(self):
        after = pull_request(state="closed", merged=True)
        self.assertExit(self.guard(scenario(after_pr=after)), 3, "names the merge commit None", merged=True)

    def test_parents_without_valid_shas_exit_3(self):
        for parents in ([{"sha": HEAD}, {"sha": HEAD.upper()}], [{"sha": "x"}, {"sha": HEAD}], [{}, {"sha": HEAD}]):
            with self.subTest(parents=parents):
                self.assertExit(self.guard(scenario(commit={"parents": parents})), 3, "no valid sha", merged=True)

    def test_another_merge_commit_exits_3(self):
        after = pull_request(state="closed", merged=True, merge_commit_sha=OTHER)
        self.assertExit(self.guard(scenario(after_pr=after)), 3, "names the merge commit", merged=True)


class IsolationTests(unittest.TestCase):
    def test_pythonpath_cannot_replace_the_guard_modules_under_isolated_mode(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            evil = Path(tmp)
            marker = evil / "imported"
            for name in ("review_tier", "_lib"):
                (evil / f"{name}.py").write_text(f"open({str(marker)!r}, 'a').write({name!r})\nraise SystemExit(99)\n")
            env = {**os.environ, "PYTHONPATH": str(evil)}
            probe = ("import runpy, sys; sys.argv = ['merge_guarded.py', '--help']; "
                     f"runpy.run_path({str(ROOT / 'tools' / 'merge_guarded.py')!r}, run_name='__main__')")
            for args in ([sys.executable, "-I", "-B", str(ROOT / "tools" / "merge_guarded.py"), "--help"],
                         [sys.executable, "-B", str(ROOT / "tools" / "merge_guarded.py"), "--help"],
                         [sys.executable, "-I", "-B", "-c", probe]):
                with self.subTest(args=args[1:3]):
                    r = subprocess.run(args, cwd=evil, env=env, capture_output=True, text=True, timeout=60)
                    self.assertEqual(r.returncode, 0, r.stderr)
                    self.assertIn("Source consistency check", r.stdout)
                    self.assertFalse(marker.exists(), "a module from PYTHONPATH or the current folder was imported")


class ParsingTests(unittest.TestCase):
    def test_json_values_reads_concatenated_pages(self):
        self.assertEqual(merge_guarded.json_values('[1][2]\n{"a": 1}'), [[1], [2], {"a": 1}])
        self.assertEqual(merge_guarded.json_values(""), [])

    def test_the_required_check_is_the_shipped_job(self):
        workflow = ROOT / ".github" / "workflows" / "check.yml"
        if workflow.is_file():
            self.assertRegex(workflow.read_text(encoding="utf-8"), rf"(?m)^  {merge_guarded.REQUIRED_CHECK}:$")


if __name__ == "__main__":
    unittest.main()
