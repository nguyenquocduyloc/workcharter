"""The two advisor bundles name no vendor or model and carry no personal path."""
import re
from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[1] / "template/agents/skills"


@pytest.mark.parametrize("name", ("advisor-associate", "advisor-partner"))
def test_advisor_bundle_has_no_vendor_ids_or_personal_paths(name):
    bundle = SKILLS / name
    tokens = (
        "anthropic", "claude", "openai", "gpt", "chatgpt", "codex", "gemini", "deepmind", "google",
        "deepseek", "sonnet", "opus", "haiku", "copilot", "opencode", "mistral", "mixtral", "llama",
        "meta", "qwen", "alibaba", "kimi", "moonshot", "glm", "zhipu", "grok", "xai", "cohere",
        "command-r", "perplexity", "cursor", "windsurf", "antigravity", "o1", "o3", "o4",
    )
    for path in bundle.rglob("*.md"):
        # "O1" is also the id of a question in the example on this page, not only a model name.
        content = path.read_text(encoding="utf-8").replace("**⭐ O1. ", "**⭐ ")
        assert not re.search(r"\b(?:" + "|".join(tokens) + r")\b", content, re.I), path
        assert not re.search(r"(?i)/Users/|/home/|owner\s+said\s*[\"“]", content), path
        assert not re.search(r"[\u3040-\u30ff\u4e00-\u9fff\u0400-\u04ff\u0600-\u06ff]", content), path
