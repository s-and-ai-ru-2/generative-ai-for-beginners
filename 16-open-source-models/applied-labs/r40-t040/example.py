"""R40-T040 - Worked decision example: is a model "open source" or an "open model"?

SIMULATION: the scenarios below describe FICTIONAL models with made-up
facts. Nothing is downloaded or looked up, and no claim is made about any
real model. The point is to apply the lesson's definition consistently.

The lesson ("What are Open Source Models?") says that, to match the
traditional definition of open source, all of these should be public:
    training_data      - datasets used to train the model
    weights            - full model weights
    evaluation_code    - the evaluation code
    fine_tuning_code   - the fine-tuning code
    training_metrics   - training metrics
and that models which do not meet all of them are called "open models".

Each fact is True (public), False (not public) or None (unknown).
Anything else, e.g. the string "no", is rejected with ValueError.

Decision policy (decide as soon as the known facts settle the answer):
    1. weights False                         -> NOT AN OPEN MODEL
    2. weights None                          -> NEEDS MORE INFORMATION
    3. weights True, any other fact False    -> OPEN MODEL
    4. weights True, any other fact None     -> NEEDS MORE INFORMATION
    5. weights True, all other facts True    -> OPEN SOURCE

Run:  python3 example.py
"""

CRITERIA = ["training_data", "weights", "evaluation_code",
            "fine_tuning_code", "training_metrics"]

OPEN_SOURCE = "OPEN SOURCE"
OPEN_MODEL = "OPEN MODEL"
NOT_OPEN = "NOT AN OPEN MODEL"
NEED_INFO = "NEEDS MORE INFORMATION"


def _facts(training_data, weights, evaluation_code, fine_tuning_code, training_metrics):
    return {"training_data": training_data, "weights": weights,
            "evaluation_code": evaluation_code, "fine_tuning_code": fine_tuning_code,
            "training_metrics": training_metrics}


SCENARIOS = {
    # normal: everything the lesson lists is public
    "Model Alpha": _facts(True, True, True, True, True),
    # boundary: weights and code are public, but the training data is not
    "Model Beta": _facts(False, True, True, True, True),
    # missing information: nobody has confirmed whether weights are released
    "Model Gamma": _facts(True, None, True, True, True),
}


def validate(facts):
    missing = [c for c in CRITERIA if c not in facts]
    extra = sorted(set(facts) - set(CRITERIA))
    if missing or extra:
        raise ValueError(f"facts must have exactly {CRITERIA}; missing={missing} extra={extra}")
    for name, value in facts.items():
        if value is not True and value is not False and value is not None:
            raise ValueError(f"{name} must be True, False or None, got {value!r}")


def classify(facts):
    """Return (decision, rationale) for one scenario."""
    validate(facts)
    if facts["weights"] is False:
        return NOT_OPEN, "weights are not public, so it is not an open model"
    if facts["weights"] is None:
        return NEED_INFO, "unknown: weights"
    others = [c for c in CRITERIA if c != "weights"]
    not_public = [c for c in others if facts[c] is False]
    unknown = [c for c in others if facts[c] is None]
    if not_public:
        return OPEN_MODEL, "weights public; not public: " + ", ".join(not_public)
    if unknown:
        return NEED_INFO, "unknown: " + ", ".join(unknown)
    return OPEN_SOURCE, "all five lesson criteria are public"


def check_table(rows):
    """Compare a published decision table with classify().

    rows: list of (scenario_name, decision). Returns a list of mismatch
    messages (empty when the table is correct).
    """
    problems = []
    names = [name for name, _ in rows]
    if sorted(names) != sorted(SCENARIOS):
        problems.append(f"table scenarios {names} != {sorted(SCENARIOS)}")
    for name, published in rows:
        if name in SCENARIOS:
            actual, _ = classify(SCENARIOS[name])
            if actual != published:
                problems.append(f"{name}: table says {published!r}, checker says {actual!r}")
    return problems


def main():
    for name, facts in SCENARIOS.items():
        decision, why = classify(facts)
        shown = " ".join(f"{k}={'?' if v is None else 'yes' if v else 'no'}"
                         for k, v in facts.items())
        print(f"{name}: {shown}")
        print(f"  -> {decision} ({why})")


if __name__ == "__main__":
    main()
