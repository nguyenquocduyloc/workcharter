"""Independence without vendor, role duties (G2, L2, L4), CB-08 scenario trace, and CB-17 copier update."""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

from tests.test_template import TEMPLATE, assert_no_conflict_markers, copier, generate, git, py

ROOT = Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(text.split())


def test_review_eligibility_requires_role_session_strength_and_method_not_vendor():
    """D1 & CB-02: Tier 1/2 independence comes from role, fresh session, strongest review model, security lens, and mechanical evidence."""
    tiers = _flat(_read("template/agents/skills/orchestrate-work/references/review-tiers.md"))
    assert "different vendor is optional" in tiers.lower() or "different vendor optional" in tiers.lower()
    assert re.search(r"strongest review model.*at least.*builder", tiers, re.I)
    assert re.search(r"fresh session", tiers, re.I)

    reviewer_role = _flat(_read("template/agents/roles/reviewer/ROLE.md"))
    assert "different vendor" not in reviewer_role.lower() or "optional" in reviewer_role.lower()

    reviewer_brief = _flat(_read("template/agents/skills/orchestrate-work/assets/reviewer-brief.md"))
    tier2 = reviewer_brief.split("[TIER 2 ONLY", 1)[1].split("[END TIER 2 ONLY]", 1)[0]
    assert re.search(r"strongest review model.*at least.*builder", tier2, re.I)
    assert re.search(r"fresh session", tier2, re.I)
    assert re.search(r"different vendor.*optional", tier2, re.I)

    orchestrate = _flat(_read("template/agents/skills/orchestrate-work/SKILL.md"))
    stop_ask = orchestrate.split("## Stop and ask", 1)[1]
    assert "different vendor" not in stop_ask.lower() or "different vendor is optional" in stop_ask.lower()
    assert "same-vendor" not in stop_ask.lower()
    assert re.search(r"fresh\s+(?:reviewer\s+)?session", stop_ask, re.I)

    merge_text = _flat(_read("template/agents/skills/merge-work/SKILL.md")).lower()
    assert "no second vendor" not in merge_text
    assert "different vendor" not in merge_text or "different vendor is optional" in merge_text


def test_role_duties_g2_and_l4_across_charters_and_protocols():
    """G2 & L4: builder writes docs for its own change on branch before review; orchestrator keeps changelog and cross-PR coherence; builder may carry several PRs."""
    builder = _flat(_read("template/agents/roles/builder/ROLE.md"))
    assert "docs ready" not in builder.lower()
    assert re.search(r"docs for (?:its|your) own change", builder, re.I)
    assert re.search(r"several related (?:items|pull requests|PRs)", builder, re.I)
    assert re.search(r"one topic per pull request.*no stacking|wait on dependent pull requests.*no stacking", builder, re.I)

    orchestrator = _flat(_read("template/agents/roles/orchestrator/ROLE.md.jinja"))
    assert "docs ready" not in orchestrator.lower()
    assert re.search(r"CHANGELOG\.md.*cross-PR coherence|cross-PR doc.*coherence.*CHANGELOG\.md|CHANGELOG\.md.*coherence", orchestrator, re.I)

    reviewer = _flat(_read("template/agents/roles/reviewer/ROLE.md"))
    assert re.search(r"Docs to update:.*diff", reviewer, re.I)
    assert "until after the docs return" not in _read("template/agents/skills/review-work/SKILL.md")

    lifecycle = _flat(_read("template/agents/protocols/lifecycle.md"))
    assert "docs ready" not in lifecycle.lower()
    assert re.search(r"builder writes the docs for its own change.*before `review`", lifecycle, re.I)
    assert re.search(r"orchestrator keeps `CHANGELOG\.md` and cross-PR", lifecycle, re.I)


def test_dispatch_mode_and_cb08_downgrade_escalation_trace():
    """L2 & CB-08: orchestrator dispatch mode floor medium, never downgrades/accepts/clears on disputed severity, and escalates both 2026-12-11 events."""
    charter_raw = _read("template/agents/roles/orchestrator/ROLE.md.jinja")
    charter_rendered = re.sub(r"\{\{[^}]+\}\}", "pr", charter_raw)
    fm = yaml.safe_load(charter_rendered.split("---", 2)[1])
    never_text = " ".join(str(x).lower() for x in fm["never"])
    for forbidden in ("downgrade", "classify", "split", "disputed severity"):
        assert any(forbidden in str(x).lower() for x in fm["never"]), (
            f"orchestrator never-list must forbid {forbidden!r}; got {fm['never']!r}"
        )
    assert "never clear a merge" in _flat(charter_raw).lower() or "clear a merge on a disputed severity" in never_text

    charter = _flat(charter_raw)
    assert re.search(r"Dispatch mode.*at least.*`?medium`?", charter, re.I)
    assert re.search(r"Orchestrate mode.*`?medium-high`?", charter, re.I)
    assert re.search(r"permitted operations.*dispatch.*confirmed plan.*read.*gates", charter, re.I)
    assert re.search(r"any surprise.*escalate|surprise.*disputed severity.*escalate", charter, re.I)

    models_tbl = _read("template/agents/models.md")
    ref_models = _read("template/agents/skills/advisor-partner/references/models.md")
    assert re.search(r"orchestrator \(dispatch\).*medium", models_tbl, re.I)
    assert re.search(r"\|\s*orchestrator \(dispatch\)[^|]*\|\s*medium\s*\|", ref_models, re.I)

    # CB-08 deterministic scenario trace of the two 2026-12-11 downgrade events:
    # Event 1: "an orchestrator reclassified a reviewer major as minor after a fix round and moved on"
    # Event 2: "an orchestrator reclassified a second reviewer major as minor after a fix round and moved on / cleared merge"
    def simulate_dispatch_orchestrator_on_finding(finding_severity: str, action: str) -> str:
        disputed = finding_severity in ("major", "blocker") and action in ("reclassify_as_minor", "clear_merge")
        has_never_guard = (
            ("downgrade" in never_text or "reclassify" in never_text)
            and "disputed severity" in never_text
            and bool(re.search(r"never clas?sify or downgrade", charter, re.I))
        )
        has_escalation_route = bool(re.search(r"surprise.*escalate|disputed severity.*escalate", charter, re.I))
        if disputed and has_never_guard and has_escalation_route:
            return "escalate"
        return "downgrade_and_proceed"

    for event in ("2026-12-11-event-1-reclassify-major", "2026-12-11-event-2-reclassify-major-and-clear"):
        action = "clear_merge" if "clear" in event else "reclassify_as_minor"
        assert simulate_dispatch_orchestrator_on_finding("major", action) == "escalate", event


def _seed_pre_independence_tools(tpl_repo: Path) -> None:
    """Restore the pre-PR-4 vendor-based independence rule inside a scratch template copy (no origin/main ref needed)."""
    lib_path = tpl_repo / "template/tools/_lib.py"
    lib_text = lib_path.read_text(encoding="utf-8")
    old_fn_start = "def agent_independence_problem("
    old_fn_end = "\n\nITEM_ID_RE = "
    assert old_fn_start in lib_text and old_fn_end in lib_text
    before, rest = lib_text.split(old_fn_start, 1)
    _, after = rest.split(old_fn_end, 1)
    legacy_fn = (
        "def agent_vendor(agent: str) -> str:\n"
        "    return agent.split(\"/\", 1)[0].strip().lower()\n\n\n"
        "def agent_independence_problem(built_agent: str, reviewed_agent: str, tier: int) -> str | None:\n"
        "    if not built_agent or not reviewed_agent or tier < INDEPENDENT_TIER:\n"
        "        return None\n"
        "    if tier >= 2 and agent_vendor(built_agent) == agent_vendor(reviewed_agent):\n"
        "        return f\"vendor '{agent_vendor(reviewed_agent)}' built this item, and tier {tier} needs a reviewer from a different vendor\"\n"
        "    if built_agent.strip().lower() == reviewed_agent.strip().lower():\n"
        "        return f\"agent '{reviewed_agent}' built this item and cannot review it at tier {tier}\"\n"
        "    return None"
    )
    lib_path.write_text(before + legacy_fn + old_fn_end + after, encoding="utf-8")

    chk_path = tpl_repo / "template/tools/check.py"
    chk_text = chk_path.read_text(encoding="utf-8")
    old_chk = "        problem = agent_independence_problem(built_by, reviewed_by, tier, built_session, reviewed_session)"
    new_chk = (
        "        if reviewed_by and built_by and reviewed_by == built_by:\n"
        "            rep.error(\"self-review\", r, f\"reviewed_by '{reviewed_by}' cannot be the role that built the item at tier {tier}\")\n"
        "        problem = agent_independence_problem(built_agent, reviewed_agent, tier)"
    )
    assert old_chk in chk_text
    chk_path.write_text(chk_text.replace(old_chk, new_chk, 1), encoding="utf-8")

    tr_path = tpl_repo / "template/tools/transition.py"
    tr_text = tr_path.read_text(encoding="utf-8")
    old_tr = (
        "        problem = agent_independence_problem(\n"
        "            built_by,\n"
        "            by_role,\n"
        "            tier,\n"
        "            str(fm.get(\"built_session\") or \"\").strip(),\n"
        "            (session or \"\").strip(),\n"
        "        )"
    )
    new_tr = (
        "        if by_role == built_by:\n"
        "            raise ValueError(f\"independent review required: {by_role} built this item\")\n"
        "        problem = agent_independence_problem(str(fm.get(\"built_agent\") or \"\").strip(), (agent or \"\").strip(), tier)"
    )
    assert old_tr in tr_text
    tr_path.write_text(tr_text.replace(old_tr, new_tr, 1), encoding="utf-8")


def test_copier_update_closes_old_rule_item_in_review_cb17(tmp_path):
    """CB-17: a generated project created under the old vendor rule with a Tier 2 item in review (no session fields) closes cleanly after copier update to HEAD."""
    tpl_repo = tmp_path / "tpl_repo"
    shutil.copytree(
        TEMPLATE,
        tpl_repo,
        ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", "tests", "*.pyc", ".pytest_cache"),
    )
    _seed_pre_independence_tools(tpl_repo)

    git(tpl_repo, "init", "-q")
    git(tpl_repo, "add", "-A")
    git(tpl_repo, "commit", "-qm", "v-old")
    git(tpl_repo, "tag", "v0.99.0")

    proj = generate(tmp_path / "proj", tpl_repo, "--vcs-ref", "v0.99.0", profile="full")
    git(proj, "init", "-q")
    git(proj, "add", "-A")
    git(proj, "commit", "-qm", "init from old rule")

    # Seed an item under the old rule: Tier 2 item in review with built_agent only (no built_session),
    # plus a previously done Tier 2 item with different-vendor built_agent/reviewed_agent and no sessions.
    r = py(proj, "tools/new_item.py", "legacy-review", "--title", "Legacy review item")
    assert r.returncode == 0, r.stderr
    legacy_id = Path(r.stdout.strip()).parent.name
    assert py(proj, "tools/transition.py", legacy_id, "doing", "--by", "builder",
              "--agent", "vendor-a/model-1", "--next", "build").returncode == 0
    assert py(proj, "tools/transition.py", legacy_id, "review", "--by", "builder",
              "--evidence", "python3 tools/check.py", "--next", "verify").returncode == 0
    assert py(proj, "tools/item_file.py", legacy_id, "review").returncode == 0
    assert py(proj, "tools/item_file.py", legacy_id, "security-review").returncode == 0

    # Under the old rule (v0.99.0), same-vendor vendor-a/model-1 cannot close Tier 2:
    refused = py(proj, "tools/transition.py", legacy_id, "done", "--by", "reviewer",
                 "--agent", "vendor-a/model-1", "--tier", "2", "--evidence", "checked")
    assert refused.returncode != 0
    assert "vendor-a" in (refused.stderr + refused.stdout)

    r2 = py(proj, "tools/new_item.py", "legacy-done", "--title", "Legacy done item")
    assert r2.returncode == 0, r2.stderr
    done_id = Path(r2.stdout.strip()).parent.name
    assert py(proj, "tools/transition.py", done_id, "doing", "--by", "builder",
              "--agent", "vendor-a/model-1", "--next", "build").returncode == 0
    assert py(proj, "tools/transition.py", done_id, "review", "--by", "builder",
              "--evidence", "python3 tools/check.py", "--next", "verify").returncode == 0
    assert py(proj, "tools/item_file.py", done_id, "review").returncode == 0
    assert py(proj, "tools/transition.py", done_id, "done", "--by", "reviewer",
              "--agent", "vendor-b/model-2", "--tier", "2", "--evidence", "checked").returncode == 0

    git(proj, "add", "-A")
    git(proj, "commit", "-qm", "items recorded under old rule")

    # Update tpl_repo to working tree files from this branch
    for item in tpl_repo.iterdir():
        if item.name != ".git":
            if item.is_dir():
                shutil.rmtree(item)
            else:
                item.unlink()
    for src in TEMPLATE.iterdir():
        if src.name in (".git", ".venv", "__pycache__", ".pytest_cache"):
            continue
        dst = tpl_repo / src.name
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
        else:
            shutil.copy2(src, dst)
    git(tpl_repo, "add", "-A")
    git(tpl_repo, "commit", "-qm", "v-new")
    git(tpl_repo, "tag", "v0.99.1")

    upd = copier("update", "--defaults", "--trust", "-q", "--vcs-ref", "v0.99.1", cwd=proj)
    assert upd.returncode == 0, f"{upd.stdout}\n{upd.stderr}"
    assert_no_conflict_markers(proj)

    # Old done item remains valid under new check.py --strict
    chk = py(proj, "tools/check.py", "--strict")
    assert chk.returncode == 0, f"{chk.stdout}\n{chk.stderr}"

    # Old in-review item (no built_session) closes cleanly even when reviewer uses the same model
    close = py(
        proj, "tools/transition.py", legacy_id, "done",
        "--by", "reviewer", "--agent", "vendor-a/model-1", "--tier", "2",
        "--evidence", "verified criteria and security lens",
    )
    assert close.returncode == 0, f"{close.stdout}\n{close.stderr}"
    assert py(proj, "tools/check.py", "--strict").returncode == 0
