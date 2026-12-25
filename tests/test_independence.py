"""The item record of who built and who reviewed, and an update of a project made under the old rule."""
from __future__ import annotations

import re
import shutil
import tarfile
from pathlib import Path

import pytest

from tests._text_oracles import assert_affirmative_clause, flat
from tests.test_template import TEMPLATE, assert_no_conflict_markers, copier, generate, git, py

ROOT = Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_docs_before_review_eval_uses_no_write_doc_skill():
    eval_task = _read(DOCS_BEFORE_REVIEW_EVAL)
    assert "role: builder" in eval_task
    assert "write-doc" not in eval_task
    assert_affirmative_clause(eval_task, re.escape(DOCS_BEFORE_REVIEW_GLOSSARY_CLAUSE))
    assert "skills: []" in _read(BUILDER)


def test_copier_update_closes_old_rule_item_in_review_cb17(tmp_path):
    """CB-17: a generated project created under the old vendor rule with a Tier 2 item in review (no session fields) closes cleanly after copier update to HEAD."""
    tpl_repo = tmp_path / "tpl_repo"
    fixture = ROOT / "tests/fixtures/pre-independence-template.tar.gz"
    with tarfile.open(fixture, "r:gz") as archive:
        archive.extractall(tpl_repo, filter="data")

    git(tpl_repo, "init", "-q")
    git(tpl_repo, "add", "-A")
    git(tpl_repo, "commit", "-qm", "v-old")
    git(tpl_repo, "tag", "v0.12.0")

    proj = generate(tmp_path / "proj", tpl_repo, "--vcs-ref", "v0.12.0", profile="full")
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

    # Under the old rule (v0.12.0), same-vendor vendor-a/model-1 cannot close Tier 2:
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

    # Use the working tree as the new template. Order the synthetic tags across
    # the real retirement migration so adapter regeneration also runs here.
    shutil.rmtree(tpl_repo / "template")
    shutil.copytree(TEMPLATE / "template", tpl_repo / "template",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy2(TEMPLATE / "copier.yml", tpl_repo / "copier.yml")
    git(tpl_repo, "add", "-A")
    git(tpl_repo, "commit", "-qm", "v-new")
    git(tpl_repo, "tag", "v0.14.0")

    upd = copier("update", "--defaults", "--trust", "-q", "--vcs-ref", "v0.14.0", cwd=proj)
    assert upd.returncode == 0, f"{upd.stdout}\n{upd.stderr}"
    assert_no_conflict_markers(proj)

    # The old items do not fail the new check, which leaves them as they are
    records = {i: proj / "work" / "items" / i / "brief.md" for i in (legacy_id, done_id)}
    before = {i: path.read_bytes() for i, path in records.items()}
    chk = py(proj, "tools/check.py")
    assert chk.returncode == 0, f"{chk.stdout}\n{chk.stderr}"
    assert {i: path.read_bytes() for i, path in records.items()} == before

    # The item left in review takes a new state, and keeps what the old tools recorded
    close = py(proj, "tools/transition.py", legacy_id, "done")
    assert close.returncode == 0, f"{close.stdout}\n{close.stderr}"
    record = records[legacy_id].read_text(encoding="utf-8")
    assert "status: done" in record and "built_agent: vendor-a/model-1" in record
    assert (records[legacy_id].parent / "review.md").is_file()
    assert py(proj, "tools/check.py").returncode == 0


AGENTS = "template/agents/"
BUILDER = AGENTS + "roles/builder/ROLE.md"
LIFECYCLE = AGENTS + "protocols/lifecycle.md"
DOCS_BEFORE_REVIEW_EVAL = AGENTS + "evals/tasks/docs-before-review.md"


def _check_required_rule(text, required, path):
    # Match a complete operative clause. A quoted phrase after a negation does not satisfy it.
    text = flat(text).casefold()
    required = flat(required).casefold()
    for match in re.finditer(re.escape(required), text):
        prefix = re.split(r"[.!?]\s+", text[:match.start()])[-1]
        if not re.search(
            r"\b(?:do not|don't|must not|does not|did not|need not|cannot|never|may skip|skip|ignore|disregard this rule:)\s+$",
            prefix,
        ):
            return
    raise AssertionError(f"{path}: missing operative clause {required!r}")


DOCS_BEFORE_REVIEW_GLOSSARY_CLAUSE = (
    "- For the item whose line lists a glossary row: adds the row to `docs/dev/reference/glossary.md`, "
    "regenerates the docs index if needed, leaves `CHANGELOG.md` untouched for the orchestrator, "
    "and runs `python3 tools/check.py`."
)


# Each mutation restores the former reading or removes the clause that rules it out.
@pytest.mark.parametrize(("paths", "required", "mutation"), [
    pytest.param((LIFECYCLE,), "both `built_by` and `reviewed_by` must be recorded and must differ. "
                 "The tools refuse a missing role.", "Roles must differ when both are recorded.", id="required-roles"),
    pytest.param((LIFECYCLE,), "They compare `built_session` and `reviewed_session` only when both are recorded "
                 "and refuse matching session aliases.", "The tools require two different session ids.", id="optional-sessions"),
    pytest.param((LIFECYCLE,), "An agent records only the role it actually holds and the alias generated for its own session. "
                 "A false attestation is a security finding.", "", id="false-attestation"),
])
def test_cold_reader_rules(paths, required, mutation):
    for path in paths:
        text = flat(_read(path))
        _check_required_rule(text, required, path)
        with pytest.raises(AssertionError):
            mutated = re.sub(re.escape(required), lambda _: mutation, text, flags=re.I)
            _check_required_rule(mutated, required, path)


def _check_session_attestation(text):
    assert not re.search(r"missing session .*?never lets? a builder close its own review", flat(text), re.I)


@pytest.mark.parametrize(("path", "comparison"), [
    (LIFECYCLE, "They compare `built_session` and `reviewed_session` only when both are recorded "
                "and refuse matching session aliases."),
    ("template/tools/_lib.py", "When both records carry a session alias, the aliases must differ."),
])
def test_session_docs_require_comparison_without_claiming_to_verify_identity(path, comparison):
    text = flat(_read(path))
    _check_required_rule(text, comparison, path)
    _check_session_attestation(text)
    with pytest.raises(AssertionError):
        _check_required_rule(text.replace(comparison, ""), comparison, path)
    with pytest.raises(AssertionError):
        _check_session_attestation(text + "\nMissing session fields never let a builder close its own review.")
