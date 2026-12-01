"""Unit tests for the three-scenario text-generation decision example and offline adapter."""
from __future__ import annotations

import unittest

from example import (
    DEFAULT_SCENARIOS,
    PUBLISHED_DECISION_TABLE,
    SIMULATION_LABEL,
    UNESTABLISHED_REAL_SERVICE_BEHAVIORS,
    LocalTextGenerationAdapter,
    check_decision_table,
    decide_text_generation,
)


class TextGenerationDecisionTests(unittest.TestCase):
    def test_published_three_scenarios_match_table_and_call_adapter_once(self) -> None:
        adapter = LocalTextGenerationAdapter()
        report = check_decision_table(
            DEFAULT_SCENARIOS, PUBLISHED_DECISION_TABLE, backend=adapter
        )

        self.assertEqual(report["simulation_mode"], SIMULATION_LABEL)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["scenario_count"], 3)
        self.assertEqual(report["backend_call_count"], 1)
        self.assertEqual(len(adapter.calls), 1)
        self.assertEqual(adapter.calls[0]["model"], "Llama-3.3-70B-Instruct")

        by_id = {item["scenario_id"]: item for item in report["results"]}
        self.assertEqual(
            by_id["normal_sampling_request"]["actual_decision"], "dispatch_to_backend"
        )
        self.assertTrue(by_id["normal_sampling_request"]["backend_called"])

        self.assertEqual(
            by_id["boundary_reasoning_model_temperature"]["actual_decision"],
            "reject_unsupported_temperature",
        )
        self.assertFalse(
            by_id["boundary_reasoning_model_temperature"]["backend_called"]
        )

        self.assertEqual(
            by_id["missing_api_key_credential"]["actual_decision"],
            "block_missing_credentials",
        )
        self.assertFalse(by_id["missing_api_key_credential"]["backend_called"])

    def test_custom_callable_backend_works_without_referencing_local_adapter(self) -> None:
        recorded: list[str] = []

        def fake_backend(request: dict[str, object]) -> dict[str, object]:
            recorded.append(str(request["model"]))
            return {"output_text": "custom-callable-ok"}

        report = check_decision_table(
            [DEFAULT_SCENARIOS[0]],
            {"normal_sampling_request": "dispatch_to_backend"},
            backend=fake_backend,
        )
        self.assertTrue(report["all_match"])
        self.assertEqual(recorded, ["Llama-3.3-70B-Instruct"])
        self.assertEqual(
            report["results"][0]["backend_response"],
            {"output_text": "custom-callable-ok"},
        )

    def test_unestablished_real_service_behaviors_are_explicit(self) -> None:
        self.assertGreaterEqual(len(UNESTABLISHED_REAL_SERVICE_BEHAVIORS), 3)
        joined = " ".join(UNESTABLISHED_REAL_SERVICE_BEHAVIORS).lower()
        self.assertIn("authentication", joined)
        self.assertIn("quality", joined)
        self.assertIn("latency", joined)

    def test_deliberate_changed_decision_fails_checker(self) -> None:
        tampered_table = dict(PUBLISHED_DECISION_TABLE)
        tampered_table["boundary_reasoning_model_temperature"] = "dispatch_to_backend"

        report = check_decision_table(DEFAULT_SCENARIOS, tampered_table)
        self.assertFalse(report["all_match"])
        self.assertEqual(
            report["mismatches"],
            [
                {
                    "scenario_id": "boundary_reasoning_model_temperature",
                    "expected_decision": "dispatch_to_backend",
                    "actual_decision": "reject_unsupported_temperature",
                }
            ],
        )
        with self.assertRaises(AssertionError):
            self.assertTrue(report["all_match"])

    def test_invalid_fact_inputs_raise_explicit_errors(self) -> None:
        with self.assertRaisesRegex(ValueError, "missing required key"):
            decide_text_generation({"prompt": "hi"})
        bad_tokens = dict(DEFAULT_SCENARIOS[0]["input_facts"])
        bad_tokens["max_output_tokens"] = 0
        with self.assertRaisesRegex(ValueError, "at least 1"):
            decide_text_generation(bad_tokens)
        with self.assertRaisesRegex(TypeError, "callable"):
            check_decision_table(
                DEFAULT_SCENARIOS,
                PUBLISHED_DECISION_TABLE,
                backend="bad",  # type: ignore[arg-type]
            )


if __name__ == "__main__":
    unittest.main()
