"""Three-scenario decision table, checker, and invalid-input recovery for Lesson 01.

Illustrates Lesson 01 (Introduction to Generative AI and Large Language Models)
for "Scenario: our educational startup" with three scenarios (normal, boundary,
missing_information), a decision-table checker, and documented error-and-recovery
handling on invalid input followed by a valid input (all local simulation).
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
            "scenario_id": "normal_virtual_tutor_practice_quiz",
            "kind": "normal",
            "use_case": "practice_quiz_generation",
            "temperature": 0.3,
            "prompt_tokens": 600,
            "context_window": 4096,
            "educator_review": True,
            "audience": "high_school_biology",
        },
        "expected_decision": "allow_with_educator_review",
        "rationale": (
            "Lesson 01 notes that LLMs are effective for drafting educational "
            "quizzes and explanations while temperature controls variance; with "
            "low temperature (0.3), token headroom (600 < 4096), and educator "
            "review, draft generation is safe to enable."
        ),
    },
    {
        "input_facts": {
            "scenario_id": "boundary_high_temp_near_context_cap",
            "kind": "boundary",
            "use_case": "personalized_study_summary",
            "temperature": 1.0,
            "prompt_tokens": 4096,
            "context_window": 4096,
            "educator_review": False,
            "audience": "middle_school_history",
        },
        "expected_decision": "require_review_and_reduce_prompt",
        "rationale": (
            "Lesson 01 warns that higher temperature increases randomness and "
            "fabrication risk, and prompt_tokens == context_window (4096) leaves "
            "zero tokens for output generation; without educator review, the "
            "request must be held for prompt reduction and review."
        ),
    },
    {
        "input_facts": {
            "scenario_id": "missing_info_no_audience_or_review",
            "kind": "missing_information",
            "use_case": "personalized_study_summary",
            "temperature": 0.5,
            "prompt_tokens": 450,
            "context_window": 4096,
            "educator_review": None,
            "audience": "",
        },
        "expected_decision": "reject_missing_data",
        "rationale": (
            "Lesson 01 ties our startup's mission to equitable, age-appropriate "
            "learning while guarding against persuasive fabrications; missing "
            "educator_review (null) and empty audience prevent safety verification."
        ),
    },
]

INVALID_THEN_VALID_STREAM: list[dict[str, Any]] = [
    {
        "scenario_id": "invalid_negative_prompt_tokens",
        "kind": "invalid",
        "use_case": "practice_quiz_generation",
        "temperature": 0.3,
        "prompt_tokens": -10,
        "context_window": 4096,
        "educator_review": True,
        "audience": "high_school_biology",
    },
    PUBLISHED_SCENARIOS[0]["input_facts"],
]


class DecisionTableError(AssertionError):
    """Raised when a scenario's actual decision disagrees with the expected table."""


class InvalidScenarioError(ValueError):
    """Raised in strict evaluation when a scenario has malformed/invalid values."""


def evaluate_startup_scenario(
    facts: dict[str, Any], *, strict: bool = False
) -> dict[str, Any]:
    """Deterministically evaluate one educational-startup scenario."""
    if not isinstance(facts, dict):
        raise InvalidScenarioError("Scenario input_facts must be a JSON object.")

    scenario_id = facts.get("scenario_id", "")
    kind = facts.get("kind", "")
    use_case = facts.get("use_case")
    temperature = facts.get("temperature")
    prompt_tokens = facts.get("prompt_tokens")
    context_window = facts.get("context_window")
    educator_review = facts.get("educator_review")
    audience = facts.get("audience")

    if strict:
        if isinstance(prompt_tokens, bool) or not isinstance(prompt_tokens, int) or prompt_tokens < 0:
            raise InvalidScenarioError(
                f"Invalid 'prompt_tokens' for '{scenario_id}': expected a non-negative integer, got {prompt_tokens!r}."
            )
        if isinstance(context_window, bool) or not isinstance(context_window, int) or context_window <= 0:
            raise InvalidScenarioError(
                f"Invalid 'context_window' for '{scenario_id}': expected a positive integer, got {context_window!r}."
            )
        if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or not (0.0 <= float(temperature) <= 2.0):
            raise InvalidScenarioError(
                f"Invalid 'temperature' for '{scenario_id}': expected a number in [0.0, 2.0], got {temperature!r}."
            )

    missing_fields: list[str] = []
    if not isinstance(use_case, str) or not use_case.strip():
        missing_fields.append("use_case")
    if educator_review is None:
        missing_fields.append("educator_review")
    if not isinstance(audience, str) or not audience.strip():
        missing_fields.append("audience")
    if isinstance(prompt_tokens, bool) or not isinstance(prompt_tokens, int):
        missing_fields.append("prompt_tokens")
    if isinstance(context_window, bool) or not isinstance(context_window, int):
        missing_fields.append("context_window")
    if isinstance(temperature, bool) or not isinstance(temperature, (int, float)):
        missing_fields.append("temperature")

    if missing_fields:
        decision = "reject_missing_data"
        reason = f"Missing required fact(s): {', '.join(missing_fields)}."
    elif (
        prompt_tokens >= context_window
        or float(temperature) >= 1.0
        or not educator_review
    ):
        decision = "require_review_and_reduce_prompt"
        reason = (
            "Boundary condition triggered: prompt at/above context_window, "
            "high temperature (>= 1.0), or educator_review is false."
        )
    else:
        decision = "allow_with_educator_review"
        reason = "Low-variance draft generation with token headroom and educator review."

    return {
        "scenario_id": scenario_id,
        "kind": kind,
        "decision": decision,
        "reason": reason,
        "simulated": True,
    }


def check_decision_table(scenarios: list[dict[str, Any]]) -> dict[str, Any]:
    """Evaluate all scenarios and verify each matches its expected_decision."""
    if not isinstance(scenarios, list) or not scenarios:
        raise DecisionTableError("Published scenarios list must be non-empty.")

    results: list[dict[str, Any]] = []
    mismatches: list[str] = []

    for entry in scenarios:
        facts = entry["input_facts"]
        expected = entry["expected_decision"]
        rationale = entry.get("rationale", "")
        evaluated = evaluate_startup_scenario(facts, strict=False)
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


def process_batch_with_recovery(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Process a stream of records, logging invalid errors and recovering on valid inputs."""
    outcomes: list[dict[str, Any]] = []
    error_count = 0
    recovered_count = 0

    for record in records:
        scenario_id = record.get("scenario_id", "<unknown>") if isinstance(record, dict) else "<invalid>"
        try:
            evaluated = evaluate_startup_scenario(record, strict=True)
            outcomes.append(
                {
                    "scenario_id": scenario_id,
                    "status": "ok",
                    "decision": evaluated["decision"],
                    "reason": evaluated["reason"],
                    "simulated": True,
                }
            )
            if error_count > 0:
                recovered_count += 1
        except InvalidScenarioError as exc:
            error_count += 1
            outcomes.append(
                {
                    "scenario_id": scenario_id,
                    "status": "error_handled",
                    "error": str(exc),
                    "recovered_on_next": False,
                    "simulated": True,
                }
            )

    return {
        "status": "recovered" if error_count > 0 and recovered_count > 0 else "ok",
        "simulated": True,
        "error_count": error_count,
        "recovered_count": recovered_count,
        "outcomes": outcomes,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for decision-table check or invalid-input recovery demo."""
    parser = argparse.ArgumentParser(
        description="Check Lesson 01 scenarios and demonstrate invalid-input recovery."
    )
    parser.add_argument(
        "--fixture",
        type=Path,
        help="Optional path to a JSON file containing a list of scenario entries.",
    )
    parser.add_argument(
        "--recovery-demo",
        action="store_true",
        help="Run the documented invalid-input error and recovery stream.",
    )
    parsed = parser.parse_args(argv)

    try:
        if parsed.recovery_demo:
            report = process_batch_with_recovery(INVALID_THEN_VALID_STREAM)
        elif parsed.fixture is not None:
            scenarios = json.loads(parsed.fixture.read_text(encoding="utf-8"))
            report = check_decision_table(scenarios)
        else:
            report = check_decision_table(PUBLISHED_SCENARIOS)
    except (
        DecisionTableError,
        InvalidScenarioError,
        ValueError,
        KeyError,
        json.JSONDecodeError,
        OSError,
    ) as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}), file=sys.stderr)
        return 1

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
