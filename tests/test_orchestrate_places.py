"""orchestrate-work in its four places: what a lead reads first, that every file is reached, and the commands a place gives."""
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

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


def test_every_file_is_reached_from_the_skill():
    reached, queue = {"SKILL.md"}, ["SKILL.md"]
    while queue:
        for name in named_files(queue.pop()) - reached:
            reached.add(name)
            if name.endswith(".md"):
                queue.append(name)
    everything = {path.relative_to(SKILL).as_posix() for folder in ("references", "assets")
                  for path in (SKILL / folder).rglob("*") if path.is_file()
                  and not path.read_bytes().startswith(b"# Moved\n")}  # kept for a link from elsewhere, not to be read
    assert everything - reached == set()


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


@pytest.mark.parametrize("case", ("manifest inside", "used name", "left half way", "unreadable file", "unreadable folder", "link", "linked folder", "empty", "missing", "backslash"))
def test_the_folder_recipe_stops_instead_of_naming_a_wrong_version(version, case, request):
    manifest, folder = version.review / "round-1.sha256", version.folder
    if case == "manifest inside":
        manifest = folder / "round-1.sha256"
    elif case == "used name":
        manifest.write_text("older\n", encoding="utf-8")
    elif case == "left half way":
        manifest.with_name("round-1.sha256.part").write_text("older\n", encoding="utf-8")
    elif case.startswith("unreadable"):
        if os.geteuid() == 0:
            pytest.skip("root reads everything")
        closed = folder / ("data/one.csv" if case == "unreadable file" else "data")
        mode = closed.stat().st_mode
        closed.chmod(0)
        request.addfinalizer(lambda: closed.chmod(mode))
    elif case == "link":
        (folder / "link.md").symlink_to(folder / "a b.md")
    elif case == "linked folder":
        folder.with_name("alias").symlink_to(folder)
        folder = f"{folder.with_name('alias')}/"  # the slash must not hide the link
    elif case == "empty":
        folder = folder.with_name("nothing")
        folder.mkdir()
    elif case == "missing":
        folder = folder.with_name("absent")
    else:
        (folder / "a\\b.md").write_text("x\n", encoding="utf-8")
    code, name, error = version(manifest, folder)
    assert code == 1 and not name and re.search(r"(?m)^STOP: ", error), (code, name, error)  # `find` may complain first
    if case == "used name":
        assert manifest.read_text(encoding="utf-8") == "older\n"
    elif case == "left half way":
        assert manifest.with_name("round-1.sha256.part").read_text(encoding="utf-8") == "older\n"


def test_the_git_place_hides_its_one_record_and_no_file_of_the_project(tmp_path):
    line = next(line for line in read("references/places/git.md").splitlines() if line.startswith("- **Record:**"))
    command = re.search(r"you keep this one file out of every commit: `([^`]+info/exclude\)\")`\.", line)[1]
    assert command.count("<branch>") == 1 and "Never exclude the folder" in line
    main, work = tmp_path / "main", tmp_path / "work"

    def sh(cwd, *command):
        return subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True, timeout=30).stdout

    def write(root, *names):
        for name in names:
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text("text\n", encoding="utf-8")

    main.mkdir()
    sh(main, "git", "init", "-q", "-b", "main")
    sh(main, "git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "x")
    sh(main, "git", "worktree", "add", "-q", "-b", "fix/topic", str(work))
    exclude = main / ".git/info/exclude"
    if exclude.parent.exists():
        shutil.rmtree(exclude.parent)  # Git works without this folder, so the command makes it
    first = command.replace("<branch>", "a-first-record")
    sh(work, "sh", "-c", first)
    assert exclude.read_text(encoding="utf-8").splitlines()[-1] == "/reviews/a-first-record.md"
    exclude.write_text("private.txt", encoding="utf-8")  # the user's own last line, without a line break
    sh(work, "sh", "-c", command.replace("<branch>", "fix-topic"))
    write(main, "reviews/fix-topic.md", "private.txt")
    assert sh(main, "git", "status", "--porcelain", "-uall") == ""
    own = {"reviews/stars.py", "reviews/other.md", "app/reviews/stars.py", "app/reviews/fix-topic.md"}
    for root in (main, work):
        write(root, *own)
        assert {found[3:] for found in sh(root, "git", "status", "--porcelain", "-uall").splitlines()} == own
        sh(root, "git", "add", "-A")
        assert set(sh(root, "git", "diff", "--cached", "--name-only").splitlines()) == own
    refused = subprocess.run(["git", "worktree", "remove", str(work)], cwd=main, capture_output=True, text=True, timeout=30)
    assert refused.returncode and (work / "app/reviews/stars.py").is_file()
