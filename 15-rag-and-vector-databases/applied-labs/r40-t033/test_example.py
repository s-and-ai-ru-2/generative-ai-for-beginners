import copy
import unittest

from example import REFERENCE_RESULTS, retrieve, verify_reference


class LexicalRetrievalTests(unittest.TestCase):
    def test_red_apple_returns_source_ids_in_expected_order(self):
        results = retrieve("red apple")
        self.assertEqual([result["document_id"] for result in results], ["A", "B"])
        self.assertEqual([result["score"] for result in results], [2, 1])
        self.assertEqual(results[0]["matched_words"], ["apple", "red"])

    def test_query_normalization_is_case_insensitive(self):
        self.assertEqual(retrieve("RED APPLE"), retrieve("red apple"))

    def test_no_match_returns_empty_results(self):
        self.assertEqual(retrieve("ocean"), [])

    def test_ties_break_by_document_id(self):
        self.assertEqual(
            [result["document_id"] for result in retrieve("apple")], ["A", "B"]
        )

    def test_table_matches_and_rejects_a_deliberately_wrong_result(self):
        self.assertTrue(verify_reference())
        changed = copy.deepcopy(REFERENCE_RESULTS)
        changed["red apple"] = ["B", "A"]
        self.assertFalse(verify_reference(expected=changed))

    def test_query_must_be_text(self):
        with self.assertRaisesRegex(ValueError, "query must be a string"):
            retrieve(None)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
