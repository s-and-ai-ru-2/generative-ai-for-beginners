import unittest

from example import SAMPLE_BATCH, meets_contract, normalize_batch, process_batch


class ImageBatchPreprocessingTests(unittest.TestCase):
    def test_sample_shape_and_endpoint_normalization(self):
        result = normalize_batch(SAMPLE_BATCH)
        self.assertEqual(result["shape"], (1, 2, 2))
        self.assertEqual(result["pixels"][0][0][0], 0.0)
        self.assertEqual(result["pixels"][0][0][1], 1.0)
        self.assertAlmostEqual(result["pixels"][0][1][0], 128 / 255)

    def test_negative_and_over_255_pixels_are_rejected(self):
        for pixel in (-1, 256):
            with self.subTest(pixel=pixel):
                with self.assertRaisesRegex(ValueError, "0 through 255"):
                    normalize_batch([[[pixel]]])

    def test_ragged_batch_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "consistent width"):
            normalize_batch([[[0, 255], [128]]])

    def test_boolean_is_not_accepted_as_a_numeric_pixel(self):
        with self.assertRaisesRegex(ValueError, "finite numeric values"):
            normalize_batch([[[True]]])

    def test_callable_adapter_receives_normalized_batch(self):
        seen = []

        def adapter(pixels):
            seen.append(pixels)
            return {"accepted": True}

        result = process_batch(SAMPLE_BATCH, adapter)
        self.assertEqual(seen, [result["pixels"]])
        self.assertEqual(result["service_result"], {"accepted": True})

    def test_local_adapter_is_deterministic_and_contract_checker_rejects_wrong_shape(self):
        result = process_batch(SAMPLE_BATCH)
        self.assertEqual(
            result["service_result"],
            {
                "adapter": "local deterministic test double",
                "received_shape": (1, 2, 2),
                "pixel_count": 4,
            },
        )
        self.assertTrue(meets_contract(result, (1, 2, 2)))
        self.assertFalse(meets_contract(result, (2, 2, 2)))


if __name__ == "__main__":
    unittest.main()
