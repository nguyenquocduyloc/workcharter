# Advisor plan storage

Every mode creates a plan at the user's first answer and updates it before the next round. Reread it after compaction or on resuming. A plan starts `draft`, becomes `confirmed` after the required confirmations, and becomes `done` when the advice, critique, brief or work is delivered. A draft confers no grant. The advisor plan is separate from any tracked delivery plan. For non-forge delivery treat a saved revision or versioned deliverable as the review head. Apply the confirmed quality evidence and fallback to that revision.

Keep only decision-bearing user words verbatim. Omit secrets and private personal data as `[omitted: <kind>]`. Keep approvals and named-risk acceptances verbatim only in the private plan or original conversation. On resume, reconcile the plan with available records and restate progress before the next question. On request, refresh Resume and hand off a path and a short kickoff naming the skills, next step and any pending questions. Share a sanitized summary with recipients who cannot read the plan. Never carry words verbatim into tracked artifacts.

Use the user's explicit plan path first if it is safe to write. Otherwise use `work/plans/` (optional integration: work-tracker) only when Git confirms the directory and destination are ignored. Check every enclosing Git repository so a nested checkout cannot hide an outer tracked file. Otherwise use ~/.agents/plans/<name>-<hash>/ outside Git, resolving it inside your home directory. If there is no safe writable location, keep the plan in the session. Always print the chosen path or “in-session only”, and reuse the same path on updates, checking it again each time.

Run the procedure below from the project directory if you have Python and Git. Pass only a date-prefixed slug you chose and the optional explicit **path** as arguments. Supply the redacted Markdown through stdin, never as a shell interpolation, command argument or environment variable. For example, pass the Python block as the source argument to `python3 -c`, and send the plan separately as stdin. If your tools cannot do that, keep it in-session.

```python
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile

def git(directory, *args):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    return subprocess.run(
        ["git", "-C", str(directory), *args], env=env, capture_output=True, text=True
    )

def checkout(path):
    directory = next(directory for directory in (path, *path.parents) if directory.is_dir())
    result = git(directory, "rev-parse", "--show-toplevel")
    if result.returncode == 0:
        return Path(result.stdout.rstrip("\n")).resolve()
    if git(directory, "rev-parse", "--is-inside-git-dir").stdout.strip() == "true":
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

def write(path, payload):
    temporary = None
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, delete=False) as file:
            temporary = Path(file.name)
            file.write(payload)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

def main():
    slug = sys.argv[1] if len(sys.argv) > 1 else ""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", slug):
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
            path = candidate.expanduser().resolve()
            repos = enclosing_checkouts(path.parent)
            if kind == "private" and (repos or not path.is_relative_to(home)):
                continue
            if kind == "tracker" and (
                not repos or repos[0] != root or path.parent != root / "work" / "plans"
                or not ignored(root, str(path.parent) + "/")
            ):
                continue
            if any(not ignored(repo, path) for repo in repos):
                continue
            write(path, payload)
        except (OSError, RuntimeError, ValueError):
            continue
        print(path)
        return
    print("in-session only")

main()
```
