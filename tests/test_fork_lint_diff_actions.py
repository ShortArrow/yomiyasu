"""利用者の行動の表（docs/user-actions-table-lint-diff.md）の lint と diff の行を、そのまま試験にしたもの。

各試験の docstring に、表の行の ID（L-nn、D-nn）を書く。後半は、表と試験の結びつきを確かめる。
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINT = ROOT / "scripts" / "yomiyasu_lint.py"
DIFF = ROOT / "scripts" / "yomiyasu_diff.py"
TABLE = ROOT / "docs" / "user-actions-table-lint-diff.md"
THIS_FILE = "tests/test_fork_lint_diff_actions.py"

CLEAN = "これは確認用の文です。\n"
WARN = "重要なのは、テストを書くことです。\n"
FOUR_CANDIDATES = (
    "重要なのは、テストを書くことです。\n"
    "本記事では、設計の解像度を上げる方法を紹介します。\n"
    "これは**「重要」**です。\n"
)
BEFORE = "田中が佐藤を承認した。設定は3日ごとに保存します。\n"
AFTER = "佐藤が田中を承認した。設定は30日ごとに保存しません。\n"


def _text(path):
    """チェックアウトの改行（LF でも CRLF でも）によらず、LF に直した本文を返す。"""
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


class _Scratch(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.work = Path(holder.name)
        self.env = dict(os.environ, PYTHONIOENCODING="utf-8")

    def put(self, name, text):
        (self.work / name).write_bytes(text.encode("utf-8"))

    def run_tool(self, tool, *args, stdin=None):
        process = subprocess.run([sys.executable, "-B", str(tool)] + [str(arg) for arg in args], cwd=str(self.work), env=self.env,
                                 capture_output=True, timeout=120, input=stdin if stdin is not None else b"", stdin=None)
        return process.returncode, (process.stdout + process.stderr).decode("utf-8")


class LintActions(_Scratch):
    def test_given_candidates_when_lint_without_fail_on_then_exit_0_and_the_candidates_are_shown(self):
        """L-01"""
        self.put("a.md", FOUR_CANDIDATES)
        code, output = self.run_tool(LINT, "a.md")
        self.assertEqual(code, 0, output)
        self.assertIn("見直し候補: 4件", output)

    def test_given_a_warn_candidate_when_lint_with_fail_on_warn_then_exit_1(self):
        """L-02"""
        self.put("a.md", WARN)
        code, output = self.run_tool(LINT, "a.md", "--fail-on", "warn")
        self.assertEqual(code, 1, output)

    def test_given_a_warn_candidate_when_lint_with_strict_then_exit_1(self):
        """L-03"""
        self.put("a.md", WARN)
        code, output = self.run_tool(LINT, "a.md", "--strict")
        self.assertEqual(code, 1, output)

    def test_given_no_candidates_when_lint_with_fail_on_warn_then_exit_0(self):
        """L-04"""
        self.put("a.md", CLEAN)
        code, output = self.run_tool(LINT, "a.md", "--fail-on", "warn")
        self.assertEqual(code, 0, output)

    def test_given_an_unknown_fail_on_value_when_lint_then_exit_2(self):
        """L-05"""
        self.put("a.md", CLEAN)
        code, output = self.run_tool(LINT, "a.md", "--fail-on", "zzz")
        self.assertEqual(code, 2, output)

    def test_given_a_missing_file_when_lint_then_exit_2(self):
        """L-06"""
        code, output = self.run_tool(LINT, "nofile.md")
        self.assertEqual(code, 2, output)

    def test_given_candidates_when_lint_with_json_then_counts_and_candidate_count_are_given(self):
        """L-07"""
        self.put("a.md", FOUR_CANDIDATES)
        code, output = self.run_tool(LINT, "a.md", "--json")
        self.assertEqual(code, 0, output)
        data = json.loads(output)
        self.assertEqual(data["counts"], {"error": 1, "warn": 2, "info": 1})
        self.assertEqual(data["candidate_count"], 4)

    def test_given_no_candidates_when_lint_then_the_first_three_lines_are_the_documented_ones(self):
        """L-08"""
        self.put("a.md", CLEAN)
        code, output = self.run_tool(LINT, "a.md")
        self.assertEqual(code, 0, output)
        self.assertEqual(output.splitlines()[:3], [
            "表現・書式の検査を実行しました。",
            "見直し候補: 0件",
            "この検査では、意味の保持と読者にとっての分かりやすさは判定していません。",
        ])

    def test_given_text_on_stdin_when_lint_dash_then_the_same_candidates_as_the_file(self):
        """L-09"""
        self.put("a.md", FOUR_CANDIDATES)
        _, from_file = self.run_tool(LINT, "a.md", "--json")
        code, from_stdin = self.run_tool(LINT, "-", "--json", stdin=FOUR_CANDIDATES.encode("utf-8"))
        self.assertEqual(code, 0, from_stdin)
        self.assertEqual(json.loads(from_stdin)["counts"], json.loads(from_file)["counts"])


class DiffActions(_Scratch):
    def test_given_meaning_risks_when_diff_with_fail_on_then_exit_1(self):
        """D-01"""
        self.put("before.md", BEFORE)
        self.put("after.md", AFTER)
        code, output = self.run_tool(DIFF, "before.md", "after.md", "--fail-on=meaning-risk")
        self.assertEqual(code, 1, output)

    def test_given_the_same_text_when_diff_with_fail_on_then_exit_0_and_no_change(self):
        """D-02"""
        self.put("a.md", CLEAN)
        code, output = self.run_tool(DIFF, "a.md", "a.md", "--fail-on=meaning-risk")
        self.assertEqual(code, 0, output)
        self.assertIn("状態: 変更なし", output)

    def test_given_meaning_risks_when_diff_then_the_three_documented_risks_are_listed(self):
        """D-03"""
        self.put("before.md", BEFORE)
        self.put("after.md", AFTER)
        _, output = self.run_tool(DIFF, "before.md", "after.md", "--stance=説明")
        self.assertIn("■ 意味が変わる恐れ（3件", output)
        for line in ("「が」「を」などが入れ替わった", "数値が変わった", "否定の有無が変わった"):
            self.assertIn(line, output)

    def test_given_a_text_when_diff_endings_then_only_the_distribution_is_shown(self):
        """D-04"""
        self.put("a.md", CLEAN)
        code, output = self.run_tool(DIFF, "--endings", "a.md")
        self.assertEqual(code, 0, output)
        self.assertIn("文末の種類", output)
        self.assertNotIn("差分の検査を実行しました", output)

    def test_given_a_missing_file_when_diff_then_exit_2(self):
        """D-05"""
        self.put("a.md", CLEAN)
        code, output = self.run_tool(DIFF, "a.md", "nofile.md")
        self.assertEqual(code, 2, output)


class TableLink(unittest.TestCase):
    def rows(self):
        text = _text(TABLE)
        return {cells[0]: cells for cells in ([c.strip() for c in line.strip().strip("|").split("|")] for line in text.splitlines()
                                              if re.match(r"\| [LD]-\d\d ", line))}

    def test_given_the_table_when_read_then_each_test_named_in_it_exists(self):
        tree = _text(ROOT / THIS_FILE)
        for row_id, cells in self.rows().items():
            named = re.findall(r"`tests/test_fork_lint_diff_actions\.py::(\w+)::(\w+)`", cells[5])
            if "未決" not in cells[5]:
                self.assertTrue(named, "%s names no test" % row_id)
            for class_name, test_name in named:
                self.assertRegex(tree, r"class %s\b[\s\S]*?def %s\(" % (class_name, test_name), row_id)

    def test_given_the_tests_when_read_then_each_names_a_row_of_the_table(self):
        rows = self.rows()
        source = _text(ROOT / THIS_FILE)
        named = re.findall(r'def (test_\w+)\(self\):\n        """([LD]-\d\d)"""', source)
        self.assertTrue(named)
        for test_name, row_id in named:
            self.assertIn(row_id, rows, test_name)
            self.assertIn(test_name, rows[row_id][5], row_id)

    def test_given_an_undecided_row_when_read_then_it_has_no_test(self):
        source = _text(ROOT / THIS_FILE)
        for row_id, cells in self.rows().items():
            if "未決" in cells[5]:
                self.assertNotIn('"""%s"""' % row_id, source, row_id)
                self.assertEqual(cells[4].split("（")[0], "なし", row_id)


if __name__ == "__main__":
    unittest.main()
