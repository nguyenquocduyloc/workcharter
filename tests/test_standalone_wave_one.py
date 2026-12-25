"""CB-08: exercise the reviewed bundles, their named files and fallback clauses."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from _text_oracles import assert_ordered_clauses, markdown_clauses, markdown_section
from _wave_one_clauses import BUNDLE_CLAUSES

TEMPLATE = Path(__file__).resolve().parents[1] / "template"
SKILLS = (
    "second-opinion", "write-doc", "case-breakdown", "progress-report",
    "record-decision", "model-domain", "research-question",
)

# Named files from the seven reviewed flows. General reference discovery is
# tracked by issue #161. These checks concern the specific shipped bundles.
REQUIRED_FILES = {
    "second-opinion": ("references/lens.md",),
    "write-doc": (),
    "case-breakdown": (
        "references/selection.md",
        "references/cases.md",
        "references/components/quality-levels.md",
        "references/lens-engineering.md",
        "references/lens-evidence.md",
        "references/lens-operations.md",
        "references/lens-rules.md",
        "references/lens-tests.md",
        "references/lens-trust.md",
        "references/lens-use.md",
        "references/method-adversarial-inputs.md",
        "references/method-cold-reader.md",
        "references/method-decision-table-bva.md",
        "references/method-diff-base-vs-head.md",
        "references/method-fail-on-base.md",
        "references/method-fault-injection-io.md",
        "references/method-hazop-deviation.md",
        "references/method-metamorphic-testing.md",
        "references/method-mutation.md",
        "references/method-pairwise.md",
        "references/method-premortem-plan.md",
        "references/method-property-based-testing.md",
        "references/method-refute-or-promote.md",
        "references/method-rule-consistency-audit.md",
        "references/method-scenario-tracing.md",
        "references/method-stride-trust-boundary.md",
        "references/method-tester.md",
        "references/method-traceability-matrix.md",
        "references/method-trusted-branch-reading.md",
    ),
    "progress-report": ("references/rules.md",),
    "record-decision": (),
    "model-domain": ("CREDITS.md",),
    "research-question": (),
}

INTEGRATION_NAME = re.compile(r"optional integration: ([a-z0-9-]+)")


def bundle_problems(skill: str, folder: Path) -> list[str]:
    problems = [
        f"missing named bundled file: {name}"
        for name in ("SKILL.md", *REQUIRED_FILES[skill])
        if not (folder / name).is_file()
    ]
    if problems:
        return problems
    documented = set()
    for name, clauses in BUNDLE_CLAUSES.items():
        owner, relative = name.split("/", 1)
        if owner != skill:
            continue
        text = (folder / relative).read_text(encoding="utf-8")
        documented.update(INTEGRATION_NAME.findall(" ".join(clauses)))
        try:
            assert_ordered_clauses(text, clauses)
            if skill == "record-decision":
                step = text.partition("\n5. ")[2].partition("\n6. ")[0]
                assert markdown_clauses("5. " + step) == clauses[2:5]
                assert markdown_clauses(markdown_section(text, "Stop and ask")) == clauses[-3:]
            if relative == "references/rules.md" and skill == "progress-report":
                assert markdown_clauses(markdown_section(text, "Optional integrations")) == clauses
        except AssertionError as error:
            problems.append(f"{relative}: reviewed clauses changed\n{error}")
    # Shared pages under references/components are written and reviewed at their source, for every skill
    # that carries them, so their fallbacks are not listed per skill here.
    body = "\n".join(p.read_text(encoding="utf-8") for p in sorted(folder.rglob("*.md"))
                     if p.name != "CREDITS.md" and p.parent.name != "components")
    for name in sorted(set(INTEGRATION_NAME.findall(body)) - documented):
        problems.append(f"no fallback check for optional integration: {name}")
    return problems


@pytest.mark.parametrize("skill", SKILLS)
def test_each_skill_ships_named_files_and_fallbacks_after_installing_alone(skill, tmp_path):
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
    problems = bundle_problems(skill, folder)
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


@pytest.mark.parametrize("skill", SKILLS)
def test_rendered_skills_keep_named_files_and_fallbacks(skill, full):
    problems = bundle_problems(skill, full / "agents/skills" / skill)
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize("dry_run", (False, True), ids=("install", "dry-run"))
@pytest.mark.parametrize("target", ("agents", "claude", "opencode"))
@pytest.mark.parametrize("linked_level", (0, 1, 2), ids=("target-parent", "skills-dir", "bundle-dir"))
def test_installer_refuses_linked_destination_before_staging(tmp_path, target, linked_level, dry_run):
    project = tmp_path / "project"
    outside = tmp_path / "outside"
    project.mkdir()
    outside.mkdir()
    relative = (f".{target}", "skills", "write-doc")
    linked = project.joinpath(*relative[:linked_level + 1])
    linked.parent.mkdir(parents=True, exist_ok=True)
    linked.symlink_to(outside, target_is_directory=True)
    command = [
        sys.executable, "-B", str(TEMPLATE / "tools/install_skills.py"), "--root", str(TEMPLATE),
        "--target", target, "--skill", "write-doc", "--project", str(project), "--force",
    ]
    if dry_run:
        command.append("--dry-run")
    result = subprocess.run(command, capture_output=True, text=True, timeout=20)
    assert result.returncode == 1, result.stdout + result.stderr
    assert f"destination path is a symlink: {linked.relative_to(project).as_posix()}" in (
        result.stdout + result.stderr
    )
    assert linked.is_symlink()
    assert list(outside.iterdir()) == []
    assert list(linked.parent.iterdir()) == [linked]
