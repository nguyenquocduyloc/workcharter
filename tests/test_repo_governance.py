"""Drift test for the governance lists that are kept in step by hand.

Several files repeat the same facts: who the owners are, which paths are protected, and which CI
checks the ruleset requires. If one is edited and the others are forgotten, nothing fails today.
This file reads them and fails when they disagree. It runs in well under a second:

Lists compared (derived from the files, never hard-coded here):
  accounts        .github/CODEOWNERS only; AGENTS.md rule 1 must not copy a handle
  protected paths the path lines of CODEOWNERS, AGENTS.md rule 3
  path kinds      a CODEOWNERS line ending in / must name a directory, and one without must name a file
  sensitive       every CODEOWNERS and rule 3 path must match an entry of the sensitive-path list (the tool's matching)
  CI check names  .github/workflows/test.yml and the constants below
  merge gates     AGENTS.md, the maintainer notes, the policy record and the guard
  rules restate   AGENTS.md rules 1, 3 and 4, the CODEOWNERS comment, the maintainer notes against the sensitive-path
                  list, the tier limits in review_tier.py and the policy record (zero approvals, no Code Owner review)

The ruleset itself lives in GitHub, not in this repo, so it cannot be read here. The constants
below record the names it requires.

Every check is a function that takes a repo root and returns a list of problems, so the same
checks run on the real repo and on mutated copies (see the last tests). Python 3.13 compatible.
"""
from __future__ import annotations

import functools
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]

CODEOWNERS = ".github/CODEOWNERS"
CI = ".github/workflows/test.yml"
RULES = "AGENTS.md"
DECISIONS = "docs/maintainers/decisions.md"
RUNBOOK = "docs/maintainers/runbook.md"
POLICY_RECORD = "docs/decisions/0054-merge-gate-and-governance.md"
GUARD_SCRIPT = ".github/scripts/merge_guarded.sh"
SENSITIVE = ".github/sensitive-paths.txt"
REVIEW_TIER = "template/tools/review_tier.py"
GOVERNANCE_FILES = [CODEOWNERS, CI, RULES, DECISIONS, RUNBOOK, POLICY_RECORD, GUARD_SCRIPT, SENSITIVE, REVIEW_TIER]

# The ruleset `protect-main` requires `ci-gate`; this set must track test.yml. If a check below fails
# because the job names changed, change the ruleset (GitHub settings) first or together with the workflow.
EXPECTED_CI_CHECKS = {
    "already-tested", "ci-gate", "template (3.13, copier-floor)",
    *(f"template ({version}, {part}/3)" for version in ("3.13", "3.14", "3.15") for part in (1, 2, 3)),
}

VERSION_PLACEHOLDER = "${{ matrix.python-version }}"
PART_PLACEHOLDER = "${{ matrix.part }}"
# Every problem that means "a file could not be read or understood" starts with this, as opposed to "two
# files disagree" (see `check`). The mutation tests assert no problem starts with it, so a mutation cannot
# pass by breaking a file, whatever the wording of the message.
FILE_PROBLEM = "file problem, not drift: "


class GovernanceError(Exception):
    """A governance file is missing or has a shape this test does not understand."""


def check(fn):
    """Turn a GovernanceError into a problem starting with FILE_PROBLEM, so an unreadable file fails the
    check loudly and can be told apart from two files that disagree."""
    @functools.wraps(fn)
    def wrapper(root: Path) -> list[str]:
        try:
            return fn(root)
        except GovernanceError as exc:
            return [FILE_PROBLEM + str(exc)]
    return wrapper


# --- readers -----------------------------------------------------------------------------------

def read(root: Path, rel: str) -> str:
    try:
        return (root / rel).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise GovernanceError(f"{rel} cannot be read: {exc}") from exc


def load_yaml(root: Path, rel: str) -> dict:
    try:
        data = yaml.safe_load(read(root, rel))
    except yaml.YAMLError as exc:
        raise GovernanceError(f"{rel} is not valid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise GovernanceError(f"{rel} is not a YAML mapping")
    return data


def parse_codeowners(root: Path) -> list[tuple[str, set[str]]]:
    """(pattern, owner handles lower-cased without @) for every pattern line."""
    entries = []
    for raw in read(root, CODEOWNERS).splitlines():
        line = raw.split("#", 1)[0].strip()  # GitHub allows a trailing comment: it is not an owner
        if not line:
            continue
        pattern, *owners = line.split()
        if not owners:
            # GitHub reads a pattern with no owner as "nobody owns this", which would lift the review requirement.
            raise GovernanceError(f"{CODEOWNERS}: the line for {pattern} has no owners, so it requires no review")
        entries.append((pattern, {o.lstrip("@").lower() for o in owners}))
    if not entries:
        raise GovernanceError(f"{CODEOWNERS} has no pattern lines")
    return entries


def codeowners_owners(root: Path) -> set[str]:
    owners = set().union(*(owners for _, owners in parse_codeowners(root)))
    if not owners:
        raise GovernanceError(f"{CODEOWNERS} names no owners, so no review could ever be required")
    return owners


def protected_paths(root: Path) -> set[str]:
    """The path lines of CODEOWNERS in the form AGENTS.md rule 3 writes them: no leading slash."""
    return {pattern.strip("/") for pattern, _ in parse_codeowners(root) if pattern != "*"}


def rule_list_line(root: Path, number: int) -> str:
    """The first line of hard rule `number`: where the rule lists its paths or handles. Its sub-bullets
    may name a path again in passing and must not stand in for the list."""
    return rule_block(root, number).splitlines()[0]


def excerpt(line: str, width: int = 110) -> str:
    """The line itself when it is short, else its start and its end, so a message shows where it stops."""
    return line if len(line) <= width else f"{line[:width // 2]} ... {line[-(width // 2):]}"


def rule_block(root: Path, number: int) -> str:
    """The text of hard rule `number` in AGENTS.md: its line plus its sub-bullets."""
    lines = read(root, RULES).splitlines()
    try:
        heading = next(i for i, line in enumerate(lines) if line.strip() == "## Hard rules")
    except StopIteration:
        raise GovernanceError(f"{RULES}: no '## Hard rules' heading found") from None
    start = next((i for i in range(heading + 1, len(lines)) if lines[i].startswith(f"{number}. ")), None)
    if start is None:
        raise GovernanceError(f"{RULES}: no rule {number} under '## Hard rules'")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith(f"{number + 1}. ")), None)
    if end is None:
        raise GovernanceError(f"{RULES}: no rule {number + 1} after rule {number}, so rule {number} has no end")
    return "\n".join(lines[start:end])


def backticked(text: str) -> set[str]:
    return {t.strip() for t in re.findall(r"`([^`]+)`", text)}


def names_in_rule(block: str) -> set[str]:
    """Backticked tokens, plus AGENTS.md when the rule says 'this file' (the rules file names itself so)."""
    names = {t.strip("/") for t in backticked(block)}
    if re.search(r"\bthis file\b", block, re.IGNORECASE):
        names.add(RULES)
    return names


def ci_check_names(root: Path) -> set[str]:
    """The check names test.yml produces: each job name with the python-version and part of every matrix entry filled in."""
    jobs = load_yaml(root, CI).get("jobs")
    if not isinstance(jobs, dict):
        raise GovernanceError(f"{CI} has no jobs")
    names = set()
    for key, job in jobs.items():
        job = job or {}
        template = str(job.get("name", key))
        matrix = (job.get("strategy") or {}).get("matrix") or {}
        entries = [e for e in matrix.get("include") or [] if isinstance(e, dict) and "python-version" in e]
        versions = [e["python-version"] for e in entries]
        plain = matrix.get("python-version")
        if plain is not None:
            versions += plain if isinstance(plain, list) else [plain]
        unquoted = [v for v in versions if not isinstance(v, str)]
        if unquoted:
            raise GovernanceError(f"{CI}: python-version {unquoted!r} must be a quoted string "
                                  "(YAML reads an unquoted 3.10 as the number 3.1)")
        if VERSION_PLACEHOLDER in template:
            if not versions:
                raise GovernanceError(f"{CI}: job {key!r} uses {VERSION_PLACEHOLDER} but has no matrix python-version")
            parts = [str(e.get("part", "")) for e in entries] + [""] * (len(versions) - len(entries))
            names.update(template.replace(VERSION_PLACEHOLDER, v).replace(PART_PLACEHOLDER, part)
                         for v, part in zip(versions, parts))
        else:
            names.add(template)
    return names


# --- the checks: each returns a list of problems, empty when the files agree --------------------

@check
def check_codeowners_lines_share_one_owner_set(root: Path) -> list[str]:  # a
    entries = parse_codeowners(root)
    catch_all = [owners for pattern, owners in entries if pattern == "*"]
    if len(catch_all) != 1:
        return [f"{CODEOWNERS} needs exactly one '*' catch-all line, found {len(catch_all)}"]
    return [f"{CODEOWNERS}: the line for {pattern} has owners {sorted(owners)} but the '*' line has {sorted(catch_all[0])}"
            for pattern, owners in entries if pattern != "*" and owners != catch_all[0]]


def test_codeowners_names_only_the_current_owner():
    assert codeowners_owners(ROOT) == {"nguyenquocduyloc"}


@check
def check_rule_3_lists_the_protected_paths(root: Path) -> list[str]:  # b
    from_codeowners = protected_paths(root)
    line = rule_list_line(root, 3)
    from_rule = names_in_rule(line)
    problems = []
    if from_codeowners - from_rule:
        problems.append(f"{CODEOWNERS} has lines for {sorted(from_codeowners - from_rule)} but the first line of "
                        f"{RULES} rule 3 does not name them (as backticked paths, or 'this file' for {RULES})")
    if from_rule - from_codeowners:
        problems.append(f"the first line of {RULES} rule 3 names {sorted(from_rule - from_codeowners)} but "
                        f"{CODEOWNERS} has no line for them")
    if problems:
        problems.append(f"the list line is {excerpt(line)!r}; keep the list on that one line and do not wrap it")
    return problems


@check
def check_codeowners_path_kinds(root: Path) -> list[str]:  # c
    """GitHub reads a trailing slash as "directories only". A file written with one protects nothing."""
    problems = []
    for pattern, _ in parse_codeowners(root):
        if pattern == "*":
            continue
        plain = pattern.strip("/")
        path = root / plain
        if not path.exists():  # a mutated copy holds only the governance files
            continue
        written_as_dir = pattern.endswith("/")
        if path.is_dir() != written_as_dir:
            advice = ("A trailing slash matches directories only, so this line would protect nothing"
                      if written_as_dir else "Write the directory with a trailing slash, as GitHub documents")
            problems.append(
                f"{CODEOWNERS}: the line for {pattern} writes {plain} as a "
                f"{'directory' if written_as_dir else 'file'}, but it is a "
                f"{'file' if written_as_dir else 'directory'} in the repo. {advice}.")
    return problems


@check
def check_rule_1_does_not_name_accounts(root: Path) -> list[str]:  # d
    text = rule_block(root, 1)
    leaked = sorted(owner for owner in codeowners_owners(root)
                    if re.search(rf"(?<![\w-])@?{re.escape(owner)}(?![\w-])", text, re.IGNORECASE))
    if not leaked:
        return []
    return [f"{RULES} rule 1 names the account(s) {leaked}; the rules must not pin an account, because "
            f"the owner and access model live in the access decision. {CODEOWNERS} is the list of record."]


@check
def check_ci_job_names_match_the_ruleset(root: Path) -> list[str]:  # e
    names = ci_check_names(root)
    if names == EXPECTED_CI_CHECKS:
        return []
    return [f"{CI} produces the check names {sorted(names)} but the ruleset requires {sorted(EXPECTED_CI_CHECKS)} "
            "(EXPECTED_CI_CHECKS in tests/test_repo_governance.py): change the ruleset in GitHub, then this constant"]


@check
def check_merge_gates_are_named(root: Path) -> list[str]:  # f
    """The policy states the same two required gates wherever it is written, and the guard enforces
    them. A rename in one place must not leave the others describing a gate that no longer exists."""
    problems = []
    for rel, text in (
        (RULES, rule_block(root, 1)),
        (DECISIONS, read(root, DECISIONS)),
        (RUNBOOK, read(root, RUNBOOK)),
        (POLICY_RECORD, read(root, POLICY_RECORD)),
        (GUARD_SCRIPT, read(root, GUARD_SCRIPT)),
    ):
        for gate in ("ci-gate", "agent-review"):
            if not re.search(rf"(?<![\w-]){re.escape(gate)}(?![\w-])", text):
                problems.append(f"{rel} does not name the required merge gate {gate}")
    return problems


def sensitive_entries(root: Path) -> set[str]:
    return {line.split("#", 1)[0].strip() for line in read(root, SENSITIVE).splitlines()} - {""}


@check
def check_rules_restate_the_policy(root: Path) -> list[str]:  # g
    """Rules 1, 3 and 4 restate ADR 0054: the Tier 0 floor, the gate that covers a merge, the list that
    decides Tier 2, and the approval model. The ADR, the path list and the tier tool are the source."""
    problems = []
    tier_tool = read(root, REVIEW_TIER)
    limits = {}
    for constant in ("TIER_ONE_LINES", "TIER_TWO_LINES"):
        found = re.search(rf"^{constant} = (\d+)", tier_tool, re.MULTILINE)
        if not found:
            raise GovernanceError(f"{REVIEW_TIER}: no {constant} constant found")
        limits[constant] = found.group(1)
    rule_4 = " ".join(rule_block(root, 4).split())
    for needed in (f"at most {limits['TIER_ONE_LINES']} changed lines", "no sensitive path", "no deleted or renamed file"):
        if needed not in rule_4:
            problems.append(f"{RULES} rule 4 does not state the Tier 0 floor ({needed!r}, see {REVIEW_TIER} and {POLICY_RECORD})")
    tier_2, tier_1 = limits["TIER_TWO_LINES"], limits["TIER_ONE_LINES"]
    # Each tier's whole clause: its label, its triggers and its reviewer move together or the check fails.
    clauses = (
        "`template/tools/review_tier.py`",
        "the default branch's copies of both, not the PR's own, and `--head` set to the PR's head sha.",
        f"Tier 2 is any sensitive path, any deleted or renamed file, any binary file or more than {tier_2} changed lines: "
        "a fresh session (a new session with no memory of the build) in the reviewer role, plus a security lens and mechanical evidence.",
        f"Tier 1 (at most {tier_2} changed lines, no deleted or renamed file, and no other Tier 2 trigger) is any non-Markdown file or more than {tier_1} changed lines: "
        "an independent reviewer (different role from the builder) in a fresh session (a new session with no memory of the build) using a model at least as strong as the builder's and at least at the `medium` floor, unless the user chooses a reviewer under ADR 0054's recorded-acceptance rule.",
        f"Tier 0 is everything else (a Markdown-only change of at most {tier_1} changed lines with no sensitive path, "
        "no deleted or renamed file, and no binary file): the builder's self-check.",
    )
    for needed in clauses:
        if needed not in rule_4:
            problems.append(f"{RULES} rule 4 does not state this tier clause or trusted-tool rule ({needed!r}, see {REVIEW_TIER} and {POLICY_RECORD})")
    commands = " ".join(read(root, RULES).split())
    if "a builder never posts" in commands or "The reviewer posts that status (a builder only at Tier 0)" not in commands:
        problems.append(f"{RULES} must say the reviewer posts the review status and a builder only at Tier 0, not that a builder posts it or never does")
    rule_1 = " ".join(rule_block(root, 1).split())
    if "Tier 2 gate" in rule_1 or "at the PR's computed tier" not in rule_1:
        problems.append(f"{RULES} rule 1 must say the merge gate works at the PR's computed tier, not 'the Tier 2 gate'")
    if ("when the guard refuses (exit 2), fix the cause and retry" not in rule_1 or "when the cause is the owner's" not in rule_1
            or "On any other non-zero exit, do not retry blindly" not in rule_1):
        problems.append(f"{RULES} rule 1 must follow the runbook on the guard: on a refusal (exit 2) fix the cause and retry, or leave it to the owner "
                        "when the cause is the owner's; on any other non-zero exit do not retry blindly")
    rule_3 = " ".join(rule_block(root, 3).split())
    if not rule_3.startswith("3. Changes to the agent harness are Tier 2: "):
        problems.append(f"{RULES} rule 3 must say changes to the agent harness are Tier 2")
    if f"`{SENSITIVE}`" not in rule_3 or "decides which paths are sensitive" not in rule_3 or "decides what is Tier 2" in rule_3:
        problems.append(f"{RULES} rule 3 must say {SENSITIVE} decides which paths are sensitive, not what is Tier 2: its list line is only the harness part")
    if "deleted or renamed files, binary files and size (rule 4)" not in rule_3:
        problems.append(f"{RULES} rule 3 must say the tier also follows deleted or renamed files, binary files and size (rule 4)")
    missing = {"copier.yml", "tests/", "docs/decisions/"} - sensitive_entries(root)
    if missing:
        problems.append(f"{SENSITIVE} no longer lists {sorted(missing)}: update the example in {RULES} rule 3")
    if "required approvals are zero and no Code Owner review is required" not in rule_3:
        problems.append(f"{RULES} rule 3 must say required approvals are zero and no Code Owner review is required ({POLICY_RECORD})")
    if "provider/model named" not in rule_3:
        problems.append(f"{RULES} rule 3 must say the status names the reviewer's provider/model ({POLICY_RECORD})")
    if "no longer requires an owner approval" in rule_3:
        problems.append(f"{RULES} rule 3 still carries the stale owner-approval sentence")
    owners_file = " ".join(w for w in read(root, CODEOWNERS).split() if w != "#").lower()
    if "currently requires" in owners_file or "required approvals are zero and no code owner review is required" not in owners_file:
        problems.append(f"{CODEOWNERS} must say required approvals are zero and no Code Owner review is required, not that the ruleset requires one")
    decisions = " ".join(read(root, DECISIONS).split())
    if "Tier 2 gate" in decisions or "through the merge gate at the PR's computed tier" not in decisions:
        problems.append(f"{DECISIONS} must say an ordinary merge goes through the merge gate at the PR's computed tier, not a fixed tier's gate")
    for needed in (f"Tier 0 (at most {tier_1} changed lines, Markdown only, no sensitive path, no deleted or renamed file, no binary file) is the builder's self-check",
                   f"Tier 1 (no Tier 2 trigger, and either a non-Markdown file or more than {tier_1} changed lines) "
                   "needs an independent reviewer (different role from the builder) in a fresh session (a new session with no memory of the build), with a model at least as strong as the builder's and at least at the `medium` floor by default",
                   f"Tier 2 (more than {tier_2} lines, any sensitive path, any deleted or renamed file, or any binary file) "
                   "needs a fresh session (a new session with no memory of the build) in the reviewer role with the security lens and mechanical evidence"):
        if needed not in decisions:
            problems.append(f"{DECISIONS} must state this tier clause ({needed!r}, see rule 4 and {REVIEW_TIER}): Tier 1 has no Tier 2 trigger")
    runbook = " ".join(read(root, RUNBOOK).split())
    if "Edit the protected paths" in runbook or "`.github/sensitive-paths.txt` decides which paths are sensitive" not in runbook \
            or "decides the review tier" in runbook:
        problems.append(f"{RUNBOOK} must call the CODEOWNERS and rule 3 list the Code Owner list, and say {SENSITIVE} decides which paths are sensitive, not the tier")
    if "The tier also follows deleted or renamed files, binary files and size" not in runbook:
        problems.append(f"{RUNBOOK} must say the tier also follows deleted or renamed files, binary files and size, not only the path list")
    if "touches three places" not in runbook or "3. `.github/sensitive-paths.txt`: a harness path must match an entry there" not in runbook \
            or "The governance test enforces all three" not in runbook or "no test checks the third" in runbook:
        problems.append(f"{RUNBOOK} must list {SENSITIVE} as the third place to edit for a harness path, and say the governance test enforces all three")
    if "from the main checkout on the default branch, so it uses the default branch's copies of the tool and the path list against the PR's pinned head" not in runbook \
            or "review_tier.py --base origin/main --head <head sha> --sensitive" not in runbook:
        problems.append(f"{RUNBOOK} must say the review-tier command runs from the main checkout on the default branch, as rule 4 requires, "
                        "against the PR's pinned head, with `--head <head sha>` (the tool's default `HEAD` is main itself)")
    if "Without coverage, the tool can assign a tier below Tier 2, including Tier 0 for a small Markdown edit" not in runbook \
            or "Tier 1 by the tool" in runbook:
        problems.append(f"{RUNBOOK} must say that without coverage in {SENSITIVE} the tool can assign a tier below Tier 2, including Tier 0 for a small Markdown edit")
    if "only when it matches an entry in that file" not in runbook:
        problems.append(f"{RUNBOOK} must say a path is sensitive when it matches an entry (a prefix or a pattern) in {SENSITIVE}, not only when listed by name")
    policy = " ".join(read(root, POLICY_RECORD).split())
    if "required approvals are zero" not in policy or "required approvals are zero" not in rule_3:
        problems.append(f"{RULES} rule 3 and {POLICY_RECORD} must both say 'required approvals are zero'")
    return problems


_TIER_TOOL = None


def tier_tool():
    """The review-tier tool, loaded once from the real repository: only its matching code is used, never its
    data, so a mutated copy of the governance files is judged by the same rules the guard's parity test pins."""
    global _TIER_TOOL
    if _TIER_TOOL is None:
        from test_merge_guard import _load_review_tier  # loads the tool without leaving bytecode or sys.path behind
        _TIER_TOOL = _load_review_tier()
    return _TIER_TOOL


@pytest.mark.parametrize("sensitive_file", [SENSITIVE, "template/agents/sensitive-paths.txt"])
@pytest.mark.parametrize(("path", "entry", "floor_without_entry"), [
    ("evals/graders/check.py", "evals/graders/", 1),
    ("evals/evaluators/score.py", "evals/evaluators/", 1),
    ("src/security/permissions.py", "src/security/", 1),
    ("SECURITY.md", "SECURITY.md", 0),
])
def test_one_line_content_risk_is_tier_two(sensitive_file, path, entry, floor_without_entry):
    tool = tier_tool()
    patterns = tool.parse_patterns(read(ROOT, sensitive_file))
    changes = [tool.Change(status="M", path=path, added=1)]
    result = tool.compute_tier(changes, patterns)
    assert (result["tier"], result["lines"], result["sensitive"]) == (2, 1, [path])
    assert tool.compute_tier(changes, [p for p in patterns if p != entry])["tier"] == floor_without_entry


@pytest.mark.parametrize(("sensitive_file", "path"), [
    (SENSITIVE, "template/SECURITY.md"),
    (SENSITIVE, "template/docs/dev/explanation/merge-policy.md"),
    ("template/agents/sensitive-paths.txt", "docs/dev/explanation/merge-policy.md"),
])
def test_one_line_authority_text_entry_is_tier_two(sensitive_file, path):
    tool = tier_tool()
    patterns = tool.parse_patterns(read(ROOT, sensitive_file))
    changes = [tool.Change(status="M", path=path, added=1)]
    assert tool.compute_tier(changes, patterns)["tier"] == 2
    assert tool.compute_tier(changes, [pattern for pattern in patterns if pattern != path])["tier"] == 0


def paths_from_ls_files_z(raw: bytes) -> list[str]:
    """Paths from `git ls-files -z` output: NUL-separated and never quoted, so a name with non-ASCII characters
    (which plain `git ls-files` shows quoted, as "r\\303\\251sum\\303\\251.md") reaches the matcher as written."""
    return [os.fsdecode(path) for path in raw.split(b"\0") if path]


def tracked_files_under(directory: str, repo: Path = ROOT) -> list[str]:
    """Every file git tracks beneath a real directory of the repository (the real tree, not a mutated copy)."""
    done = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--", directory.rstrip("/") + "/"],
                          capture_output=True, check=False)
    if done.returncode != 0:
        raise GovernanceError(f"git ls-files {directory} failed: {done.stderr.decode(errors='replace').strip()}")
    return paths_from_ls_files_z(done.stdout)


@check
def check_harness_paths_are_sensitive(root: Path) -> list[str]:  # h
    """Every file of the harness must match an entry of the sensitive-path list, or a small Markdown edit to it
    could be Tier 0 (a builder's self-check). A harness path in CODEOWNERS or rule 3 is a file or a directory; for
    a directory every tracked file beneath it is judged, so `template/agents/*` (one level) fails as `template/agents/`
    does not. The same `matches` the tool applies decides."""
    tool = tier_tool()
    patterns = tool.parse_patterns(read(root, SENSITIVE))
    harness = {pattern.lstrip("/") for pattern, _ in parse_codeowners(root) if pattern != "*"}
    harness |= {token for token in backticked(rule_list_line(root, 3)) if token != SENSITIVE}
    if re.search(r"\bthis file\b", rule_list_line(root, 3), re.IGNORECASE):
        harness.add(RULES)
    problems = []
    for path in sorted(harness):
        if (ROOT / path.rstrip("/")).is_dir():
            files = tracked_files_under(path)
            if not files:
                raise GovernanceError(f"{path} is a directory with no tracked file; cannot judge its coverage")
        else:
            # a file written as a directory is check c's finding; judge its name here, not its slash
            files = [path.rstrip("/")]
        uncovered = [f for f in files if not any(tool.matches(pattern, f) for pattern in patterns)]
        if uncovered:
            shown = ", ".join(uncovered[:3]) + (f" and {len(uncovered) - 3} more" if len(uncovered) > 3 else "")
            problems.append(f"{SENSITIVE} has no entry matching {shown} (under the harness path {path}, named in {CODEOWNERS} "
                            f"or {RULES} rule 3): add one; without coverage the tool can assign a tier below Tier 2, "
                            "including Tier 0 for a small Markdown edit")
    return problems

CHECKS = {
    "a_codeowners_lines": check_codeowners_lines_share_one_owner_set,
    "b_rule_3_paths": check_rule_3_lists_the_protected_paths,
    "c_codeowners_path_kinds": check_codeowners_path_kinds,
    "d_rule_1_accounts": check_rule_1_does_not_name_accounts,
    "e_ci_job_names": check_ci_job_names_match_the_ruleset,
    "f_merge_gates": check_merge_gates_are_named,
    "g_rules_restate_policy": check_rules_restate_the_policy,
    "h_harness_paths_are_sensitive": check_harness_paths_are_sensitive,
}


# --- the real repo -------------------------------------------------------------------------------

@pytest.mark.parametrize("name", list(CHECKS))
def test_governance_lists_agree(name):
    problems = CHECKS[name](ROOT)
    assert not problems, "\n".join(problems)


# --- the helpers themselves ----------------------------------------------------------------------

STRICT_REVIEWER_CLASS = "openai/gpt-6.3-astra"
CLASS_DECLARATION = re.compile(
    r"(?im)^[ \t]*(?:[-*] +)?(?:\*\*)?(?:this repository's |the )?"
    r"strict-reviewer class(?:\*\*)?(?: is\b|:)"
)


def tracked_regular_files_under(root: Path, directory: str):
    from tests.test_retired_terms import _has_symlink_component

    index = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--stage", "-z", "--", directory],
        capture_output=True, check=True,
    ).stdout
    for entry in paths_from_ls_files_z(index):
        metadata, rel = entry.split("\t", 1)
        if metadata.split()[0] not in {"100644", "100755"} or _has_symlink_component(root, rel):
            continue
        file = root / rel
        if file.is_file():
            yield file


def strict_reviewer_class_declarations(root: Path) -> list[str]:
    return [
        file.relative_to(root).as_posix()
        for file in tracked_regular_files_under(root, "docs/maintainers")
        if file.suffix == ".md"
        for _ in CLASS_DECLARATION.finditer(file.read_text(encoding="utf-8"))
    ]


def shipped_reviewer_name_leaks(root: Path) -> list[str]:
    model_name = STRICT_REVIEWER_CLASS.split("/", 1)[1].encode()
    return [
        file.relative_to(root).as_posix()
        for file in tracked_regular_files_under(root, "template")
        if model_name in file.read_bytes().lower()
    ]


def test_strict_reviewer_class_has_one_maintainer_home_and_does_not_ship():
    assert strict_reviewer_class_declarations(ROOT) == [DECISIONS]
    assert f"This repository's strict-reviewer class is `{STRICT_REVIEWER_CLASS}`." in read(ROOT, DECISIONS)
    leaks = shipped_reviewer_name_leaks(ROOT)
    assert not leaks, f"Repository reviewer model appears under template/: {leaks}"


def test_reviewer_class_scan_ignores_untracked_files_and_symlink_components(tmp_path):
    root = tmp_path / "repo"
    nested = root / "template/nested"
    nested.mkdir(parents=True)
    leaf = nested / "models.md"
    leaf.write_text("Safe tracked text", encoding="utf-8")
    marker = tmp_path / "models.md"
    marker.write_text(STRICT_REVIEWER_CLASS, encoding="utf-8")
    (root / "template/linked.md").symlink_to(marker)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "template"], check=True)

    leaf.unlink()
    nested.rmdir()
    nested.symlink_to(tmp_path, target_is_directory=True)
    leak = root / "template/models.md"
    leak.write_text(STRICT_REVIEWER_CLASS, encoding="utf-8")
    assert shipped_reviewer_name_leaks(root) == []
    subprocess.run(["git", "-C", str(root), "add", "template/models.md"], check=True)
    assert shipped_reviewer_name_leaks(root) == ["template/models.md"]


def test_reviewer_class_scan_detects_a_conflicting_model(tmp_path):
    docs = tmp_path / "docs/maintainers"
    docs.mkdir(parents=True)
    (docs / "decisions.md").write_text(
        f"This repository's strict-reviewer class is `{STRICT_REVIEWER_CLASS}`.\n", encoding="utf-8",
    )
    (docs / "runbook.md").write_text("**Strict-reviewer class:** `example/other-reviewer`.\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "add", "docs"], check=True)
    assert strict_reviewer_class_declarations(tmp_path) == [DECISIONS, RUNBOOK]


def test_this_file_in_a_rule_counts_for_the_rules_file():
    assert RULES in names_in_rule("3. Edits need approval: `template/agents/`, this file, `CLAUDE.md`.")
    assert RULES not in names_in_rule("3. Edits need approval: `template/agents/`, `CLAUDE.md`.")
    assert {"template/agents", "CLAUDE.md"} <= names_in_rule("3. `template/agents/` and `CLAUDE.md`")


# --- the checks catch drift: one mutation per check, applied to a temporary copy ------------------

def copy_governance_files(dest: Path) -> Path:
    for rel in GOVERNANCE_FILES:
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dest / rel)
    return dest


def replace_once(root: Path, rel: str, old: str, new: str) -> None:
    text = (root / rel).read_text(encoding="utf-8")
    if old not in text:
        pytest.fail(f"mutation target {old!r} not found in {rel}: the file changed, update this mutation")
    (root / rel).write_text(text.replace(old, new, 1), encoding="utf-8")


def change_owner_on_one_codeowners_line(root: Path) -> None:
    for raw in (root / CODEOWNERS).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#") and not line.startswith("*"):
            pattern = line.split()[0]
            replace_once(root, CODEOWNERS, raw, f"{pattern} @other-owner")
            return
    pytest.fail("no non-catch-all CODEOWNERS line to mutate")


def add_a_path_to_codeowners(root: Path) -> None:
    owners = " ".join("@" + o for o in sorted(codeowners_owners(root)))
    with (root / CODEOWNERS).open("a", encoding="utf-8") as fh:
        fh.write(f"/docs/maintainers/runbook.md {owners}\n")


def unbacktick_a_path_in_rule_3(root: Path) -> None:
    first = rule_list_line(root, 3)
    protected = protected_paths(root)
    victim = next(t for t in sorted(backticked(first)) if t.strip("/") in protected)
    # Only the list line. A sub-bullet may name the same path again (`.github/CODEOWNERS` is), and that
    # must not rescue a path that dropped out of the list.
    replace_once(root, RULES, first, first.replace(f"`{victim}`", victim, 1))


def add_a_path_to_rule_3(root: Path) -> None:
    first = rule_list_line(root, 3)
    replace_once(root, RULES, first, first.replace("`template/agents/`", "`template/agents/`, `docs/maintainers/runbook.md`", 1))


def write_a_file_as_a_directory_in_codeowners(root: Path) -> None:
    replace_once(root, CODEOWNERS, "/AGENTS.md ", "/AGENTS.md/ ")


def name_an_account_in_rule_1(root: Path) -> None:
    block = rule_block(root, 1)
    handle = sorted(codeowners_owners(root))[0]
    replace_once(root, RULES, block, block + f"\n   - {handle} is exempt.")


def revert_rule_4_tier_0_floor(root: Path) -> None:
    replace_once(root, RULES, "a Markdown-only change of at most 50 changed lines with no sensitive path, no deleted or renamed file, and no binary file",
                 "Markdown-only changes")


def revert_rule_4_tier_1_and_2_triggers(root: Path) -> None:
    replace_once(root, RULES, "Tier 2 is any sensitive path, any deleted or renamed file, any binary file or more than 300 changed lines",
                 "Tier 2 is a risky change")


def revert_rule_4_tier_1_reviewer(root: Path) -> None:
    replace_once(root, RULES, "Tier 1 (at most 300 changed lines, no deleted or renamed file, and no other Tier 2 trigger) is any non-Markdown file or more than 50 changed lines: an independent reviewer (different role from the builder) in a fresh session (a new session with no memory of the build) using a model at least as strong as the builder's",
                 "Tier 1 an independent reviewer in a fresh session")


def relabel_rule_4_tier_2_as_tier_1(root: Path) -> None:
    replace_once(root, RULES, "Tier 2 is any sensitive path", "Tier 1 is any sensitive path")


def relabel_rule_4_tier_1_as_tier_0(root: Path) -> None:
    replace_once(root, RULES, "Tier 1 (at most 300", "Tier 0 (at most 300")


def drop_rule_4_security_lens(root: Path) -> None:
    replace_once(
        root,
        RULES,
        "any binary file or more than 300 changed lines: a fresh session (a new session with no memory of the build) in the reviewer role, plus a security lens and mechanical evidence.",
        "any binary file or more than 300 changed lines: a fresh session (a new session with no memory of the build) in the reviewer role with mechanical evidence.",
    )


def drop_rule_4_binary_files(root: Path) -> None:
    replace_once(root, RULES, "any binary file or more than 300", "more than 300")


def drop_rule_4_trusted_tool_copies(root: Path) -> None:
    replace_once(root, RULES, "run the tool with the default branch's copies of both, not the PR's own", "run the tool")


def require_code_owner_review_in_codeowners(root: Path) -> None:
    replace_once(root, CODEOWNERS, "# no Code Owner review is required:", "# Code Owner review is required:")


def runbook_lists_paths_by_name_only(root: Path) -> None:
    replace_once(root, RUNBOOK, "only when it matches an\nentry in that file (a directory prefix, an exact path or a pattern)", "only when it is listed there")


def revert_commands_tie_status_to_builder(root: Path) -> None:
    replace_once(root, RULES, "The reviewer posts that status (a builder only at Tier 0)", "A builder posts that status only at Tier 0")


def revert_commands_builder_posts(root: Path) -> None:
    replace_once(root, RULES, "which also waits for the review status. The reviewer posts that status (a builder only at Tier 0).",
                 "which also waits for the review status a builder never posts.")


def revert_rule_1_guard_refusal(root: Path) -> None:
    replace_once(root, RULES, "fix the cause and retry, or leave the merge to the owner when the cause is the owner's (rulesets, settings)",
                 "leave the merge to the owner")


def revert_rule_1_exit_2(root: Path) -> None:
    replace_once(root, RULES, "when the guard refuses (exit 2),", "when the guard refuses,")


def revert_rule_1_other_exits(root: Path) -> None:
    replace_once(root, RULES, " On any other non-zero exit, do not retry blindly: follow the runbook's Merge section.", "")


def revert_rule_3_status_description(root: Path) -> None:
    replace_once(root, RULES, "with the tier and the reviewer's provider/model named", "with the tier and reviewer named")


def revert_codeowners_ruleset_comment(root: Path) -> None:
    replace_once(root, CODEOWNERS, "# no Code Owner review is required:",
                 "# The ruleset `protect-main` currently requires review from Code Owners:")


def revert_decisions_tier_2_gate(root: Path) -> None:
    replace_once(root, DECISIONS, "the merge gate at the PR's computed tier", "the Tier 2 gate")


def revert_runbook_protected_paths(root: Path) -> None:
    replace_once(root, RUNBOOK, "`.github/sensitive-paths.txt` decides which paths are sensitive", "`.github/sensitive-paths.txt` decides the review tier")


def revert_rule_1_gate_wording(root: Path) -> None:
    replace_once(root, RULES, "the merge gate (`ci-gate` and `agent-review` at the PR's computed tier)", "the Tier 2 gate")


def revert_rule_3_sensitive_list_pointer(root: Path) -> None:
    replace_once(root, RULES, "decides which paths are sensitive", "decides what is Tier 2")


def revert_rule_3_tier_follows_more(root: Path) -> None:
    replace_once(root, RULES, " The tier also follows deleted or renamed files, binary files and size (rule 4).", "")


def revert_runbook_tier_follows_more(root: Path) -> None:
    replace_once(root, RUNBOOK, " The tier also follows deleted or renamed files,\nbinary files and size (see Merge).", "")


def revert_runbook_two_place_edit(root: Path) -> None:
    replace_once(root, RUNBOOK, "touches three places in one PR. The governance test enforces all three: it\ncompares the first two, and fails when a harness path in either matches no entry in the third:",
                 "is a two-place edit in one PR, because the governance test compares them:")


def revert_runbook_tier_command_location(root: Path) -> None:
    replace_once(root, RUNBOOK, ", from the main checkout on the\ndefault branch, so it uses the default branch's copies of the tool and the path list against the PR's pinned head.", ".")


def revert_runbook_tier_command_head(root: Path) -> None:
    replace_once(root, RUNBOOK, "--base origin/main --head <head sha> --sensitive", "--base origin/main --sensitive")


def revert_rule_4_head_flag(root: Path) -> None:
    replace_once(root, RULES, ", and `--head` set to the PR's head sha.", ".")


def revert_runbook_third_place_untested(root: Path) -> None:
    replace_once(root, RUNBOOK, "The governance test enforces all three: it\ncompares the first two, and fails when a harness path in either matches no entry in the third:",
                 "The governance test compares the first two; no test\nchecks the third:")


def remove_a_sensitive_entry(root: Path) -> None:
    replace_once(root, SENSITIVE, "template/agents/\n", "")


def make_a_sensitive_prefix_exact(root: Path) -> None:
    replace_once(root, SENSITIVE, "template/agents/\n", "template/agents\n")


def remove_the_github_entry(root: Path) -> None:
    replace_once(root, SENSITIVE, ".github/\n", "")


def narrow_a_sensitive_directory_to_one_level(root: Path) -> None:
    replace_once(root, SENSITIVE, "template/agents/\n", "template/agents/*\n")


def narrow_the_github_directory_to_one_level(root: Path) -> None:
    replace_once(root, SENSITIVE, ".github/\n", ".github/*\n")


def narrow_a_sensitive_directory_to_markdown(root: Path) -> None:
    replace_once(root, SENSITIVE, "template/agents/\n", "template/agents/**/*.md\n")


def revert_rule_3_tier_label(root: Path) -> None:
    replace_once(root, RULES, "Changes to the agent harness are Tier 2:", "Changes to the agent harness are Tier 1:")


def revert_decisions_gate_label(root: Path) -> None:
    replace_once(root, DECISIONS, "through the merge gate at the PR's computed tier", "through the Tier 1 gate")


def revert_decisions_tier_1_overlap(root: Path) -> None:
    replace_once(root, DECISIONS, "Tier 1 (no Tier 2 trigger, and either a non-Markdown file or more than 50 changed lines)\n  needs an independent reviewer (different role from the builder) in a fresh session (a new session with no memory of the build), with a model at least as strong as the builder's and at least at the `medium` floor by default.",
                 "Tier 1 (at most 300 lines, or any short non-Markdown change) needs an independent\n  reviewer in a fresh session;")


def relabel_decisions_tier_2_as_tier_1(root: Path) -> None:
    replace_once(root, DECISIONS, "Tier 2 (more than 300 lines", "Tier 1 (more than 300 lines")


def change_the_decisions_tier_0_threshold(root: Path) -> None:
    replace_once(root, DECISIONS, "Tier 0 (at most 50 changed lines", "Tier 0 (at most 100 changed lines")


def broaden_the_decisions_tier_1_trigger(root: Path) -> None:
    replace_once(root, DECISIONS, "either a non-Markdown file or more than 50", "either any file or more than 50")


def revert_runbook_fallback_tier(root: Path) -> None:
    replace_once(root, RUNBOOK, "Without coverage, the tool can assign a tier below Tier 2, including Tier 0 for a small\n   Markdown edit, so the test fails.",
                 "Without a match the path would be Tier 2 by rule and Tier 1 by the tool, so the test fails.")


def revert_rule_3_approval_sentence(root: Path) -> None:
    replace_once(root, RULES, "required approvals are zero and no Code Owner review is required (ADR 0054)",
                 "the repository policy no longer requires an owner approval. The owner changes the ruleset that currently requires Code Owner review")


MUTATIONS = {
    "one_codeowners_line_has_a_different_owner": (change_owner_on_one_codeowners_line, "a_codeowners_lines"),
    "codeowners_gains_a_path": (add_a_path_to_codeowners, "b_rule_3_paths"),
    "rule_3_loses_a_path": (unbacktick_a_path_in_rule_3, "b_rule_3_paths"),
    "rule_3_gains_a_path": (add_a_path_to_rule_3, "b_rule_3_paths"),
    "codeowners_writes_a_file_as_a_directory": (write_a_file_as_a_directory_in_codeowners, "c_codeowners_path_kinds"),
    "rule_1_names_an_account": (name_an_account_in_rule_1, "d_rule_1_accounts"),
    "ci_matrix_version_changes": (
        lambda r: replace_once(r, CI, 'python-version: "3.14", part: "1/3"', 'python-version: "3.12", part: "1/3"'), "e_ci_job_names"),
    "rule_4_loses_the_tier_0_floor": (revert_rule_4_tier_0_floor, "g_rules_restate_policy"),
    "rule_4_loses_the_tier_1_and_2_triggers": (revert_rule_4_tier_1_and_2_triggers, "g_rules_restate_policy"),
    "rule_4_loses_the_tier_1_reviewer": (revert_rule_4_tier_1_reviewer, "g_rules_restate_policy"),
    "rule_4_relabels_tier_2_as_tier_1": (relabel_rule_4_tier_2_as_tier_1, "g_rules_restate_policy"),
    "rule_4_relabels_tier_1_as_tier_0": (relabel_rule_4_tier_1_as_tier_0, "g_rules_restate_policy"),
    "rule_4_drops_the_security_lens": (drop_rule_4_security_lens, "g_rules_restate_policy"),
    "rule_4_drops_binary_files": (drop_rule_4_binary_files, "g_rules_restate_policy"),
    "rule_4_drops_the_trusted_tool_copies": (drop_rule_4_trusted_tool_copies, "g_rules_restate_policy"),
    "codeowners_requires_code_owner_review": (require_code_owner_review_in_codeowners, "g_rules_restate_policy"),
    "runbook_says_sensitive_means_listed_by_name": (runbook_lists_paths_by_name_only, "g_rules_restate_policy"),
    "commands_tie_the_status_to_the_builder": (revert_commands_tie_status_to_builder, "g_rules_restate_policy"),
    "commands_say_a_builder_posts_the_status": (revert_commands_builder_posts, "g_rules_restate_policy"),
    "rule_1_loses_the_guard_refusal_wording": (revert_rule_1_guard_refusal, "g_rules_restate_policy"),
    "rule_1_loses_the_exit_2_wording": (revert_rule_1_exit_2, "g_rules_restate_policy"),
    "rule_1_loses_the_other_exit_wording": (revert_rule_1_other_exits, "g_rules_restate_policy"),
    "rule_3_loses_the_other_tier_inputs": (revert_rule_3_tier_follows_more, "g_rules_restate_policy"),
    "runbook_loses_the_other_tier_inputs": (revert_runbook_tier_follows_more, "g_rules_restate_policy"),
    "runbook_calls_the_edit_two_place": (revert_runbook_two_place_edit, "g_rules_restate_policy"),
    "runbook_loses_the_tier_command_location": (revert_runbook_tier_command_location, "g_rules_restate_policy"),
    "runbook_tier_command_loses_the_head_flag": (revert_runbook_tier_command_head, "g_rules_restate_policy"),
    "rule_4_loses_the_head_flag": (revert_rule_4_head_flag, "g_rules_restate_policy"),
    "runbook_says_no_test_checks_the_third_place": (revert_runbook_third_place_untested, "g_rules_restate_policy"),
    "sensitive_list_loses_a_harness_directory": (remove_a_sensitive_entry, "h_harness_paths_are_sensitive"),
    "sensitive_list_makes_a_directory_prefix_exact": (make_a_sensitive_prefix_exact, "h_harness_paths_are_sensitive"),
    "sensitive_list_loses_the_github_prefix": (remove_the_github_entry, "h_harness_paths_are_sensitive"),
    "sensitive_list_narrows_a_directory_to_one_level": (narrow_a_sensitive_directory_to_one_level, "h_harness_paths_are_sensitive"),
    "sensitive_list_narrows_the_github_directory_to_one_level": (narrow_the_github_directory_to_one_level, "h_harness_paths_are_sensitive"),
    "sensitive_list_narrows_a_directory_to_markdown": (narrow_a_sensitive_directory_to_markdown, "h_harness_paths_are_sensitive"),
    "rule_3_calls_the_harness_tier_1": (revert_rule_3_tier_label, "g_rules_restate_policy"),
    "decisions_names_the_tier_1_gate": (revert_decisions_gate_label, "g_rules_restate_policy"),
    "decisions_tier_1_overlaps_tier_2": (revert_decisions_tier_1_overlap, "g_rules_restate_policy"),
    "decisions_relabels_tier_2_as_tier_1": (relabel_decisions_tier_2_as_tier_1, "g_rules_restate_policy"),
    "runbook_names_the_wrong_fallback_tier": (revert_runbook_fallback_tier, "g_rules_restate_policy"),
    "decisions_changes_the_tier_0_threshold": (change_the_decisions_tier_0_threshold, "g_rules_restate_policy"),
    "decisions_broadens_the_tier_1_trigger": (broaden_the_decisions_tier_1_trigger, "g_rules_restate_policy"),
    "rule_3_loses_the_status_description": (revert_rule_3_status_description, "g_rules_restate_policy"),
    "codeowners_claims_a_code_owner_ruleset": (revert_codeowners_ruleset_comment, "g_rules_restate_policy"),
    "decisions_names_the_tier_2_gate": (revert_decisions_tier_2_gate, "g_rules_restate_policy"),
    "runbook_loses_the_sensitive_list_pointer": (revert_runbook_protected_paths, "g_rules_restate_policy"),
    "rule_1_names_the_tier_2_gate": (revert_rule_1_gate_wording, "g_rules_restate_policy"),
    "rule_3_loses_the_sensitive_list_pointer": (revert_rule_3_sensitive_list_pointer, "g_rules_restate_policy"),
    "rule_3_claims_code_owner_review": (revert_rule_3_approval_sentence, "g_rules_restate_policy"),
    "merge_gate_name_changes": (
        lambda r: (r / RULES).write_text(read(r, RULES).replace("agent-review", "agent-review-renamed"), encoding="utf-8"),
        "f_merge_gates"),
}


def test_an_unmutated_copy_passes_every_check(tmp_path):
    root = copy_governance_files(tmp_path)
    assert {name: fn(root) for name, fn in CHECKS.items() if fn(root)} == {}


@pytest.mark.parametrize("mutation", list(MUTATIONS))
def test_each_check_fails_alone_on_its_own_kind_of_drift(tmp_path, mutation):
    edit, expected = MUTATIONS[mutation]
    root = copy_governance_files(tmp_path)
    edit(root)
    failing = {name: fn(root) for name, fn in CHECKS.items() if fn(root)}
    assert set(failing) == {expected}, f"mutation {mutation!r} should fail only {expected!r}, got: {failing}"
    broken = [p for problems in failing.values() for p in problems if p.startswith(FILE_PROBLEM)]
    assert not broken, f"mutation {mutation!r} broke a file instead of making two files disagree: {broken}"


# --- loud failures: a file that is missing, unreadable or empty must fail, never be skipped ---------

def all_problems(root: Path) -> list[str]:
    return [p for fn in CHECKS.values() for p in fn(root)]


@pytest.mark.parametrize("rel, content, expected", [
    (CODEOWNERS, None, "cannot be read"),
    (CI, None, "cannot be read"),
    (RULES, None, "cannot be read"),
    (RULES, b"\xff\xfe\x00", "cannot be read"),
    (POLICY_RECORD, None, "cannot be read"),
    (CI, "jobs: [unclosed", "not valid YAML"),
    (CI, "", "is not a YAML mapping"),
    (CODEOWNERS, "# only a comment\n", "no pattern lines"),
    (RULES, "# no rules here\n", "no '## Hard rules'"),
    (RULES, "## Hard rules\n1. a\n2. b\n", "no rule 3 under"),
    (RULES, "## Hard rules\n1. a\n2. b\n3. c\n", "no rule 4 after rule 3"),
    (CI, "jobs:\n  t:\n    name: t (${{ matrix.python-version }})\n", "has no matrix python-version"),
])
def test_a_missing_or_unreadable_file_fails_loudly(tmp_path, rel, content, expected):
    root = copy_governance_files(tmp_path)
    target = root / rel
    if content is None:
        target.unlink()
    elif isinstance(content, bytes):
        target.write_bytes(content)
    else:
        target.write_text(content, encoding="utf-8")
    hits = [p for p in all_problems(root) if expected in p]
    assert hits, f"expected a problem containing {expected!r}, got: {all_problems(root)}"
    assert all(rel in p for p in hits), hits
    assert all(p.startswith(FILE_PROBLEM) for p in hits), hits  # a broken file is never reported as drift


# --- the vacuous direction: no owners anywhere must fail, not pass as an empty set equal to an empty set

def test_codeowners_lines_with_no_owners_fail(tmp_path):
    root = copy_governance_files(tmp_path)
    lines = (root / CODEOWNERS).read_text(encoding="utf-8").splitlines()
    stripped = [l if not l.strip() or l.lstrip().startswith("#") else l.split()[0] for l in lines]
    (root / CODEOWNERS).write_text("\n".join(stripped) + "\n", encoding="utf-8")
    assert any("has no owners" in p for p in check_codeowners_lines_share_one_owner_set(root))


# --- things that are valid and must not be reported as drift ------------------------------------

def test_a_trailing_comment_on_a_codeowners_line_is_not_an_owner(tmp_path):
    root = copy_governance_files(tmp_path)
    lines = (root / CODEOWNERS).read_text(encoding="utf-8").splitlines()
    lines = [l + "  # harness file" if l.startswith("/CLAUDE.md") else l for l in lines]
    (root / CODEOWNERS).write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert any(l.endswith("# harness file") for l in lines), "the test did not edit the CLAUDE.md line"
    assert check_codeowners_lines_share_one_owner_set(root) == []
    assert check_rule_3_lists_the_protected_paths(root) == []


def test_rule_1_must_not_name_an_account(tmp_path):
    root = copy_governance_files(tmp_path)
    name_an_account_in_rule_1(root)
    assert any("names the account(s)" in p for p in check_rule_1_does_not_name_accounts(root))


def accented_repo(tmp_path: Path) -> Path:
    """A scratch repository tracking a covered file whose name has non-ASCII characters, with Git's default path
    quoting forced on (a user's or CI's config may differ)."""
    repo = tmp_path / "scratch"
    repo.mkdir()
    for args in (["init", "-q"], ["config", "core.quotepath", "true"]):
        subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
    target = repo / "template" / "agents" / "r\u00e9sum\u00e9.md"
    target.parent.mkdir(parents=True)
    target.write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True, capture_output=True)
    return repo


def test_a_covered_file_with_an_accented_name_is_judged_by_its_real_name(tmp_path):
    repo = accented_repo(tmp_path)
    files = tracked_files_under("template/agents/", repo)
    assert files == ["template/agents/r\u00e9sum\u00e9.md"]
    tool = tier_tool()
    assert all(tool.matches("template/agents/", f) for f in files)


def test_reading_paths_with_splitlines_would_miss_an_accented_name(tmp_path):
    """Mutation: the reader that check h used before (`git ls-files` split on lines) gets Git's quoted form, which no
    sensitive-path entry matches, so the accented regression case above would fail on it."""
    repo = accented_repo(tmp_path)
    done = subprocess.run(["git", "-C", str(repo), "ls-files", "--", "template/agents/"],
                          capture_output=True, text=True, check=True)
    quoted = done.stdout.splitlines()
    assert quoted != ["template/agents/r\u00e9sum\u00e9.md"], "Git did not quote the path; the scratch repo is not exercising the bug"
    assert not any(tier_tool().matches("template/agents/", f) for f in quoted)


def test_the_merge_guard_is_a_protected_path():
    assert GUARD_SCRIPT in protected_paths(ROOT)
    assert GUARD_SCRIPT in names_in_rule(rule_list_line(ROOT, 3))


def test_a_codeowners_line_must_match_the_file_or_directory_on_disk(tmp_path):
    root = copy_governance_files(tmp_path)
    (root / "template" / "agents").mkdir(parents=True)
    replace_once(root, CODEOWNERS, "/template/agents/", "/template/agents")
    assert any("writes template/agents as a file" in p for p in check_codeowners_path_kinds(root))
    replace_once(root, CODEOWNERS, "/AGENTS.md ", "/AGENTS.md/ ")
    assert any("writes AGENTS.md as a directory" in p for p in check_codeowners_path_kinds(root))
