# Applied Lab R40-T059: Educational Startup Decision Table & Invalid-Input Recovery

## Lesson Context & Scope

In Lesson 01 ([Introduction to Generative AI and Large Language Models](../../README.md)), **Scenario: our educational startup** explores leveraging LLMs for personalized learning while accounting for temperature-driven variance, context-window limits, and persuasive fabrications. This local example illustrates those principles using a three-scenario decision table (normal, boundary, and missing-information) plus a documented invalid-input error and recovery stream (`process_batch_with_recovery`). Its simplifications stop at deterministic local rule evaluation over mock fixtures: no live LLM, hardware, or cloud service is invoked, and human review is still required to verify that rationales align with the lesson.

## Decision Table & Recovery Flow

| Scenario | Kind | Key Input Facts | Expected Decision |
| :--- | :--- | :--- | :--- |
| `normal_virtual_tutor_practice_quiz` | `normal` | `temperature=0.3`, `prompt_tokens=600 < 4096`, `educator_review=true`, `audience="high_school_biology"` | `allow_with_educator_review` |
| `boundary_high_temp_near_context_cap` | `boundary` | `temperature=1.0`, `prompt_tokens=4096 == 4096`, `educator_review=false` | `require_review_and_reduce_prompt` |
| `missing_info_no_audience_or_review` | `missing_information` | `educator_review=null`, `audience=""` | `reject_missing_data` |

**Invalid-input error & recovery (`--recovery-demo`)**:
1. Record 1 (`invalid_negative_prompt_tokens`, `prompt_tokens=-10`) raises `InvalidScenarioError` (`"Invalid 'prompt_tokens' ... expected a non-negative integer, got -10"`), recorded as `"status": "error_handled"`.
2. Record 2 (`normal_virtual_tutor_practice_quiz`) recovers cleanly (`"status": "ok"`, `"decision": "allow_with_educator_review"`), yielding `"status": "recovered"`, `"error_count": 1`, `"recovered_count": 1`.

## Prerequisites

- Python 3.9+ (standard library only; no model download, paid provider, GPU, or network required).

## Exact Invocation

Run the decision-table checker:

```bash
python3 01-introduction-to-genai/applied-labs/r40-t059/example.py
```

Run the invalid-input error and recovery demo:

```bash
python3 01-introduction-to-genai/applied-labs/r40-t059/example.py --recovery-demo
```

Run the unit tests and mutation check:

```bash
python3 -m unittest discover -s 01-introduction-to-genai/applied-labs/r40-t059 -p "test_*.py" -v
python3 01-introduction-to-genai/applied-labs/r40-t059/check_mutation.py
```
