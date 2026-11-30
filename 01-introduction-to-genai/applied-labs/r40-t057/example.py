"""Three-scenario decision table and checker for Lesson 01 educational startup.

Illustrates Lesson 01 (Introduction to Generative AI and Large Language Models)
by evaluating three local scenarios (normal, boundary, missing_information)
for "Scenario: our educational startup" against a published decision table
using deterministic local rules (no model download, network, or GPU).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

PUBLISHED_SCENARIOS: list[dict[str, Any]] = [
    {
        "input_facts": {
            "scenario_id": "normal_personalized_draft_tutoring",
            "kind": "normal",
            "feature_name": "24/7 Practice Essay Feedback",
            "task_type": "draft_feedback",
            "requires_exact_arithmetic": False,
            "human_review_available": True,
            "max_input_tokens": 1200,
            "model_context_limit": 4096,
            "target_language": "en",
        },
        "expected_decision": "approve_with_human_oversight",
        "rationale": (
            "Lesson 01 notes that LLMs are effective for generating first-draft "
            "personalized learning feedback, but remain non-deterministic and prone "
            "to fabrications; with human review in the loop and ample token headroom "
            "(1200 < 4096), draft assistance is appropriate."
        ),
    },
    {
        "input_facts": {
            "scenario_id": "boundary_exact_grading_at_context_limit",
            "kind": "boundary",
            "feature_name": "Automated Final Math Exam Grading",
            "task_type": "final_grading",
            "requires_exact_arithmetic": True,
            "human_review_available": False,
            "max_input_tokens": 4096,
            "model_context_limit": 4096,
            "target_language": "en",
        },
        "expected_decision": "escalate_do_not_auto_grade",
        "rationale": (
            "Lesson 01 warns that LLMs are statistical next-token predictors rather "
            "than deterministic calculators, making them unreliable for exact arithmetic "
            "or unreviewed high-stakes grading; additionally, max_input_tokens == "
            "model_context_limit (4096) leaves zero tokens for output completion."
        ),
    },
    {
        "input_facts": {
            "scenario_id": "missing_info_unspecified_oversight_and_language",
            "kind": "missing_information",
            "feature_name": "Global Multilingual Study Guide",
            "task_type": "summarization",
            "requires_exact_arithmetic": False,
            "human_review_available": None,
            "max_input_tokens": 800,
            "model_context_limit": 4096,
            "target_language": "",
        },
        "expected_decision": "block_missing_information",
        "rationale": (
            "Lesson 01 emphasizes equitable global access and mitigating persuasive "
            "fabrications; because human_review_available is null and target_language "
            "is empty, safety and accessibility cannot be verified."
        ),
    },
]


class DecisionTableError(AssertionError):
    """Raised when a scenario's actual decision disagrees with the expected table."""


def evaluate_startup_scenario(facts: dict[str, Any]) -> dict[str, Any]:
    """Deterministically evaluate one educational-startup scenario from input facts."""
    if not isinstance(facts, dict):
        raise ValueError("Scenario input_facts must be a JSON object.")

    scenario_id = facts.get("scenario_id", "")
    kind = facts.get("kind", "")
    task_type = facts.get("task_type")
    human_review = facts.get("human_review_available")
    target_language = facts.get("target_language")
    max_input_tokens = facts.get("max_input_tokens")
    model_context_limit = facts.get("model_context_limit")
    requires_exact_arithmetic = facts.get("requires_exact_arithmetic")

    missing_fields: list[str] = []
    if not isinstance(task_type, str) or not task_type.strip():
        missing_fields.append("task_type")
    if human_review is None:
        missing_fields.append("human_review_available")
    if not isinstance(target_language, str) or not target_language.strip():
        missing_fields.append("target_language")
    if not isinstance(max_input_tokens, int) or isinstance(max_input_tokens, bool):
        missing_fields.append("max_input_tokens")
    if not isinstance(model_context_limit, int) or isinstance(model_context_limit, bool):
        missing_fields.append("model_context_limit")
    if not isinstance(requires_exact_arithmetic, bool):
        missing_fields.append("requires_exact_arithmetic")

    if missing_fields:
        decision = "block_missing_information"
        reason = f"Missing required fact(s): {', '.join(missing_fields)}."
    elif (requires_exact_arithmetic and not human_review) or (
        max_input_tokens >= model_context_limit
    ):
        decision = "escalate_do_not_auto_grade"
        reason = (
            "Boundary condition triggered: exact arithmetic without human review "
            "or input tokens at/above model context limit."
        )
    elif human_review:
        decision = "approve_with_human_oversight"
        reason = "Draft-assistance task with human review and token headroom."
    else:
        decision = "escalate_do_not_auto_grade"
        reason = "No human review available for non-deterministic LLM output."

    return {
        "scenario_id": scenario_id,
        "kind": kind,
        "decision": decision,
        "reason": reason,
        "simulated": True,
    }


def check_decision_table(
    scenarios: list[dict[str, Any]],
) -> dict[str, Any]:
    """Evaluate all scenarios and verify each matches its expected_decision."""
    if not isinstance(scenarios, list) or not scenarios:
        raise DecisionTableError("Published scenarios list must be non-empty.")

    results: list[dict[str, Any]] = []
    mismatches: list[str] = []

    for entry in scenarios:
        facts = entry["input_facts"]
        expected = entry["expected_decision"]
        rationale = entry.get("rationale", "")
        evaluated = evaluate_startup_scenario(facts)
        actual = evaluated["decision"]
        matched = actual == expected

        if not matched:
            mismatches.append(
                f"{evaluated['scenario_id']}: expected '{expected}', got '{actual}'"
            )

        results.append(
            {
                "scenario_id": evaluated["scenario_id"],
                "kind": evaluated["kind"],
                "expected_decision": expected,
                "actual_decision": actual,
                "matched": matched,
                "rationale": rationale,
                "simulated": True,
            }
        )

    if mismatches:
        raise DecisionTableError(
            "Decision table mismatch: " + "; ".join(mismatches)
        )

    return {
        "status": "passed",
        "simulated": True,
        "checked_count": len(results),
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for checking the published three-scenario decision table."""
    parser = argparse.ArgumentParser(
        description="Check Lesson 01 educational startup scenarios against expected decisions."
    )
    parser.add_argument(
        "--fixture",
        type=Path,
        help="Optional path to a JSON file containing a list of scenario entries.",
    )
    parsed = parser.parse_args(argv)

    try:
        if parsed.fixture is not None:
            scenarios = json.loads(parsed.fixture.read_text(encoding="utf-8"))
        else:
            scenarios = PUBLISHED_SCENARIOS
        report = check_decision_table(scenarios)
    except (DecisionTableError, ValueError, KeyError, json.JSONDecodeError, OSError) as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}), file=sys.stderr)
        return 1

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
