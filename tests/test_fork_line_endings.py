"""The files two upstream tests read as bytes are checked out with LF, whatever core.autocrlf says.

test_v200_doc_type.UnchangedOutputTest compares check's output on tests/corpus/**/*.md with hashes in a fixture, and the
output carries the sha256 of the final file's bytes. test_v213_tests.PacedLimitTest reads PACE_SECONDS from
tests/test_v200_diff_full.py with a regex anchored at the line end. A CRLF checkout (Git for Windows sets
core.autocrlf=true system-wide) fails both. .gitattributes fixes these paths to LF; this test checks the attribute and,
when the working tree is a git checkout, that the files on disk carry no CR.
"""
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
PATHS = sorted(path.relative_to(ROOT).as_posix() for path in (ROOT / "tests" / "corpus").rglob("*.md"))
PATHS.append("tests/test_v200_diff_full.py")


def _git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, timeout=60)


@unittest.skipUnless((ROOT / ".git").exists() and _git("rev-parse").returncode == 0, "not a git checkout")
class LineEndingTests(unittest.TestCase):
    def test_attribute_fixes_lf(self):
        result = _git("check-attr", "eol", "--", *PATHS)
        lines = result.stdout.decode("utf-8").splitlines()
        self.assertEqual(len(lines), len(PATHS))
        wrong = [line for line in lines if not line.endswith(": eol: lf")]
        self.assertEqual(wrong, [], "these paths are not fixed to LF in .gitattributes")

    def test_files_on_disk_have_no_cr(self):
        with_cr = [path for path in PATHS if b"\r" in (ROOT / path).read_bytes()]
        self.assertEqual(
            with_cr,
            [],
            "git applies .gitattributes only to files it writes, so a clone made before it keeps CR. "
            "Delete these files and run `git checkout -- tests/corpus tests/test_v200_diff_full.py`.",
        )


if __name__ == "__main__":
    unittest.main()
