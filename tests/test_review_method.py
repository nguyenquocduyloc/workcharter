"""The review pages name no person's folder, quota, model or program."""
import re
from pathlib import Path

from _text_oracles import without_integration_names

ROOT = Path(__file__).resolve().parents[1]
REVIEW_WORK = ROOT / "template/agents/skills/review-work/SKILL.md"
REVIEW_SECURITY = ROOT / "template/agents/skills/review-security/SKILL.md"
REVIEWER_BRIEF = ROOT / "template/agents/skills/orchestrate-work/assets/reviewer-brief.md"
BUILDER_BRIEF = ROOT / "template/agents/skills/orchestrate-work/assets/builder-brief.md"
BUILDER_ROLE = ROOT / "template/agents/roles/builder/ROLE.md"

PR_TEMPLATE_FILES = (REVIEW_WORK, REVIEW_SECURITY, BUILDER_ROLE, BUILDER_BRIEF, REVIEWER_BRIEF)

FORBIDDEN_VENDOR_OR_MODEL_TOKENS = (
    "anthropic", "claude", "openai", "gpt", "gemini", "copilot", "cursor", "codex",
    "opencode", "sonnet", "opus", "haiku", ".claude", ".cursor", ".gemini",
)


def read(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    return without_integration_names(text) if "orchestrate-work" in path.parts else text


def test_changed_template_files_respect_privacy_and_tool_neutrality():
    """CB-11 & ADR 0033: no personal paths, no quota figures, and no model/vendor/harness names in template edits."""
    for path in PR_TEMPLATE_FILES:
        text = read(path)
        assert not re.search(r"/Users/|/home/|[A-Za-z]:\\", text), f"personal path in {path}"
        assert not re.search(r"weekly\s+quota|rate[- ]limit\s+%", text, re.I), f"quota leak in {path}"
        lower = text.lower()
        for token in FORBIDDEN_VENDOR_OR_MODEL_TOKENS:
            assert token not in lower, f"forbidden vendor/model token {token!r} in {path}"
