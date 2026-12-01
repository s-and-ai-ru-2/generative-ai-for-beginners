"""Tests for R40-T038. Run from the repository root:

    python3 -m unittest discover -s 08-building-search-applications/applied-labs/r40-t038 -p "test_*.py"
"""
import itertools
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from example import CORPUS, search  # noqa: E402

EXPECTED_RED = [{"id": "doc-1", "score": 1}, {"id": "doc-2", "score": 1}]


class NormalCase(unittest.TestCase):
    def test_red_matches_apple_and_berry_equally_blue_sky_omitted(self):
        self.assertEqual(search(CORPUS, "red"), EXPECTED_RED)

    def test_tie_order_is_independent_of_corpus_order(self):
        for perm in itertools.permutations(CORPUS):
            with self.subTest(order=[d["id"] for d in perm]):
                self.assertEqual(search(list(perm), "red"), EXPECTED_RED)

    def test_every_hit_carries_its_source_id(self):
        ids = {d["id"] for d in CORPUS}
        for hit in search(CORPUS, "red berry"):
            self.assertIn(hit["id"], ids)

    def test_higher_score_ranks_first(self):
        self.assertEqual(search(CORPUS, "red berry"),
                         [{"id": "doc-2", "score": 2}, {"id": "doc-1", "score": 1}])


class BoundaryCases(unittest.TestCase):
    def test_smallest_valid_input_empty_corpus(self):
        self.assertEqual(search([], "red"), [])

    def test_smallest_valid_input_single_document(self):
        self.assertEqual(search([{"id": "a", "text": "red"}], "red"),
                         [{"id": "a", "score": 1}])

    def test_threshold_is_inclusive(self):
        # score == min_score is kept; score == min_score - 1 is dropped
        self.assertEqual(search(CORPUS, "red apple", min_score=2), [{"id": "doc-1", "score": 2}])
        self.assertEqual(search(CORPUS, "red", min_score=2), [])

    def test_case_and_punctuation_ignored_repeated_words_counted_once(self):
        self.assertEqual(search(CORPUS, "RED, red!!"), EXPECTED_RED)


class InvalidCases(unittest.TestCase):
    def test_query_without_words_rejected(self):
        for q in ["", "   ", "!!!"]:
            with self.subTest(query=q), self.assertRaises(ValueError):
                search(CORPUS, q)

    def test_min_score_below_one_rejected(self):
        for bad in [0, -1, 1.5, True, "1"]:
            with self.subTest(min_score=bad), self.assertRaises(ValueError):
                search(CORPUS, "red", min_score=bad)

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            search([{"id": "x", "text": "red"}, {"id": "x", "text": "red"}], "red")

    def test_deliberately_wrong_expectation_is_detected(self):
        wrong = [{"id": "doc-2", "score": 1}, {"id": "doc-1", "score": 1}]
        self.assertNotEqual(search(CORPUS, "red"), wrong)


class PublishedExampleRegression(unittest.TestCase):
    def _block_after(self, path, marker):
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        start = text.index(marker)
        return re.search(r"```text\n(.*?)\n```", text[start:], re.S).group(1).strip()

    def test_cli_output_matches_lab_and_lesson_readmes(self):
        out = subprocess.run([sys.executable, os.path.join(HERE, "example.py")],
                             check=True, capture_output=True, text=True).stdout.strip()
        lab = self._block_after(os.path.join(HERE, "README.md"), "Expected output:")
        lesson = self._block_after(os.path.join(HERE, "..", "..", "README.md"),
                                   "## Applied Lab: Ranking, Thresholds and Ties")
        self.assertEqual(out, lab)
        self.assertEqual(out, lesson)


if __name__ == "__main__":
    unittest.main()
