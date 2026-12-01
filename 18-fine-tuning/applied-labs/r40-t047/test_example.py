"""Regression checks for the local parameter-accounting example."""
import unittest

from example import ParameterAccounting, account_parameters


class AccountParametersTests(unittest.TestCase):
    def test_encoder_frozen_worked_example(self) -> None:
        result = account_parameters(
            [("encoder.weight", 100), ("head.weight", 20)],
            ["encoder.", "decoder."],
        )

        self.assertEqual(result.total_parameters, 120)
        self.assertEqual(result.trainable_parameters, 20)
        self.assertEqual(result.matched_freeze_prefixes, ("encoder.",))
        self.assertEqual(result.unmatched_freeze_prefixes, ("decoder.",))

    def test_empty_manifest_is_zero(self) -> None:
        self.assertEqual(
            account_parameters([], []),
            ParameterAccounting(0, 0, (), (), ()),
        )

    def test_zero_sized_parameter_is_valid(self) -> None:
        result = account_parameters([("head.bias", 0)], [])

        self.assertEqual(result.total_parameters, 0)
        self.assertEqual(result.trainable_parameters, 0)

    def test_prefix_match_is_literal(self) -> None:
        result = account_parameters(
            [("encoder.weight", 100), ("encoderish.weight", 7), ("head.weight", 20)],
            ["encoder."],
        )

        self.assertEqual(result.trainable_parameters, 27)

    def test_all_parameters_can_be_frozen(self) -> None:
        result = account_parameters([("encoder.weight", 100)], ["encoder."])

        self.assertEqual(result.total_parameters, 100)
        self.assertEqual(result.trainable_parameters, 0)

    def test_duplicate_parameter_names_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "duplicate parameter name"):
            account_parameters(
                [("head.weight", 10), ("head.weight", 20)],
                [],
            )

    def test_negative_count_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "non-negative"):
            account_parameters([("head.weight", -1)], [])

    def test_boolean_count_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "must be an integer"):
            account_parameters([("head.weight", True)], [])

    def test_blank_name_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "non-empty strings"):
            account_parameters([(" ", 1)], [])

    def test_empty_freeze_prefix_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "freeze prefixes must be non-empty"):
            account_parameters([("head.weight", 1)], [""])


if __name__ == "__main__":
    unittest.main()
