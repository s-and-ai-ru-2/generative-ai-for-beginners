# Applied Lab R40-T057: Educational Startup Three-Scenario Decision Table

## Lesson Context & Scope

In Lesson 01 ([Introduction to Generative AI and Large Language Models](../../README.md)), **Scenario: our educational startup** explores using LLMs for personalized 24/7 learning while accounting for tokenization/context limits, non-deterministic token selection, and fabrication risks. This local example illustrates those concepts through a three-scenario decision table (normal, boundary, and missing-information) where each scenario pairs structured input facts with an expected decision and lesson-grounded rationale. Its simplifications stop at deterministic rule checking over small local fixtures: no real LLM is called, no hardware or cloud service is used, and human review is still required to judge pedagogical quality and verify that rationales align with the lesson.

## Decision Table

| Scenario | Kind | Key Input Facts | Expected Decision | Lesson Rationale |
| :--- | :--- | :--- | :--- | :--- |
| `normal_personalized_draft_tutoring` | `normal` | `task_type="draft_feedback"`, `requires_exact_arithmetic=false`, `human_review_available=true`, `max_input_tokens=1200 < 4096`, `target_language="en"` | `approve_with_human_oversight` | LLMs work well for first-draft personalized feedback when human review mitigates non-determinism and fabrications. |
| `boundary_exact_grading_at_context_limit` | `boundary` | `task_type="final_grading"`, `requires_exact_arithmetic=true`, `human_review_available=false`, `max_input_tokens=4096 == 4096` | `escalate_do_not_auto_grade` | LLMs are statistical next-token predictors (not deterministic calculators) and hitting the context limit leaves zero tokens for output. |
| `missing_info_unspecified_oversight_and_language` | `missing_information` | `human_review_available=null`, `target_language=""` | `block_missing_information` | Safety oversight and equitable language accessibility cannot be verified with missing facts. |

## Prerequisites

- Python 3.9+ (standard library only; no model download, paid provider, GPU, or network required).

## Files

- [example.py](./example.py) — Published 3-scenario fixture (`PUBLISHED_SCENARIOS`), deterministic evaluator (`evaluate_startup_scenario`), decision-table checker (`check_decision_table`), and CLI entrypoint.
- [test_example.py](./test_example.py) — Regression tests for normal, boundary, missing-information, deliberate-mismatch failure, and fresh-process CLI exit codes.
- [check_mutation.py](./check_mutation.py) — Fresh-process mutation check proving that changing a published decision causes the test suite to fail with a non-zero exit code.

## Exact Invocation

Run the decision-table checker:

```bash
python3 01-introduction-to-genai/applied-labs/r40-t057/example.py
```

Run the unit tests:

```bash
python3 -m unittest discover -s 01-introduction-to-genai/applied-labs/r40-t057 -p "test_*.py" -v
```

Run the mutation proof:

```bash
python3 01-introduction-to-genai/applied-labs/r40-t057/check_mutation.py
```

## Expected Output

> **Simulation Notice**: All scenarios are deterministic local fixtures (`"simulated": true`); no live LLM or cloud service is invoked.

```json
{
  "status": "passed",
  "simulated": true,
  "checked_count": 3,
  "results": [
    {
      "scenario_id": "normal_personalized_draft_tutoring",
      "kind": "normal",
      "expected_decision": "approve_with_human_oversight",
      "actual_decision": "approve_with_human_oversight",
      "matched": true,
      "rationale": "Lesson 01 notes that LLMs are effective for generating first-draft personalized learning feedback, but remain non-deterministic and prone to fabrications; with human review in the loop and ample token headroom (1200 < 4096), draft assistance is appropriate.",
      "simulated": true
    },
    {
      "scenario_id": "boundary_exact_grading_at_context_limit",
      "kind": "boundary",
      "expected_decision": "escalate_do_not_auto_grade",
      "actual_decision": "escalate_do_not_auto_grade",
      "matched": true,
      "rationale": "Lesson 01 warns that LLMs are statistical next-token predictors rather than deterministic calculators, making them unreliable for exact arithmetic or unreviewed high-stakes grading; additionally, max_input_tokens == model_context_limit (4096) leaves zero tokens for output completion.",
      "simulated": true
    },
    {
      "scenario_id": "missing_info_unspecified_oversight_and_language",
      "kind": "missing_information",
      "expected_decision": "block_missing_information",
      "actual_decision": "block_missing_information",
      "matched": true,
      "rationale": "Lesson 01 emphasizes equitable global access and mitigating persuasive fabrications; because human_review_available is null and target_language is empty, safety and accessibility cannot be verified.",
      "simulated": true
    }
  ]
}
```
