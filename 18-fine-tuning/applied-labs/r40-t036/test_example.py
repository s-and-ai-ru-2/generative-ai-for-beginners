"""Tests for R40-T036. Run from the repository root:

    python3 -m unittest discover -s 18-fine-tuning/applied-labs/r40-t036 -p "test_*.py"
"""
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from example import (FIXTURE_FREEZE, FIXTURE_MANIFEST,  # noqa: E402
                     count_parameters, count_parameters_baseline,
                     matching_prefixes)

EXPECTED = {"total": 120, "trainable": 20, "frozen": 100, "unmatched": []}

CASES = [
    # (manifest, freeze_prefixes)
    (FIXTURE_MANIFEST, FIXTURE_FREEZE),
    ({"encoder": 100, "head": 20}, ["encoder", "decoder"]),
    ({"encoder": 100, "head": 20}, []),
    ({}, ["encoder"]),
    ({"encoder.layer0.weight": 60, "encoder.layer0.bias": 40, "head": 20}, ["encoder"]),
    ({"encoder": 10, "encoder2": 5, "enc": 1}, ["encoder"]),
    ({"encoder": 100, "head": 20}, ["encoder", "head"]),
    ({"a": 0, "b": 3}, ["a"]),
]


class NormalCase(unittest.TestCase):
    def test_fixture_matches_contract(self):
        self.assertEqual(count_parameters(FIXTURE_MANIFEST, FIXTURE_FREEZE), EXPECTED)

    def test_unmatched_prefix_is_reported(self):
        r = count_parameters(FIXTURE_MANIFEST, ["encoder", "decoder"])
        self.assertEqual(r["unmatched"], ["decoder"])
        self.assertEqual((r["total"], r["trainable"]), (120, 20))


class BoundaryCases(unittest.TestCase):
    def test_nothing_frozen(self):
        self.assertEqual(count_parameters(FIXTURE_MANIFEST, [])["trainable"], 120)

    def test_everything_frozen(self):
        self.assertEqual(count_parameters(FIXTURE_MANIFEST, ["encoder", "head"])["trainable"], 0)

    def test_empty_manifest_reports_prefix_unmatched(self):
        self.assertEqual(count_parameters({}, ["encoder"]),
                         {"total": 0, "trainable": 0, "frozen": 0, "unmatched": ["encoder"]})

    def test_prefix_matches_whole_name_segments_only(self):
        self.assertEqual(matching_prefixes("encoder.layer0.weight", ["encoder"]), ["encoder"])
        self.assertEqual(matching_prefixes("encoder2", ["encoder"]), [])
        self.assertEqual(matching_prefixes("enc", ["encoder"]), [])


class FailureCases(unittest.TestCase):
    def test_negative_count_rejected(self):
        with self.assertRaises(ValueError):
            count_parameters({"encoder": -1}, [])

    def test_non_integer_count_rejected(self):
        for bad in (1.5, "100", True, None):
            with self.assertRaises(ValueError):
                count_parameters({"encoder": bad}, [])

    def test_deliberately_wrong_expectation_is_detected(self):
        wrong = dict(EXPECTED, trainable=120)  # forgot to apply the freeze
        self.assertNotEqual(count_parameters(FIXTURE_MANIFEST, FIXTURE_FREEZE), wrong)


class RefactorEquivalence(unittest.TestCase):
    def test_refactor_matches_baseline_on_every_case(self):
        for manifest, freeze in CASES:
            with self.subTest(manifest=manifest, freeze=freeze):
                self.assertEqual(count_parameters(manifest, freeze),
                                 count_parameters_baseline(manifest, freeze))


class FreshProcess(unittest.TestCase):
    def test_cli_output_in_fresh_process(self):
        out = subprocess.run([sys.executable, os.path.join(HERE, "example.py")],
                             check=True, capture_output=True, text=True).stdout
        self.assertIn("total=120 trainable=20 frozen=100 unmatched=[]", out)
        self.assertIn("unmatched=['decoder']", out)


if __name__ == "__main__":
    unittest.main()
