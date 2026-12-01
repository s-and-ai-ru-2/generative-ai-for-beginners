# Applied lab R40-T040: worked decision example for "What are Open Source Models?"

> **Simulation with fictional models.** *Model Alpha*, *Beta*, *Gamma*, *Delta* and *Epsilon* are made-up examples with made-up facts. Nothing is downloaded or looked up, and no claim is made about any real model, its licence or its performance.

## How this connects to the lesson

The lesson says that a model matches the traditional definition of open source only if all of the following are public: the **training datasets**, the **full model weights**, the **evaluation code**, the **fine-tuning code** and the **training metrics**. Few models meet all of them, so the lesson calls the rest **"open models"**. This lab turns that definition into a checklist you can apply the same way every time.

Where the simplification stops: real decisions also depend on the **licence** (for example, whether commercial use or redistribution is allowed) and on how complete each artefact is. Being "partly public" is often a matter of degree. Here, each fact is simply `True` (public), `False` (not public) or `None` (unknown).

## Decision policy

1. Weights not public → **NOT AN OPEN MODEL**
2. Weights unknown → **NEEDS MORE INFORMATION**
3. Weights public and any other item not public → **OPEN MODEL**
4. Weights public and any other item unknown → **NEEDS MORE INFORMATION**
5. Weights public and every other item public → **OPEN SOURCE**

The rule is to decide as soon as the known facts settle the answer, and never to guess an unknown fact.

## Published decision table

| Scenario | Facts (training data / weights / eval code / fine-tuning code / metrics) | Expected decision | Rationale from the lesson |
|----------|------------------------------------------------------------------------|-------------------|---------------------------|
| Model Alpha | yes / yes / yes / yes / yes | OPEN SOURCE | Every item the lesson lists for the traditional definition is public. |
| Model Beta | no / yes / yes / yes / yes | OPEN MODEL | Weights and code are public, but the training data is not. Missing even one item means the model does not meet the definition, so the lesson calls it an "open model". |
| Model Gamma | yes / ? / yes / yes / yes | NEEDS MORE INFORMATION | Whether the weights are public is unknown. That fact decides between "open" and "not open", so the checker refuses to guess. |

## Run it

Prerequisites: Python 3.8+ (standard library only).

```bash
python3 16-open-source-models/applied-labs/r40-t040/example.py
```

Expected output:

```text
Model Alpha: training_data=yes weights=yes evaluation_code=yes fine_tuning_code=yes training_metrics=yes
  -> OPEN SOURCE (all five lesson criteria are public)
Model Beta: training_data=no weights=yes evaluation_code=yes fine_tuning_code=yes training_metrics=yes
  -> OPEN MODEL (weights public; not public: training_data)
Model Gamma: training_data=yes weights=? evaluation_code=yes fine_tuning_code=yes training_metrics=yes
  -> NEEDS MORE INFORMATION (unknown: weights)
```

`check_table()` compares the decision table above with `classify()`. The tests change one decision on purpose and confirm that the checker reports the mismatch. A human reviewer still needs to check that each **rationale** follows the lesson, because a program can only check the decision.

## Applied questions

**Q1. Predict the output.** *Model Delta* has public training data, weights and fine-tuning code. Its evaluation code is **not** public, and nobody knows about its training metrics. What does `classify` return?

> **Answer: OPEN MODEL.** The weights are public, and one item (evaluation code) is known to be missing, so the model already cannot meet the full definition. The unknown metrics cannot change that, so the policy decides now instead of asking for more information.
> *Check:* `test_q1_predict_delta`.

**Q2. Diagnose a failure.** A teammate loads facts from a spreadsheet and gets `ValueError: weights must be True, False or None, got 'no'`. What went wrong, and why is the error useful?

> **Answer:** The spreadsheet cell `"no"` was passed as a string. Any non-empty string such as `"no"` counts as true in Python. If the checker accepted it, a model **without** public weights would be treated as having them, and could even be labelled OPEN SOURCE. Convert `"yes"`/`"no"`/blank to `True`/`False`/`None` before calling `classify`.
> *Check:* `test_q2_string_no_is_rejected` (and the same facts with `False` give `NOT AN OPEN MODEL`).

**Q3. Choose a boundary policy.** *Model Epsilon*'s weights are **not** public, and the other four items are unknown. Should the answer be *NEEDS MORE INFORMATION* or *NOT AN OPEN MODEL*?

> **Answer: NOT AN OPEN MODEL.** Without public weights, the model fails the lesson's definition whatever the other four facts turn out to be. Asking for more information would only delay a decision that is already settled. Compare *Model Gamma*, where the **weights** are the unknown fact and the answer really could go either way.
> *Check:* `test_q3_boundary_epsilon`.

## Tests

```bash
python3 -m unittest discover -s 16-open-source-models/applied-labs/r40-t040 -p "test_*.py"
```
