"""Applied checks for ranking, lexical misses, and zero-overlap policy."""
import unittest

from example import DOCUMENTS, Document, build_report, retrieve


class LexicalRetrievalScenarioTests(unittest.TestCase):
    def test_predict_red_apple_ranks_a_then_b_with_source_ids(self) -> None:
        self.assertEqual(
            retrieve("red apple"),
            [{"document_id": "A", "score": 2}, {"document_id": "B", "score": 1}],
        )

    def test_predict_apple_tie_breaks_by_document_id(self) -> None:
        self.assertEqual(
            retrieve("apple"),
            [{"document_id": "A", "score": 1}, {"document_id": "B", "score": 1}],
        )

    def test_diagnose_lexical_gap_returns_no_semantic_guess(self) -> None:
        self.assertEqual(retrieve("orchard"), [])

    def test_zero_overlap_boundary_excludes_all_documents(self) -> None:
        self.assertEqual(retrieve("ocean"), [])

    def test_boundary_excludes_zero_score_docs_when_some_terms_match(self) -> None:
        results = retrieve("sky ocean")

        self.assertEqual(results, [{"document_id": "C", "score": 1}])
        self.assertTrue(all(result["score"] > 0 for result in results))

    def test_matching_is_case_insensitive_and_uses_word_sets(self) -> None:
        self.assertEqual(retrieve("APPLE apple"), [{"document_id": "A", "score": 1}, {"document_id": "B", "score": 1}])

    def test_empty_query_has_no_matches(self) -> None:
        self.assertEqual(retrieve("   "), [])

    def test_duplicate_document_ids_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "duplicate document ID"):
            retrieve("apple", [Document("A", "red apple"), Document("A", "green apple")])

    def test_non_string_query_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "query must be a string"):
            retrieve(None)  # type: ignore[arg-type]

    def test_deliberately_wrong_prediction_fails_an_assertion(self) -> None:
        expected = retrieve("apple")
        deliberately_wrong = [{"document_id": "B", "score": 1}, {"document_id": "A", "score": 1}]

        with self.assertRaises(AssertionError):
            self.assertEqual(deliberately_wrong, expected)

    def test_default_fixture_ids_are_a_b_c(self) -> None:
        self.assertEqual([document.document_id for document in DOCUMENTS], ["A", "B", "C"])


if __name__ == "__main__":
    unittest.main()
