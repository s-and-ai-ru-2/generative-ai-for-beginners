"""A local invoice-flow fixture showing low-code intermediate state."""

from __future__ import annotations

import json
import math
from numbers import Real
from typing import Any


APPROVAL_THRESHOLD = 500.0

SCENARIOS = [
    {
        "name": "normal",
        "facts": {"invoice_id": "INV-100", "supplier": "Northwind", "amount": 240.0},
        "expected_decision": "standard_approval",
        "rationale": "A complete invoice below the fixture threshold follows the standard approval route.",
    },
    {
        "name": "boundary",
        "facts": {"invoice_id": "INV-500", "supplier": "Contoso", "amount": 500.0},
        "expected_decision": "manager_approval",
        "rationale": "The fixture routes amounts equal to or above its explicit threshold to manager approval.",
    },
    {
        "name": "missing_information",
        "facts": {"invoice_id": None, "supplier": "Fabrikam", "amount": 80.0},
        "expected_decision": "hold_for_correction",
        "rationale": "The flow cannot write a complete invoice record without an invoice ID, so it holds for correction.",
    },
]


def process_invoice(facts: dict[str, object]) -> dict[str, Any]:
    """Run local fixture steps analogous to extraction, validation and routing."""
    if not isinstance(facts, dict):
        raise ValueError("invoice facts must be a dictionary")
    trace: list[dict[str, Any]] = [
        {"step": "intake", "state": {"status": "received", "facts": dict(facts)}}
    ]

    # This copy stands in for AI Builder extraction; it does not parse an invoice.
    fields = {name: facts.get(name) for name in ("invoice_id", "supplier", "amount")}
    trace.append(
        {
            "step": "extract",
            "state": {"status": "extracted", "adapter": "local fixture", "fields": fields},
        }
    )

    missing_fields = [
        name
        for name in ("invoice_id", "supplier")
        if not isinstance(fields[name], str) or not fields[name].strip()
    ]
    amount = fields["amount"]
    amount_valid = (
        isinstance(amount, Real)
        and not isinstance(amount, bool)
        and math.isfinite(float(amount))
        and amount >= 0
    )
    trace.append(
        {
            "step": "validate",
            "state": {
                "status": "validated" if not missing_fields and amount_valid else "needs_correction",
                "missing_fields": missing_fields,
                "amount_valid": amount_valid,
            },
        }
    )

    if missing_fields or not amount_valid:
        decision = "hold_for_correction"
    elif amount >= APPROVAL_THRESHOLD:
        decision = "manager_approval"
    else:
        decision = "standard_approval"
    trace.append({"step": "route", "state": {"status": "routed", "decision": decision}})
    return {"trace": trace, "final_decision": decision}


def trace_matches_final(result: dict[str, Any]) -> bool:
    """Check the trace's routed state is the state published as final output."""
    trace = result.get("trace")
    if not isinstance(trace, list) or len(trace) != 4:
        return False
    if [step.get("step") for step in trace] != ["intake", "extract", "validate", "route"]:
        return False
    return trace[-1].get("state", {}).get("decision") == result.get("final_decision")


def verify_decision_table(scenarios: list[dict[str, Any]] = SCENARIOS) -> bool:
    for scenario in scenarios:
        result = process_invoice(scenario["facts"])
        if result["final_decision"] != scenario["expected_decision"] or not trace_matches_final(result):
            return False
    return True


def demonstration() -> list[dict[str, Any]]:
    rows = []
    for scenario in SCENARIOS:
        result = process_invoice(scenario["facts"])
        rows.append(
            {
                "name": scenario["name"],
                "input_facts": scenario["facts"],
                "expected_decision": scenario["expected_decision"],
                "rationale": scenario["rationale"],
                **result,
            }
        )
    return rows


if __name__ == "__main__":
    print(json.dumps(demonstration(), indent=2))
