"""Normalize synthetic N x H x W image pixels and call an injected adapter."""

from __future__ import annotations

import json
import math
from numbers import Real
from typing import Any, Callable, Sequence


PixelBatch = Sequence[Sequence[Sequence[Real]]]
ImageAdapter = Callable[[list[list[list[float]]]], dict[str, Any]]
SAMPLE_BATCH = [[[0, 255], [128, 64]]]


def _shape(batch: PixelBatch) -> tuple[int, int, int]:
    if not isinstance(batch, Sequence) or isinstance(batch, (str, bytes)) or not batch:
        raise ValueError("batch must contain at least one image")
    first_image = batch[0]
    if not isinstance(first_image, Sequence) or isinstance(first_image, (str, bytes)) or not first_image:
        raise ValueError("each image must contain at least one row")
    first_row = first_image[0]
    if not isinstance(first_row, Sequence) or isinstance(first_row, (str, bytes)) or not first_row:
        raise ValueError("each row must contain at least one pixel")

    image_count = len(batch)
    height = len(first_image)
    width = len(first_row)
    for image in batch:
        if not isinstance(image, Sequence) or isinstance(image, (str, bytes)) or len(image) != height:
            raise ValueError("batch must have a consistent height")
        for row in image:
            if not isinstance(row, Sequence) or isinstance(row, (str, bytes)) or len(row) != width:
                raise ValueError("batch must have a consistent width")
    return image_count, height, width


def normalize_batch(batch: PixelBatch) -> dict[str, Any]:
    """Validate a rectangular batch and scale each pixel from 0..255 to 0..1."""
    shape = _shape(batch)
    normalized: list[list[list[float]]] = []
    for image in batch:
        normalized_image = []
        for row in image:
            normalized_row = []
            for pixel in row:
                if isinstance(pixel, bool) or not isinstance(pixel, Real):
                    raise ValueError("pixels must be finite numeric values from 0 through 255")
                if not math.isfinite(float(pixel)) or pixel < 0 or pixel > 255:
                    raise ValueError("pixels must be finite numeric values from 0 through 255")
                normalized_row.append(float(pixel) / 255.0)
            normalized_image.append(normalized_row)
        normalized.append(normalized_image)
    return {"shape": shape, "pixels": normalized}


def local_service_adapter(normalized_pixels: list[list[list[float]]]) -> dict[str, Any]:
    """Deterministic local stand-in for an external image service."""
    shape = _shape(normalized_pixels)
    return {
        "adapter": "local deterministic test double",
        "received_shape": shape,
        "pixel_count": shape[0] * shape[1] * shape[2],
    }


def process_batch(batch: PixelBatch, adapter: ImageAdapter = local_service_adapter) -> dict[str, Any]:
    """Normalize locally, then pass the normalized batch to a callable adapter."""
    normalized = normalize_batch(batch)
    return {
        "shape": normalized["shape"],
        "pixels": normalized["pixels"],
        "service_result": adapter(normalized["pixels"]),
    }


def meets_contract(result: dict[str, Any], expected_shape: tuple[int, int, int]) -> bool:
    """Check shape preservation and the expected normalized endpoint values."""
    if result.get("shape") != expected_shape:
        return False
    pixels = result.get("pixels")
    try:
        return pixels[0][0][0] == 0.0 and pixels[0][0][1] == 1.0
    except (IndexError, TypeError):
        return False


def demonstration() -> dict[str, Any]:
    try:
        process_batch([[[-1]]])
    except ValueError as error:
        invalid_pixel_error = str(error)
    else:  # pragma: no cover - protects the demonstration if validation is removed
        raise AssertionError("negative pixel should be rejected")
    return {
        "invalid_pixel_error": invalid_pixel_error,
        "recovered_result": process_batch(SAMPLE_BATCH),
    }


if __name__ == "__main__":
    print(json.dumps(demonstration(), indent=2))
