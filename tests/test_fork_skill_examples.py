"""SKILL.md の bash の例を、そのまま実行して、書いてある出力が出ることを確かめる。

例の中の置き換える語（原文のファイル名、立場の選択肢、heredoc の本文）だけを実在の値にして、コマンドの形は変えない。
例が使うスクリプトの名前や旗が変わって、例が動かなくなったときに落ちる。
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "yomiyasu"
SKILL = SKILL_DIR / "SKILL.md"
COMMAND = "python3 ${CLAUDE_SKILL_DIR}/scripts/yomiyasu_check.py"
HASH_MATCHED = "ハッシュが記録と合いました"


def examples():
    text = SKILL.read_bytes().decode("utf-8").replace("\r\n", "\n")
    return [block.strip("\n") for block in re.findall(r"```bash\n(.*?)\n```", text, re.S) if COMMAND in block]


def find(prefix):
    found = [block for block in examples() if block.startswith(COMMAND + " " + prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


class SkillExamples(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.work = Path(holder.name)
        self.env = dict(os.environ, HOME=str(self.work), PYTHONIOENCODING="utf-8")
        for name in ("YOMIYASU_STATE_DIR", "YOMIYASU_SESSION", "CODEX_THREAD_ID", "CLAUDE_PROJECT_DIR"):
            self.env.pop(name, None)

    def execute(self, command, stdin=None):
        """例のコマンドの先頭（python3 ${CLAUDE_SKILL_DIR}/...）だけ実在のパスに替え、残りの引数は例のまま渡す。"""
        rest = command[len(COMMAND):].split("<<")[0].split()
        rest = [word for word in rest]
        process = subprocess.run([sys.executable, "-B", str(SKILL_DIR / "scripts" / "yomiyasu_check.py")] + rest + ["--state-dir", str(self.work / "state")],
                                 cwd=str(self.work), env=self.env, capture_output=True, timeout=120, input=stdin)
        return process.returncode, (process.stdout + process.stderr).decode("utf-8")

    def test_given_the_skill_when_read_then_it_has_run_stdin_and_verify_examples(self):
        found = examples()
        self.assertEqual(len(found), 3, found)
        self.assertTrue(all(block.startswith(COMMAND) for block in found))

    def test_given_the_final_file_example_when_run_then_exit_0_and_the_verify_example_says_the_hash_matched(self):
        (self.work / "元の文.md").write_bytes("これは元の文です。\n".encode("utf-8"))
        (self.work / "書き直した文.md").write_bytes("これは書き直した文です。\n".encode("utf-8"))
        run = find("run --source").replace("<勧め|決まり|説明>", "説明")
        code, output = self.execute(run)
        self.assertEqual(code, 0, output)
        (self.work / "提出するファイル").write_bytes((self.work / "書き直した文.md").read_bytes())
        code, output = self.execute(find("verify --final"))
        self.assertEqual(code, 0, output)
        self.assertIn(HASH_MATCHED, output.splitlines()[0])

    def test_given_the_stdin_example_when_run_with_its_own_body_then_exit_0_and_verify_from_stdin_says_the_hash_matched(self):
        block = find("run --stdin")
        body = re.search(r"<<'YOMIYASU_EOF'\n(.*)\nYOMIYASU_EOF", block, re.S).group(1)
        body = body.replace("（原文）", "これは原文です。").replace("（最終稿）", "これは最終稿です。")
        code, output = self.execute(block, stdin=(body + "\n").encode("utf-8"))
        self.assertEqual(code, 0, output)
        code, output = self.execute(COMMAND + " verify --final -", stdin="これは最終稿です。\n".encode("utf-8"))
        self.assertEqual(code, 0, output)
        self.assertIn(HASH_MATCHED, output.splitlines()[0])


if __name__ == "__main__":
    unittest.main()
