"""Shared component and skill diagnostics through the generated project CLIs."""
from __future__ import annotations

import json
import shutil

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

    outside_notes = findings(project, "skill-outside-path")
    notes = [f for f in outside_notes if "/assets/" in f["where"]
             and f["where"].startswith((f"{SKILLS}/write-doc/", f"{SKILLS}/review-work/"))]
    assert [(f["where"], f["level"]) for f in notes] == [
        (f"{SKILLS}/write-doc/assets/domain/plan.txt:{line}", "note") for line in (1, 3, 4, 5, 6)
    ] + [(f"{SKILLS}/write-doc/assets/domain/spaced-paths.txt:1", "note")] * 2
    assert {"agents/protocols/my rules.md", "../../../foo file.md"} == {
        f["msg"].split(": ", 1)[1].split("; ", 1)[0] for f in notes[5:]
    }
    assert all("optional" not in f["msg"].split("; ", 1)[0] for f in notes)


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
