"""Shared component and skill diagnostics through the generated project CLIs."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pytest

import skill_paths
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
    """What check.py finds as in CI, where it writes nothing."""
    result = py(project, "tools/check.py", "--json", env={"CI": "true"})
    assert result.returncode == status, result.stdout + result.stderr
    return [finding for finding in json.loads(result.stdout) if finding["code"] == code]


def path_findings(project):
    """What the template asks of a skill that is installed alone."""
    return [{"code": f.code, "level": f.level, "where": f.where, "msg": f.msg} for f in skill_paths.findings(project)]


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
    missing = findings(project, "component-drift")
    assert {(f["where"], f["level"]) for f in missing} == {(path, "note") for path in copies}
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
    drift = findings(project, "component-drift")
    assert [(f["where"], f["level"]) for f in drift] == [(copies[0], "note")]
    kept = f"kept: {copies[0]} was edited by hand. Move the change to {COMPONENTS}/writing-rules.md, then delete the copy."
    assert kept in tool(project, "sync_components").stdout
    assert changed.read_bytes() != data, "a hand edit is never overwritten"
    assert f"NOTE   kept-file        {copies[0]}  was edited by hand." in tool(project, "check").stdout
    assert changed.read_bytes() != data
    changed.unlink()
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
    assert len(findings(project, "component-drift")) == 2
    tool(project, "sync_components", "--check", status=1)
    tool(project, "sync_components", "--force")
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
    tracked = project / SKILLS / "tracker-skill" / "assets"  # it requires the tracker
    tracked.mkdir(parents=True)
    (tracked.parent / "SKILL.md").write_text(
        "---\nname: tracker-skill\ndescription: Needs the tracker.\nmetadata:\n  requires: work-tracker\n---\nBody.\n")
    (tracked / "rules.txt").write_text("`agents/protocols/tracker.md`", encoding="utf-8")
    tool(project, "sync_agents")

    warnings = [f for f in path_findings(project) if f["code"] == "skill-outside-path" and "/assets/" in f["where"]
                and f["where"].startswith((f"{SKILLS}/write-doc/", f"{SKILLS}/tracker-skill/"))]
    assert [f["where"] for f in warnings] == [
        f"{SKILLS}/write-doc/assets/domain/plan.txt:{line}" for line in (1, 3, 4, 5, 6)
    ] + [f"{SKILLS}/write-doc/assets/domain/spaced-paths.txt:1"] * 2
    assert {"agents/protocols/my rules.md", "../../../foo file.md"} == {
        f["msg"].split(": ", 1)[1].split("; ", 1)[0] for f in warnings[5:]
    }
    assert all("optional" not in f["msg"].split("; ", 1)[0] for f in warnings)


def test_a_project_may_name_its_own_folders_in_its_own_skill(project):
    folder = project / SKILLS / "house-rules"
    folder.mkdir()
    (folder / "SKILL.md").write_text(
        "---\nname: house-rules\ndescription: Reads the project's rules.\n---\n"
        "Read `agents/protocols/lifecycle.md`. Keep records in work/items/.\n")
    (project / "scripts").mkdir()
    output = tool(project, "check").stdout
    assert "ERROR" not in output and "NOTE   skill  " not in output
    assert {f["code"] for f in path_findings(project)} == {"skill-outside-path", "skill-bare-path"}


def test_write_skill_uses_portable_strict_validation_guidance(project):
    # A portable skill names no repository commands or paths (agents/AGENTS.md). The generated how-to does.
    folder = project / SKILLS / "write-skill"
    text = "\n".join(path.read_text() for path in sorted(folder.rglob("*.md")))
    for repository_text in ("tools/", "check.py", "agents/skills/", "--strict", "--all", "--skill", "where available"):
        assert repository_text not in text, repository_text
    body = (folder / "SKILL.md").read_text()
    assert "where the project or the agent tool keeps its skills" in body
    assert "the project's skill check, if it has one" in body
    assert "else the checklist by hand" in body
    assert "[checklist](references/checklist.md)" in body
    how_to = (project / "docs/dev/how-to/add-a-skill.md").read_text()
    assert "python3 tools/check.py" in how_to and "agents/skills/<name>/SKILL.md" in how_to


def test_check_help_describes_note_summaries(project):
    help_text = tool(project, "check", "--help").stdout
    assert "one summary per note code" in help_text
    assert "quiet on success" not in help_text


def test_shipped_token_estimates_include_routine_local_reads(project):
    totals = {f["where"]: f for f in findings(project, "skill-tokens")}
    declared = {}
    for entry in sorted((project / SKILLS).glob("*/SKILL.md")):
        reads = set(re.findall(r"(?m)^(?:- )?Normal-path read: `([^`]+)`$", entry.read_text(encoding="utf-8")))
        total = totals[entry.relative_to(project).as_posix()]
        assert total["level"] == "note" and total["msg"].endswith(f", {len(reads)} declared reads)"), total
        declared[entry.parent.name] = reads
    assert set(declared) >= {"advisor-associate", "advisor-partner"}
    assert not findings(project, "skill-normal-path")


@pytest.mark.parametrize("problem", ["clean", "note", "error"])
def test_check_groups_notes_without_changing_findings_or_status(project, problem):
    entry = project / SKILLS / "write-doc/SKILL.md"
    if problem == "note":
        entry.write_text(entry.read_text() + "\nTODO: write this.\n\nTODO: and this.\n")
    if problem == "error":
        entry.write_text(entry.read_text() + "\nSee [missing](missing.md).\n")
    tool(project, "sync_agents")
    for flags in ((), ("--strict",)):  # the old option is accepted and changes nothing
        status = int(problem == "error")
        data = json.loads(tool(project, "check", *flags, "--json", status=status).stdout)
        grouped = tool(project, "check", *flags, status=status).stdout.splitlines()
        by_code = defaultdict(list)
        for f in data:
            if f["level"] == "note":
                by_code[f["code"]].append(f["where"])
        # This project is not in Git: that nothing was checked for secrets is said in full, not counted as a finding.
        unchecked = [f"NOTE   {f['code']:<16} {f['where']}  {f['msg']}" for f in data if f["code"] == "secret"]
        assert len(unchecked) == 1 and "nothing was checked" in unchecked[0]
        assert [line for line in grouped if line.startswith("NOTE")] == [
            line for code, paths in sorted(by_code.items()) for line in (unchecked if code == "secret" else [
                f"NOTE   {code:<16} {len(paths)} finding(s); example: {min(paths)} (use --verbose for detail)"])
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
    plain = tool(project, "check").stdout
    assert plain.splitlines()[-1].startswith("ok ")
    assert "skill-tokens" in plain


@pytest.mark.parametrize("declared", ["../../AGENTS.md", "/etc/hosts"])
def test_a_normal_path_read_outside_the_skill_is_a_note(project, declared):
    entry = project / SKILLS / "write-doc/SKILL.md"
    entry.write_text(entry.read_text() + f"\nNormal-path read: `{declared}`\n")
    assert [f["level"] for f in findings(project, "skill-normal-path")] == ["note"]


# ----------------------------------------------------------------- Markdown scanner regression corpus
# Every reproduction from the PR #167 review rounds 1 to 3, the earlier cold-reader cases and hostile inputs.
# A case appends text to files (`@` is write-doc's SKILL.md) or writes new files, then runs the plain check.
# Expected findings are (code, level, file, line, value). For appended text, the line counts from the
# first appended line; `None` means a finding without a line. `check.py` finds what is broken, `skill_paths.py` what
# would break in a skill that is installed alone. `check.py` must fail exactly when it finds something broken.
SCANNER_CODES = {"skill-bare-path", "skill-portable", "skill-outside-path", "skill-normal-path", "broken-link",
                 "link-outside-repo"}
ENTRY = "@"
WRITE_DOC = f"{SKILLS}/write-doc"
HOSTILE = {
    "long-word": "a" * 80_000,
    "open-links": "[x](" * 20_000,
    "open-brackets": "[" * 80_000,
    "open-link-long-destination": "[x](" + "a" * 80_000,
    "bracket-paren-pairs": "](" * 40_000,
    "angle-destinations": "[a](<" * 20_000,
    "open-titles": '[a](b "' * 20_000,
    "backslashes": "\\" * 80_000,
    "slashes": "x/" * 40_000,
    "url-long": "http://" + "a" * 80_000,
    "open-parens": "[x](a(" * 20_000,
    "backtick-run": "`" * 80_000,
    "backtick-pairs": "` " * 40_000,
    "backtick-ladder": " ".join("`" * k for k in range(1, 400)),
    "nested-parens": "[x](" + "(" * 40_000 + ")" * 40_000,
    "deep-quote": ">" * 40_000 + "\n" + ">\n" * 20_000,
    "deep-list": "- " * 20_000 + "\n" + "\n" * 20_000,
    "quote-over-deep-list": "> " + "- " * 20_000 + "\n" + ">\n" * 20_000,
    "fence-lines": "~~~\n" * 40_000,
    "list-fence-lines": "- ~~~\n" * 40_000,
    "link-openers-per-line": "[x](\n" * 40_000,
    "inactive-openers": "[" * 40_000 + "[a](#b)" * 20_000,
    "dash-markers": "- " * 30_000 + "x",
    "star-markers": "* " * 30_000 + "x",
}


def _case(name, append=None, files=None, expect=()):
    return pytest.param(append or {}, files or {}, list(expect), id=name)


def _bare(line, value, path=ENTRY):
    return ("skill-bare-path", "error", path, line, value)


def _portable(line, target, path=ENTRY):
    return ("skill-portable", "error", path, line, target)


SCANNER_CORPUS = [
    # Round 1, T1: wrapped and plain outside destinations are errors; wrapped local and web links are fine.
    _case("r1-t1-angle-outside", {ENTRY: "Read [rules](<../../../agents/AGENTS.md>).\n"},
          expect=[_portable(1, "<../../../agents/AGENTS.md>")]),
    _case("r1-t1-plain-outside", {ENTRY: "Read [rules](../../../agents/AGENTS.md).\n"},
          expect=[_portable(1, "../../../agents/AGENTS.md")]),
    _case("r1-t1-angle-outside-with-space", {ENTRY: "Read [rules](<../../../agents/outside rules.md>).\n"},
          files={"agents/outside rules.md": "# Rules\n"},
          expect=[_portable(1, "<../../../agents/outside rules.md>")]),
    _case("r1-t1-angle-titled-outside", {ENTRY: "Read [rules](<../../../agents/AGENTS.md> 'Rules').\n"},
          expect=[_portable(1, "<../../../agents/AGENTS.md>")]),
    _case("r1-t1-wrapped-local-and-web", {ENTRY: "Read [rules](<local rules.md>) and [self](<SKILL.md>).\n"
                                                 "See [web](<https://example.org/agents/x.md>) and "
                                                 "[web](<//example.org/agents/x.md>).\n"},
          files={f"{WRITE_DOC}/local rules.md": "# Local\n"}),
    _case("r1-t1-wrapped-local-missing", {ENTRY: "Read [rules](<local rules.md>).\n"},
          expect=[("broken-link", "error", ENTRY, 1, "<local rules.md>")]),
    # Round 1, T2: fences inside lists and quotes, with and without a path inside, resume checking after.
    *[
        _case(f"r1-t2-fence-{label}-{kind}",
              {ENTRY: f"{opener}\n{indent}{inside}\n{indent}{closer}\n\nRead agents/protocols/lifecycle.md.\n"},
              expect=[_bare(5, "agents/protocols/lifecycle.md")])
        for label, opener, indent, closer in [
            ("plain", "~~~text", "", "~~~"),
            ("list", "- ~~~text", "  ", "~~~"),
            ("ordered", "1. ```text", "   ", "```"),
            ("nested-list", "- - ~~~text", "    ", "~~~"),
            ("list-quote", "- > ~~~text", "  > ", "~~~"),
            ("tab-list", "-\t~~~text", "\t", "~~~"),
        ]
        for kind, inside in [("path", "agents/fenced.md"), ("text", "plain text")]
    ],
    _case("r1-t2-link-after-list-fence", {ENTRY: "- ~~~text\n  [example](missing.md)\n  ~~~\n\n"
                                                 "Read [rules](<../../../agents/AGENTS.md>).\n"},
          expect=[_portable(5, "<../../../agents/AGENTS.md>")]),
    *[
        _case(f"r1-t2-container-ends-{label}", {ENTRY: fenced + "\nRead agents/protocols/lifecycle.md.\n"},
              expect=[_bare(4, "agents/protocols/lifecycle.md")])
        for label, fenced in [
            ("list", "- ~~~text\n  agents/fenced.md\n"),
            ("quote", "> ~~~text\n> agents/fenced.md\n"),
            ("list-quote", "- > ~~~text\n  > agents/fenced.md\n"),
        ]
    ],
    # Round 1, T3: emphasis, URLs and link titles.
    _case("r1-t3-underscore-emphasis", {ENTRY: "Read _agents/protocols/lifecycle.md_ before starting.\n"},
          expect=[_bare(1, "agents/protocols/lifecycle.md")]),
    _case("r1-t3-bold", {ENTRY: "Read **agents/protocols/lifecycle.md** before starting.\n"},
          expect=[_bare(1, "agents/protocols/lifecycle.md")]),
    _case("r1-t3-strong-underscore-dir", {ENTRY: "Read __work/research/__.\n"}, expect=[_bare(1, "work/research/")]),
    _case("r1-t3-literal-underscores", {ENTRY: "Read _private/file_name_.md and _agents/x_.md_.\n"},
          files={f"{WRITE_DOC}/_private/keep.txt": "kept\n"},
          expect=[_bare(1, "_private/file_name_.md"), _bare(1, "agents/x_.md")]),
    _case("r1-t3-unknown-emphasis", {ENTRY: "Read _unknown/file_name.md_.\n"}),
    _case("r1-t3-network-path-url", {ENTRY: "See //example.org/?file=agents/x.md.\n"}),
    _case("r1-t3-https-query", {ENTRY: "See https://example.org/?file=agents/x.md.\n"}),
    _case("r1-t3-single-quoted-title", {ENTRY: "Read [file](SKILL.md 'agents/x.md').\n"}),
    _case("r1-t3-double-quoted-title", {ENTRY: 'Read [file](SKILL.md "agents/x.md").\n'}),
    _case("r1-t3-paren-title", {ENTRY: "Read [file](SKILL.md (agents/x.md)).\n"}),
    # Earlier cold-reader cases: location rules, explicit relative paths, source-relative links, annotations.
    _case("cold-location-and-prose", files={
        f"{WRITE_DOC}/references/local.md": "# Local\n",
        f"{WRITE_DOC}/references/domain/paths.md": (
            "Read from\n"
            "(agents/x.md), then work/research/: and ../local.md.\n"
            "See https://example.org/agents/x.md, www.example.org/work/research/, and "
            "https://example.org/?file=agents/x.md.\n"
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
        )},
        expect=[_bare(line, value, f"{WRITE_DOC}/references/domain/paths.md") for line, value in
                [(2, "agents/x.md"), (2, "work/research/"), (2, "../local.md"), (13, "references/local.md")]]),
    _case("cold-source-relative-link", files={
        f"{WRITE_DOC}/references/domain/paths.md":
            "Read [tracker policy](../../../../../agents/protocols/lifecycle.md).\n"},
        expect=[_portable(1, "../../../../../agents/protocols/lifecycle.md",
                          f"{WRITE_DOC}/references/domain/paths.md")]),
    _case("cold-root-slash-link", {ENTRY: "Read [rules](/agents/AGENTS.md).\n"},
          expect=[_portable(1, "/agents/AGENTS.md")]),
    _case("cold-backticked-outside", {ENTRY: "Read `agents/protocols/lifecycle.md` first.\n"},
          expect=[("skill-outside-path", "error", ENTRY, 1, "agents/protocols/lifecycle.md")]),
    _case("cold-annotated-backticked", {ENTRY: "Read `agents/protocols/lifecycle.md` "
                                               "(optional integration: work-tracker) when available.\n"}),
    _case("cold-annotated-bare-still-warns", {ENTRY: "Read agents/protocols/lifecycle.md "
                                                     "(optional integration: work-tracker).\n"},
          expect=[_bare(1, "agents/protocols/lifecycle.md")]),
    # Round 2, N1: a stray backtick never pairs across a blank line.
    _case("r2-n1-stray-backtick-paragraphs", {ENTRY: "Type the ` character to start code.\n\n"
                                                     "Read agents/protocols/lifecycle.md first.\n\nThen run `x`.\n"},
          expect=[_bare(3, "agents/protocols/lifecycle.md")]),
    _case("r2-n1-wrapped-code-span", {ENTRY: "Run `tool agents/protocols/lifecycle.md\nand more` now.\n"}),
    # Round 2, N2: outside links in assets, nested references and titled links fail the plain check.
    _case("r2-n2-asset-link", files={f"{WRITE_DOC}/assets/notes.md": "See [rules](../../../AGENTS.md).\n"},
          expect=[_portable(1, "../../../AGENTS.md", f"{WRITE_DOC}/assets/notes.md")]),
    _case("r2-n2-nested-reference-link",
          files={f"{WRITE_DOC}/references/deep/d.md": "See [rules](../../../../AGENTS.md).\n"},
          expect=[_portable(1, "../../../../AGENTS.md", f"{WRITE_DOC}/references/deep/d.md")]),
    _case("r2-n2-single-quoted-title", {ENTRY: "See [r](../../AGENTS.md 'title').\n"},
          expect=[_portable(1, "../../AGENTS.md")]),
    # Round 2, N4 and N5: a bare ">" line stays in a quoted fence; a backtick info string is no fence.
    _case("r2-n4-quote-list-fence-blank", {ENTRY: "> - ~~~text\n>   agents/inside.md\n>\n>   agents/inside2.md\n"
                                                  ">   ~~~\n\nRead agents/protocols/lifecycle.md.\n"},
          expect=[_bare(7, "agents/protocols/lifecycle.md")]),
    _case("r2-n5-backtick-info-string", {ENTRY: "```text `x`\nagents/protocols/lifecycle.md\n```\n"},
          expect=[_bare(2, "agents/protocols/lifecycle.md")]),
    # Round 3, T2: a quoted marker inside an outer fence does not close it.
    *[
        _case(f"r3-t2-quoted-marker-{label}",
              {ENTRY: f"~~~md\n{inner}\n~~~\nRead agents/x.md.\nRead [rule](../../AGENTS.md).\n"},
              expect=[_bare(4, "agents/x.md"), _portable(5, "../../AGENTS.md")])
        for label, inner in [("tilde", "> ~~~"), ("text", "> txt"), ("list", "- ~~~"), ("backtick", "> ```")]
    ],
    # Round 3, T1: query and fragment characters never hide an outside link.
    _case("r3-t1-query-dollar", {ENTRY: "Read [rules](../../AGENTS.md?price=$5).\n"},
          expect=[_portable(1, "../../AGENTS.md?price=$5")]),
    _case("r3-t1-query-control", {ENTRY: "Read [rules](../../AGENTS.md?price=5).\n"},
          expect=[_portable(1, "../../AGENTS.md?price=5")]),
    _case("r3-t1-fragment-braces", {ENTRY: "Read [rules](../../AGENTS.md#{x}).\n"},
          expect=[_portable(1, "../../AGENTS.md#{x}")]),
    _case("r3-t1-local-query", {ENTRY: "Read [self](SKILL.md?x=$1#top).\n"}),
    _case("r3-t1-placeholder-skipped", {ENTRY: "Read [page]({{url}}).\n"}),
    _case("r3-t1-missing-with-query", {ENTRY: "Read [gone](missing.md?x=1).\n"},
          expect=[("broken-link", "error", ENTRY, 1, "missing.md?x=1")]),
    # Round 3, N3a: no length cap drops a valid link, on either side of the old limits.
    *[
        _case(f"r3-n3a-{label}-{size}", {ENTRY: text.format(pad="x" * size) + "\n"},
              expect=[_portable(1, target.format(pad="x" * size))])
        for label, text, target in [
            ("label", "[{pad}](../../AGENTS.md)", "../../AGENTS.md"),
            ("title", '[r](../../AGENTS.md "{pad}")', "../../AGENTS.md"),
            ("destination", "[r](../../AGENTS.md#{pad})", "../../AGENTS.md#{pad}"),
        ]
        for size in (200, 201, 301, 5000)
    ],
    *[
        _case(f"r3-n3a-readme-{size}", {"README.md": "[" + "a" * size + "](nonexistent.md)\n"},
              expect=[("broken-link", "error", "README.md", 1, "nonexistent.md")])
        for size in (200, 201)
    ],
    # Round 3, N1: code spans stay inside one list item, quote or heading.
    _case("r3-n1-list-items", {ENTRY: "Type a ` character.\n- Read agents/protocols/lifecycle.md first.\n"
                                      "- Then run `x`.\n"},
          expect=[_bare(2, "agents/protocols/lifecycle.md")]),
    _case("r3-n1-quote", {ENTRY: "Type a ` character.\n> Read agents/protocols/lifecycle.md first.\n"
                                 "> Then run `x`.\n"},
          expect=[_bare(2, "agents/protocols/lifecycle.md")]),
    _case("r3-n1-heading", {ENTRY: "Type a ` character.\n# Read agents/protocols/lifecycle.md\nThen run `x`.\n"},
          expect=[_bare(2, "agents/protocols/lifecycle.md")]),
    _case("r3-n1-nested-items", {ENTRY: "- a ` b\n  - Read agents/protocols/lifecycle.md\n  - c `d`\n"},
          expect=[_bare(2, "agents/protocols/lifecycle.md")]),
    _case("r3-n1-item-paragraphs", {ENTRY: "- a ` b\n\n  Read agents/protocols/lifecycle.md\n\n  `c`\n"},
          expect=[_bare(3, "agents/protocols/lifecycle.md")]),
    _case("r3-n1-item-continuation", {ENTRY: "- run `tool\n  agents/protocols/lifecycle.md` now\n"}),
    _case("r3-n1-lazy-continuation", {ENTRY: "- run `tool\nagents/protocols/lifecycle.md` now\n"}),
    # Round 3, R3-1: an in-folder declaration with ".." is a note; one that leaves the folder warns.
    _case("r3-r31-in-folder-parent", {f"{SKILLS}/write-skill/SKILL.md":
                                      "Normal-path read: `references/../references/checklist.md`\n"},
          expect=[("skill-normal-path", "note", f"{SKILLS}/write-skill/SKILL.md", None,
                   "references/../references/checklist.md")]),
    _case("r3-r31-escaping-parent", {ENTRY: "Normal-path read: `../../AGENTS.md`\n"},
          expect=[("skill-normal-path", "note", f"{WRITE_DOC}/SKILL.md", None, "../../AGENTS.md"),
                  ("skill-outside-path", "error", ENTRY, 1, "../../AGENTS.md")]),
    # Round 3, R3-2: a network-path URL is a web URL in a code span too.
    _case("r3-r32-network-path-code-span", {ENTRY: "See `//example.org/?file=agents/x.md`.\n"}),
    # Round 4, F1: a thematic break or setext underline ends a paragraph, so a stray backtick cannot pair across it.
    *[
        _case(f"r4-f1-{kind}-{label}", {path: text.format(rule=rule)},
              expect=[(code, "error", path, 3, value)])
        for label, rule in [("stars", "***"), ("underscores", "___"), ("dashes", "---"), ("equals", "==="),
                            ("spaced-underscores", "_ _ _"), ("spaced-dashes", "- - -"), ("spaced-stars", "* * *")]
        for kind, path, text, code, value in [
            ("bare", ENTRY, "Type the ` key.\n{rule}\nRead agents/protocols/lifecycle.md first, then `x`.\n",
             "skill-bare-path", "agents/protocols/lifecycle.md"),
            ("skill-link", ENTRY, "Type the ` key.\n{rule}\nRead [rules](../../AGENTS.md) first, then `x`.\n",
             "skill-portable", "../../AGENTS.md"),
            ("readme-link", "README.md", "Press the ` key.\n{rule}\nSee [guide](missing.md) and `x`.\n",
             "broken-link", "missing.md"),
        ]
    ],
    *[
        _case(f"r4-f1-{label}", {ENTRY: text}, expect=[_bare(3, "agents/protocols/lifecycle.md")])
        for label, text in [
            ("list-stars", "- Type the ` key.\n  ***\n  Read agents/protocols/lifecycle.md, then `x`.\n"),
            ("list-dashes", "- Type the ` key.\n  ---\n  Read agents/protocols/lifecycle.md, then `x`.\n"),
            ("list-spaced-dashes", "- Type the ` key.\n  - - -\n  Read agents/protocols/lifecycle.md, then `x`.\n"),
            ("quote-dashes", "> Type the ` key.\n> ---\n> Read agents/protocols/lifecycle.md, then `x`.\n"),
            ("quote-equals", "> Type the ` key.\n> ===\n> Read agents/protocols/lifecycle.md, then `x`.\n"),
            ("quote-underscores", "> Type the ` key.\n> ___\n> Read agents/protocols/lifecycle.md, then `x`.\n"),
        ]
    ],
    _case("r4-f1-thematic-break-is-no-list", {ENTRY: "* * *\n      agents/indented.md\n"}),
    # Round 4, F2: placeholder characters never hide an outside link from the portability check.
    *[
        _case(f"r4-f2-{label}", {ENTRY: f"Read [rules]({target}).\n"}, expect=[_portable(1, target)])
        for label, target in [("dollar", "../../$x/../AGENTS.md"), ("open-brace", "../../{x/../AGENTS.md"),
                              ("close-brace", "../../x}/../AGENTS.md"), ("braces", "../../{x}/../AGENTS.md"),
                              ("star", "../../AGENTS.md*"), ("less-than", "../../a<b/../AGENTS.md"),
                              ("greater-than", "../../a>b/../AGENTS.md")]
    ],
    _case("r4-f2-placeholder-inside-folder", {ENTRY: "Read [page](${page}.md).\n"}),
    _case("r4-f2-existence-skip-kept", {"README.md": "See [page](missing-$x.md).\n"}),
    # Round 4, F3: a NUL character never drops a skill file from the scan.
    _case("r4-f3-nul-in-skill", {ENTRY: "Read [rules](../../AGENTS.md).\n\x00\nRead agents/x.md.\n"},
          expect=[_portable(1, "../../AGENTS.md"), _bare(3, "agents/x.md")]),
    # Round 4, F5: a bare "../" path that leaves the repository is no repository path; one inside it is.
    _case("r4-f5-parent-leaves-repository", {ENTRY: "Read ../../../../outside/file.md.\n"}),
    _case("r4-f5-parent-stays-in-repository", {ENTRY: "Read ../../AGENTS.md.\n"}, expect=[_bare(1, "../../AGENTS.md")]),
    # Round 5, P1: a link from the repository root is an error even when it points into the skill's own folder.
    _case("r5-p1-rooted-link", {ENTRY: f"Read [x](/{WRITE_DOC}/SKILL.md).\n"},
          expect=[_portable(1, f"/{WRITE_DOC}/SKILL.md")]),
    _case("r5-p1-rooted-angle-link", {ENTRY: f"Read [x](</{WRITE_DOC}/SKILL.md>).\n"},
          expect=[_portable(1, f"</{WRITE_DOC}/SKILL.md>")]),
    *[
        _case(f"r5-p1-rooted-link-in-{folder}", files={f"{WRITE_DOC}/{folder}/n.md": f"See [x](/{WRITE_DOC}/SKILL.md).\n"},
              expect=[_portable(1, f"/{WRITE_DOC}/SKILL.md", f"{WRITE_DOC}/{folder}/n.md")])
        for folder in ("references", "assets")
    ],
    # Round 5, P2: list markers before text, too few marks or mixed marks are no thematic break, so the fence
    # opens inside the list item and the unindented line after it is prose.
    *[
        _case(f"r5-p2-list-not-break-{label}", {ENTRY: f"{first}\n  ~~~\nagents/x.md\n"},
              expect=[_bare(3, "agents/x.md")])
        for label, first in [("text-before-marks", "- a - - -"), ("two-marks", "- -"), ("mixed-marks", "- * - -")]
    ],
    # Round 5, P4: a two-dash setext underline ends a paragraph too.
    _case("r5-p4-two-dash-setext", {ENTRY: "Type the ` key.\n--\nRead [rules](../../AGENTS.md) first, then `x`.\n"},
          expect=[_portable(3, "../../AGENTS.md")]),
    # Scanner rules: CommonMark fences, escapes, nesting and link shapes.
    _case("fence-longer-closer", {ENTRY: "~~~\nagents/x.md\n~~~~~\nRead agents/y.md.\n"},
          expect=[_bare(4, "agents/y.md")]),
    _case("fence-short-closer-stays-open", {ENTRY: "~~~~\nagents/x.md\n~~~\nwork/y/\n~~~~\nRead agents/z.md.\n"},
          expect=[_bare(6, "agents/z.md")]),
    _case("fence-other-marker-stays-open", {ENTRY: "```\nagents/x.md\n~~~\nagents/y.md\n```\nRead agents/z.md.\n"},
          expect=[_bare(6, "agents/z.md")]),
    _case("fence-closer-with-text", {ENTRY: "~~~\nagents/x.md\n~~~ no\nagents/y.md\n~~~\nRead agents/z.md.\n"},
          expect=[_bare(6, "agents/z.md")]),
    _case("quote-fence-ends-at-blank-line", {ENTRY: "> ~~~\n> agents/x.md\n\n> Read agents/protocols/lifecycle.md.\n"},
          expect=[_bare(4, "agents/protocols/lifecycle.md")]),
    _case("list-fence-ends-at-shallow-line", {ENTRY: "- ~~~text\n agents/protocols/lifecycle.md\n"},
          expect=[_bare(2, "agents/protocols/lifecycle.md")]),
    _case("fence-unclosed-masks-rest", {ENTRY: "~~~\nRead agents/x.md.\n"}),
    _case("fence-indented-four-is-code", {ENTRY: "Text.\n\n    ```\n    [x](missing.md)\n    ```\n"}),
    _case("indented-code-block", {ENTRY: "Text.\n\n    agents/indented.md\n\nRead agents/x.md.\n"},
          expect=[_bare(5, "agents/x.md")]),
    _case("escaped-backtick", {ENTRY: "Type \\` then agents/x.md and `y`.\n"}, expect=[_bare(1, "agents/x.md")]),
    _case("double-backtick-span", {ENTRY: "Use ``a ` agents/x.md`` here.\n"}),
    _case("escaped-bracket-is-no-link", {ENTRY: "\\[not](../../AGENTS.md)\n"},
          expect=[_bare(1, "../../AGENTS.md")]),
    _case("badge-link", {ENTRY: "[![b](SKILL.md)](../../AGENTS.md)\n"}, expect=[_portable(1, "../../AGENTS.md")]),
    _case("wrapped-link-label", {ENTRY: "See [rules\nfile](../../AGENTS.md).\n"},
          expect=[_portable(1, "../../AGENTS.md")]),
    _case("balanced-parens-destination", {ENTRY: "Read [r](foo(bar).md).\n"},
          expect=[("broken-link", "error", ENTRY, 1, "foo(bar).md")]),
    _case("escaped-paren-destination", {ENTRY: "Read [r](foo\\(bar.md).\n"},
          files={f"{WRITE_DOC}/foo(bar.md": "# Local\n"}),
    _case("code-span-in-label", {ENTRY: "Read [`x`](../../AGENTS.md).\n"}, expect=[_portable(1, "../../AGENTS.md")]),
    _case("links-do-not-nest", {ENTRY: "See [a [b](SKILL.md)](missing.md).\n"}),
    _case("unbalanced-paren-destination", {ENTRY: "See [r](a(b.md ) now.\n"}),
    _case("code-span-in-destination", {ENTRY: "See [a](x`y`) now.\n"}),
    _case("destination-on-next-line", {ENTRY: "See [rules](\n../../AGENTS.md).\n"},
          expect=[_portable(1, "../../AGENTS.md")]),
    _case("link-in-code-span", {ENTRY: "Write `[r](../../AGENTS.md)` literally.\n"}),
    _case("autolink", {ENTRY: "See <https://example.org/agents/x.md>.\n"}),
    _case("www-url", {ENTRY: "See www.example.org/work/research/ now.\n"}),
    # Hostile inputs must finish quickly in an asset and in a Markdown reference.
    *[
        _case(f"hostile-{label}", files={f"{WRITE_DOC}/assets/s.txt": shape, f"{WRITE_DOC}/references/s.md": shape})
        for label, shape in HOSTILE.items()
    ],
]


def _corpus_where(path, line, offsets):
    file = f"{WRITE_DOC}/SKILL.md" if path == ENTRY else path
    if line is None:
        return file
    return f"{file}:{line + offsets.get(path, 0)}"


@pytest.mark.parametrize("append,files,expect", SCANNER_CORPUS)
def test_markdown_scanner_corpus(project, append, files, expect):
    for path, content in files.items():
        target = project / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    offsets = {}
    for path, text in append.items():
        target = project / (f"{WRITE_DOC}/SKILL.md" if path == ENTRY else path)
        original = target.read_text(encoding="utf-8") + "\n"
        offsets[path] = len(original.splitlines())
        target.write_text(original + text, encoding="utf-8")
    tool(project, "sync_agents")
    result = subprocess.run([sys.executable, "-B", "tools/check.py", "--json"], cwd=project, capture_output=True,
                            text=True, timeout=20, env={**os.environ, "REPO_ROOT": str(project)})
    data = json.loads(result.stdout) + path_findings(project)
    found = sorted((f["code"], f["level"], f["where"], f["msg"].split(": ", 1)[1].split("; ", 1)[0])
                   for f in data if f["code"] in SCANNER_CODES)
    wanted = sorted((code, level, _corpus_where(path, line, offsets), value)
                    for code, level, path, line, value in expect)
    assert found == wanted
    broken = any(code in ("broken-link", "link-outside-repo") for code, *_ in expect)
    assert result.returncode == int(broken), result.stdout[-2000:]
