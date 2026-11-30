"""Synthetic N×H×W image batch validator and [0, 1] normalizer (preprocessing only).

Illustrates Lesson 09 (Building Image Generation Applications) by validating
N×H×W numeric pixel batches in 0..255 and normalizing them to 0..1 while
preserving shape. Verifies preprocessing only, not model quality.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

DEFAULT_BATCH: list[list[list[int]]] = [[[0, 255], [128, 64]]]

PREPROCESSING_DISCLAIMER = (
    "Local preprocessing simulation only (Python stdlib); verifies NxHxW shape "
    "and 0..255 -> 0..1 scaling, not image-generation model quality."
)


class ImageBatchValidationError(ValueError):
    """Raised when an N×H×W image batch violates shape or 0..255 pixel rules."""


def normalize_image_batch(batch: Any) -> dict[str, Any]:
    """Validate an N×H×W numeric batch in 0..255 and normalize values to 0..1."""
    if not isinstance(batch, list) or not batch:
        raise ImageBatchValidationError(
            "Invalid batch: expected a non-empty N×H×W list of images."
        )

    n = len(batch)
    expected_h: int | None = None
    expected_w: int | None = None
    normalized: list[list[list[float]]] = []
    min_val = math.inf
    max_val = -math.inf

    for img_idx, image in enumerate(batch):
        if not isinstance(image, list) or not image:
            raise ImageBatchValidationError(
                f"Invalid image at index {img_idx}: expected a non-empty H×W matrix."
            )
        if expected_h is None:
            expected_h = len(image)
        elif len(image) != expected_h:
            raise ImageBatchValidationError(
                f"Ragged height at image {img_idx}: expected {expected_h} rows, got {len(image)}."
            )

        norm_image: list[list[float]] = []
        for row_idx, row in enumerate(image):
            if not isinstance(row, list) or not row:
                raise ImageBatchValidationError(
                    f"Invalid row at [{img_idx}][{row_idx}]: expected a non-empty list of pixels."
                )
            if expected_w is None:
                expected_w = len(row)
            elif len(row) != expected_w:
                raise ImageBatchValidationError(
                    f"Ragged width at [{img_idx}][{row_idx}]: expected {expected_w} pixels, got {len(row)}."
                )

            norm_row: list[float] = []
            for col_idx, pixel in enumerate(row):
                if isinstance(pixel, bool) or not isinstance(pixel, (int, float)):
                    raise ImageBatchValidationError(
                        f"Non-numeric pixel at [{img_idx}][{row_idx}][{col_idx}]: {pixel!r}."
                    )
                if not math.isfinite(float(pixel)):
                    raise ImageBatchValidationError(
                        f"Non-finite pixel at [{img_idx}][{row_idx}][{col_idx}]: {pixel!r}."
                    )
                if pixel < 0 or pixel > 255:
                    raise ImageBatchValidationError(
                        f"Out-of-range pixel at [{img_idx}][{row_idx}][{col_idx}]: {pixel} (expected 0..255)."
                    )
                scaled = float(pixel) / 255.0
                min_val = min(min_val, scaled)
                max_val = max(max_val, scaled)
                norm_row.append(scaled)
            norm_image.append(norm_row)
        normalized.append(norm_image)

    assert expected_h is not None and expected_w is not None
    return {
        "status": "ok",
        "simulated": True,
        "disclaimer": PREPROCESSING_DISCLAIMER,
        "shape": [n, expected_h, expected_w],
        "min_pixel": min_val,
        "max_pixel": max_val,
        "normalized_batch": normalized,
    }


APPLIED_QUESTIONS: list[dict[str, str]] = [
    {
        "id": "Q1_predict_output",
        "kind": "predict_output",
        "question": "For batch [[[0, 255], [128, 64]]], what are the output shape, min_pixel, and max_pixel?",
        "answer": "shape=[1, 2, 2], min_pixel=0.0, max_pixel=1.0",
        "rationale": (
            "Element-wise division by 255.0 preserves the N×H×W dimensions (1×2×2) "
            "while mapping 0 -> 0.0 and 255 -> 1.0."
        ),
    },
    {
        "id": "Q2_diagnose_failure",
        "kind": "diagnose_failure",
        "question": "Why does [[[0, 256], [10, 20]]] fail validation?",
        "answer": "Out-of-range pixel 256 at [0][0][1] exceeds 0..255.",
        "rationale": (
            "Dividing 256 by 255.0 would exceed 1.0 and break the 0..1 normalization contract."
        ),
    },
    {
        "id": "Q3_boundary_policy",
        "kind": "boundary_policy",
        "question": "Should out-of-range pixels (<0 or >255) be silently clamped or rejected?",
        "answer": "Reject with ImageBatchValidationError.",
        "rationale": (
            "Strict rejection surfaces upstream data/encoding bugs immediately instead "
            "of silently distorting pixel values."
        ),
    },
]


def verify_applied_questions() -> dict[str, Any]:
    """Run executable checks for all three applied questions."""
    # Q1: predict output
    q1_out = normalize_image_batch(DEFAULT_BATCH)
    q1_ok = (
        q1_out["shape"] == [1, 2, 2]
        and q1_out["min_pixel"] == 0.0
        and q1_out["max_pixel"] == 1.0
    )

    # Q2: diagnose failure (256 > 255)
    q2_ok = False
    q2_err = ""
    try:
        normalize_image_batch([[[0, 256], [10, 20]]])
    except ImageBatchValidationError as exc:
        q2_err = str(exc)
        q2_ok = "256" in q2_err and "0..255" in q2_err

    # Q3: boundary policy (reject both <0 and >255)
    q3_ok = True
    for bad in ([[[-1, 0], [0, 0]]], [[[0, 256], [0, 0]]]):
        try:
            normalize_image_batch(bad)
            q3_ok = False
        except ImageBatchValidationError:
            pass

    if not (q1_ok and q2_ok and q3_ok):
        raise AssertionError("Applied question executable verification failed.")

    return {
        "status": "passed",
        "simulated": True,
        "verified_questions": len(APPLIED_QUESTIONS),
        "q1_shape": q1_out["shape"],
        "q2_error": q2_err,
        "q3_policy": "reject_out_of_range",
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for normalizing an N×H×W batch or verifying applied Q&A."""
    parser = argparse.ArgumentParser(
        description="Validate and normalize a synthetic N×H×W image batch (0..255 -> 0..1)."
    )
    parser.add_argument(
        "--fixture",
        type=Path,
        help="Optional path to a JSON file containing an N×H×W nested list.",
    )
    parser.add_argument(
        "--questions",
        action="store_true",
        help="Run executable checks for the three applied questions.",
    )
    parsed = parser.parse_args(argv)

    try:
        if parsed.questions:
            report = verify_applied_questions()
        elif parsed.fixture is not None:
            batch = json.loads(parsed.fixture.read_text(encoding="utf-8"))
            report = normalize_image_batch(batch)
        else:
            report = normalize_image_batch(DEFAULT_BATCH)
    except (
        ImageBatchValidationError,
        AssertionError,
        json.JSONDecodeError,
        OSError,
    ) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
        return 1

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
