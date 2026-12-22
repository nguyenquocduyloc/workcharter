"""Exercise the reviewed-files CLI with real git commits and fixture GitHub responses."""
from __future__ import annotations

import argparse
import json
import os
import runpy
import shlex
import stat
import string
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
TOOL = (HERE.parent if HERE.parent.name == "tools" else HERE.parent / "template/tools") / "reviewed_files.py"
HEAD = "a" * 40
LIVE = ("repos/example/project/pulls/12", "repos/example/project/pulls/12/files?per_page=100")


class ValidatorBoundaryTests(unittest.TestCase):
    def validator(self, name):
        # Load the same script in both the template checkout and generated projects.
        with mock.patch.object(sys, "path", sys.path.copy()):
            return runpy.run_path(str(TOOL))[name]

    def test_isolated_import_uses_adjacent_library_without_running_cli(self):
        script = """
import runpy
import sys
from pathlib import Path

tool = Path(sys.argv[1])
sys.path.insert(0, sys.argv[2])
runpy.run_path(str(tool), run_name="reviewed_files")
assert Path(sys.modules["_lib"].__file__).resolve() == tool.with_name("_lib.py")
"""
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "_lib.py").write_text("raise AssertionError('wrong _lib')\n", encoding="utf-8")
            result = subprocess.run([sys.executable, "-I", "-B", "-c", script, str(TOOL), directory],
                                    capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout + result.stderr, "")

    def test_read_command_sets_the_subprocess_deadline(self):
        read_command = self.validator("read_command")
        with mock.patch.object(subprocess, "run", return_value=subprocess.CompletedProcess(
            ("git", "status"), 0, stdout=b"output",
        )) as run:
            self.assertEqual(read_command(TOOL.parent, "git", "status", error="status failed"), b"output")
        run.assert_called_once_with(("git", "status"), cwd=TOOL.parent, check=True, capture_output=True, timeout=120)

    def check_arguments(self, name, valid, invalid):
        validate = self.validator(name)
        for value, expected in valid:
            with self.subTest(valid=value):
                self.assertEqual(validate(value), expected)
        for value in invalid:
            with self.subTest(invalid=value):
                with self.assertRaises(argparse.ArgumentTypeError):
                    validate(value)

    def test_repository_boundaries(self):
        # Each component has a minimum of one character and no regex maximum.
        valid = ["a/b", "Z/0", "0/z", "9/A", "A/9", "A/z", "z/Z", "_/-", "-/_", "a/a.b",
                 "a/...", "a/.a", "a/a.", "x" * 100 + "/" + "y" * 100]
        invalid = ["", "a", "/a", "a/", "/", "a//b", "a/b/c", "./a", "a/.", "a/.."]
        owner_chars = string.ascii_letters + string.digits + "_-"
        repo_chars = owner_chars + "."
        for char in map(chr, range(128)):
            (valid if char in owner_chars else invalid).append(f"{char}/b")
            (valid if char in repo_chars else invalid).append(f"a/b{char}")
        invalid += ["é/b", "a/bé", "a/b١"]
        # A wrong separator between two valid components is not a slash, so it must be a usage error,
        # never an IndexError from splitting on "/".
        invalid += ["a\\b", "a\\\\b", "a/\\b", "a\\/b", "abc", "a b", "///", "a//", "//b", "/a/b", "a/b/",
                    "a/b/c/d"]
        invalid += [f"a{char}b" for char in map(chr, range(128)) if char != "/"]
        self.check_arguments("repository", [(name, name) for name in valid], invalid)

    def test_sha_boundaries(self):
        # The two accepted widths are adjacent to rejected lengths on both sides.
        valid = ["09af" * 10, "fa90" * 16]
        invalid = ["a" * size for size in (0, 1, 38, 39, 41, 62, 63, 65, 66, 88)]
        for width, position in ((40, 0), (40, 39), (64, 40), (64, 63)):
            for char in [*map(chr, range(128)), "é", "١"]:
                sha = "a" * position + char + "a" * (width - position - 1)
                (valid if char in "0123456789abcdef" else invalid).append(sha)
        self.check_arguments("commit_sha", [(sha, sha) for sha in valid], invalid)

    def test_pull_number_boundaries(self):
        # A single nonzero decimal digit may be followed by any number of decimal digits.
        valid = [("1", 1), ("9", 9), ("10", 10), ("99", 99), ("100", 100),
                 ("155", 155), ("999", 999), ("1000", 1000), ("1" + "0" * 30, 10**30)]
        invalid = ["", "0", "00", "01", "-1", "+1", "1.0", "1_0", "1e2", "١", "1١"]
        for char in map(chr, range(128)):
            if char in "123456789":
                valid.append((char + "1", int(char) * 10 + 1))
            else:
                invalid.append(char + "1")
            if char in string.digits:
                valid.append(("1" + char, 10 + int(char)))
            else:
                invalid.append("1" + char)
        self.check_arguments("pull_number", valid, invalid)

    def test_live_path_boundaries(self):
        validate = self.validator("live_name")
        error = validate.__globals__["ReviewedFilesError"]
        for current, old, status in (
            ("x", None, "added"),
            ("x", "", "added"),
            (" ", " ", "renamed"),
            ("./x\t" + "é" * 128, "x", "copied"),
        ):
            with self.subTest(current=current, old=old, status=status):
                item = {"filename": current, "previous_filename": old, "status": status}
                self.assertEqual(validate(item), current.encode())
        invalid = [
            None, [], {}, {"filename": None}, {"filename": 1}, {"filename": ""},
            {"filename": "x", "previous_filename": []},
        ]
        invalid += [
            {"filename": current, "previous_filename": old}
            for char in ("\n", "\r") for current, old in ((char, ""), ("x", char))
        ]
        for item in invalid:
            with self.subTest(invalid=item):
                with self.assertRaises(error):
                    validate(item)
        for status in ("renamed", "copied"):
            for old in (None, "", 1):
                with self.subTest(status=status, old=old):
                    item = {"filename": "x", "previous_filename": old, "status": status}
                    with self.assertRaisesRegex(error, "has no old path"):
                        validate(item)

    def test_path_preview_truncation_at_95_96_and_97_bytes(self):
        preview = self.validator("path_preview")
        prefix = "é".encode() * 47
        for path, expected in (
            (prefix + b"x", repr(prefix + b"x")),
            (prefix + b"xy", repr(prefix + b"xy")),
            (prefix + b"x" + "é".encode(), repr(prefix + b"x\xc3") + "..."),
        ):
            with self.subTest(length=len(path)):
                self.assertEqual(preview(path + b"\n"), expected)


class ReviewedFilesTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.scratch = Path(directory.name)
        self.repo = self.scratch / "repo"
        self.repo.mkdir()
        self.output = self.scratch / "output"
        self.output.mkdir()
        self.env = {
            **os.environ, "REPO_ROOT": str(self.repo),
            "PATH": str(self.scratch) + os.pathsep + os.environ["PATH"],
        }

    def git(self, *args):
        result = subprocess.run(
            ["git", "-c", "user.name=Reviewer", "-c", "user.email=reviewer@example.test",
             "-c", "diff.renames=true", "-c", "commit.gpgSign=false", *args],
            cwd=self.repo, check=True, capture_output=True,
        )
        return result.stdout

    def commit(self):
        self.git("add", "--all")
        self.git("commit", "--allow-empty", "-qm", "Fixture")
        return self.git("rev-parse", "HEAD").decode().strip()

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-I", "-B", str(TOOL), *map(str, args)],
            cwd=self.repo, env=self.env, capture_output=True, text=True, timeout=10,
        )

    def record(self, base, head):
        return self.cli("manifest", "--pr", 12, "--base", base, "--head", head, "--directory", self.output)

    def test_manifest_matches_the_recipe_on_a_three_dot_diff(self):
        self.git("init", "-q")
        (self.repo / "old\nname").write_text("identical rename content")
        (self.repo / "deleted.txt").write_text("removed")
        fork = self.commit()
        branch = self.git("branch", "--show-current").decode().strip()
        self.git("checkout", "-qb", "base")
        (self.repo / "base-only.txt").write_text("content exclusive to the base branch")
        base = self.commit()
        self.git("checkout", "-q", branch)
        name = 'é"quote\\backslash\ttab.txt'
        (self.repo / "old\nname").rename(self.repo / name)
        (self.repo / "deleted.txt").unlink()
        (self.repo / "-leading").touch()
        head = self.commit()
        result = self.record(base, head)
        self.assertEqual(result.returncode, 0, result.stderr)
        path = Path(result.stdout.strip().removeprefix("manifest: "))
        self.assertEqual(path.name, f"reviewed-files-12-{base}-{head}.txt")
        self.assertEqual(path.parent.parent, self.output)
        self.assertEqual(stat.S_IMODE(path.parent.stat().st_mode), 0o700)
        recipe_names = self.git("diff", "--name-only", "-z", f"{base}...{head}").split(b"\0")[:-1]
        self.assertEqual(path.read_bytes(), b"".join(name + b"\n" for name in sorted(recipe_names)))
        self.assertEqual(path.read_bytes(), f"-leading\ndeleted.txt\n{name}\n".encode())
        empty = self.record(fork, fork)
        self.assertEqual(empty.returncode, 0, empty.stderr)
        self.assertEqual(Path(empty.stdout.strip().removeprefix("manifest: ")).read_bytes(), b"")
        second = self.record(base, head)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertNotEqual(second.stdout, result.stdout)

    def test_manifest_refuses_line_breaks_and_git_failure(self):
        self.git("init", "-q")
        base = self.commit()
        for char in ("\r", "\n"):
            with self.subTest(char=char):
                path = self.repo / f"line{char}break"
                path.touch()
                head = self.commit()
                path.unlink()
                deleted = self.commit()
                for older, newer in ((base, head), (head, deleted)):
                    result = self.record(older, newer)
                    self.assertIn("current filename holds a line break", result.stderr)
                    self.assertEqual(result.returncode, 1)
                base = deleted
        result = self.record(base, "0" * 40)
        self.assertIn("cannot read git diff", result.stderr)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(list(self.output.iterdir()), [])

    def test_manifest_cleans_up_a_partial_write(self):
        self.git("init", "-q")
        base = self.commit()
        script = """
import runpy
import sys
from pathlib import Path
from unittest.mock import patch

def partial_write(path, data):
    path.touch()
    raise OSError("write failed")

sys.argv = sys.argv[1:]
with patch.object(Path, "write_bytes", partial_write):
    runpy.run_path(sys.argv[0], run_name="__main__")
"""
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-c", script, str(TOOL), "manifest",
             "--pr", "12", "--base", base, "--head", base, "--directory", str(self.output)],
            cwd=self.repo, env=self.env, capture_output=True, text=True, timeout=10,
        )
        self.assert_refused(result, "write failed")
        self.assertEqual(list(self.output.iterdir()), [])

    def compare(self, pages, manifest, *, count=1, before=None, after=None, failure=None):
        (self.output / "manifest").write_bytes(manifest)
        calls = [["api", LIVE[0]], ["api", "--paginate", LIVE[1]], ["api", LIVE[0]]]
        steps = self.scratch / "steps.json"
        responses = [
            json.dumps({"head": {"sha": HEAD}, "changed_files": count} if before is None else before),
            pages,
            json.dumps({"head": {"sha": HEAD}, "changed_files": count} if after is None else after),
        ]
        steps.write_text(json.dumps(list(zip(calls, responses))), encoding="utf-8")
        gh = self.scratch / "gh"
        gh.write_text(
            f"#!{sys.executable}\n"
            "import json, sys\nfrom pathlib import Path\n"
            "steps = Path(__file__).with_name('steps.json')\n"
            "pending = json.loads(steps.read_text())\n"
            "expected, body = pending.pop(0)\n"
            "assert expected == sys.argv[1:], sys.argv\n"
            "steps.write_text(json.dumps(pending))\n"
            "print(body)\n"
            f"sys.exit(4 if len(pending) == {None if failure is None else 2 - failure} else 0)\n",
            encoding="utf-8",
        )
        gh.chmod(0o700)
        result = self.cli("reconcile", "--repo", "example/project", "--pr", 12,
                          "--head", HEAD, "--manifest", self.output / "manifest")
        # Even a failing file-page read may have returned a partial body.
        remaining = json.loads(steps.read_text())
        self.assertEqual(len(remaining), 0 if failure is None else 2 - failure, result.stderr)
        return result

    def assert_refused(self, result, diagnostic):
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(diagnostic, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_reconcile_matches_paginated_unicode_renamed_deleted_and_copied_paths(self):
        pages = json.dumps([
            {"filename": "é", "status": "renamed", "previous_filename": "old"},
            {"filename": "gone", "status": "removed"},
        ]) + json.dumps([{"filename": "copy", "status": "copied", "previous_filename": "old copy"}])
        result = self.compare(pages, "copy\ngone\né\n".encode(), count=3)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("MATCH", result.stdout)
        self.assertEqual(self.compare("[]", b"", count=0).returncode, 0)

    def test_reconcile_checks_both_heads_and_counts(self):
        # Both reads must name exactly the reviewed head: a lower, higher, shorter or longer
        # value must be refused, not only a lexicographically greater one.
        wrong_heads = ["0" * 40, "9" * 40, "b" * 40, "f" * 40, "a" * 39 + "0", "a" * 39 + "b",
                       "0" + "a" * 39, "b" + "a" * 39, "a" * 39, "a" * 41, "", None, 1]
        for phase in ("before", "after"):
            paths = '[{"filename":"file"}]'
            for pr in ([], {}, {"head": []}, {"head": {}}):
                with self.subTest(phase=phase, pr=pr):
                    self.assert_refused(self.compare(paths, b"file\n", **{phase: pr}), "not the reviewed head")
            for sha in wrong_heads:
                with self.subTest(phase=phase, sha=sha):
                    pr = {"head": {"sha": sha}, "changed_files": 1}
                    self.assert_refused(self.compare(paths, b"file\n", **{phase: pr}), "not the reviewed head")
            for invalid in (None, True, -1, "1", 1.0):
                with self.subTest(phase=phase, count=invalid):
                    pr = {"head": {"sha": HEAD}, "changed_files": invalid}
                    self.assert_refused(self.compare(paths, b"file\n", **{phase: pr}), "not a count")

    def test_reconcile_refuses_a_count_that_moves_in_either_direction(self):
        # The page and manifest agree with the first read, so only the second read can refuse.
        thousand = [f"file-{index:04}" for index in range(1000)]
        pages_1000 = json.dumps([{"filename": name} for name in thousand])
        manifest_1000 = ("\n".join(thousand) + "\n").encode()
        cases = ((1, 0, '[{"filename":"a"}]', b"a\n"), (1, 2, '[{"filename":"a"}]', b"a\n"),
                 (0, 1, "[]", b""), (2, 1, '[{"filename":"a"},{"filename":"b"}]', b"a\nb\n"),
                 (1, 1000, '[{"filename":"a"}]', b"a\n"), (1000, 1, pages_1000, manifest_1000))
        for before, after, pages, manifest in cases:
            with self.subTest(before=before, after=after):
                moved = {"head": {"sha": HEAD}, "changed_files": after}
                result = self.compare(pages, manifest, count=before, after=moved)
                self.assert_refused(result, "count changed while it was read")
        # The same page and manifest do match when the second read agrees.
        self.assertEqual(self.compare('[{"filename":"a"}]', b"a\n", count=1).returncode, 0)
        self.assertEqual(self.compare("[]", b"", count=0).returncode, 0)
        self.assertEqual(self.compare(pages_1000, manifest_1000, count=1000).returncode, 0)

    def test_reconcile_refuses_bad_pages_records_and_partial_reads(self):
        for pages, diagnostic in (
            (" ", "no page"),
            ("[]{", "ERROR:"),
            ("[]{}", "not a list of files"),
            ("[][null]", "record that is not a file"),
            ('[{"filename":""}]', "invalid filename"),
            ('[{"filename":2}]', "invalid filename"),
            ('[{"filename":"file","previous_filename":2}]', "invalid filename"),
            ('[{"filename":"file","status":"copied","previous_filename":""}]', "has no old path"),
            ('[{"filename":"file","status":"renamed"}]', "has no old path"),
        ):
            with self.subTest(pages=pages):
                self.assert_refused(self.compare(pages, b"", count=0), diagnostic)
        for index in range(3):
            with self.subTest(failed_read=index):
                self.assert_refused(self.compare("[]", b"", count=0, failure=index), "cannot read")

    def test_reconcile_refuses_line_breaks_in_either_path(self):
        for char in ("\r", "\n"):
            for key in ("filename", "previous_filename"):
                with self.subTest(char=char, key=key):
                    file = {"filename": "file", "status": "renamed", "previous_filename": "old"}
                    file[key] += char + "another"
                    self.assert_refused(self.compare(json.dumps([file]), b"file\n"), "with a line break")

    def test_reconcile_enforces_raw_limit_distinct_count_and_literal_match(self):
        records = [{"filename": f"file-{index:04}"} for index in reversed(range(2999))]
        expected = b"".join(f"file-{index:04}\n".encode() for index in range(2999))
        self.assertEqual(self.compare(json.dumps(records), expected, count=2999).returncode, 0)
        for extra in (1, 2):
            self.assert_refused(self.compare(json.dumps(records + records[:extra]), expected, count=2999), "3000 or more")
        duplicate = '[{"filename":"file"},{"filename":"file"}]'
        self.assert_refused(self.compare(duplicate, b"file\nfile\n", count=2), "1 distinct files")
        self.assert_refused(self.compare('[{"filename":"file"}]', b"file\n", count=0), "1 distinct files")
        # The original recipe counts distinct paths but also preserves duplicates for the byte comparison.
        self.assert_refused(self.compare(duplicate, b"file\n"), "differs from the reviewed manifest")
        for wrong in (b"other\n", b"file\r\n", b"file"):
            with self.subTest(wrong=wrong):
                self.assert_refused(self.compare('[{"filename":"file"}]', wrong), "differs from the reviewed manifest")

    def test_reconcile_names_the_first_difference_safely(self):
        live_path = "new\x1b[31m\tfileé"
        reviewed_path = b"old\rpath"
        pages = json.dumps([{"filename": "!first"}, {"filename": live_path}])
        result = self.compare(pages, b"!first\n" + reviewed_path + b"\n", count=2)
        self.assert_refused(result, "differs from the reviewed manifest at line 2")
        self.assertIn(f"reviewed {reviewed_path!r}, live {live_path.encode()!r}", result.stderr)
        self.assertNotIn("\x1b", result.stderr)
        self.assertNotIn("\t", result.stderr)
        self.assertEqual(len(result.stderr.splitlines()), 1)

        path = "\x1b" * 128 + "tail"
        result = self.compare(json.dumps([{"filename": path}]), b"")
        self.assert_refused(result, "at line 1 (reviewed end of file, live " + repr(path.encode()[:96]) + "...)")
        self.assertNotIn("tail", result.stderr)
        result = self.compare("[]", b"removed", count=0)
        self.assert_refused(result, "reviewed b'removed' (missing final LF), live end of file")

    def test_cli_argument_boundaries_before_io(self):
        calls = self.scratch / "subprocess-called"
        for executable in ("git", "gh"):
            shim = self.scratch / executable
            shim.write_text(f"#!/bin/sh\ntouch {shlex.quote(str(calls))}\nexit 1\n")
            shim.chmod(0o700)
        missing_command = self.cli()
        self.assertEqual(missing_command.returncode, 2, missing_command.stderr)
        self.assertIn("required: command", missing_command.stderr)
        self.assertFalse(calls.exists())
        record = ["manifest", "--base", "b" * 40, "--head", HEAD, "--pr", "12"]
        compare = ["reconcile", "--pr", "12", "--repo", "example/project", "--head", HEAD,
                   "--manifest", str(self.output / "manifest")]
        for args, flag, invalid, diagnostic in (
            (record, "--base", ("", "HEAD", "b" * 39), "full commit SHA"),
            (record, "--head", ("", "HEAD", HEAD[:39], HEAD + "a"), "full commit SHA"),
            (record, "--pr", ("", "0", "01"), "positive pull request number"),
            (compare, "--head", ("", "HEAD", HEAD[:39]), "full commit SHA"),
            (compare, "--repo", ("", "example/.", "example/..", "example/bad/repo",
                                  "example/repo?ref=main", "example\\repo", "example//repo", "/example/repo",
                                  "example/repo/", "example", "example/repo/extra", "a\\b", "abc", "///"),
             "owner/repo"),
            (compare, "--pr", ("", "0", "../12"), "positive pull request number"),
            (compare, "--manifest", (), ""),
        ):
            index = args.index(flag)
            for value in (*invalid, None):
                with self.subTest(command=args[0], flag=flag, value=value):
                    candidate = args.copy()
                    if value is None:
                        del candidate[index:index + 2]
                    else:
                        candidate[index + 1] = value
                    result = self.cli(*candidate)
                    self.assertFalse(calls.exists(), "invalid arguments reached git or gh")
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertEqual(result.stdout, "")
                    self.assertIn("required: " + flag if value is None else diagnostic, result.stderr)
        self.assertEqual(list(self.output.iterdir()), [])

    def test_repo_root_wins_over_the_working_directory_and_cwd_is_the_fallback(self):
        self.git("init", "-q")
        head = self.commit()
        elsewhere = self.scratch / "elsewhere"
        elsewhere.mkdir()
        for label, root, cwd in (("REPO_ROOT", str(self.repo), elsewhere), ("cwd", None, self.repo)):
            with self.subTest(source=label):
                env = {key: value for key, value in self.env.items() if key != "REPO_ROOT"}
                if root:
                    env["REPO_ROOT"] = root
                result = subprocess.run(
                    [sys.executable, "-I", "-B", str(TOOL), "manifest", "--pr", "12", "--base", head,
                     "--head", head, "--directory", str(self.output)],
                    cwd=cwd, env=env, capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_manifest_accepts_full_sha_widths_and_three_digit_pr(self):
        # A Git shim isolates parsing and checks exactly what gets passed to diff.
        calls = self.scratch / "git-arguments"
        self.env["TMPDIR"] = str(self.output)
        shim = self.scratch / "git"
        shim.write_text(f"#!/bin/sh\nprintf '%s\\n' \"$@\" > {shlex.quote(str(calls))}\n")
        shim.chmod(0o700)
        for width, directory in ((40, ["--directory", self.output]), (64, [])):
            with self.subTest(width=width, directory=directory):
                base, head = "a" * width, "b" * width
                result = self.cli("manifest", "--base", base, "--head", head, "--pr", "155", *directory)
                self.assertEqual(result.returncode, 0, result.stderr)
                path = Path(result.stdout.strip().removeprefix("manifest: "))
                self.assertEqual(path.name, f"reviewed-files-155-{base}-{head}.txt")
                self.assertEqual(path.parent.parent, self.output)
                self.assertEqual(path.read_bytes(), b"")
                self.assertEqual(calls.read_text().splitlines(),
                                 ["diff", "--name-only", "-z", f"{base}...{head}", "--"])


if __name__ == "__main__":
    unittest.main()
