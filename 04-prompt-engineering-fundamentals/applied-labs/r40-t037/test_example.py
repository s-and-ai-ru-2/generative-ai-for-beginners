"""Tests for R40-T037. Run from the repository root:

    python3 -m unittest discover -s 04-prompt-engineering-fundamentals/applied-labs/r40-t037 -p "test_*.py"
"""
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from example import TEMPLATE, TemplateError, declared_fields, render  # noqa: E402


def published_expected_output():
    """The 'Expected output' block from this lab's README."""
    with open(os.path.join(HERE, "README.md"), encoding="utf-8") as fh:
        text = fh.read()
    start = text.index("Expected output:")
    return re.search(r"```text\n(.*?)\n```", text[start:], re.S).group(1)


class NormalCase(unittest.TestCase):
    def test_renders_supplied_values(self):
        self.assertEqual(
            render(TEMPLATE, {"name": "Asha", "topic": "tokenization"}),
            "You are a tutor. Explain tokenization to Asha in two sentences.")

    def test_fields_in_first_seen_order(self):
        self.assertEqual(declared_fields(TEMPLATE), ["topic", "name"])


class BoundaryCases(unittest.TestCase):
    def test_braces_in_user_data_stay_literal(self):
        out = render(TEMPLATE, {"name": "Asha", "topic": "the {name} placeholder"})
        self.assertIn("Explain the {name} placeholder to Asha", out)
        self.assertNotIn("the Asha placeholder", out)

    def test_escaped_braces_in_template(self):
        self.assertEqual(render("Return JSON like {{\"a\": 1}} about {x}", {"x": "y"}),
                         "Return JSON like {\"a\": 1} about y")

    def test_template_without_fields(self):
        self.assertEqual(render("Say hello.", {}), "Say hello.")

    def test_repeated_field_declared_once(self):
        self.assertEqual(declared_fields("{a} and {a}"), ["a"])
        self.assertEqual(render("{a} and {a}", {"a": "x"}), "x and x")

    def test_empty_string_value_is_allowed(self):
        self.assertEqual(render("[{a}]", {"a": ""}), "[]")


class FailureCases(unittest.TestCase):
    def test_missing_topic_fails(self):
        with self.assertRaisesRegex(TemplateError, "missing field\\(s\\): topic"):
            render(TEMPLATE, {"name": "Asha"})

    def test_unknown_key_fails(self):
        with self.assertRaisesRegex(TemplateError, "unknown field\\(s\\): role"):
            render(TEMPLATE, {"name": "Asha", "topic": "t", "role": "admin"})

    def test_non_string_value_fails(self):
        with self.assertRaises(TemplateError):
            render(TEMPLATE, {"name": "Asha", "topic": 42})

    def test_unsafe_field_forms_rejected(self):
        for bad in ["{}", "{a.b}", "{a[0]}", "{a!r}", "{a:>10}", "oops {"]:
            with self.subTest(template=bad), self.assertRaises(TemplateError):
                declared_fields(bad)

    def test_deliberately_wrong_expectation_is_detected(self):
        wrong = "You are a tutor. Explain Asha to tokenization in two sentences."
        self.assertNotEqual(render(TEMPLATE, {"name": "Asha", "topic": "tokenization"}), wrong)


class PublishedExampleRegression(unittest.TestCase):
    def test_cli_output_matches_readme_exactly(self):
        out = subprocess.run([sys.executable, os.path.join(HERE, "example.py")],
                             check=True, capture_output=True, text=True).stdout
        self.assertEqual(out.strip().splitlines(),
                         published_expected_output().strip().splitlines())

    def test_lesson_readme_shows_the_same_output(self):
        lesson = os.path.join(HERE, "..", "..", "README.md")
        with open(lesson, encoding="utf-8") as fh:
            text = fh.read()
        start = text.index("### Applied Lab: Rendering Templates Safely")
        block = re.search(r"```text\n(.*?)\n```", text[start:], re.S).group(1)
        self.assertEqual(block.strip(), published_expected_output().strip())
        self.assertIn("applied-labs/r40-t037/README.md", text)


if __name__ == "__main__":
    unittest.main()
