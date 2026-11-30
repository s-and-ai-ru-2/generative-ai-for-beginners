# Applied Lab R40-T060: Synthetic Image Batch Validation & Normalization

## Lesson Context & Scope

In Lesson 09 ([Building Image Generation Applications](../../README.md)), image pipelines rely on well-formed image tensors/batches with predictable spatial dimensions (`N × H × W`) and pixel value ranges. This local lab illustrates those preprocessing invariants by validating an `N × H × W` numeric batch in `0..255` and normalizing pixels to `0..1` without changing the batch shape. Its simplifications stop at pure-Python nested-list preprocessing over small synthetic fixtures: it verifies preprocessing only (not image-generation model quality, hardware acceleration, or cloud API behavior).

## Contract

- **Input**: Non-empty rectangular `N × H × W` list of finite numeric pixels (`int`/`float`, not `bool`) in `0..255`.
- **Output**: Shape `[N, H, W]` preserved; pixels scaled by `pixel / 255.0` into `0..1` (`0 → 0.0`, `255 → 1.0`).
- **Rejections**: Negative pixels (`< 0`), `> 255`, non-numeric/boolean values, ragged dimensions, or empty lists raise `ImageBatchValidationError`.

## Applied Questions (With Rationale & Executable Checks)

1. **Predict an output (`Q1_predict_output`)**: For `[[[0, 255], [128, 64]]]`, what are `shape`, `min_pixel`, and `max_pixel`?
   - **Answer**: `shape = [1, 2, 2]`, `min_pixel = 0.0`, `max_pixel = 1.0`.
   - **Rationale**: Dividing by `255.0` is element-wise, preserving `(1, 2, 2)` and mapping `0 → 0.0` and `255 → 1.0`.
   - **Executable check**: `example.verify_applied_questions()` (`test_applied_questions_executable_checks_pass`).
2. **Diagnose a failure (`Q2_diagnose_failure`)**: Why does `[[[0, 256], [10, 20]]]` fail?
   - **Answer**: Pixel `256` at `[0][0][1]` is outside `0..255`.
   - **Rationale**: Scaling `256 / 255.0` would exceed `1.0`, violating the `0..1` normalization contract.
   - **Executable check**: `example.verify_applied_questions()` asserts `ImageBatchValidationError` mentions `256` and `0..255`.
3. **Choose a boundary policy (`Q3_boundary_policy`)**: Should `< 0` or `> 255` pixels be silently clamped or rejected?
   - **Answer**: Reject with `ImageBatchValidationError`.
   - **Rationale**: Silent clamping hides upstream encoding/sensor errors and corrupts pixel distributions.
   - **Executable check**: `example.verify_applied_questions()` asserts both `-1` and `256` raise `ImageBatchValidationError`.

## Prerequisites

- Python 3.9+ (standard library only; no model download, paid provider, GPU, or network required).

## Exact Invocation

```bash
python3 09-building-image-applications/applied-labs/r40-t060/example.py
python3 09-building-image-applications/applied-labs/r40-t060/example.py --questions
python3 -m unittest discover -s 09-building-image-applications/applied-labs/r40-t060 -p "test_*.py" -v
python3 09-building-image-applications/applied-labs/r40-t060/check_mutation.py
```
