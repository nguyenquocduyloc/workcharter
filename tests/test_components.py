"""Shared component and skill diagnostics through the generated project CLIs."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pytest

from test_template import generate, py

SKILLS = "agents/skills"
COMPONENTS = "agents/components"
COPY = "references/components/writing-rules.md"


@pytest.fixture(scope="module")
def pristine(tmp_path_factory):
    return generate(tmp_path_factory.mktemp("components") / "project", profile="lean")


@pytest.fixture
def project(tmp_path, pristine):
    return shutil.copytree(pristine, tmp_path / "project")


def tool(project, name, *args, status=0):
    result = py(project, f"tools/{name}.py", *args)
    assert result.returncode == status, result.stdout + result.stderr
    return result


def findings(project, code, *, status=0):
    result = tool(project, "check", "--strict", "--json", status=status)
    return [finding for finding in json.loads(result.stdout) if finding["code"] == code]


def seed_component(project, *consumers):
    data = "# Writing rules\r\n\r\nName the café.\r\n".encode()
    (project / COMPONENTS).mkdir(exist_ok=True)
    (project / COMPONENTS / "writing-rules.md").write_bytes(data)
    (project / COMPONENTS / "manifest.json").write_text(
        json.dumps({"writing-rules.md": list(consumers)}), encoding="utf-8")
    return data


def test_component_copies_sync_install_and_fail_check_on_drift(project, tmp_path):
    consumers = ("write-doc", "record-decision")
    data = seed_component(project, *consumers)
    copies = [f"{SKILLS}/{skill}/{COPY}" for skill in consumers]
    missing = findings(project, "component-drift", status=1)
    assert {(f["where"], f["level"]) for f in missing} == {(path, "error") for path in copies}
    assert copies[0] in tool(project, "sync_components", "--check", status=1).stderr
    assert not any((project / path).exists() for path in copies)

    tool(project, "sync_components")
    for path in copies:
        assert (project / path).read_bytes() == data
    tool(project, "sync_components", "--check")
    tool(project, "sync_agents")
    assert findings(project, "component-drift") == []

    installed = tmp_path / "standalone"
    installed.mkdir()
    tool(project, "install_skills", "--target", "agents", "--skill", consumers[0], "--project", str(installed))
    assert (installed / ".agents/skills" / consumers[0] / COPY).read_bytes() == data

    # Newline normalization would hide this hand edit.
    changed = project / copies[0]
    changed.write_bytes(data.replace(b"\r\n", b"\n"))
    tool(project, "sync_agents")
    drift = findings(project, "component-drift", status=1)
    assert [(f["where"], f["level"]) for f in drift] == [(copies[0], "error")]
    tool(project, "sync_components")
    assert changed.read_bytes() == data
    tool(project, "sync_agents")
    assert findings(project, "component-drift") == []


def test_asset_and_script_components_sync_to_skill_local_paths(project):
    paths = ("assets/plan.md", "scripts/plan-tool.py")
    payloads = (b"# Sample plan\n", b"print('sample')\n")
    for name, payload in zip(paths, payloads):
        source = project / COMPONENTS / name
        source.parent.mkdir(exist_ok=True)
        source.write_bytes(payload)
    (project / COMPONENTS / "manifest.json").write_text(
        json.dumps({name: ["write-doc"] for name in paths}), encoding="utf-8")
    copies = [project / SKILLS / "write-doc" / name for name in paths]
    tool(project, "sync_components")
    for copy, payload in zip(copies, payloads):
        assert copy.read_bytes() == payload
        copy.write_bytes(payload + b"\n")
    assert len(findings(project, "component-drift", status=1)) == 2
    tool(project, "sync_components", "--check", status=1)
    tool(project, "sync_components")
    tool(project, "sync_components", "--check")
    for copy, payload in zip(copies, payloads):
        assert copy.read_bytes() == payload


def test_component_manifest_rejects_symlink_destinations_before_writing(project, tmp_path):
    seed_component(project, "write-doc", "record-decision")
    outside = tmp_path / "outside"
    outside.mkdir()
    sentinel = outside / "writing-rules.md"
    sentinel.write_bytes(b"keep")
    vendored = project / SKILLS / "record-decision" / "references/components"
    vendored.parent.mkdir(exist_ok=True)
    vendored.symlink_to(outside, target_is_directory=True)

    errors = findings(project, "component-manifest", status=1)
    assert len(errors) == 1 and "uses a symlink" in errors[0]["msg"]
    assert "uses a symlink" in tool(project, "sync_components", status=1).stderr
    assert sentinel.read_bytes() == b"keep"
    assert not (project / SKILLS / "write-doc" / COPY).exists()


@pytest.mark.parametrize(
    ("component", "consumer", "diagnostic"),
    [
        ("../outside.md", "write-doc", "invalid component filename"),
        ("assets/../outside.md", "write-doc", "invalid component filename"),
        ("scripts/../outside.py", "write-doc", "invalid component filename"),
        ("scripts/outside.sh", "write-doc", "invalid component filename"),
        ("Outside.md", "write-doc", "invalid component filename"),
        ("writing-rules.md", "../outside", "invalid skill name"),
        ("writing-rules.md", "Outside", "invalid skill name"),
    ],
)
def test_component_manifest_rejects_invalid_names(project, component, consumer, diagnostic):
    existing = set((project / "agents").rglob("references/components"))
    data = seed_component(project, "write-doc")
    (project / "agents/outside.md").write_bytes(data)
    (project / COMPONENTS / "Outside.md").write_bytes(data)
    for path in ("agents/outside", f"{SKILLS}/Outside"):
        folder = project / path
        folder.mkdir()
        (folder / "SKILL.md").write_text("Fixture for manifest validation.\n", encoding="utf-8")
    (project / COMPONENTS / "manifest.json").write_text(
        json.dumps({"writing-rules.md": ["write-doc"], component: [consumer]}), encoding="utf-8",
    )
    errors = findings(project, "component-manifest", status=1)
    assert len(errors) == 1 and diagnostic in errors[0]["msg"]
    assert diagnostic in tool(project, "sync_components", "--check", status=1).stderr
    assert diagnostic in tool(project, "sync_components", status=1).stderr
    assert set((project / "agents").rglob("references/components")) == existing
    assert not (project / SKILLS / "write-doc" / COPY).exists()


@pytest.mark.parametrize("directory", [False, True], ids=["file", "directory"])
def test_standalone_install_refuses_source_symlinks(project, tmp_path, directory):
    outside = tmp_path / "outside"
    outside.mkdir()
    sentinel = outside / "rules.md"
    sentinel.write_text("Harmless fixture outside the skill.\n", encoding="utf-8")
    assets = project / SKILLS / "write-doc" / "assets"
    assets.mkdir(exist_ok=True)
    (assets / "alias").symlink_to(outside if directory else sentinel, target_is_directory=directory)
    installed = tmp_path / "standalone"
    destination = installed / ".agents/skills/write-doc"
    destination.mkdir(parents=True)
    previous = b"Previous install.\n"
    (destination / "SKILL.md").write_bytes(previous)

    args = ("--target", "agents", "--skill", "write-doc", "--project", str(installed), "--force")
    for flags in (("--dry-run",), ()):
        result = tool(project, "install_skills", *args, *flags, status=1)
        assert "source path is a symlink: assets/alias" in result.stdout
        assert list(destination.iterdir()) == [destination / "SKILL.md"]
        assert (destination / "SKILL.md").read_bytes() == previous
        assert list(destination.parent.iterdir()) == [destination]


def test_portable_paths_include_nested_assets_and_respect_scoped_opt_ins(project, tmp_path):
    skill = project / SKILLS / "write-doc"
    asset = skill / "assets/domain/plan.txt"
    asset.parent.mkdir(parents=True)
    (asset.parent / "local.txt").write_text("Local instructions.", encoding="utf-8")
    (asset.parent / "local rules.md").write_text("Local instructions.", encoding="utf-8")
    asset.write_text(
        "Read `agents/protocols/x.md`.\n"
        "If installed, read `agents/protocols/optional.md` (optional integration: work-tracker).\n"
        "Read `./local.txt`, then `../../../review-work/SKILL.md`.\n"
        "If installed, use `agents/protocols/optional.md` (optional integration: work-tracker) and read `agents/protocols/rules.md`.\n"
        "Read `AGENTS.md`.\n"
        "Read `agents/protocols/unnamed.md` (optional integration: ).\n",
        encoding="utf-8",
    )
    (asset.parent / "spaced-paths.txt").write_text(
        "Read `agents/protocols/my rules.md` and `../../../foo file.md`.\n"
        "Read `./local rules.md` and `local rules.md`.\n"
        "Read `agents/protocols/optional rules.md` (optional integration: work-tracker).\n"
        "See `https://example.org/guide with spaces`.\n",
        encoding="utf-8",
    )
    (skill / "assets/binary.dat").write_bytes(b"\x00`agents/protocols/binary.md`")
    outside = tmp_path / "other.txt"
    outside.write_text("`agents/protocols/outside.md`", encoding="utf-8")
    (skill / "assets/alias.txt").symlink_to(outside)
    tracked = project / SKILLS / "review-work" / "assets"
    tracked.mkdir(exist_ok=True)
    (tracked / "rules.txt").write_text("`agents/protocols/tracker.md`", encoding="utf-8")
    tool(project, "sync_agents")

    warnings = [f for f in findings(project, "skill-outside-path", status=1) if "/assets/" in f["where"]
             and f["where"].startswith((f"{SKILLS}/write-doc/", f"{SKILLS}/review-work/"))]
    assert [(f["where"], f["level"]) for f in warnings] == [
        (f"{SKILLS}/write-doc/assets/domain/plan.txt:{line}", "warn") for line in (1, 3, 4, 5, 6)
    ] + [(f"{SKILLS}/write-doc/assets/domain/spaced-paths.txt:1", "warn")] * 2
    assert {"agents/protocols/my rules.md", "../../../foo file.md"} == {
        f["msg"].split(": ", 1)[1].split("; ", 1)[0] for f in warnings[5:]
    }
    assert all("optional" not in f["msg"].split("; ", 1)[0] for f in warnings)


def test_custom_tracker_skill_migration_clears_path_warnings(project):
    changelog = (Path(__file__).resolve().parents[1] / "CHANGELOG.md").read_text()
    breaking = changelog.split("### Breaking", 1)[1].split("###", 1)[0]
    assert "`requires: work-tracker` under `metadata:`" in breaking
    assert "move required outside files into the skill folder" in breaking
    folder = project / SKILLS / "custom-tracker"
    folder.mkdir()
    entry = folder / "SKILL.md"
    header = "---\nname: custom-tracker\ndescription: Reads the work tracker policy.\n"
    body = "---\nRead `agents/protocols/lifecycle.md`. Keep records in work/items/.\n"
    entry.write_text(header + body)
    role = project / "agents/roles/builder/ROLE.md"
    role.write_text(role.read_text().replace("skills: []", "skills: [custom-tracker]"))
    tool(project, "sync_indexes")
    tool(project, "sync_agents")
    output = tool(project, "check", "--strict", status=1).stdout
    assert "WARN   skill-outside-path" in output
    assert "WARN   skill-bare-path" in output
    entry.write_text(header + "metadata:\n  requires: work-tracker\n" + body)
    tool(project, "sync_agents")
    tool(project, "check", "--strict")


def test_bare_skill_paths_require_a_repository_location_and_prose(project):
    folder = project / SKILLS / "write-doc"
    nested = folder / "references/domain"
    nested.mkdir(parents=True)
    (nested.parent / "local.md").write_text("# Local\n")
    source = nested / "paths.md"
    source.write_text(
        "Read from\n"
        "(agents/x.md), then work/research/: and ../local.md.\n"
        "See https://example.org/agents/x.md, www.example.org/work/research/, and https://example.org/?file=agents/x.md.\n"
        "Use 3/4, a/b, and/or, or tools/report with the speed in km/h. Ignore unknown/file.md.\n"
        "Use [agents/x.md](../local.md), `../local.md`, and `` `references/local.md` ``.\n"
        "Use `some text\n"
        "references/local.md` after the break.\n"
        "~~~~text\n"
        "agents/fenced.md\n"
        "~~~\n"
        "work/fenced/\n"
        "~~~~\n"
        "Now see references/local.md.\n"
        "> ~~~\n"
        "> agents/quoted.md\n"
        "> ~~~\n"
    )
    tool(project, "sync_agents")
    warnings = findings(project, "skill-bare-path", status=1)
    assert [(f["where"], f["msg"].rsplit(": ", 1)[1], f["level"]) for f in warnings] == [
        (f"{SKILLS}/write-doc/references/domain/paths.md:{line}", path, "warn")
        for line, path in [(2, "agents/x.md"), (2, "work/research/"), (2, "../local.md"), (13, "references/local.md")]
    ]

    # Making the path explicit routes it through the source-relative link check.
    source.write_text("Read [tracker policy](../../../../../agents/protocols/lifecycle.md).\n")
    tool(project, "sync_agents")
    assert [f["where"] for f in findings(project, "skill-portable", status=1)] == [
        f"{SKILLS}/write-doc/references/domain/paths.md:1"
    ]
    assert not findings(project, "broken-link", status=1)


@pytest.mark.parametrize("destination", [
    "../../../agents/AGENTS.md",
    "<../../../agents/AGENTS.md>",
    "<../../../agents/outside rules.md>",
])
def test_outside_markdown_links_fail_even_without_strict(project, destination):
    (project / "agents/outside rules.md").write_text("# Rules\n")
    entry = project / SKILLS / "write-doc/SKILL.md"
    entry.write_text(entry.read_text() + f"\nRead [rules]({destination}).\n")
    tool(project, "sync_agents")
    result = tool(project, "check", "--json", status=1)
    problems = [f for f in json.loads(result.stdout) if f["level"] in ("error", "warn")]
    assert [(f["code"], f["level"]) for f in problems] == [("skill-portable", "error")]


def test_wrapped_local_and_external_links_resolve(project):
    entry = project / SKILLS / "write-doc/SKILL.md"
    (entry.parent / "local rules.md").write_text("# Local\n")
    entry.write_text(entry.read_text() + "\n"
                     "Read [rules](<local rules.md>) and [self](<SKILL.md>).\n"
                     "See [web](<https://example.org/agents/x.md>) and [web](<//example.org/agents/x.md>).\n")
    tool(project, "sync_agents")
    tool(project, "check", "--strict")
    (entry.parent / "local rules.md").rename(entry.parent / "renamed.md")
    tool(project, "sync_agents")
    assert [f["code"] for f in findings(project, "broken-link", status=1)] == ["broken-link"]


@pytest.mark.parametrize("opener,indent", [
    ("~~~text", ""),
    ("- ~~~text", "  "),
    ("1. ```text", "   "),
    ("- - ~~~text", "    "),
    ("- > ~~~text", "  > "),
])
@pytest.mark.parametrize("fenced_text", ["agents/fenced.md", "plain text"])
def test_bare_paths_after_markdown_fences(project, opener, indent, fenced_text):
    entry = project / SKILLS / "write-doc/SKILL.md"
    closing = "```" if "```" in opener else "~~~"
    original = entry.read_text()
    text = f"\n{opener}\n{indent}{fenced_text}\n{indent}{closing}\n\nRead agents/protocols/lifecycle.md.\n"
    entry.write_text(original + text)
    tool(project, "sync_agents")
    warnings = findings(project, "skill-bare-path", status=1)
    expected_line = len((original + text).splitlines())
    assert [(f["where"], f["msg"].rsplit(": ", 1)[1]) for f in warnings] == [
        (f"{SKILLS}/write-doc/SKILL.md:{expected_line}", "agents/protocols/lifecycle.md")
    ]


def test_markdown_link_checks_resume_after_list_fence(project):
    entry = project / SKILLS / "write-doc/SKILL.md"
    entry.write_text(entry.read_text() + "\n- ~~~text\n  [example](missing.md)\n  ~~~\n\n"
                     "Read [rules](<../../../agents/AGENTS.md>).\n")
    tool(project, "sync_agents")
    errors = [f for f in json.loads(tool(project, "check", "--json", status=1).stdout)
              if f["level"] == "error"]
    assert [(f["code"], f["where"]) for f in errors] == [
        ("skill-portable", f"{SKILLS}/write-doc/SKILL.md:{len(entry.read_text().splitlines())}")
    ]


@pytest.mark.parametrize("fenced", [
    "- ~~~text\n  agents/fenced.md\n",
    "> ~~~text\n> agents/fenced.md\n",
    "- > ~~~text\n  > agents/fenced.md\n",
])
def test_bare_paths_after_fence_container_ends(project, fenced):
    entry = project / SKILLS / "write-doc/SKILL.md"
    entry.write_text(entry.read_text() + "\n" + fenced + "\nRead agents/protocols/lifecycle.md.\n")
    tool(project, "sync_agents")
    warnings = findings(project, "skill-bare-path", status=1)
    assert [(f["where"], f["msg"].rsplit(": ", 1)[1]) for f in warnings] == [
        (f"{SKILLS}/write-doc/SKILL.md:{len(entry.read_text().splitlines())}", "agents/protocols/lifecycle.md")
    ]


@pytest.mark.parametrize("text,expected", [
    ("Read _agents/protocols/lifecycle.md_ before starting.", ["agents/protocols/lifecycle.md"]),
    ("Read **agents/protocols/lifecycle.md** before starting.", ["agents/protocols/lifecycle.md"]),
    ("Read __work/research/__.", ["work/research/"]),
    ("Read _private/file_name_.md and _agents/x_.md_.", ["_private/file_name_.md", "agents/x_.md"]),
    ("Read _unknown/file_name.md_.", []),
    ("See //example.org/?file=agents/x.md.", []),
    ("See https://example.org/?file=agents/x.md.", []),
    ("Read [file](SKILL.md 'agents/x.md').", []),
    ('Read [file](SKILL.md "agents/x.md").', []),
    ("Read [file](SKILL.md (agents/x.md)).", []),
])
def test_bare_path_emphasis_urls_and_link_titles(project, text, expected):
    entry = project / SKILLS / "write-doc/SKILL.md"
    (entry.parent / "_private").mkdir()
    entry.write_text(entry.read_text() + f"\n{text}\n")
    tool(project, "sync_agents")
    warnings = findings(project, "skill-bare-path", status=int(bool(expected)))
    assert [f["msg"].rsplit(": ", 1)[1] for f in warnings] == expected


def test_long_non_url_text_does_not_stall_strict_check(project):
    asset = project / SKILLS / "write-doc/assets/sequence.txt"
    asset.parent.mkdir(exist_ok=True)
    asset.write_text("a" * 80_000)
    tool(project, "sync_agents")
    result = subprocess.run([sys.executable, "-B", "tools/check.py", "--strict"], cwd=project,
                            capture_output=True, text=True, timeout=4)
    assert result.returncode == 0, result.stdout + result.stderr


def test_write_skill_uses_portable_strict_validation_guidance(project):
    skill = project / SKILLS / "write-skill/SKILL.md"
    body = skill.read_text()
    assert "python3 tools/check.py --strict` (optional integration: health-check)" in body
    assert "agents/skills/<name>/SKILL.md" in body
    assert "where available" not in body
    how_to = project / "docs/dev/how-to/add-a-skill.md"
    assert "python3 tools/check.py --strict" in how_to.read_text()


def test_check_help_describes_note_summaries(project):
    help_text = tool(project, "check", "--help").stdout
    assert "summarize notes" in help_text
    assert "quiet on success" not in help_text


def test_shipped_token_estimates_include_routine_local_reads(project):
    counts = {
        "advisor-partner": 14,
        "case-breakdown": 1,
        "merge-work": 1,
        "orchestrate-work": 4,
        "progress-report": 1,
        "review-security": 1,
        "review-work": 1,
        "second-opinion": 1,
        "write-skill": 1,
    }
    totals = {f["where"]: f for f in findings(project, "skill-tokens")}
    for skill, count in counts.items():
        total = totals[f"{SKILLS}/{skill}/SKILL.md"]
        assert total["level"] == "note" and total["msg"].endswith(f", {count} declared reads)"), total
    assert not findings(project, "skill-normal-path")
    body = (project / SKILLS / "orchestrate-work/SKILL.md").read_text()
    reads = re.findall(r"^(?:- )?Normal-path read: `([^`]+)`$", body, re.M)
    assert set(reads) == {
        "references/review-tiers.md",
        "references/briefs.md",
        "assets/builder-brief.md",
        "references/components/quality-levels.md",
    }


@pytest.mark.parametrize("problem", ["clean", "warning", "error"])
def test_check_groups_notes_without_changing_findings_or_status(project, problem):
    entry = project / SKILLS / "write-doc/SKILL.md"
    if problem == "warning":
        entry.write_text(entry.read_text() + "\nRead agents/x.md and agents/y.md.\n")
    if problem == "error":
        entry.write_text(entry.read_text() + "\nSee [missing](missing.md).\n")
    tool(project, "sync_agents")
    for flags in ((), ("--strict",)):
        status = int(problem == "error" or problem == "warning" and bool(flags))
        data = json.loads(tool(project, "check", *flags, "--json", status=status).stdout)
        grouped = tool(project, "check", *flags, status=status).stdout.splitlines()
        by_code = defaultdict(list)
        for f in data:
            if f["level"] == "note":
                by_code[f["code"]].append(f["where"])
        assert [line for line in grouped if line.startswith("NOTE")] == [
            f"NOTE   {code:<16} {len(paths)} finding(s); example: {min(paths)} (use --verbose for detail)"
            for code, paths in sorted(by_code.items())
        ]
        verbose = tool(project, "check", *flags, "--verbose", status=status).stdout.splitlines()
        expected = [f"{f['level'].upper():<5}  {f['code']:<16} {f['where']}  {f['msg']}"
                    for f in data if f["level"] != "info"]
        assert sorted(verbose[:-1]) == sorted(expected)
        assert [line for line in grouped if not line.startswith("NOTE")] == [
            line for line in verbose if not line.startswith("NOTE")
        ]


@pytest.mark.parametrize(
    ("body_length", "reference_length", "body_tokens", "over_budget"),
    [(3996, 7996, 999, False), (4000, 8000, 1000, False), (4001, 8001, 1001, True)],
    ids=["one-below", "exact", "one-above"],
)
def test_skill_sizes_character_boundaries(project, body_length, reference_length, body_tokens, over_budget):
    skill = project / SKILLS / "write-doc"
    entry = skill / "SKILL.md"
    _, header, _ = entry.read_text(encoding="utf-8").split("---", 2)
    entry.write_text(f"---{header}---\n" + "x" * body_length + "\n", encoding="utf-8")
    reference = skill / "references/boundary.txt"
    reference.parent.mkdir(exist_ok=True)
    reference.write_text("x" * reference_length + "\n", encoding="utf-8")
    tool(project, "sync_agents")

    prefix = f"{SKILLS}/write-doc/"
    sizes = [f for f in findings(project, "skill-size") if f["where"].startswith(prefix)]
    paths = ["SKILL.md", "references/boundary.txt"] if over_budget else []
    assert [(f["where"], f["level"]) for f in sizes] == [(prefix + path, "note") for path in paths]
    totals = findings(project, "skill-tokens")
    assert any(f["where"] == prefix + "SKILL.md" and f"body ~{body_tokens}," in f["msg"] for f in totals)


def test_skill_sizes_use_tokens_and_normal_path_counts_unique_declared_reads(project):
    skill = project / SKILLS / "write-doc"
    entry = skill / "SKILL.md"
    _, header, _ = entry.read_text(encoding="utf-8").split("---", 2)
    details = skill / "references/domain"
    details.mkdir(parents=True)
    (details / "usual.txt").write_text("abc " * 30, encoding="utf-8")
    (details / "conditional.txt").write_text("abc " * 1600, encoding="utf-8")
    long_line = "abc " * 1000
    entry.write_text(
        f"---{header}---\n{long_line}\n"
        "Normal-path read: `references/domain/usual.txt`\n"
        "- Normal-path read: `references/domain/usual.txt`\n"
        "Normal-path read: `references/domain/missing.txt`\n",
        encoding="utf-8",
    )
    tool(project, "sync_agents")
    prefix = f"{SKILLS}/write-doc/"
    sizes = findings(project, "skill-size")
    assert [(f["where"], f["level"]) for f in sizes if f["where"].startswith(prefix)] == [
        (prefix + "SKILL.md", "note"), (prefix + "references/domain/conditional.txt", "note"),
    ]
    totals = findings(project, "skill-tokens")
    assert len(totals) == len(list((project / SKILLS).glob("*/SKILL.md")))
    total = next(f for f in totals if f["where"] == prefix + "SKILL.md")
    assert total["msg"] == "normal path ~1387 tokens (body ~1347, 1 declared reads)"
    invalid = findings(project, "skill-normal-path")
    assert len(invalid) == 1 and "missing.txt" in invalid[0]["msg"]
    plain = tool(project, "check", "--strict").stdout
    assert plain.splitlines()[-1].startswith("ok ")
    assert "skill-tokens" in plain


def _write_and_check(project, text, status):
    entry = project / SKILLS / "write-doc/SKILL.md"
    entry.write_text(entry.read_text() + text)
    tool(project, "sync_agents")
    return entry, findings(project, "skill-bare-path", status=status)


def test_stray_backtick_does_not_hide_bare_paths_in_later_paragraphs(project):
    text = ("\nType the ` character to start code.\n\n"
            "Read agents/protocols/lifecycle.md first.\n\nThen run `x`.\n")
    entry, warnings = _write_and_check(project, text, 1)
    assert [f["msg"].rsplit(": ", 1)[1] for f in warnings] == ["agents/protocols/lifecycle.md"]
    assert warnings[0]["where"] == f"{SKILLS}/write-doc/SKILL.md:{len(entry.read_text().splitlines()) - 2}"


def test_inline_code_spanning_wrapped_lines_still_masks_paths(project):
    _write_and_check(project, "\nRun `tool agents/protocols/lifecycle.md\nand more` now.\n", 0)


def test_backtick_fence_info_string_cannot_contain_a_backtick(project):
    entry, warnings = _write_and_check(project, "\n```text `x`\nagents/protocols/lifecycle.md\n```\n", 1)
    assert [f["msg"].rsplit(": ", 1)[1] for f in warnings] == ["agents/protocols/lifecycle.md"]


def test_fence_in_list_in_quote_survives_bare_quote_line(project):
    text = "\n> - ~~~text\n>   agents/inside.md\n>\n>   agents/inside2.md\n>   ~~~\n\nRead agents/protocols/lifecycle.md.\n"
    entry, warnings = _write_and_check(project, text, 1)
    assert [f["msg"].rsplit(": ", 1)[1] for f in warnings] == ["agents/protocols/lifecycle.md"]


@pytest.mark.parametrize("shape", ["[x](" * 20_000, "[" * 80_000, "[x](" + "a" * 80_000])
def test_hostile_link_shaped_text_does_not_stall_check(project, shape):
    for name in ("assets/s.txt", "references/s.md"):
        target = project / SKILLS / "write-doc" / name
        target.parent.mkdir(exist_ok=True)
        target.write_text(shape)
    tool(project, "sync_agents")
    subprocess.run([sys.executable, "-B", "tools/check.py", "--strict"], cwd=project,
                   capture_output=True, text=True, timeout=15)


@pytest.mark.parametrize("path,body", [
    ("assets/notes.md", "See [rules](../../../AGENTS.md).\n"),
    ("references/deep/d.md", "See [rules](../../../../AGENTS.md).\n"),
])
def test_outside_links_in_assets_and_nested_references_fail_plain_check(project, path, body):
    target = project / SKILLS / "write-doc" / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body)
    tool(project, "sync_agents")
    problems = [f for f in json.loads(tool(project, "check", "--json", status=1).stdout) if f["level"] == "error"]
    assert [f["code"] for f in problems] == ["skill-portable"]


def test_outside_link_with_single_quoted_title_fails_plain_check(project):
    entry = project / SKILLS / "write-doc/SKILL.md"
    entry.write_text(entry.read_text() + "\nSee [r](../../AGENTS.md 'title').\n")
    tool(project, "sync_agents")
    problems = [f for f in json.loads(tool(project, "check", "--json", status=1).stdout) if f["level"] == "error"]
    assert [f["code"] for f in problems] == ["skill-portable"]


@pytest.mark.parametrize("declared,tracker_bound", [
    ("../../AGENTS.md", False),
    ("/etc/hosts", False),
    ("../../AGENTS.md", True),
])
def test_outside_normal_path_declaration_warns_only_in_portable_skills(project, declared, tracker_bound):
    entry = project / SKILLS / "write-doc/SKILL.md"
    text = entry.read_text()
    if tracker_bound:
        _, header, body = text.split("---", 2)
        text = f"---{header}metadata:\n  requires: work-tracker\n---{body}"
    entry.write_text(text + f"\nNormal-path read: `{declared}`\n")
    tool(project, "sync_agents")
    levels = [f["level"] for f in findings(project, "skill-normal-path", status=0 if tracker_bound else 1)]
    assert levels == ["note" if tracker_bound else "warn"]
