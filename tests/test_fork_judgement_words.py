"""Examples for the fork rules on evaluation words and degree words (references/local/).

The rules are read by the agent, not by lint, so nothing here checks that the agent follows them. What this checks is
that every example in tests/fixtures/fork_judgement_words.json appears in its rule file, and that yomiyasu_diff.py,
which the skill runs after rewriting, agrees with each example:

- fix: the rewrite in the rule adds nothing the checker counts (--fail-on meaning-risk stays 0), so the skill is not
  told to revert it.
- ask: the tempting rewrite is counted (an invented number, a changed sentence type, a new causal link). This is why
  the rule asks the writer instead of rewriting.
- keep with a tempting rewrite: dropping the warning word is NOT counted. Only the rule protects it; if the checker
  starts counting it, this test fails and the rule's keep list can point to the checker instead.
"""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import yomiyasu_diff  # noqa: E402
import yomiyasu_lint  # noqa: E402

LOCAL = ROOT / "references" / "local"
EXAMPLES = json.loads((ROOT / "tests" / "fixtures" / "fork_judgement_words.json").read_bytes().decode("utf-8"))


def counted(before, after, doc_type):
    return yomiyasu_diff.diff(before, after, doc_type=doc_type)["fail_on_meaning_risk_count"]


class JudgementWordExamplesTests(unittest.TestCase):
    def test_examples_appear_in_their_rule(self):
        for example in EXAMPLES:
            with self.subTest(id=example["id"]):
                rule = (LOCAL / example["rule"]).read_bytes().decode("utf-8")
                self.assertIn(example["before"], rule)
                if example["kind"] == "fix":
                    self.assertIn(example["after"], rule)

    def test_fix_rewrites_are_not_counted(self):
        for example in (e for e in EXAMPLES if e["kind"] == "fix"):
            with self.subTest(id=example["id"]):
                self.assertEqual(counted(example["before"], example["after"], example["doc_type"]), 0)

    def test_fix_rewrites_carry_no_pause_comma(self):
        # A rewrite shown as the model must not carry a comma SKILL.md tells the skill to remove (pause_comma, 3.3.0).
        for example in (e for e in EXAMPLES if e["kind"] == "fix"):
            with self.subTest(id=example["id"]):
                rules = [f["rule"] for f in yomiyasu_lint.lint_text(example["after"])["findings"]]
                self.assertNotIn("pause_comma", rules)

    def test_rewrites_the_rule_refuses_are_counted(self):
        for example in (e for e in EXAMPLES if e["kind"] == "ask"):
            with self.subTest(id=example["id"]):
                self.assertGreaterEqual(counted(example["before"], example["naive"], example["doc_type"]), 1)

    def test_checker_does_not_catch_a_dropped_warning(self):
        for example in (e for e in EXAMPLES if e["kind"] == "keep" and "naive" in e):
            with self.subTest(id=example["id"]):
                self.assertEqual(counted(example["before"], example["naive"], example["doc_type"]), 0)


if __name__ == "__main__":
    unittest.main()
