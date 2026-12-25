"""Questions that wait for the human: what the rules tell each session to do with them (ADR 0076).

The tool's own behaviour is tested in tool-tests/test_tools.py, QueueTests.
"""
import re
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
WAITING = "template/agents/protocols/waiting-questions.md"
ADVISORS = [f"template/agents/skills/advisor-{name}/SKILL.md" for name in ("associate", "partner")]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def flat(path):
    return " ".join(read(path).split())


def test_the_answer_is_written_before_the_question_leaves_and_the_work_is_only_reopened():
    text = flat(WAITING)
    steps = [text.index(part) for part in ("Write the answer where it belongs", "question.py done <id>", "one line to paste that reopens")]
    assert steps == sorted(steps)


@pytest.mark.parametrize("path", ADVISORS, ids=["associate", "partner"])
def test_the_queue_line_follows_the_two_opening_lines_and_comes_before_the_mode(path):
    text = flat(path)
    line = "Show questions waiting for the user as the project's rules say (optional integration: work-tracker)."
    assert text.count(line) == 1
    assert text.index("“Mode: <mode, or to be chosen>. Intensity: <intensity>.”") < text.index(line) < text.index("Mode unclear?")
    # A skill installed for all projects must not run a tool of the project it is opened in.
    assert "question.py" not in text and "HUMAN.md" not in text


def test_the_roles_send_only_a_session_with_the_human_to_the_queue():
    line = "how the waiting questions first, as `agents/protocols/waiting-questions.md` says. An entry there gives no permission."
    assert "You talk to the user." in flat("template/agents/roles/advisor/ROLE.md")
    assert "S" + line in flat("template/agents/roles/advisor/ROLE.md")
    assert "If you talk to the user, s" + line in flat("template/agents/roles/orchestrator/ROLE.md")


def test_an_unattended_grant_run_opens_its_closing_message_with_the_waiting_questions():
    assert "Open with full waiting questions, then about ten lines in chat" in flat("template/agents/skills/grant-authority/SKILL.md")
    assert "If standalone, keep holds in the private log for closing chat" in flat("template/agents/skills/grant-authority/SKILL.md")


def test_no_retired_rule_on_expiring_questions_comes_back():
    for path in sorted((ROOT / "template").rglob("*")):
        if path.is_file() and path.suffix in {".md", ".jinja", ".py"}:
            text = path.read_text(encoding="utf-8")
            assert not re.search(r"seven days, orchestrators|question\.py answer|past its horizon|QUESTION_WARN_DAYS", text), path


def test_a_private_matter_stays_out_of_public_text():
    assert "“a private matter waits”" in flat("template/.github/pull_request_template.md")


def test_the_rules_on_removing_a_worktree_name_the_step_that_saves_its_questions():
    text = flat("template/agents/skills/orchestrate-work/references/several-parts.md")
    assert "The tool first saves the questions that wait there." in text
    assert "Git by itself deletes ignored files such as `work/HUMAN.md`" in text and "without a word: move them out first." in text


GRANT_RECORD = {
    "template/docs/dev/explanation/ownership-and-handoffs.md":
        r"Record it in the pull request description as a dated English paraphrase, and keep the original words private\.",
}


def assert_grants_are_paraphrased(text, path):
    assert re.search(GRANT_RECORD[path], text), path
    assert not re.search(r"\bquote\b[^.]*\b(ordinary grant|it with the date)", text, re.I), path


@pytest.mark.parametrize("path", GRANT_RECORD, ids=["handbook"])
def test_a_merge_grant_is_paraphrased_in_public_and_its_words_stay_private(path):
    text = flat(path)
    assert_grants_are_paraphrased(text, path)
    with pytest.raises(AssertionError):
        assert_grants_are_paraphrased(re.sub(GRANT_RECORD[path], "Quote the ordinary grant in the pull request.", text), path)
    with pytest.raises(AssertionError):
        assert_grants_are_paraphrased(text + " Quote ordinary grants with dates in the PR.", path)
    assert "Never carry words verbatim into tracked artifacts." in flat("template/agents/components/advisor-plan.md")
