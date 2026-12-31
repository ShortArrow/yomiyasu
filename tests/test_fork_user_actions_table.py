"""利用者の行動の表（docs/user-actions-table.md）と、それを確かめる試験。

前半は、表のうちまだ試験で押さえられていなかった行（Given / When / Then）を、そのまま試験にしたもの。
後半は、表と試験の結びつきを確かめる。表の「試験」の欄に書いた試験が実在すること、この
ファイルの試験が表のどの行のものかを docstring の B-nn で名乗ること、表にない行を試験が名乗らないことを調べる。
"""
import ast
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts" / "yomiyasu_check.py"
TABLE = ROOT / "docs" / "user-actions-table.md"
THIS_FILE = "tests/test_fork_user_actions_table.py"

FINAL = "これは確認用の文です。\n"
MATERIAL = "確認用の資料です。\n"


class _Scratch(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.work = Path(holder.name)
        self.state = self.work / "state"
        (self.work / "final.md").write_bytes(FINAL.encode("utf-8"))
        (self.work / "material.md").write_bytes(MATERIAL.encode("utf-8"))
        self.env = dict(os.environ, HOME=str(self.work), PYTHONIOENCODING="utf-8")
        for name in ("YOMIYASU_STATE_DIR", "YOMIYASU_SESSION", "CODEX_THREAD_ID", "CLAUDE_PROJECT_DIR"):
            self.env.pop(name, None)

    def check(self, *args):
        process = subprocess.run([sys.executable, "-B", str(CHECK)] + [str(arg) for arg in args], cwd=str(self.work),
                                 env=self.env, capture_output=True, timeout=120, stdin=subprocess.DEVNULL)
        return process.returncode, (process.stdout + process.stderr).decode("utf-8")

    def run_final(self, *extra):
        return self.check("run", "--final", "final.md", "--material", "material.md", "--state-dir", self.state, *extra)

    def verify_final(self, name="final.md"):
        return self.check("verify", "--final", name, "--state-dir", self.state)

    def records(self):
        return sorted(path for path in self.state.glob("runs/*/attempt-*.json") if re.fullmatch(r"attempt-\d+\.json", path.name))


class TestUnpinnedCells(_Scratch):
    def test_given_no_record_when_run_then_exit_0_and_one_record_is_written(self):
        """B-01"""
        code, output = self.run_final()
        self.assertEqual(code, 0, output)
        self.assertIn("新規作成、1回目", output)
        self.assertEqual(len(self.records()), 1)

    def test_given_a_record_when_run_the_same_final_again_then_it_is_attempt_2_of_the_same_run(self):
        """B-02"""
        self.run_final()
        code, output = self.run_final()
        self.assertEqual(code, 0, output)
        self.assertIn("attempt=2", output)
        self.assertEqual(len(self.records()), 2)
        self.assertEqual(len({path.parent for path in self.records()}), 1)

    def test_given_no_record_when_verify_then_exit_1_and_it_says_there_is_no_record(self):
        """B-03"""
        code, output = self.verify_final()
        self.assertEqual(code, 1, output)
        self.assertIn("no_record", output)
        self.assertIn("検査記録がありません", output)

    def test_given_a_record_when_the_final_is_edited_then_verify_says_there_is_no_record(self):
        """B-04"""
        self.run_final()
        (self.work / "edited.md").write_bytes((FINAL + "別の文です。\n").encode("utf-8"))
        code, output = self.verify_final("edited.md")
        self.assertEqual(code, 1, output)
        self.assertIn("no_record", output)

    def test_given_an_unknown_doc_type_when_run_then_exit_2_and_the_allowed_values_are_listed(self):
        """B-09"""
        code, output = self.run_final("--doc-type", "zzz")
        self.assertEqual(code, 2, output)
        self.assertIn("--doc-type に使えない値です: zzz", output)
        self.assertIn("pr（PR説明）", output)
        self.assertEqual(self.records(), [])

    def test_given_a_damaged_record_when_run_again_then_verify_uses_the_new_record(self):
        """B-14"""
        self.run_final()
        for path in self.records():
            path.write_bytes(b"{broken")
        code, output = self.verify_final()
        self.assertEqual(code, 1, output)
        self.assertIn("invalid_record", output)
        self.run_final()
        code, output = self.verify_final()
        self.assertEqual(code, 0, output)
        self.assertIn("executed via=verify", output)
        self.assertIn("実行した記録があり", output)

    def test_given_neither_source_nor_material_when_run_then_exit_2_with_usage_and_no_record(self):
        """B-18"""
        code, output = self.check("run", "--final", "final.md", "--state-dir", self.state)
        self.assertEqual(code, 2, output)
        self.assertIn("使い方: yomiyasu_check.py run", output)
        self.assertEqual(self.records(), [])

    @unittest.skipUnless(os.name == "nt", "Windows でだけ、フォルダを開く失敗が Permission denied と報告される")
    @unittest.expectedFailure
    def test_given_the_final_is_a_folder_when_run_then_the_message_does_not_blame_permission(self):
        """B-08"""
        (self.work / "folder").mkdir()
        code, output = self.check("run", "--final", "folder", "--material", "material.md", "--state-dir", self.state)
        self.assertEqual(code, 2, output)
        self.assertNotIn("Permission denied", output)

    @unittest.skipIf(os.name == "nt", "Windows の動きは B-08（macOS は CI にジョブがなく、確かめていない）")
    def test_given_the_final_is_a_folder_when_run_on_linux_then_it_exits_2_without_blaming_permission(self):
        """B-19"""
        (self.work / "folder").mkdir()
        code, output = self.check("run", "--final", "folder", "--material", "material.md", "--state-dir", self.state)
        self.assertEqual(code, 2, output)
        self.assertIn("Error opening file folder", output)
        self.assertNotIn("Permission denied", output)
        self.assertEqual(self.records(), [])


def _table_rows():
    rows = {}
    for line in TABLE.read_text(encoding="utf-8").splitlines():
        match = re.match(r"\|\s*(B-\d+)\s*\|", line)
        if match:
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            rows[match.group(1)] = cells
    return rows


FULL_REFERENCE = re.compile(r"`tests/[\w./]+\.py::\w+::\w+`")


def _unparsed_references(cell):
    """表の欄のうち、`tests/ファイル.py::クラス::テスト` の形で書かれていない `::` を含む断片を返す。

    そういう書き方は欄の検査（`::` を含むか）を通るが、実在の確認では読み飛ばされる。
    """
    return [part for part in FULL_REFERENCE.sub("", cell).split() if "::" in part]


def _defined_tests(relative):
    tree = ast.parse((ROOT / relative).read_text(encoding="utf-8"))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for member in node.body:
                if isinstance(member, ast.FunctionDef) and member.name.startswith("test"):
                    found.add((node.name, member.name))
    return found


class TestTableMatchesTheCode(unittest.TestCase):
    def test_given_the_table_when_read_then_every_row_has_six_cells_and_a_known_ending(self):
        rows = _table_rows()
        self.assertGreaterEqual(len(rows), 10)
        for key, cells in rows.items():
            self.assertEqual(len(cells), 6, key)
            self.assertTrue(cells[5].startswith(("同じ", "違う")), key)
            self.assertTrue(cells[4].startswith("なし") or "::" in cells[4], key)

    def test_given_the_table_when_each_test_reference_is_looked_up_then_it_exists(self):
        for key, cells in _table_rows().items():
            for relative, klass, name in re.findall(r"`(tests/[\w./]+\.py)::(\w+)::(\w+)`", cells[4]):
                self.assertIn((klass, name), _defined_tests(relative), "{}: {}::{}::{}".format(key, relative, klass, name))

    def test_given_a_test_cell_when_a_reference_is_not_in_the_full_form_then_it_is_reported(self):
        full = "`tests/test_fork_user_actions_table.py::TestUnpinnedCells::test_x`"
        self.assertEqual(_unparsed_references(full), [])
        self.assertEqual(_unparsed_references(full + "、" + full), [])
        self.assertEqual(_unparsed_references("なし"), [])
        for broken in ("tests/test_x.py::TestA::test_b", "`tests/test_x.py::test_b`", "foo::bar", "`tests/test_x.py::TestA::`"):
            self.assertEqual(len(_unparsed_references(broken)), 1, broken)
        self.assertEqual(len(_unparsed_references(full + "、`tests/test_x.py::test_b`")), 1)

    def test_given_the_table_when_each_test_cell_is_read_then_every_reference_is_in_the_full_form(self):
        for key, cells in _table_rows().items():
            self.assertEqual(_unparsed_references(cells[4]), [], key)

    def test_given_the_tests_in_this_file_when_compared_with_the_table_then_the_same_rows_are_named(self):
        own = {}
        for klass, name in _defined_tests(THIS_FILE):
            if klass != "TestUnpinnedCells":
                continue
            tree = ast.parse((ROOT / THIS_FILE).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name == name:
                    own[(ast.get_docstring(node) or "").strip()] = name
        cited = set()
        for key, cells in _table_rows().items():
            for _relative, _klass, name in re.findall(r"`(tests/test_fork_user_actions_table\.py)::(\w+)::(\w+)`", cells[4]):
                cited.add((key, name))
        self.assertEqual({(key, name) for key, name in own.items()}, cited)

    def test_given_a_row_that_differs_from_then_when_looked_up_then_a_test_is_marked_as_a_known_failure(self):
        source = (ROOT / THIS_FILE).read_text(encoding="utf-8")
        known_failures = set(re.findall(r"@unittest\.expectedFailure\s+def \w+\(self\):\s+\"\"\"(B-\d+)\"\"\"", source))
        differs = {key for key, cells in _table_rows().items() if cells[5].startswith("違う")}
        self.assertEqual(known_failures, differs)


if __name__ == "__main__":
    unittest.main()
