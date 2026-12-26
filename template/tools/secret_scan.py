#!/usr/bin/env python3
"""Look for clear forms of secrets: in the files that Git holds or would add, and in commits that were not pushed yet.

`python3 tools/check.py` runs it with the rest, `python3 tools/check.py --secrets` runs only this. It prints the
place and the kind, never the value. It knows private keys, GitHub tokens, AWS keys and `.env` files. It does not
see passwords, tokens of other services, a secret split over lines, files that Git ignores, files over 5 MB (`--secrets`
names them), the message of an annotated tag, or what this remote has already: nothing found is no proof.

An example is left out when its line holds the words example-secret, or when the value ends in EXAMPLE.

`install_hook` puts a pre-push hook in place once in each clone. The hook looks at exactly the commits that Git is
about to push, whole, so one hook is enough for several projects in one repository. Standard library only.
"""
from __future__ import annotations

import os
import re
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from _lib import file_lock

KINDS = [
    ("private key", re.compile(rb"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY(?: BLOCK)?-----")),
    ("GitHub token", re.compile(
        rb"(?<![A-Za-z0-9_])(?:(?:gh[pousr]_[A-Za-z0-9]{36,255}|github_pat_[A-Za-z0-9_]{60,255})(?![A-Za-z0-9_])"
        rb"|ghs_[A-Za-z0-9]+_eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)")),  # the form of apps since 2026
    ("AWS key", re.compile(rb"(?<![A-Za-z0-9])(?:AKIA|ASIA)[A-Z2-7]{16}(?![A-Za-z0-9])")),
]
ENV_FILE = re.compile(r"(?:^|/)\.env(?:\.(?!(?:[^/]+\.)?(?:example|sample|template|dist)$)[^/]+)?$")
ENV_KIND = ".env file"
MARK = b"example-secret"  # on the same line: this one is an example
MAX_BYTES = 5_000_000
FOUND = 3  # the exit code of the pre-push run when it found something; the hook stops the push on nothing else
ADVICE = ("Remove it, or make the commits again without it. If it was ever pushed, replace the secret itself. "
          "Only an example? Write example-secret on the same line.")
ENV_ADVICE = ("Keep a copy outside Git, run `git rm --cached <file>`, let .gitignore name it, and commit a .env.example without "
              "real values if others need one. In a commit that was not pushed yet? Make that commit again without the file. "
              "If it held a secret and was ever pushed, replace the secret itself.")
NOTHING = "No known form of a secret found. That is no proof that there is none."

NO_INPUT = ("Git named no commits here, so nothing was checked for secrets. Nothing new to push? Then this is fine. "
            "In a hook of your own, put this command first: a command before it may have read what Git says.")

HOOK_NOTE = "secrets.hook"  # local Git setting: this clone was asked once
HOOK_MANAGERS = (".pre-commit-config.yaml", ".husky", "lefthook.yml", ".lefthook.yml", "lefthook.yaml", ".lefthook.yaml")
HOOK_COMMAND = 'python3 tools/check.py --secrets --pre-push "$1"'
HOOK = '''#!/bin/sh
# Looks for secrets in the commits you push. Delete this file to switch it off for good.
# Only a person may skip it once: git push --no-verify
cd "$(git rev-parse --show-toplevel)"/{folder} 2>/dev/null
unset $(git rev-parse --local-env-vars)
if ! command -v python3 >/dev/null || ! grep -qs -e "--pre-push" tools/check.py; then
  echo "pre-push: the check for secrets is not here, nothing was checked" >&2
  exit 0
fi
{command} >&2
case $? in
  0) ;;
  {found}) exit 1 ;;
  *) echo "pre-push: the check for secrets could not run, nothing was checked" >&2 ;;
esac
exit 0
'''


@dataclass(frozen=True)
class Hit:
    where: str
    line: int  # 0: the whole file or message
    kind: str

    def __str__(self) -> str:
        return f"{self.where}:{self.line}: {self.kind}" if self.line else f"{self.where}: {self.kind}"

    @property
    def advice(self) -> str:
        return ENV_ADVICE if self.kind == ENV_KIND else ADVICE


def _git(root: Path, *args: str) -> bytes:
    r = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(root), *args], capture_output=True)
    if r.returncode:
        raise OSError(r.stderr.decode("utf-8", "replace").strip() or f"git {args[0]} failed")
    return r.stdout


def _ask(root: Path, *args: str) -> bytes:
    """Like _git, with an empty answer when Git says no."""
    try:
        return _git(root, *args)
    except OSError:
        return b""


def in_git(root: Path) -> bool:
    """Also for a project in a subfolder, but not when the repository around it ignores the project."""
    if not _ask(root, "rev-parse", "--git-dir"):
        return False
    return subprocess.run(["git", "-C", str(root), "check-ignore", "-q", "."], capture_output=True).returncode != 0


def line_kind(line: bytes) -> str | None:
    line = line.replace(b"\0", b"")  # UTF-16, as some Windows shells write it
    if MARK in line:
        return None
    for kind, form in KINDS:
        if any(not m[0].endswith(b"EXAMPLE") for m in form.finditer(line)):
            return kind
    return None


def in_files(root: Path, left_out: list[str] | None = None) -> list[Hit]:
    """What Git holds or would add with the next `git add`. `left_out` gets the files that nobody looked at."""
    left_out = [] if left_out is None else left_out
    names = sorted(set(_git(root, "ls-files", "-z", "-co", "--exclude-standard").split(b"\0")) - {b""})
    hits: list[Hit] = []
    for raw in names:
        name = os.fsdecode(raw)
        path = root / name
        shown = raw.decode("utf-8", "replace")
        if path.is_symlink() or not path.is_file():
            continue
        try:
            size = path.stat().st_size
            if size and ENV_FILE.search(name):
                hits.append(Hit(shown, 0, ENV_KIND))
            if size > MAX_BYTES:
                left_out.append(f"{shown} (over 5 MB)")
                continue
            data = path.read_bytes()
        except OSError:
            left_out.append(f"{shown} (cannot be read)")
            continue
        if any(form.search(data.replace(b"\0", b"")) for _, form in KINDS):
            hits += [Hit(shown, n, kind) for n, line in enumerate(data.split(b"\n"), 1) if (kind := line_kind(line))]
    return hits


def in_commits(root: Path, revs: Iterable[str], known: Iterable[str]) -> list[Hit]:
    """Every line and message that `revs` add beyond `known`. A merge counts with the lines none of its parents has."""
    out = _git(root, "-c", "core.quotePath=false", "log", "--encoding=UTF-8", "-p", "-c", "-U0", "--no-color", "--no-ext-diff",
               "--no-textconv", "--no-renames", "--no-show-signature", "--submodule=short", "--text", "--src-prefix=a/", "--dst-prefix=b/",
               "--format=%x00%h%n%B%x00", *revs, "--not", *known)
    hits: list[Hit] = []
    sha = name = ""
    number = width = 0  # width: how many parents the current hunk compares with, 0 outside a hunk
    message = False
    for line in out.split(b"\n"):
        if message:
            message = not line.startswith(b"\0")
            if kind := line_kind(line):
                hits.append(Hit(f"message of commit {sha}", 0, kind))
            continue
        if line.startswith(b"\0"):
            sha, message, width = line[1:].decode(), True, 0
            continue
        if line.startswith(b"diff "):
            width = 0
        elif width == 0 and line.startswith(b"+++ "):
            name = "" if line == b"+++ /dev/null" else line[6:].decode("utf-8", "replace").rstrip("\t")
        hunk = re.match(rb"(@@+) .*?\+(\d+)(?:,\d+)? @@", line)
        if hunk and not (width and line[:1] in b"+- "):
            number, width = int(hunk[2]) - 1, len(hunk[1]) - 1
            hit = Hit(f"{name} (commit {sha})", 0, ENV_KIND)
            if name and ENV_FILE.search(name) and hit not in hits:
                hits.append(hit)
        elif width and b"-" not in line[:width] and not line.startswith(b"\\"):
            number += 1
            if line[:width] == b"+" * width and (kind := line_kind(line[width:])):
                hits.append(Hit(f"{name} (commit {sha})", number, kind))
    return hits


def scan(root: Path, left_out: list[str] | None = None) -> list[Hit]:
    """Files, and the commits that no remote has yet. Without a remote there is nothing to push, so files only."""
    left_out = [] if left_out is None else left_out
    if not in_git(root):
        raise OSError("this folder is not in Git, so nothing was checked")
    hits = in_files(root, left_out)
    if _ask(root, "rev-parse", "-q", "--verify", "HEAD"):
        if _ask(root, "remote"):
            hits += in_commits(root, ["HEAD"], ["--remotes"])
        else:
            left_out.append("the commits (this repository has no remote yet)")
    return hits


def scan_push(root: Path, remote: str, lines: str) -> list[Hit]:
    """The commits that Git names to a pre-push hook, without those that this remote has already."""
    pushed: list[str] = []
    known = [f"--remotes={remote}"] if remote and re.fullmatch(r"[\w./-]+", remote) and "://" not in remote else []
    for line in lines.splitlines():
        _, new, _, old = line.rsplit(" ", 3)
        if set(new) != {"0"}:
            pushed.append(new)
        if set(old) != {"0"} and _ask(root, "rev-parse", "-q", "--verify", old + "^{commit}"):
            known.append(old)
    return in_commits(root, pushed, known) if pushed else []


def install_hook(root: Path) -> str | None:
    """Once in each clone, for all its worktrees. Returns what to tell the user, or None."""
    if os.environ.get("CI") or not (root / "AGENTS.md").is_file() or not in_git(root) or _ask(root, "config", "--get", HOOK_NOTE):
        return None
    try:
        # Two checks can run at once, also in two worktrees: the lock lies in the Git folder that they share.
        shared = root / os.fsdecode(_git(root, "rev-parse", "--git-common-dir").rstrip(b"\n"))
        with file_lock(shared, "pre-push-check", folder="."):
            return None if _ask(root, "config", "--get", HOOK_NOTE) else _install_hook(root)
    except OSError:  # a sandbox that may not write to .git: the next run tries again
        return None


def _install_hook(root: Path) -> str | None:
    path = root / os.fsdecode(_git(root, "rev-parse", "--git-path", "hooks/pre-push").rstrip(b"\n"))
    folder_set = _ask(root, "config", "--get", "core.hooksPath").strip()
    if folder_set == b".githooks" and not os.path.lexists(root / ".githooks"):
        return ("Git looks for hooks in .githooks, a folder of an earlier template version that is gone. "
                "Run once: git config --unset core.hooksPath. The next check then adds its own hook for secrets.")
    top = root / os.fsdecode(_ask(root, "rev-parse", "--show-toplevel").rstrip(b"\n"))  # the project can lie below it
    folder = shlex.quote(os.fsdecode(_ask(root, "rev-parse", "--show-prefix").rstrip(b"\n")) or ".")
    hook = HOOK.format(folder=folder, command=HOOK_COMMAND, found=FOUND).encode()
    # A run that was stopped can leave our hook without the note.
    ours = not folder_set and path.is_file() and path.read_bytes() == hook
    if not ours and (folder_set or os.path.lexists(path)
                     or any(os.path.lexists(place / name) for place in (root, top) for name in HOOK_MANAGERS)):
        _git(root, "config", "--local", HOOK_NOTE, "left to your own hooks")
        return ("This project has Git hooks of its own, so none was added. To look for secrets before each push, "
                "let your pre-push hook run this first, before anything that reads its input: "
                + (HOOK_COMMAND if folder == "." else f"(cd {folder} && {HOOK_COMMAND})"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(hook)
    path.chmod(0o755)
    _git(root, "config", "--local", HOOK_NOTE, "installed")
    return (f"Added a check for secrets before each push from this clone: {path}. "
            "Delete that file to switch it off for good.")
