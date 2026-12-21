# Advisor plan storage

Every mode creates a plan at the user's first answer and updates it before the next round. Reread it after compaction or on resuming. A plan starts `draft`, becomes `confirmed` after the required confirmations, and becomes `done` when the advice, critique, brief or work is delivered. A draft confers no grant. The advisor plan is separate from any tracked delivery plan. For non-forge delivery treat a saved revision or versioned deliverable as the review head. Apply the confirmed quality evidence and fallback to that revision.

Keep only decision-bearing user words verbatim. Omit secrets and private personal data as `[omitted: <kind>]`. Keep approvals and named-risk acceptances verbatim only in the private plan or original conversation. On resume, reconcile the plan with available records and restate progress before the next question. On request, refresh Resume and hand off a path and a short kickoff naming the skills, next step and any pending questions. Share a sanitized summary with recipients who cannot read the plan. Never carry words verbatim into tracked artifacts.

Try the user's explicit path, then `work/plans/` (optional integration: work-tracker) if that directory is ignored. In every enclosing checkout, verify both the destination and its empty temporary sibling as ignored and untracked before writing private bytes. Otherwise use ~/.agents/plans/<name>-<hash>/ inside your home and outside Git. If no location is safe and writable, keep the plan in-session. Print the chosen path or “in-session only”. Recheck the path on each update.

Pass the Python block as the source to `python3 -c` from the project directory, then a date-prefixed slug and optional explicit path. Send the redacted Markdown separately through stdin. Keep it in-session if your tools cannot separate stdin from arguments. On update, reread and identify the same private plan first. Pass its exact previously printed path and the SHA-256 of its verified current bytes as the third argument. The digest guards updates to the verified plan. Existing files without a matching digest are collisions.

```python
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from tempfile import NamedTemporaryFile
import unicodedata

def git(directory, *args):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    return subprocess.run(
        ["git", "-C", str(directory), *args], env=env, capture_output=True
    )

def checkout(path):
    directory = next(directory for directory in (path, *path.parents) if directory.is_dir())
    result = git(directory, "rev-parse", "--show-toplevel")
    if result.returncode == 0:
        if not result.stdout.endswith(b"\n") or len(result.stdout) == 1:
            raise OSError("cannot read checkout path")
        return Path(os.fsdecode(result.stdout[:-1])).resolve(strict=True)
    if git(directory, "rev-parse", "--is-inside-git-dir").stdout == b"true\n":
        raise OSError("Git administration directory")
    if any((parent / ".git").exists() for parent in (directory, *directory.parents)):
        raise OSError("cannot verify repository")
    return None

def enclosing_checkouts(path):
    roots = []
    while (root := checkout(path)) is not None:
        if root in roots:
            raise OSError("cannot verify enclosing repository")
        roots.append(root)
        if root == root.parent:
            break
        path = root.parent
    return roots

def ignored(root, path):
    return git(root, "check-ignore", "-q", "--", str(path)).returncode == 0

def untracked_and_ignored(root, path):
    index = git(root, "--literal-pathspecs", "ls-files", "-z", "--error-unmatch", "--", str(path))
    if index.returncode != 1 or not ignored(root, path):
        return False
    # An indexed spelling can differ from the directory entry, or be absent on disk.
    entries = git(root, "ls-files", "--cached", "-z")
    key = folded(os.fsencode(path.relative_to(root).as_posix()))
    return entries.returncode == 0 and all(key != folded(name) for name in entries.stdout.split(b"\0"))

def folded(name):
    return os.fsencode(unicodedata.normalize("NFD", os.fsdecode(name)).casefold())

def exact_path(candidate):
    expanded = candidate.expanduser()
    if ".." in expanded.parts:
        raise OSError("parent traversal")
    path = expanded.absolute()
    for entry in (*reversed(path.parents), path):
        if entry == entry.parent:
            continue
        try:
            mode = entry.lstat().st_mode
        except FileNotFoundError:
            break
        if stat.S_ISLNK(mode) or os.fsencode(entry.name) not in os.listdir(os.fsencode(entry.parent)):
            raise OSError("filesystem alias")
    return path.resolve()

def verify_prior(path, digest):
    try:
        info = path.lstat()
    except FileNotFoundError:
        if digest is None:
            return
        raise
    if digest is None or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise OSError("destination collision or alias")
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise OSError("plan changed since it was read")

def write(path, payload, digest, repos):
    verify_prior(path, digest)
    temporary = None
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, suffix=path.suffix, delete=False) as file:
            temporary = Path(file.name)
            if any(not untracked_and_ignored(repo, temporary) for repo in repos):
                raise OSError("temporary plan path is not private")
            file.write(payload)
        if digest is None:
            path.hardlink_to(temporary)
        else:
            verify_prior(path, digest)
            temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

def main():
    slug = sys.argv[1] if len(sys.argv) > 1 else ""
    digest = sys.argv[3] if len(sys.argv) > 3 else None
    if (not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", slug) or len(sys.argv) > 4
            or (digest is not None and not re.fullmatch(r"[a-f0-9]{64}", digest))):
        print("in-session only")
        return
    location = Path.cwd().resolve()
    try:
        root = checkout(location)
    except OSError:
        root = None
    payload = sys.stdin.buffer.read()
    name = slug + ".md"
    candidates = []
    if len(sys.argv) > 2:
        candidates.append((Path(sys.argv[2]), "explicit"))
    if root is not None:
        candidates.append((root / "work" / "plans" / name, "tracker"))
    workspace = root or location
    key = hashlib.sha256(os.fsencode(workspace)).hexdigest()[:12]
    label = re.sub(r"[^a-z0-9-]+", "-", workspace.name.lower()).strip("-")[:60] or "workspace"
    try:
        home = Path.home().resolve()
        candidates.append((home / ".agents" / "plans" / f"{label}-{key}" / name, "private"))
    except (OSError, RuntimeError):
        pass
    for candidate, kind in candidates:
        try:
            path = exact_path(candidate)
            repos = enclosing_checkouts(path.parent)
            if kind == "private" and (repos or not path.is_relative_to(home)):
                continue
            if kind == "tracker" and (
                not repos or repos[0] != root or path.parent != root / "work" / "plans"
                or not ignored(root, str(path.parent) + "/")
            ):
                continue
            if any(not untracked_and_ignored(repo, path) for repo in repos):
                continue
            write(path, payload, digest if kind == "explicit" else None, repos)
        except (OSError, RuntimeError, ValueError):
            continue
        sys.stdout.buffer.write(os.fsencode(path) + b"\n")
        return
    print("in-session only")

main()
```
