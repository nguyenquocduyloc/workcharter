#!/usr/bin/env python3
"""Merge a pull request only when every condition a script can check holds; otherwise say why and merge nothing.

Usage, from a clean checkout of the default branch's head, never from the branch of the pull request:
  python3 -I -B tools/merge_guarded.py <number> <full commit id> [options]
The commit is the one that was reviewed. Options, in any order:
  --owner-granted               the user said yes to this merge. The script cannot check that.
  --accept-red "<check>=<reason>"  merge although this check is red; at least three words of reason. Repeatable.
  --no-look "<reason>"          no second agent looked at the files that steer agents. Only two reasons count:
                                "user edited it" and "same as template release <tag>".
  --revert-of <merge commit>    this pull request takes back exactly that merge, and nothing else.

Running it gives nobody a permission. It reads two lines under "## Limits" in `AGENTS.md` on the default branch:
  Who may merge: "agents" needs a passed `agent-review` status. "the user", a missing or an unreadable line needs
    --owner-granted, except for an exact revert; a missing status is then said, not refused.
  Red CI: "may be merged with a reason", or no such line, allows --accept-red. Anything else refuses a red check.

Source consistency check: the script compares its own file, `review_tier.py` and `_lib.py` with the default branch
and refuses if they differ. That finds a run from the wrong checkout, but it runs after the import: the protection is
the clean checkout and `-I`, which keeps PYTHONPATH and the current folder out. `-B` writes no bytecode.

It refuses (exit 2) unless all of this holds:
  - The pull request is open, no draft, aims at the default branch, and its head is a branch of this repository (never
    a fork) on exactly the named commit.
  - Every check and every other commit status has ended, and each red one is named with --accept-red. The check
    `check` from GitHub Actions has run.
  - A present `agent-review` status on that commit is a success, its description names the tier and the reviewer and
    does not say `verdict=blocking`, and its tier is not below the floor from the path list on the default branch
    (`review_tier.py` explains the list). The changed files come from the named commit itself, not from GitHub's list
    for the branch. A repository too big for one listing gives floor 2. Where agents merge, files that steer agents
    give floor 1, and `AGENTS.md` only when its limits changed.
  - GitHub calls the pull request `clean`, or `unstable` when red checks were accepted.
  - With --revert-of: the commit is the merge commit of a pull request merged into the default branch, and this pull
    request undoes every path, mode and content of it. Such a revert has no floor 2.
Right before the merge it reads the pull request, the checks and the statuses again. The merge commit is pinned to the
named commit, and its message records the review, both lines and every option that let something pass.

Exit codes: 0 merged and checked. 1 a call failed; read the pull request before you try again, it may have merged.
2 refused, nothing merged. 3 merged, or perhaps merged, but a check afterwards failed: do not repeat it, read the pull
request and the default branch.

Polling, from the environment: MERGEABLE_POLLS (12), MERGEABLE_SLEEP (10), MAIN_CI_POLLS (60), MAIN_CI_SLEEP (10),
BRANCH_DELETE_POLLS (10), BRANCH_DELETE_SLEEP (3); sleeps are in seconds. Needs `gh`, logged in, and a clone of the
repository. Its one write is the merge call.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from urllib.parse import quote

# Under `python3 -I` the script's folder is not on sys.path: put it first, from this file, so the guard imports its
# own review_tier.py and _lib.py and nothing that PYTHONPATH or the current directory offers.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lib import PROJECT_LINES, limits_changed, project_lines  # noqa: E402
from review_tier import DEFAULT_SENSITIVE, compute_floor, parse_list, shown  # noqa: E402

# The required check. It is the job id in `.github/workflows/check.yml` and the first status context in
# `.github/rulesets/protect-default-branch.json`; rename all three together.
REQUIRED_CHECK = "check"
# The branch `.github/workflows/check.yml` runs push CI on. Elsewhere the guard cannot see `check` after the merge.
CI_PUSH_BRANCH = "main"
GITHUB_ACTIONS_APP_ID = 15368  # the GitHub Actions app on github.com, which runs `check`
REVIEW_CONTEXT = "agent-review"
ROOT_RULES = "AGENTS.md"
WHO, RED_CI = PROJECT_LINES  # the names of the two lines
AGENTS_MERGE, RED_WITH_REASON = "agents", "may be merged with a reason"
# The guard's source: the source consistency check compares these files with the default branch's head.
SELF_FILES = ("tools/merge_guarded.py", "tools/review_tier.py", "tools/_lib.py")
REGULAR_MODES = ("100644", "100755")
GREEN = ("success", "neutral", "skipped")
RED = ("failure", "timed_out")  # ended with a result; cancelled, stale and action_required have none to accept
NOT_FOUND = "gh: Not Found (HTTP 404)"
GH_TIMEOUT = 120
SHA = re.compile(r"[0-9a-f]{40}")
POLLS = {
    "MERGEABLE_POLLS": 12, "MERGEABLE_SLEEP": 10, "MAIN_CI_POLLS": 60, "MAIN_CI_SLEEP": 10,
    "BRANCH_DELETE_POLLS": 10, "BRANCH_DELETE_SLEEP": 3,
}
NO_LOOK = re.compile(r"user edited it|same as template release [A-Za-z0-9][A-Za-z0-9._/+-]*")
USAGE = ("usage: merge_guarded.py <number> <full commit id> [--owner-granted] [--accept-red \"<check>=<reason>\"] "
         "[--no-look \"user edited it\" | --no-look \"same as template release <tag>\"] [--revert-of <merge commit>]")


@dataclass(frozen=True)
class GhResult:
    returncode: int
    stdout: str
    stderr: str


def run_gh(args: list[str]) -> GhResult:
    """The one place the guard runs `gh`. Tests pass a fake in its place."""
    try:
        proc = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=GH_TIMEOUT)
    except FileNotFoundError:
        return GhResult(127, "", "gh is not installed")
    except (OSError, subprocess.SubprocessError) as exc:
        return GhResult(1, "", f"cannot run gh: {exc}")
    return GhResult(proc.returncode, proc.stdout, proc.stderr)


class Stop(Exception):
    """Ends the run with an exit code and one line for stderr."""

    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class TooBig(Stop):
    """GitHub left something out of a list."""

    def __init__(self, message: str):
        super().__init__(2, f"REFUSE: {message}")


def refuse(message: str) -> Stop:
    return Stop(2, f"REFUSE: {message}")


def fail(message: str) -> Stop:
    return Stop(1, f"ERROR: {message}")


def after_merge(message: str) -> Stop:
    return Stop(3, f"ERROR: {message}")


# ------------------------------------------------------------------- parsing
def json_values(text: str) -> list:
    """Every JSON value in `text`: `gh api --paginate` prints one value per page, back to back."""
    decoder = json.JSONDecoder()
    values, index = [], 0
    while True:
        while index < len(text) and text[index] in " \t\r\n":
            index += 1
        if index == len(text):
            return values
        value, index = decoder.raw_decode(text, index)
        values.append(value)


def one_line(text: str) -> str:
    """Untrusted text on one line without control characters, so it cannot add a line to the merge message."""
    return " ".join("".join(c if c.isprintable() else " " for c in text).split())


class _Parser(argparse.ArgumentParser):
    def error(self, message: str):
        raise refuse(f"{message}\n{USAGE}")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = _Parser(add_help=False, allow_abbrev=False)
    parser.add_argument("number")
    parser.add_argument("commit")
    parser.add_argument("--owner-granted", action="store_true")
    parser.add_argument("--accept-red", action="append", default=[])
    parser.add_argument("--no-look")
    parser.add_argument("--revert-of")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[0-9]+", args.number):
        raise refuse(USAGE)
    if not SHA.fullmatch(args.commit):
        raise refuse("the reviewed commit must be a full 40-character lowercase id")
    if args.revert_of is not None and not SHA.fullmatch(args.revert_of):
        raise refuse("--revert-of needs the full 40-character lowercase id of the merge commit")
    if args.no_look is not None and not NO_LOOK.fullmatch(args.no_look):
        raise refuse('--no-look takes only "user edited it" or "same as template release <tag>"')
    return args


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def review_tier_of(description: str) -> int:
    """The tier an `agent-review` description names. ValueError when it names none, several, or no reviewer.
    Each field is a whole whitespace-separated word: `tier=2pending` names no tier."""
    words = description.lower().split()
    tiers = [word[len("tier="):] for word in words if word.startswith("tier=")]
    if len(tiers) != 1 or tiers[0] not in ("0", "1", "2"):
        raise ValueError("the agent-review description does not name exactly one tier=0, tier=1 or tier=2")
    if not any(re.fullmatch(r"reviewer=[^\s/]+/\S+", word) for word in words):
        raise ValueError("the agent-review description does not name reviewer=<vendor>/<model>")
    return int(tiers[0])


def check_run_problem(run) -> str | None:
    if not isinstance(run, dict):
        return "a check run is not an object"
    app = run.get("app")
    if not (isinstance(run.get("name"), str) and isinstance(run.get("status"), str) and _is_int(run.get("id"))
            and (run.get("conclusion") is None or isinstance(run.get("conclusion"), str))
            and isinstance(app, dict) and _is_int(app.get("id"))):
        return f"a check run lacks a name, status, conclusion, id or app id: {str(run)[:200]}"
    return None


def check_runs_from_pages(pages: list) -> list[dict]:
    """The check runs of `commits/<sha>/check-runs` pages. ValueError for any malformed page or run."""
    runs = []
    for page in pages:
        if not isinstance(page, dict) or not isinstance(page.get("check_runs"), list):
            raise ValueError("a check-run page is not an object with a check_runs list")
        for run in page["check_runs"]:
            problem = check_run_problem(run)
            if problem:
                raise ValueError(problem)
            runs.append(run)
    return runs


def _latest(runs: list[dict]) -> dict | None:
    return max(runs, key=lambda run: run["id"]) if runs else None


def _required_run(runs: list[dict]) -> dict | None:
    return _latest([r for r in runs if r["name"] == REQUIRED_CHECK and r["app"]["id"] == GITHUB_ACTIONS_APP_ID])


def required_check_is_red(runs: list[dict]) -> bool:
    run = _required_run(runs)
    return run is not None and run["status"] == "completed" and run["conclusion"] in RED


def required_check_state(runs: list[dict]) -> str:
    """`<status> <conclusion>` of the latest `check` run from GitHub Actions, or `none`."""
    run = _required_run(runs)
    return "none" if run is None else f"{run['status']} {run['conclusion']}"


def check_results(runs: list[dict], statuses: list[dict]) -> tuple[set[str], dict[str, str], list[str]]:
    """The newest result of every check (per name and app) and of every commit status except `agent-review`, as
    (all names, the red ones with their result, those without a result)."""
    newest: dict[tuple, dict] = {}
    for item in sorted(runs + statuses, key=lambda item: item["id"]):
        key = ("check", item["name"], item["app"]["id"]) if "app" in item else ("status", item["context"].lower())
        newest[key] = item
    names, red, open_ = set(), {}, []
    for key, item in sorted(newest.items(), key=lambda pair: tuple(map(str, pair[0]))):
        if key == ("status", REVIEW_CONTEXT):
            continue
        if key[0] == "check":
            name, result = item["name"], f"{item['status']} {item['conclusion']}"
            done = item["status"] == "completed"
            is_green, is_red = done and item["conclusion"] in GREEN, done and item["conclusion"] in RED
        else:
            name, result = item["context"], item["state"]
            is_green, is_red = result == "success", result in ("failure", "error")
        names.add(name)
        if is_red:
            red[name] = result
        elif not is_green:
            open_.append(f"{one_line(name)} ({one_line(result)})")
    return names, red, open_


def accepted_checks(wanted: list[str], names: set[str], red: dict[str, str]) -> dict[str, str]:
    """{check: reason} from the --accept-red values. ValueError for anything that is not a red check with a reason."""
    accepted = {}
    for text in wanted:
        # A name may hold "=", so look for the known names instead of splitting; the longest one is meant.
        name = max((n for n in names if text.startswith(n + "=")), key=len, default=None)
        if name is None or name.lower() == REVIEW_CONTEXT:
            raise ValueError(f"--accept-red {one_line(text)!r} names no check of this commit; "
                             f"write \"<check>=<reason>\". Red: {', '.join(map(one_line, red)) or 'none'}")
        if name not in red:
            raise ValueError(f"--accept-red names {one_line(name)!r}, which is not red")
        reason = one_line(text[len(name) + 1:])
        if sum(any(c.isalnum() for c in word) for word in reason.split()) < 3:
            raise ValueError(f"--accept-red for {one_line(name)!r} needs a reason of at least three words")
        accepted[name] = reason
    return accepted


def tree_step(before: dict, after: dict) -> dict:
    """{path: (what stood there, what stands there now)} between two trees {path: (mode, blob)}."""
    return {path: (before.get(path), after.get(path)) for path in before.keys() | after.keys()
            if before.get(path) != after.get(path)}


def pr_problem(pr) -> str | None:
    """Why a pull request object is malformed, or None."""
    if not isinstance(pr, dict):
        return "the PR is not an object"
    base, head = pr.get("base"), pr.get("head")
    if not (isinstance(pr.get("state"), str) and isinstance(pr.get("draft"), bool) and isinstance(pr.get("title"), str)
            and (pr.get("mergeable_state") is None or isinstance(pr.get("mergeable_state"), str))
            and isinstance(base, dict) and isinstance(base.get("ref"), str)
            and isinstance(head, dict) and isinstance(head.get("sha"), str) and isinstance(head.get("ref"), str)
            and (head.get("label") is None or isinstance(head.get("label"), str))
            and (head.get("repo") is None
                 or (isinstance(head.get("repo"), dict) and isinstance(head["repo"].get("full_name"), str)))):
        return ("the PR lacks a state, boolean draft, title, base ref, head sha, head ref or "
                "head repository")
    return None


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def loaded_self_files() -> dict[str, Path]:
    """The files this process runs the guard from: this module and the two it imports."""
    return {
        "tools/merge_guarded.py": Path(__file__).resolve(),
        "tools/review_tier.py": Path(sys.modules["review_tier"].__file__).resolve(),
        "tools/_lib.py": Path(sys.modules["_lib"].__file__).resolve(),
    }


# -------------------------------------------------------------------- guard
class Guard:
    def __init__(self, gh: Callable[[list[str]], GhResult] = run_gh, sleep: Callable[[float], None] = time.sleep,
                 environ: dict | None = None, out=None, err=None):
        self.gh_runner = gh
        self.sleep = sleep
        self.environ = os.environ if environ is None else environ
        self.out = out or sys.stdout
        self.err = err or sys.stderr
        self.written = False  # the merge call went through: from here on every failure exits 3
        self.trees: dict[tuple[str, bool], dict] = {}
        self.common: dict[tuple[str, str], list[str]] = {}

    def say(self, line: str) -> None:
        print(line, file=self.out)

    def gh(self, *args: str) -> GhResult:
        return self.gh_runner(list(args))

    def read_json(self, what: str, *args: str):
        res = self.gh(*args)
        if res.returncode != 0:
            raise fail(f"cannot read {what}: {_last_line(res.stderr)}")
        try:
            values = json_values(res.stdout)
        except ValueError as exc:
            raise fail(f"cannot parse {what}: {exc}") from exc
        if "--paginate" in args:
            return values
        if len(values) != 1:
            raise fail(f"cannot parse {what}: expected one JSON value")
        return values[0]

    def poll_settings(self) -> dict[str, float]:
        settings = {}
        for name, default in POLLS.items():
            raw = self.environ.get(name, str(default))
            if name.endswith("_POLLS"):
                if not re.fullmatch(r"[1-9][0-9]*", raw):
                    raise refuse(f"{name} must be a positive integer")
                settings[name] = int(raw)
            else:
                if not re.fullmatch(r"[0-9]+(\.[0-9]+)?", raw):
                    raise refuse(f"{name} must be a number of seconds")
                settings[name] = float(raw)
        return settings

    # -- the run
    def run(self, argv: list[str]) -> int:
        try:
            self._run(argv)
        except Stop as stop:
            code = 3 if self.written and stop.code == 1 else stop.code
            print(stop.message, file=self.err)
            return code
        except Exception as exc:  # an unexpected response shape: never a traceback, never a silent pass
            print(f"ERROR: unexpected {type(exc).__name__}: {exc}", file=self.err)
            return 3 if self.written else 1
        return 0

    def _run(self, argv: list[str]) -> None:
        if argv in (["-h"], ["--help"]):
            self.say(__doc__.strip())
            return
        args = parse_args(argv)
        number, head = args.number, args.commit
        knobs = self.poll_settings()

        # The repository and its default branch, from the local clone's GitHub remote, never from the PR.
        repo_info = self.read_json("the repository", "repo", "view", "--json", "nameWithOwner,defaultBranchRef")
        repo = _obj(repo_info).get("nameWithOwner")
        default = _obj(_obj(repo_info).get("defaultBranchRef")).get("name")
        if not isinstance(repo, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
            raise fail(f"cannot read the repository name from gh repo view: {repo!r}")
        if not isinstance(default, str) or not default or any(c in default for c in "\r\n"):
            raise fail(f"cannot read the default branch from gh repo view: {default!r}")
        api = f"repos/{repo}"
        # Source consistency check: the files this process imported must be the default branch's. It runs after the
        # import, so it detects a run from the wrong checkout; the fresh checkout and `-I` give the isolation.
        ref = self.read_json(f"the default branch {default}", "api", f"{api}/git/ref/heads/{quote(default, safe='/')}")
        default_sha = _obj(_obj(ref).get("object")).get("sha")
        if not isinstance(default_sha, str) or not SHA.fullmatch(default_sha):
            raise fail(f"cannot resolve the default branch {default} to a commit")
        for rel, local in loaded_self_files().items():
            trusted = self.read_file(api, rel, default_sha)
            if trusted is None:
                raise refuse(f"{rel} is not on the default branch {default_sha[:7]}; run the guard from a clean "
                             "checkout of the default branch's head")
            try:
                mine = local.read_bytes()
            except OSError as exc:
                raise fail(f"cannot read {local}: {exc}") from exc
            if mine != trusted:
                raise refuse(f"{local} differs from {rel} on the default branch {default_sha[:7]}; run the guard "
                             "from a clean checkout of the default branch's head, not the item branch")
        self.say(f"guard source: consistent with the default branch {default_sha[:7]}")

        # 1. The PR. Refuse a closed or draft PR at once; poll only mergeable_state, which GitHub computes lazily.
        pr, mergeable = {}, "null"
        for attempt in range(1, knobs["MERGEABLE_POLLS"] + 1):
            pr = self.read_json(f"PR #{number}", "api", f"{api}/pulls/{number}")
            problem = pr_problem(pr)
            if problem:
                raise fail(f"cannot parse PR #{number}: {problem}")
            if pr["state"] != "open":
                raise refuse("the PR is not open")
            if pr["draft"]:
                raise refuse("the PR is a draft")
            mergeable = pr["mergeable_state"] or "null"
            if mergeable not in ("unknown", "null"):
                break
            if attempt < knobs["MERGEABLE_POLLS"]:
                self.sleep(knobs["MERGEABLE_SLEEP"])
        base, head_ref = pr["base"]["ref"], pr["head"]["ref"]
        head_repo = (pr["head"]["repo"] or {}).get("full_name") or ""
        self.say(f"#{number} state={pr['state']} draft=false base={base} head={pr['head']['sha'][:7]} mergeable_state={mergeable}")
        if head_repo.lower() != repo.lower():
            raise refuse(f"the head is {head_repo or '<deleted>'}, not a branch of {repo}; "
                         "an agent merge only covers this repository's own branches")
        if base != default:
            raise refuse(f"the base is {base}, not the default branch {default}")
        if pr["head"]["sha"] != head:
            raise refuse(f"the head is {pr['head']['sha']}, not the reviewed {head}")
        if not head_ref:
            raise refuse("the PR head has no branch name")

        # 2. The two lines, from the default branch's head commit, not from the PR or this checkout.
        rules = self.read_file_text(api, ROOT_RULES, default_sha)
        lines, notes = project_lines(rules or "")
        agents_merge = lines[WHO] == AGENTS_MERGE
        for name, value in lines.items():
            self.say(f"{ROOT_RULES} on {default}: {name}: {value}")
        for note in notes:
            self.say(f"note: {one_line(note)}")
        if args.accept_red and lines[RED_CI] != RED_WITH_REASON:
            raise refuse(f'the line "{RED_CI}: {lines[RED_CI]}" in {ROOT_RULES} does not allow --accept-red')
        if agents_merge and args.owner_granted:
            self.say("--owner-granted changes nothing here: agents merge, and the review decides")
        if not agents_merge:
            if args.owner_granted:
                self.say("--owner-granted: the script cannot check that the user said yes")
            elif not args.revert_of:
                raise refuse(f'the line "{WHO}" in {ROOT_RULES} says {lines[WHO]}: get the user\'s yes to this merge, '
                             "then pass --owner-granted")

        # 3. The changed files, and what the path list on the default branch asks for them.
        paths, complete = self.changed_paths(api, default_sha, head)
        if args.revert_of:
            self.exact_revert(api, repo, args.revert_of, default, default_sha, head)
        floor, why, no_look = self.floor(api, paths, complete, agents_merge, args, default_sha, head)

        # 4. Checks and the review, on exactly this commit.
        accepted, description = self.evidence(api, head, args.accept_red, lines, floor, why)

        # 5. GitHub's own word. `unstable` means "can be merged, but a check is not green"; a required check blocks.
        allowed = ("clean", "unstable") if accepted else ("clean",)
        if mergeable not in allowed:
            raise refuse(f"mergeable_state is {mergeable}, not clean")

        # Right before the write: the PR, polled to its final state, then the checks and the review as they stand now.
        self.recheck_pr(api, number, repo, default, head, head_ref, allowed, knobs)
        accepted, description = self.evidence(api, head, args.accept_red, lines, floor, why)

        # 6. Merge, pinned to the head. The message records what let it pass, for `git log --grep`.
        label = pr["head"].get("label") or f"{repo.split('/', 1)[0]}:{head_ref}"
        trailer = [f"Review: {description or 'none, no agent-review status'}"]
        trailer += [f"Red-check-accepted: {one_line(name)}: {reason}" for name, reason in accepted.items()]
        if no_look:
            trailer.append(f"No-second-look: {no_look}")
        if args.revert_of:
            trailer.append(f"Exact-revert-of: {args.revert_of}")
            if not agents_merge and not args.owner_granted:
                trailer.append("Merged-without-yes: exact revert")
        trailer.append("Merged-under: " + "; ".join(f"{name}: {value}" for name, value in lines.items()))
        message = one_line(pr["title"]) + "\n\n" + "\n".join(trailer)
        res = self.gh("api", "-X", "PUT", f"{api}/pulls/{number}/merge", "-f", "merge_method=merge",
                      "-f", f"sha={head}", "-f", f"commit_title=Merge pull request #{number} from {one_line(label.replace(':', '/', 1))}",
                      "-f", f"commit_message={message}")
        if res.returncode != 0:
            raise fail(f"the merge call failed: {_last_line(res.stderr)}; read the PR before retrying")
        self.written = True
        try:
            values = json_values(res.stdout)
        except ValueError:
            values = []
        merge = values[0] if len(values) == 1 else None
        if not isinstance(merge, dict) or not isinstance(merge.get("merged"), bool):
            raise after_merge("cannot parse the merge response; read the PR before doing anything else")
        if merge["merged"] is not True:
            raise refuse(f"GitHub did not merge: {merge.get('message') or 'no message'}")
        merge_sha = merge.get("sha")
        if not isinstance(merge_sha, str) or not SHA.fullmatch(merge_sha):
            raise after_merge("the merge response has no merge commit sha")
        self.say(f"merged as {merge_sha}")
        seen = self.verify(api, number, default, head, head_ref, merge_sha, REQUIRED_CHECK in accepted, knobs)
        self.say(f"DONE: #{number} merged as {merge_sha}, {', '.join(seen)}")

    def changed_paths(self, api: str, default_sha: str, head: str) -> tuple[set[str], bool]:
        """(every path the reviewed commit changes, old names included; whether that is all of them).
        Read from the trees of two fixed commits: GitHub's own file list belongs to whatever the branch holds at that
        moment, and somebody could push there and back in between."""
        try:
            new = self.whole_tree(api, head)
            paths = {path for base in self.common_commits(api, default_sha, head)
                     for path in tree_step(self.whole_tree(api, base), new)}
        except TooBig as stop:
            self.say(f"changed files: unknown, {stop.message.removeprefix('REFUSE: ')}")
            return set(), False
        self.say(f"changed files: {len(paths)}")
        return paths, True

    def floor(self, api: str, paths: set[str], complete: bool, agents_merge: bool, args: argparse.Namespace,
              default_sha: str, head: str) -> tuple[int, str, str | None]:
        """(lowest tier the review may name, why, the --no-look reason if it lifted something)."""
        for list_name in DEFAULT_SENSITIVE:
            text = self.read_file_text(api, list_name, default_sha)
            if text is not None:
                break
        else:
            raise refuse(f"no sensitive-path list ({' or '.join(DEFAULT_SENSITIVE)}) on the default branch")
        try:
            found = compute_floor(paths, parse_list(text))
        except ValueError as exc:
            raise refuse(f"{list_name} on the default branch: {one_line(str(exc))}") from exc
        floor, why, no_look = 0, "", None
        steering = found["one_look"] if agents_merge else []
        if ROOT_RULES in steering and not self.limits_differ(api, default_sha, head):
            steering = [path for path in steering if path != ROOT_RULES]
        if not complete:
            floor, why = 2, "GitHub did not list every changed file"
        elif found["sensitive"] and not args.revert_of:
            floor, why = 2, f"{list_name} lists {shown(found['sensitive'])}"
        elif steering and args.no_look:
            no_look = args.no_look
            self.say(f"no second look ({no_look}), which the script cannot check, at files that steer agents: "
                     + shown(steering))
        elif steering:
            floor, why = 1, f"these files steer agents, so another agent looks first: {shown(steering)}"
        if args.no_look and not no_look:
            self.say("--no-look changes nothing here")
        self.say(f"tier floor: {floor} ({why})" if floor else "tier floor: none")
        return floor, why, no_look

    def merge_base(self, api: str, one: str, two: str) -> str:
        data = _obj(self.read_json(f"the comparison of {one[:7]} and {two[:7]}", "api",
                                   f"{api}/compare/{one}...{two}?per_page=1"))
        base = _obj(data.get("merge_base_commit")).get("sha")
        if _obj(data.get("base_commit")).get("sha") != one or not isinstance(base, str) or not SHA.fullmatch(base):
            raise fail(f"cannot read the common commit of {one[:7]} and {two[:7]}")
        return base

    def common_commits(self, api: str, default_sha: str, head: str) -> list[str]:
        """Every best common commit, as `git merge-base --all` names them. GitHub names only one. When two branches took
        in each other's work there are more, and a file can equal the one and still change the default branch."""
        if (default_sha, head) in self.common:
            return self.common[default_sha, head]
        what = f"the commits between {default_sha[:7]} and {head[:7]}"
        pages = self.read_json(what, "api", "--paginate", f"{api}/compare/{default_sha}...{head}?per_page=100")
        parents, total = {}, set()
        for page in pages:
            commits = _obj(page).get("commits")
            if not isinstance(commits, list) or not _is_int(page.get("total_commits")):
                raise fail(f"cannot parse {what}")
            total.add(page["total_commits"])
            for commit in commits:
                links = _obj(commit).get("parents")
                ids = [_obj(commit).get("sha"), *(_obj(p).get("sha") for p in links)] if isinstance(links, list) else [None]
                if not all(isinstance(sha, str) and SHA.fullmatch(sha) for sha in ids):
                    raise fail(f"cannot parse {what}")
                parents[ids[0]] = ids[1:]
        if total != {len(parents)}:
            raise TooBig(f"GitHub did not list {what}")
        named = self.merge_base(api, default_sha, head)
        # Where the pull request's own commits leave the default branch. An ancestor of the named commit is an older one.
        edge = sorted({sha for links in parents.values() for sha in links} - parents.keys() - {named})
        found = [named, *(sha for sha in edge if self.merge_base(api, sha, named) != sha)]
        self.common[default_sha, head] = found
        return found

    def limits_differ(self, api: str, default_sha: str, head: str) -> bool:
        """Did the pull request change the limits in AGENTS.md? Missing or unreadable counts as changed."""
        texts = []
        for place, commit in (("the reviewed commit", head),
                              *(("a common commit", sha) for sha in self.common_commits(api, default_sha, head))):
            try:
                texts.append(self.read_file_text(api, ROOT_RULES, commit, place))
            except Stop as stop:
                if stop.code != 2:  # a failed call is no answer
                    raise
                texts.append(None)
        return None in texts or any(limits_changed(old, texts[0]) for old in texts[1:])

    def exact_revert(self, api: str, repo: str, merge: str, default: str, default_sha: str, head: str) -> None:
        """Refuses unless the pull request undoes the merge commit exactly."""
        commit = _obj(self.read_json(f"the commit {merge[:7]}", "api", f"{api}/commits/{merge}"))
        parents = commit.get("parents")
        if commit.get("sha") != merge or not isinstance(parents, list):
            raise fail(f"cannot parse the commit {merge[:7]}")
        if len(parents) != 2:
            raise refuse(f"--revert-of {merge[:7]} is no merge commit: it has {len(parents)} parent(s), not 2")
        first = _obj(parents[0]).get("sha")
        if not isinstance(first, str) or not SHA.fullmatch(first):
            raise fail(f"the commit {merge[:7]} names no valid parent")
        if self.merge_base(api, merge, default_sha) != merge:
            raise refuse(f"--revert-of {merge[:7]} is not on {default}")
        if not self.merged_by_pull_request(api, repo, merge, default):
            raise refuse(f"--revert-of {merge[:7]} is not the merge commit of a pull request merged into {default}: "
                         "drop --revert-of and get the user's yes")
        undo = tree_step(self.whole_tree(api, merge), self.whole_tree(api, first))
        bases = self.common_commits(api, default_sha, head)
        if len(bases) != 1:
            raise refuse(f"the pull request is not the exact revert of {merge[:7]}: it has {len(bases)} common commits with "
                         f"{default}. Make the revert on a new branch from {default}")
        change = tree_step(self.whole_tree(api, bases[0]), self.whole_tree(api, head))
        differ = sorted(path for path in undo.keys() | change.keys() if undo.get(path) != change.get(path))
        if differ or not undo:
            raise refuse(f"the pull request is not the exact revert of {merge[:7]}: "
                         f"{shown(differ) or 'that merge changed nothing'}. Drop --revert-of and get the user's yes "
                         "or the review it needs")
        self.say(f"exact revert of {merge[:7]}: {len(undo)} path(s)")
        self.say("not checked, wait if you cannot answer yes to the first and no to the rest: Was that merge your own? "
                 "Is the user there to decide? Did it close a security hole or stop data loss, or change stored data or "
                 "a rule on who may do what? Does the revert itself publish or deploy?")

    def merged_by_pull_request(self, api: str, repo: str, merge: str, default: str) -> bool:
        """Did a pull request of this repository put this commit on the default branch? A merge of the default branch
        into a feature branch did not: undoing that one would take back what others merged."""
        what = f"the pull requests of {merge[:7]}"
        pages = self.read_json(what, "api", "--paginate", f"{api}/commits/{merge}/pulls?per_page=100")
        if not pages:
            raise fail(f"cannot read {what}: no page came back")
        found = False
        for page in pages:
            if not isinstance(page, list):
                raise fail(f"cannot parse {what}: a page is not a list")
            for item in page:
                base = _obj(_obj(item).get("base"))
                name = _obj(base.get("repo")).get("full_name")
                if not (isinstance(item, dict) and isinstance(base.get("ref"), str) and isinstance(name, str)
                        and all(key in item and isinstance(item[key], (str, type(None)))
                                for key in ("merge_commit_sha", "merged_at"))):
                    raise fail(f"cannot parse {what}: one lacks a base, a merge commit or a merge time")
                found |= (item["merge_commit_sha"] == merge and bool(item["merged_at"]) and base["ref"] == default
                          and name.lower() == repo.lower())
        return found

    def evidence(self, api: str, head: str, accept_red: list[str], lines: dict[str, str], floor: int,
                 why: str) -> tuple[dict[str, str], str]:
        """({accepted red check: reason}, the agent-review description) of this commit; refuses what is not good enough."""
        pages = self.read_json("the check runs", "api", "--paginate", f"{api}/commits/{head}/check-runs?per_page=100")
        try:
            runs = check_runs_from_pages(pages)
        except ValueError as exc:
            raise fail(f"cannot parse the check runs: {exc}") from exc
        statuses = self.read_statuses(api, head)
        names, red, open_ = check_results(runs, statuses)
        try:
            accepted = accepted_checks(accept_red, names, red)
        except ValueError as exc:
            raise refuse(str(exc)) from exc
        bad = open_ + [f"{one_line(name)} ({one_line(result)})" for name, result in red.items() if name not in accepted]
        self.say(f"checks not green: {len(bad)}, red ones accepted: {len(accepted)}")
        if bad:
            raise refuse(f"the latest run of a check is not completed green, neutral or skipped: {', '.join(bad)}"
                         + ("" if lines[RED_CI] == RED_WITH_REASON else f' ("{RED_CI}: {lines[RED_CI]}")'))
        required = required_check_state(runs)
        self.say(f"head {REQUIRED_CHECK}: {required}")
        if required != "completed success" and not (REQUIRED_CHECK in accepted and required_check_is_red(runs)):
            raise refuse(f"{REQUIRED_CHECK} on the head is {required}, not completed success")

        # GitHub compares status contexts without regard to case: `Agent-Review` is the same context.
        review = _latest([item for item in statuses if item["context"].lower() == REVIEW_CONTEXT])
        if review is None and lines[WHO] != AGENTS_MERGE:
            self.say(f"no {REVIEW_CONTEXT} status, so the script saw no review"
                     + (f"; it asks for tier {floor}: {why}" if floor else ""))
            return accepted, ""
        state = review["state"] if review else "missing"
        if state != "success":
            raise refuse(f"the {REVIEW_CONTEXT} status on the head is {one_line(state)}, not success")
        description = one_line(review.get("description") or "")
        if not description:
            raise refuse(f"the {REVIEW_CONTEXT} status has no description; it must name the tier and the reviewer")
        try:
            tier = review_tier_of(description)
        except ValueError as exc:
            raise refuse(str(exc)) from exc
        if re.search(r"(?<![\w-])verdict=blocking(?![\w-])", description, re.I):
            raise refuse(f"the {REVIEW_CONTEXT} status is a success, but its description says verdict=blocking")
        if tier < floor:
            raise refuse(f"the {REVIEW_CONTEXT} tier {tier} is below the computed floor {floor}: {why}")
        self.say(f"{REVIEW_CONTEXT}: {description}")
        return accepted, description

    def read_statuses(self, api: str, head: str) -> list[dict]:
        pages = self.read_json("the commit statuses", "api", "--paginate", f"{api}/commits/{head}/statuses?per_page=100")
        if not pages:
            raise fail("cannot read the commit statuses: no page came back")
        statuses = []
        for page in pages:
            if not isinstance(page, list):
                raise fail("cannot parse the commit statuses: a page is not a list")
            for item in page:
                if not (isinstance(item, dict) and isinstance(item.get("context"), str)
                        and isinstance(item.get("state"), str) and _is_int(item.get("id"))
                        and (item.get("description") is None or isinstance(item.get("description"), str))):
                    raise fail(f"cannot parse the commit statuses: a status lacks a context, state or id: {str(item)[:200]}")
                statuses.append(item)
        return statuses

    def recheck_pr(self, api: str, number: str, repo: str, default: str, head: str, head_ref: str,
                   allowed: tuple[str, ...], knobs: dict) -> None:
        """The PR, read right before the merge call, must pass every PR condition again; a change refuses."""
        for attempt in range(1, knobs["MERGEABLE_POLLS"] + 1):
            latest = self.read_json(f"PR #{number}", "api", f"{api}/pulls/{number}")
            problem = pr_problem(latest)
            if problem:
                raise fail(f"cannot parse PR #{number}: {problem}")
            state = latest["mergeable_state"] or "null"
            if state not in ("unknown", "null") or attempt == knobs["MERGEABLE_POLLS"]:
                break
            self.sleep(knobs["MERGEABLE_SLEEP"])
        head_repo = (latest["head"]["repo"] or {}).get("full_name") or ""
        changes = [what for what, ok in (
            (f"state {latest['state']}", latest["state"] == "open"),
            ("a draft", latest["draft"] is False),
            (f"head repository {head_repo or '<deleted>'}", head_repo.lower() == repo.lower()),
            (f"head branch {latest['head']['ref']}", latest["head"]["ref"] == head_ref),
            (f"head {latest['head']['sha'][:7]}", latest["head"]["sha"] == head),
            (f"base {latest['base']['ref']}", latest["base"]["ref"] == default),
            (f"mergeable_state {state}", state in allowed),
        ) if not ok]
        if changes:
            raise refuse(f"PR #{number} changed during the checks ({'; '.join(changes)}); rerun the guard")

    def tree(self, api: str, sha: str, where: str, recursive: bool = False) -> list[dict]:
        """The entries of a git tree, named by its own id or by a commit."""
        if (sha, recursive) not in self.trees:
            tree = self.read_json(f"the git tree of {where}", "api",
                                  f"{api}/git/trees/{sha}" + ("?recursive=1" if recursive else ""))
            if isinstance(tree, dict) and tree.get("truncated") is True:
                raise TooBig(f"the git tree of {where} is truncated")
            if not isinstance(tree, dict) or not isinstance(tree.get("tree"), list) or tree.get("truncated") is not False:
                raise refuse(f"the git tree of {where} is malformed")
            for entry in tree["tree"]:
                if not (isinstance(entry, dict) and isinstance(entry.get("path"), str) and isinstance(entry.get("mode"), str)
                        and isinstance(entry.get("type"), str) and isinstance(entry.get("sha"), str)
                        and SHA.fullmatch(entry["sha"])):
                    raise refuse(f"the git tree of {where} has a malformed entry")
            self.trees[sha, recursive] = tree["tree"]
        return self.trees[sha, recursive]

    def whole_tree(self, api: str, commit: str) -> dict[str, tuple[str, str]]:
        """{path: (mode, blob)} of every file, link and submodule at a commit."""
        entries = [e for e in self.tree(api, commit, commit[:7], recursive=True) if e["type"] != "tree"]
        out = {e["path"]: (e["mode"], e["sha"]) for e in entries}
        if len(out) != len(entries):
            raise refuse(f"the git tree of {commit[:7]} names a path twice")
        return out

    def read_file(self, api: str, path: str, commit_sha: str, place: str = "the default branch") -> bytes | None:
        """A regular file at a commit, found in its git tree and read as a blob; None when it has no such path.
        Refuses a symlink, a submodule or a directory where the file should be."""
        parts = path.split("/")
        tree_sha = commit_sha
        for index, name in enumerate(parts):
            where = f"{'/'.join(parts[:index]) or 'the root'} on {place}"
            entries = [e for e in self.tree(api, tree_sha, where) if e["path"] == name]
            if not entries:
                return None
            if len(entries) > 1:
                raise refuse(f"{path} appears twice in the tree of {place}")
            entry = entries[0]
            if index < len(parts) - 1:
                if entry["type"] != "tree" or entry["mode"] != "040000":
                    raise refuse(f"{path} on {place} is not a regular file "
                                 f"({'/'.join(parts[:index + 1])} is mode {entry['mode']})")
                tree_sha = entry["sha"]
                continue
            if entry["type"] != "blob" or entry["mode"] not in REGULAR_MODES:
                raise refuse(f"{path} on {place} is not a regular file (mode {entry['mode']})")
            blob = self.read_json(f"{path} from {place}", "api", f"{api}/git/blobs/{entry['sha']}")
            if not isinstance(blob, dict) or blob.get("encoding") != "base64" or not isinstance(blob.get("content"), str):
                raise refuse(f"{path} on {place} is not a base64 blob")
            try:
                data = base64.b64decode(blob["content"])
            except (binascii.Error, ValueError) as exc:
                raise refuse(f"{path} on {place} is not valid base64: {exc}") from exc
            if git_blob_sha(data) != entry["sha"]:
                raise refuse(f"{path} on {place} does not match its blob sha")
            return data
        return None

    def read_file_text(self, api: str, path: str, commit_sha: str, place: str = "the default branch") -> str | None:
        data = self.read_file(api, path, commit_sha, place)
        if data is None:
            return None
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise refuse(f"{path} on {place} is not UTF-8 text: {exc}") from exc

    def verify(self, api: str, number: str, default: str, head: str, head_ref: str, merge_sha: str,
               red_accepted: bool, knobs: dict) -> list[str]:
        """Post-merge: the PR reads merged into the default branch, two parents, the required check on the merge
        commit. Every failure here exits 3. Returns what it saw, for the last line."""
        seen = []
        pr = self.read_json(f"PR #{number} after the merge", "api", f"{api}/pulls/{number}")
        if not isinstance(pr, dict) or pr.get("merged") is not True:
            raise after_merge(f"PR #{number} does not read as merged after the merge call")
        if _obj(pr.get("base")).get("ref") != default:
            raise after_merge(f"PR #{number} was merged into {_obj(pr.get('base')).get('ref')!r}, not {default}")
        if pr.get("merge_commit_sha") != merge_sha:
            raise after_merge(f"PR #{number} names the merge commit {pr.get('merge_commit_sha')}, not {merge_sha}")
        commit = self.read_json("the merge commit", "api", f"{api}/commits/{merge_sha}")
        parents = commit.get("parents") if isinstance(commit, dict) else None
        if not isinstance(parents, list) or len(parents) != 2:
            raise after_merge(f"the merge commit has {len(parents) if isinstance(parents, list) else 'no'} parents, not 2")
        if not all(isinstance(parent, dict) and isinstance(parent.get("sha"), str) and SHA.fullmatch(parent["sha"])
                   for parent in parents):
            raise after_merge("a parent of the merge commit has no valid sha")
        if parents[1]["sha"] != head:
            raise after_merge(f"the merge commit's second parent is not the reviewed head {head}")
        self.say("merge commit parents: 2")

        # GitHub deletes a merged branch asynchronously: poll until the ref reads exactly as not found.
        ref_url = f"{api}/git/ref/heads/{quote(head_ref, safe='/')}"
        res = None
        for attempt in range(1, knobs["BRANCH_DELETE_POLLS"] + 1):
            res = self.gh("api", ref_url)
            if res.returncode != 0 and res.stderr.rstrip("\n") == NOT_FOUND:
                break
            if attempt < knobs["BRANCH_DELETE_POLLS"]:
                self.sleep(knobs["BRANCH_DELETE_SLEEP"])
        if res.returncode == 0:
            seen.append(f"the branch {one_line(head_ref)} still exists")
        elif res.stderr.rstrip("\n") != NOT_FOUND:
            raise after_merge(f"cannot verify the branch was deleted: {_last_line(res.stderr)}")
        else:
            seen.append("branch deleted")

        if default != CI_PUSH_BRANCH:
            return [*seen, "CI after the merge was not checked: .github/workflows/check.yml runs it only on "
                    + CI_PUSH_BRANCH]

        state = "none"
        for attempt in range(1, knobs["MAIN_CI_POLLS"] + 1):
            pages = self.read_json("the default branch CI", "api", "--paginate",
                                   f"{api}/commits/{merge_sha}/check-runs?per_page=100")
            try:
                runs = check_runs_from_pages(pages)
            except ValueError as exc:
                raise after_merge(f"cannot parse the default branch CI: {exc}") from exc
            state = required_check_state(runs)
            self.say(f"default branch {REQUIRED_CHECK}: {state}")
            if state == "completed success":
                return [*seen, f"{REQUIRED_CHECK} green on {default}"]
            if red_accepted and required_check_is_red(runs):
                return [*seen, f"{REQUIRED_CHECK} red on {default} as accepted before the merge"]
            if state.startswith("completed "):
                raise after_merge(f"{REQUIRED_CHECK} on the merge commit is {state}")
            if attempt < knobs["MAIN_CI_POLLS"]:
                self.sleep(knobs["MAIN_CI_SLEEP"])
        raise after_merge(f"{REQUIRED_CHECK} on the merge commit did not finish green ({state})")


def _obj(value) -> dict:
    return value if isinstance(value, dict) else {}


def _last_line(text: str) -> str:
    lines = [line for line in text.strip().splitlines() if line.strip()]
    return lines[-1] if lines else "no message"


def main(argv: list[str] | None = None) -> int:
    return Guard().run(sys.argv[1:] if argv is None else argv)


if __name__ == "__main__":
    sys.exit(main())
