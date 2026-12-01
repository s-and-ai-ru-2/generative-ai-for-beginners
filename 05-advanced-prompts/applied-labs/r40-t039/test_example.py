"""Tests for R40-T039. Run from the repository root:

    python3 -m unittest discover -s 05-advanced-prompts/applied-labs/r40-t039 -p "test_*.py"
"""
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from example import (CASES, TEMPLATE, TemplateError, evaluate,  # noqa: E402
                     format_map, naive_replace, outcome, validated)


class ValidatedRendererContract(unittest.TestCase):
    def test_renders_name_and_topic(self):
        self.assertEqual(validated(TEMPLATE, {"name": "Asha", "topic": "recursion"}),
                         "You are a tutor. Explain recursion to Asha in two sentences.")

    def test_missing_topic_fails(self):
        with self.assertRaisesRegex(TemplateError, "missing field\\(s\\): topic"):
            validated(TEMPLATE, {"name": "Asha"})

    def test_unknown_key_fails(self):
        with self.assertRaisesRegex(TemplateError, "unknown field\\(s\\): role"):
            validated(TEMPLATE, {"name": "Asha", "topic": "x", "role": "admin"})

    def test_braces_in_user_data_stay_literal(self):
        out = validated(TEMPLATE, {"topic": "the {name} placeholder", "name": "Asha"})
        self.assertIn("the {name} placeholder", out)

    def test_non_string_value_fails(self):
        with self.assertRaises(TemplateError):
            validated(TEMPLATE, {"name": "Asha", "topic": 3})

    def test_unsafe_template_fields_rejected(self):
        for bad in ["{}", "{a.b}", "{a!r}", "{a:>5}", "{"]:
            with self.subTest(template=bad), self.assertRaises(TemplateError):
                validated(bad, {})


class ExperimentResults(unittest.TestCase):
    """The three configurations, measured on the same five fixture cases."""

    def test_metric_per_configuration(self):
        self.assertEqual(evaluate(naive_replace), {"correct": 2, "rejected": 0, "silent_wrong": 3})
        self.assertEqual(evaluate(format_map), {"correct": 4, "rejected": 1, "silent_wrong": 1})
        self.assertEqual(evaluate(validated), {"correct": 5, "rejected": 2, "silent_wrong": 0})

    def test_naive_replace_expands_user_braces(self):
        values = dict(CASES[3][1])
        self.assertIn("the Asha placeholder", naive_replace(TEMPLATE, values))

    def test_naive_replace_leaves_placeholder_when_value_missing(self):
        self.assertIn("{topic}", naive_replace(TEMPLATE, {"name": "Asha"}))

    def test_format_map_silently_ignores_unknown_key(self):
        self.assertNotEqual(outcome(format_map, CASES[2][1]), "ERROR")

    def test_trade_off_stricter_means_more_rejections(self):
        rejected = [evaluate(r)["rejected"] for r in (naive_replace, format_map, validated)]
        self.assertEqual(rejected, sorted(rejected))

    def test_deliberately_wrong_result_is_detected(self):
        self.assertNotEqual(evaluate(validated)["correct"], 4)


class PublishedExampleRegression(unittest.TestCase):
    def _block(self, path, marker):
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        start = text.index(marker)
        return re.search(r"```text\n(.*?)\n```", text[start:], re.S).group(1).strip()

    def test_cli_output_matches_lab_and_lesson_readmes(self):
        out = subprocess.run([sys.executable, os.path.join(HERE, "example.py")],
                             check=True, capture_output=True, text=True).stdout.strip()
        self.assertEqual(out, self._block(os.path.join(HERE, "README.md"), "Expected output:"))
        self.assertEqual(out, self._block(os.path.join(HERE, "..", "..", "README.md"),
                                          "## Applied Lab: Comparing Template Renderers"))


if __name__ == "__main__":
    unittest.main()
