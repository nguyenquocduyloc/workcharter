"""orchestrate-work in its four places: what a lead reads first, what each place lacks, and the commands it gives."""
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from _text_oracles import assert_affirmative_match, flat

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "template/agents/skills/orchestrate-work"
PLACES = ("github", "git", "folder")
# What a lead opens before the first builder, for a small job. A longer text is a cost on every run.
WORDS_BEFORE_THE_FIRST_BUILDER = 5900


def read(name):
    return (SKILL / name).read_text(encoding="utf-8")


def section(text, heading):
    return text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]


def read_first(place):
    core = read("SKILL.md")
    return ["SKILL.md", f"references/places/{place}.md", *re.findall(r"^Normal-path read: `([^`]+)`$", core, re.M)]


@pytest.mark.parametrize("place", PLACES)
def test_the_lead_reads_little_before_the_first_builder(place):
    names = read_first(place)
    assert len(names) == 4, names
    words = sum(len(read(name).split()) for name in names)
    assert words <= WORDS_BEFORE_THE_FIRST_BUILDER, words
    assert f"](references/places/{place}.md)" in section(read("SKILL.md"), "Your place")


def named_files(name):
    """The skill files that one file sends its reader to."""
    text, folder = read(name), (SKILL / name).parent
    links = [os.path.relpath((folder / link).resolve(), SKILL.resolve())
             for link in re.findall(r"\]\(([^)#\s]+\.\w+)(?:#[^)]*)?\)", text) if "://" not in link]
    plain = re.findall(r"(?:`|<orchestrate-work>/)((?:references|assets)/[\w./-]+\.\w+)`", text)
    return {found for found in [*links, *plain] if (SKILL / found).is_file()}


def test_every_file_has_a_reader_and_none_is_open_before_its_step():
    steps = section(read("SKILL.md"), "Steps")
    late = [("references/request-review.md", 5), ("references/findings.md", 7), ("references/fix-loop.md", 7), ("references/merge.md", 8)]
    for name, number in late:
        line = re.search(rf"(?m)^{number}\. .*$", steps)[0]
        assert f"`{name}`" in line and "read as step 3 says" in line, (number, name)
        assert name not in read_first("github")
    reached, queue = {"SKILL.md"}, ["SKILL.md"]
    while queue:
        for name in named_files(queue.pop()) - reached:
            reached.add(name)
            if name.endswith(".md"):
                queue.append(name)
    everything = {path.relative_to(SKILL).as_posix() for folder in ("references", "assets")
                  for path in (SKILL / folder).rglob("*") if path.is_file()}
    assert everything - reached == set()


@pytest.mark.parametrize(("place", "gates"), (
    ("git", ("`agent-review` status", "CI", "merge guard", "reviewed-files manifest", "reviewer or builder charter")),
    ("folder", ("`agent-review` status", "CI", "merge guard", "reviewed-files manifest", "reviewer or builder charter")),
    ("github", ("CI", "merge guard", "reviewed-files manifest", "reviewer or builder charter", "merge policy")),
))
def test_each_place_names_what_happens_where_a_gate_is_missing(place, gates):
    rows = [line.strip("| ").split(" | ", 1) for line in read(f"references/places/{place}.md").splitlines()
            if line.startswith("| ") and "---" not in line]
    for gate in gates:
        found = [answer for name, answer in rows if gate in name]
        assert found and all(found), gate
    guard = next(answer for name, answer in rows if "merge guard" in name)
    assert_affirmative_match(guard, r"(?i)\b(?:merge nothing and hand back|nothing is merged)\b")


# What the lead hands to whoever merges comes from the reviewer's report, so each hand on the way names it.
HANDED_ON = (
    ("assets/reviewer-brief.md", r"in Git the target branch and the tip you recorded, and the path of the record or the entry itself\."),
    ("assets/reviewer-brief.md", r"Report what you posted and the reviewed-files manifest path"),
    ("references/request-review.md", r"Take the target branch, its tip and the path of the reviewed-files manifest from the reviewer's report into your hand-back, or into the merge when it is yours\."),
    ("SKILL.md", r"the target branch, its tip, and the path of the reviewed-files manifest when there is one, which nobody makes at merge time;"),
)


@pytest.mark.parametrize(("name", "rule"), HANDED_ON)
def test_target_tip_and_manifest_path_reach_whoever_merges(name, rule):
    assert_affirmative_match(read(name), rule)


# Each of these rules is needed by somebody who does not open the file that holds it, so a pointer stands where they read.
MET_BY_ITS_READER = (
    ("references/fix-loop.md", r"A lead that holds a grant reads it at every `blocking` verdict:"),
    ("assets/builder-brief.md", r"Outside GitHub, do not solve an unmerged dependency yourself: report it, and the lead decides\."),
    ("../../roles/builder/ROLE.md", r"or the higher one as \"Tools\" in `agents/skills/orchestrate-work/references/review-tiers\.md` says\."),
    ("assets/reviewer-brief.md", r"With a policy, finish through `<orchestrate-work>/references/finish-review\.md` \(\"Land the record, then post the status\"\) under either policy \(`agent` or `owner`\), with or without an item:"),
    ("assets/reviewer-brief.md", r"Before any verdict on work that already has a `blocking` one or needs the user's consent, read `<orchestrate-work>/references/components/what-lifts-a-block\.md` too\."),
    ("references/review-tiers.md", r"A repository whose root rules name another merge guard counts as one too,"),
)


@pytest.mark.parametrize(("name", "rule"), MET_BY_ITS_READER)
def test_a_rule_is_named_where_the_one_who_needs_it_reads(name, rule):
    assert_affirmative_match(read(name), rule)


def test_nobody_is_sent_to_what_lifts_a_block_before_there_is_a_verdict():
    before = ("SKILL.md", "references/briefs.md", "assets/builder-brief.md", *(f"references/places/{place}.md" for place in ("github", "git", "folder")))
    assert not [name for name in before if "what-lifts-a-block" in read(name)]


def test_the_invokers_consent_has_a_field_that_is_empty_unless_a_run_gives_it():
    policy_block = read("assets/reviewer-brief.md").split("NAME NEITHER A MERGE POLICY NOR `agent-review`]\n", 1)[1].split("[END]", 1)[0]
    assert ("- The invoker's consent under policy `owner`: <none; or: from this confirmed `grant-authority` run, for pull "
            "request <number, or its plan line>, one pass-status write>.") in policy_block
    assert_affirmative_match(
        read("references/request-review.md"),
        r"Fill its line only in a confirmed `grant-authority` run under policy `owner`, and only for an eligible pull "
        r"request, as the first bullet of \[The status\]\(finish-review\.md#the-status\) says\. Without it, delete the line\.")


def recipe():
    return re.search(r"```sh\n(folder_version\(\).*?)\n```", read("references/places/folder.md"), re.S)[1]


@pytest.fixture
def version(tmp_path):
    if not shutil.which("shasum"):
        pytest.skip("this computer has no shasum")
    deliverable = tmp_path / "report"
    (deliverable / "data").mkdir(parents=True)
    (deliverable / "a b.md").write_text("text\n", encoding="utf-8")
    (deliverable / "data/one.csv").write_text("1\n", encoding="utf-8")
    review = tmp_path / "report.review"
    review.mkdir()

    def run(manifest, folder=deliverable):
        result = subprocess.run(["sh", "-c", f'{recipe()}\nfolder_version "$1" "$2"', "sh", str(folder), str(manifest)],
                                capture_output=True, text=True, timeout=30)
        return result.returncode, result.stdout.split(" ")[0], result.stderr
    run.folder, run.review = deliverable, review
    return run


def test_the_folder_recipe_names_the_content_and_every_edit_makes_a_new_version(version):
    code, first, error = version(version.review / "round-1.sha256")
    assert (code, error) == (0, "") and re.fullmatch(r"[0-9a-f]{64}", first)
    (version.folder / ".DS_Store").write_bytes(b"left by a file manager")
    copy = shutil.copytree(version.folder, version.review / "kept")
    assert version(version.review / "round-1-copy.sha256", copy)[:2] == (0, first)
    names = {first}
    for change in (lambda: (version.folder / "data/one.csv").write_text("2\n", encoding="utf-8"),
                   lambda: (version.folder / "a b.md").rename(version.folder / "c.md"),
                   lambda: (version.folder / "new.md").write_text("", encoding="utf-8")):
        change()
        code, name, _ = version(version.review / f"round-{len(names) + 1}.sha256")
        assert code == 0
        names.add(name)
    assert len(names) == 4


@pytest.mark.parametrize("case", ("manifest inside", "used name", "link", "empty", "missing", "backslash"))
def test_the_folder_recipe_stops_instead_of_naming_a_wrong_version(version, case):
    manifest, folder = version.review / "round-1.sha256", version.folder
    if case == "manifest inside":
        manifest = folder / "round-1.sha256"
    elif case == "used name":
        manifest.write_text("older\n", encoding="utf-8")
    elif case == "link":
        (folder / "link.md").symlink_to(folder / "a b.md")
    elif case == "empty":
        folder = folder.with_name("nothing")
        folder.mkdir()
    elif case == "missing":
        folder = folder.with_name("absent")
    else:
        (folder / "a\\b.md").write_text("x\n", encoding="utf-8")
    code, name, error = version(manifest, folder)
    assert code == 1 and not name and error.startswith("STOP: "), (code, name, error)
    if case == "used name":
        assert manifest.read_text(encoding="utf-8") == "older\n"


def test_the_git_place_keeps_its_record_out_of_every_commit_also_from_a_worktree(tmp_path):
    command = re.search(r"Keep it out of every commit: `(echo 'reviews/' .*?)`\.", flat(read("references/places/git.md")))[1]
    main, work = tmp_path / "main", tmp_path / "work"

    def sh(cwd, *command):
        return subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True, timeout=30).stdout

    main.mkdir()
    sh(main, "git", "init", "-q", "-b", "main")
    sh(main, "git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "x")
    sh(main, "git", "worktree", "add", "-q", "-b", "topic", str(work))
    sh(work, "sh", "-c", command)
    (main / "reviews").mkdir()
    (main / "reviews/topic.md").write_text("record\n", encoding="utf-8")
    assert sh(main, "git", "status", "--porcelain") == ""
