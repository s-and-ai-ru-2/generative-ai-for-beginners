"""Unit tests for Lesson 09 applied lab r40-t060."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import example  # noqa: E402


class ImageBatchNormalizationTests(unittest.TestCase):
    """Covers normal scaling, boundaries, invalid pixels, and applied Q&A."""

    def test_default_batch_preserves_shape_and_scales_to_unit_range(self) -> None:
        report = example.normalize_image_batch(example.DEFAULT_BATCH)
        self.assertEqual(report["status"], "ok")
        self.assertTrue(report["simulated"])
        self.assertEqual(report["shape"], [1, 2, 2])
        self.assertEqual(report["min_pixel"], 0.0)
        self.assertEqual(report["max_pixel"], 1.0)
        self.assertAlmostEqual(report["normalized_batch"][0][0][0], 0.0)
        self.assertAlmostEqual(report["normalized_batch"][0][0][1], 1.0)
        self.assertAlmostEqual(report["normalized_batch"][0][1][0], 128.0 / 255.0)
        self.assertAlmostEqual(report["normalized_batch"][0][1][1], 64.0 / 255.0)

    def test_boundary_multi_image_batch_and_exact_endpoints(self) -> None:
        batch = [
            [[0, 255]],
            [[255, 0]],
        ]
        report = example.normalize_image_batch(batch)
        self.assertEqual(report["shape"], [2, 1, 2])
        self.assertEqual(report["normalized_batch"], [[[0.0, 1.0]], [[1.0, 0.0]]])

    def test_negative_and_over_255_pixels_are_rejected(self) -> None:
        with self.assertRaisesRegex(example.ImageBatchValidationError, "Out-of-range"):
            example.normalize_image_batch([[[-1, 0], [10, 20]]])
        with self.assertRaisesRegex(example.ImageBatchValidationError, "Out-of-range"):
            example.normalize_image_batch([[[0, 256], [10, 20]]])

    def test_ragged_or_empty_or_non_numeric_batches_fail(self) -> None:
        for bad_batch in [
            [],
            [[]],
            [[[0, 1], [2]]],
            [[[0, "255"], [1, 2]]],
            [[[True, 0], [1, 2]]],
        ]:
            with self.subTest(bad_batch=bad_batch):
                with self.assertRaises(example.ImageBatchValidationError):
                    example.normalize_image_batch(bad_batch)

    def test_applied_questions_executable_checks_pass(self) -> None:
        qa_report = example.verify_applied_questions()
        self.assertEqual(qa_report["status"], "passed")
        self.assertEqual(qa_report["verified_questions"], 3)
        self.assertEqual(qa_report["q1_shape"], [1, 2, 2])
        self.assertEqual(qa_report["q3_policy"], "reject_out_of_range")

    def test_cli_fresh_process_normal_qa_and_failure_exit_codes(self) -> None:
        script = str(LAB_DIR / "example.py")

        ok_proc = subprocess.run(
            [sys.executable, script],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(ok_proc.returncode, 0)
        payload = json.loads(ok_proc.stdout)
        self.assertEqual(payload["shape"], [1, 2, 2])

        qa_proc = subprocess.run(
            [sys.executable, script, "--questions"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(qa_proc.returncode, 0)
        self.assertEqual(json.loads(qa_proc.stdout)["verified_questions"], 3)

        with tempfile.TemporaryDirectory() as tmp_dir:
            bad_file = Path(tmp_dir) / "bad_batch.json"
            bad_file.write_text(json.dumps([[[0, 300], [1, 2]]]), encoding="utf-8")
            bad_proc = subprocess.run(
                [sys.executable, script, "--fixture", str(bad_file)],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertNotEqual(bad_proc.returncode, 0)
        self.assertEqual(json.loads(bad_proc.stderr)["status"], "error")


if __name__ == "__main__":
    unittest.main()
