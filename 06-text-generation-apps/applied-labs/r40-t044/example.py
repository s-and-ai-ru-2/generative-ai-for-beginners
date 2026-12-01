"""Three-scenario worked decision example and checker using an offline service adapter."""
from __future__ import annotations

import argparse
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol


SIMULATION_LABEL = (
    "Offline local adapter simulation (replaces client.responses.create; "
    "no network call, API key, or live model)"
)

UNESTABLISHED_REAL_SERVICE_BEHAVIORS: tuple[str, ...] = (
    "Live OpenAI or Microsoft Foundry authentication, endpoint routing, and quota/rate limits",
    "Real LLM output quality, fluency, safety filtering, or temperature stochasticity",
    "Actual server-side parameter-error payloads or token billing counts",
    "Network latency, timeouts, and transient retry behavior",
)


class TextGenerationBackend(Protocol):
    """Callable interface abstracting the external text-generation API call."""

    def __call__(self, request: Mapping[str, Any]) -> dict[str, Any]:
        """Generate a simulated or real text-generation payload from a validated request."""


@dataclass
class LocalTextGenerationAdapter:
    """Deterministic local adapter behind TextGenerationBackend."""

    calls: list[dict[str, Any]] = field(default_factory=list)

    def __call__(self, request: Mapping[str, Any]) -> dict[str, Any]:
        recorded = {
            "model": request["model"],
            "prompt": request["prompt"],
            "max_output_tokens": request["max_output_tokens"],
            "temperature": request.get("temperature"),
        }
        self.calls.append(recorded)
        return {
            "adapter": "LocalTextGenerationAdapter",
            "model": request["model"],
            "output_text": (
                f"[SIMULATED OUTPUT for {request['model']}] "
                f"max_output_tokens={request['max_output_tokens']} "
                f"temperature={request.get('temperature')}"
            ),
        }


DEFAULT_SCENARIOS: tuple[dict[str, Any], ...] = (
    {
        "scenario_id": "normal_sampling_request",
        "category": "normal",
        "input_facts": {
            "prompt": "Suggest 2 apple recipes without milk.",
            "model": "Llama-3.3-70B-Instruct",
            "supports_temperature": True,
            "temperature": 0.5,
            "max_output_tokens": 120,
            "api_key_configured": True,
        },
        "rationale": (
            "Lesson 06 notes that models such as Llama-3.3-70B-Instruct accept temperature "
            "alongside max_output_tokens and a configured API key, so dispatching is valid."
        ),
    },
    {
        "scenario_id": "boundary_reasoning_model_temperature",
        "category": "boundary",
        "input_facts": {
            "prompt": "Explain temperature in 2 sentences.",
            "model": "gpt-5-mini",
            "supports_temperature": False,
            "temperature": 0.5,
            "max_output_tokens": 1,
            "api_key_configured": True,
        },
        "rationale": (
            "Lesson 06 states that reasoning models like gpt-5-mini do not support temperature "
            "and fail with parameter-not-supported even when max_output_tokens is at the valid "
            "minimum boundary (1) and credentials are present."
        ),
    },
    {
        "scenario_id": "missing_api_key_credential",
        "category": "missing_information",
        "input_facts": {
            "prompt": "Summarize Lesson 06.",
            "model": "Llama-3.3-70B-Instruct",
            "supports_temperature": True,
            "temperature": 0.5,
            "max_output_tokens": 100,
            "api_key_configured": False,
        },
        "rationale": (
            "Lesson 06 emphasizes setting OPENAI_API_KEY or AZURE_OPENAI_API_KEY via "
            "environment variables and warns that requests fail when the key is missing."
        ),
    },
)

PUBLISHED_DECISION_TABLE: dict[str, str] = {
    "normal_sampling_request": "dispatch_to_backend",
    "boundary_reasoning_model_temperature": "reject_unsupported_temperature",
    "missing_api_key_credential": "block_missing_credentials",
}


def decide_text_generation(input_facts: Mapping[str, Any]) -> str:
    """Compute the expected text-generation preflight decision from lesson rules."""
    if not isinstance(input_facts, Mapping):
        raise TypeError("input_facts must be a mapping")

    required_keys = (
        "prompt",
        "model",
        "supports_temperature",
        "temperature",
        "max_output_tokens",
        "api_key_configured",
    )
    missing = [key for key in required_keys if key not in input_facts]
    if missing:
        raise ValueError(f"input_facts missing required key(s): {', '.join(missing)}")

    api_key_configured = input_facts["api_key_configured"]
    prompt = input_facts["prompt"]
    model = input_facts["model"]
    supports_temperature = input_facts["supports_temperature"]
    temperature = input_facts["temperature"]
    max_output_tokens = input_facts["max_output_tokens"]

    if not isinstance(api_key_configured, bool):
        raise TypeError("api_key_configured must be a bool")
    if not isinstance(supports_temperature, bool):
        raise TypeError("supports_temperature must be a bool")
    if not isinstance(prompt, str):
        raise TypeError("prompt must be a string")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("model must be a non-empty string")
    if isinstance(max_output_tokens, bool) or not isinstance(max_output_tokens, int):
        raise TypeError("max_output_tokens must be an integer")
    if max_output_tokens < 1:
        raise ValueError("max_output_tokens must be at least 1")

    if not api_key_configured:
        return "block_missing_credentials"
    if not prompt.strip():
        return "block_missing_prompt"
    if temperature is not None:
        if isinstance(temperature, bool) or not isinstance(temperature, (int, float)):
            raise TypeError("temperature must be numeric or None")
        if not supports_temperature:
            return "reject_unsupported_temperature"
        if not 0.0 <= float(temperature) <= 1.0:
            return "reject_invalid_temperature_range"
    return "dispatch_to_backend"


def evaluate_scenario(
    scenario: Mapping[str, Any],
    backend: TextGenerationBackend,
) -> dict[str, Any]:
    """Evaluate one scenario and invoke the callable backend only when dispatched."""
    if not callable(backend):
        raise TypeError("backend must be callable")
    if "scenario_id" not in scenario or "input_facts" not in scenario:
        raise ValueError("scenario must include 'scenario_id' and 'input_facts'")

    facts = scenario["input_facts"]
    decision = decide_text_generation(facts)
    backend_response: dict[str, Any] | None = None
    if decision == "dispatch_to_backend":
        backend_response = backend(facts)

    return {
        "scenario_id": str(scenario["scenario_id"]),
        "category": str(scenario.get("category", "custom")),
        "input_facts": dict(facts),
        "actual_decision": decision,
        "rationale": str(scenario.get("rationale", "")),
        "backend_called": backend_response is not None,
        "backend_response": backend_response,
    }


def check_decision_table(
    scenarios: Sequence[Mapping[str, Any]] = DEFAULT_SCENARIOS,
    published_table: Mapping[str, str] = PUBLISHED_DECISION_TABLE,
    backend: TextGenerationBackend | None = None,
) -> dict[str, Any]:
    """Check evaluated scenario decisions against the published decision table."""
    if not isinstance(scenarios, Sequence) or isinstance(scenarios, (str, bytes)):
        raise TypeError("scenarios must be a sequence")
    if not scenarios:
        raise ValueError("scenarios must not be empty")

    active_backend: TextGenerationBackend = (
        backend if backend is not None else LocalTextGenerationAdapter()
    )
    results: list[dict[str, Any]] = []
    mismatches: list[dict[str, Any]] = []

    for scenario in scenarios:
        evaluated = evaluate_scenario(scenario, active_backend)
        scenario_id = evaluated["scenario_id"]
        if scenario_id not in published_table:
            raise KeyError(f"missing published decision for {scenario_id!r}")
        expected_decision = published_table[scenario_id]
        matches = evaluated["actual_decision"] == expected_decision
        record = {
            **evaluated,
            "expected_decision": expected_decision,
            "matches_published_table": matches,
        }
        results.append(record)
        if not matches:
            mismatches.append(
                {
                    "scenario_id": scenario_id,
                    "expected_decision": expected_decision,
                    "actual_decision": evaluated["actual_decision"],
                }
            )

    return {
        "simulation_mode": SIMULATION_LABEL,
        "all_match": len(mismatches) == 0,
        "scenario_count": len(results),
        "backend_call_count": sum(1 for item in results if item["backend_called"]),
        "mismatches": mismatches,
        "results": results,
        "unestablished_real_service_behaviors": list(
            UNESTABLISHED_REAL_SERVICE_BEHAVIORS
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the three-scenario text-generation decision example and checker."
    )
    parser.add_argument(
        "--override-decision",
        action="append",
        default=[],
        help="Optional SCENARIO_ID=DECISION override to verify checker failure detection",
    )
    parser.add_argument(
        "--fail-on-mismatch",
        action="store_true",
        help="Exit non-zero if any scenario decision mismatches the published decision table",
    )
    args = parser.parse_args()

    table = dict(PUBLISHED_DECISION_TABLE)
    try:
        for item in args.override_decision:
            if "=" not in item:
                raise ValueError("--override-decision must use SCENARIO_ID=DECISION format")
            scenario_id, decision = item.split("=", 1)
            if scenario_id not in table:
                raise ValueError(f"unknown scenario_id: {scenario_id!r}")
            table[scenario_id] = decision
        report = check_decision_table(DEFAULT_SCENARIOS, table)
    except (KeyError, TypeError, ValueError) as error:
        parser.error(str(error))

    print(json.dumps(report, indent=2))
    if args.fail_on_mismatch and not report["all_match"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
