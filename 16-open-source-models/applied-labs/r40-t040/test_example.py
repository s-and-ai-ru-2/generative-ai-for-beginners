"""Tests for R40-T040. Run from the repository root:

    python3 -m unittest discover -s 16-open-source-models/applied-labs/r40-t040 -p "test_*.py"
"""
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LESSON = os.path.join(HERE, "..", "..", "README.md")
sys.path.insert(0, HERE)

from example import (NEED_INFO, NOT_OPEN, OPEN_MODEL, OPEN_SOURCE,  # noqa: E402
                     SCENARIOS, _facts, check_table, classify)


def published_rows(path):
    """(scenario, decision) pairs from the decision table in a README."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    return [(m.group(1).strip(), m.group(2).strip())
            for m in re.finditer(r"^\| (Model \w+) \|[^|]*\| ([A-Z ]+) \|", text, re.M)]


class ScenarioDecisions(unittest.TestCase):
    def test_normal_scenario(self):
        self.assertEqual(classify(SCENARIOS["Model Alpha"])[0], OPEN_SOURCE)

    def test_boundary_scenario(self):
        self.assertEqual(classify(SCENARIOS["Model Beta"])[0], OPEN_MODEL)

    def test_missing_information_scenario(self):
        self.assertEqual(classify(SCENARIOS["Model Gamma"])[0], NEED_INFO)

    def test_other_unknown_with_public_weights_needs_information(self):
        self.assertEqual(classify(_facts(True, True, None, True, True))[0], NEED_INFO)


class PublishedTableChecker(unittest.TestCase):
    def test_lab_and_lesson_tables_agree_with_checker(self):
        for path in (os.path.join(HERE, "README.md"), LESSON):
            with self.subTest(path=path):
                rows = published_rows(path)
                self.assertEqual(len(rows), 3)
                self.assertEqual(check_table(rows), [])

    def test_checker_fails_when_a_decision_is_deliberately_changed(self):
        rows = published_rows(LESSON)
        changed = [(n, OPEN_SOURCE if n == "Model Beta" else d) for n, d in rows]
        problems = check_table(changed)
        self.assertEqual(len(problems), 1)
        self.assertIn("Model Beta", problems[0])

    def test_checker_fails_when_a_scenario_is_missing(self):
        self.assertNotEqual(check_table(published_rows(LESSON)[:2]), [])


class AppliedQuestions(unittest.TestCase):
    def test_q1_predict_delta(self):
        delta = _facts(True, True, False, True, None)
        self.assertEqual(classify(delta)[0], OPEN_MODEL)

    def test_q2_string_no_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "weights must be True, False or None"):
            classify(_facts(True, "no", True, True, True))
        self.assertEqual(classify(_facts(True, False, True, True, True))[0], NOT_OPEN)

    def test_q3_boundary_epsilon(self):
        epsilon = _facts(None, False, None, None, None)
        self.assertEqual(classify(epsilon)[0], NOT_OPEN)


class InvalidInput(unittest.TestCase):
    def test_bad_values_rejected(self):
        for bad in ["yes", 1, 0, 0.0, ""]:
            with self.subTest(value=bad), self.assertRaises(ValueError):
                classify(_facts(True, bad, True, True, True))

    def test_missing_or_extra_keys_rejected(self):
        facts = dict(SCENARIOS["Model Alpha"])
        del facts["training_metrics"]
        with self.assertRaises(ValueError):
            classify(facts)
        with self.assertRaises(ValueError):
            classify(dict(SCENARIOS["Model Alpha"], licence=True))


class PublishedExampleRegression(unittest.TestCase):
    def test_cli_output_matches_lab_and_lesson_readmes(self):
        out = subprocess.run([sys.executable, os.path.join(HERE, "example.py")],
                             check=True, capture_output=True, text=True).stdout.strip()
        for path, marker in ((os.path.join(HERE, "README.md"), "Expected output:"),
                             (LESSON, "## Applied Lab: Open Source or Open Model?")):
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            block = re.search(r"```text\n(.*?)\n```", text[text.index(marker):], re.S).group(1)
            self.assertEqual(out, block.strip())


if __name__ == "__main__":
    unittest.main()
