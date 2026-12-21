"""CB-08: check the instructions and files that the standalone installer actually ships."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

TEMPLATE = Path(__file__).resolve().parents[1] / "template"
SKILLS = (
    "second-opinion", "write-doc", "case-breakdown", "progress-report",
    "record-decision", "model-domain", "research-question",
)

# Paths of local reads, including path arguments in inline commands. Prose in
# code spans (status names, column lists, and shell flags) is not a file read.
PATH = re.compile(
    r"(?<![\w/])(?:[A-Za-z]:)?(?:~/|/)?(?:[\w.*-]+/)*[\w.*-]+\.(?:md|py|sh|json|ya?ml|txt|toml|csv)(?=$|[\s:#])"
    r"|(?<![\w/])(?:[A-Za-z]:)?(?:~/|/)?(?:[a-z][\w.-]*/)+(?=$|\s)"
)
CODE = re.compile(r"`([^`]+)`( \(optional integration: [a-z0-9]+(?:-[a-z0-9]+)*\))?")
LINK = re.compile(r"\[[^\]\n]*\]\(([^)\s]+)\)")
INTEGRATION_NAME = re.compile(r"optional integration: ([a-z0-9-]+)")
FALLBACKS = {
    "second-opinion": (
        r"\(optional integration: advisor-partner\).*Otherwise work with the user directly in a fresh session",
        r"Without a plan, use the requester's question, facts and constraints",
    ),
    "write-doc": (
        r"\(optional integration: docs-tooling\).*Otherwise create a plain Markdown page",
        r"Otherwise update a hand-maintained index if present and check the page by reading it and following its links",
    ),
    "case-breakdown": (
        r"\(optional integration: project-review-policy\).*Otherwise use the local lenses, methods and quality levels",
        r"\(optional integration: orchestrate-work\) if available\. Otherwise use these ranks",
        r"\(optional integration: review-security\) if available\. Otherwise map new inputs, trust boundaries, secrets, authorization, and dependencies",
    ),
    "progress-report": (
        r"Read the plan the user supplies.*\(optional integration: advisor-partner\).*ask the user for the plan",
        r"\(optional integration: grant-authority\).*If the log is unavailable, use the plan",
        r"\(optional integration: forge\), verify local delivered files directly.*leave that evidence unverified",
    ),
    "record-decision": (
        r"\(optional integration: decision-record-tooling\).*Otherwise use the existing records folder or create a \*\*decisions\*\* folder",
        r"\(optional integration: escalation-protocol\) if available\. Otherwise.*return the proposal to your caller if delegated, or ask the human in your chat",
        r"Run the project check if available\. Otherwise read back the file",
        r"Before accepting or acting on a proposed irreversible, costly or security-relevant decision.*stop and route the proposal for human approval",
    ),
    "model-domain": (
        r"\(optional integration: workcharter-glossary\).*Without one, create or use a root-level \*\*GLOSSARY\.md\*\*",
        r"\(optional integration: glossary-owner\).*Without an assigned owner, edit the glossary directly",
        r"\(optional integration: record-decision\).*Otherwise offer the context, options, choice, reason and consequences",
    ),
    "research-question": (
        r"\(optional integration: model-domain\), or give the outside term, project term and meaning directly",
        r"\(optional integration: work-tracker\).*Otherwise use a requested path or an existing project research folder",
        r"If a file is requested with no specified path or research folder, write a new Markdown note in the working directory",
        r"If no file is needed, give the same sections in the reply",
    ),
}


def resolves_in_bundle(value: str, folder: Path, source: Path) -> bool:
    if Path(value).is_absolute() or value.startswith("~") or re.match(r"^[A-Za-z]:", value):
        return False
    for base in (source.parent, folder):
        if not (base / value).resolve().is_relative_to(folder):
            continue
        if any(p.resolve().is_relative_to(folder) and p.is_file() for p in base.glob(value)):
            return True
    return False


def missing_reads(folder: Path) -> list[str]:
    missing = []
    for source in sorted(folder.rglob("*.md")):
        for number, line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1):
            links = [target.split("#", 1)[0] for target in LINK.findall(line)
                     if not re.match(r"^(https?://|mailto:)", target)]
            # The import record's code spans name upstream files, not skill reads.
            spans = [] if source.name == "CREDITS.md" else CODE.findall(line)
            paths = [path for span, optional in spans if not optional for path in PATH.findall(span)]
            for value in links + paths:
                if value and not resolves_in_bundle(value, folder, source):
                    missing.append(f"{source.relative_to(folder)}:{number}: {value}")
    return missing


@pytest.mark.parametrize("skill", SKILLS)
def test_each_skill_has_local_reads_and_fallbacks_after_installing_alone(skill, tmp_path):
    project = tmp_path / "empty"
    project.mkdir()
    installed = subprocess.run(
        [sys.executable, "-B", str(TEMPLATE / "tools/install_skills.py"), "--root", str(TEMPLATE),
         "--target", "agents", "--skill", skill, "--project", str(project)],
        capture_output=True, text=True, timeout=20,
    )
    assert installed.returncode == 0, installed.stdout + installed.stderr
    parent = project / ".agents/skills"
    assert [p.name for p in parent.iterdir()] == [skill]
    assert list(project.iterdir()) == [project / ".agents"]

    folder = parent / skill
    problems = missing_reads(folder)
    body = "\n".join(p.read_text(encoding="utf-8") for p in sorted(folder.rglob("*.md"))
                     if p.name != "CREDITS.md")
    documented = set(INTEGRATION_NAME.findall(" ".join(FALLBACKS[skill])))
    for name in sorted(set(INTEGRATION_NAME.findall(body)) - documented):
        problems.append(f"no fallback check for optional integration: {name}")
    for fallback in FALLBACKS[skill]:
        if not re.search(fallback, body):
            problems.append(f"missing fallback: {fallback}")
    if installed.stderr:
        problems.append(installed.stderr.strip())
    assert not problems, "\n".join(problems)


def test_generated_wave_one_skills_are_portable_and_have_no_outside_path_notes(full):
    result = subprocess.run(
        [sys.executable, "-B", "tools/check.py", "--strict", "--json"], cwd=full,
        capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    prefixes = tuple(f"agents/skills/{skill}/" for skill in SKILLS)
    findings = [f for f in json.loads(result.stdout) if f["code"] == "skill-outside-path"
                and f["where"].startswith(prefixes)]
    research = (full / "agents/skills/research-question/SKILL.md").read_text(encoding="utf-8")
    assert not findings, findings
    assert not re.search(r"(?m)^\s*requires:", research.split("---", 2)[1])
