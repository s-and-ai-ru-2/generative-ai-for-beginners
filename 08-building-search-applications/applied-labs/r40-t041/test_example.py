"""Unit tests for the local ranked search with stable ties example."""
from __future__ import annotations

import unittest

from example import CONCEPT_MAPPING, DEFAULT_CORPUS, SCORING_MODE, rank_corpus


class RankedSearchTests(unittest.TestCase):
    def test_red_query_ties_apples_and_berries_by_id_and_omits_blue_sky(self) -> None:
        report = rank_corpus("red", DEFAULT_CORPUS, min_score=1)

        self.assertEqual(report["scoring_mode"], SCORING_MODE)
        self.assertEqual(report["omitted_count"], 1)
        self.assertEqual(
            [(item["source_id"], item["score"]) for item in report["results"]],
            [("doc-1", 1), ("doc-2", 1)],
        )
        self.assertNotIn("doc-3", [item["source_id"] for item in report["results"]])

    def test_tie_breaking_uses_source_id_independent_of_input_order(self) -> None:
        reordered = [
            {"source_id": "doc-2", "text": "red berry"},
            {"source_id": "doc-1", "text": "red apple"},
            {"source_id": "doc-3", "text": "blue sky"},
        ]
        report = rank_corpus("red", reordered, min_score=1)

        self.assertEqual(
            [item["source_id"] for item in report["results"]],
            ["doc-1", "doc-2"],
        )

    def test_higher_overlap_ranks_first_and_threshold_filters_partial_match(self) -> None:
        report = rank_corpus("red apple", DEFAULT_CORPUS, min_score=2)

        self.assertEqual(
            [(item["source_id"], item["score"]) for item in report["results"]],
            [("doc-1", 2)],
        )
        self.assertEqual(report["omitted_count"], 2)

    def test_unmatched_query_returns_empty_results(self) -> None:
        report = rank_corpus("yellow", DEFAULT_CORPUS, min_score=1)

        self.assertEqual(report["results"], [])
        self.assertEqual(report["omitted_count"], 3)

    def test_invalid_inputs_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "alphanumeric"):
            rank_corpus("   ", DEFAULT_CORPUS, min_score=1)
        with self.assertRaisesRegex(ValueError, "at least 1"):
            rank_corpus("red", DEFAULT_CORPUS, min_score=0)
        with self.assertRaisesRegex(TypeError, "string"):
            rank_corpus(None, DEFAULT_CORPUS, min_score=1)  # type: ignore[arg-type]
        with self.assertRaisesRegex(ValueError, "duplicate source_id"):
            rank_corpus(
                "red",
                [
                    {"source_id": "doc-1", "text": "red apple"},
                    {"source_id": "doc-1", "text": "red berry"},
                ],
                min_score=1,
            )

    def test_concept_mapping_covers_all_public_inputs_and_outputs(self) -> None:
        expected_keys = {
            "query",
            "corpus",
            "min_score",
            "results[].score",
            "results[].source_id",
            "omitted_count",
        }
        self.assertEqual(set(CONCEPT_MAPPING.keys()), expected_keys)
        self.assertTrue(all(description.strip() for description in CONCEPT_MAPPING.values()))

    def test_deliberate_wrong_result_fails_assertion(self) -> None:
        report = rank_corpus("red", DEFAULT_CORPUS, min_score=1)
        wrong_order = ["doc-2", "doc-1"]
        actual_order = [item["source_id"] for item in report["results"]]

        with self.assertRaises(AssertionError):
            self.assertEqual(actual_order, wrong_order)


if __name__ == "__main__":
    unittest.main()
