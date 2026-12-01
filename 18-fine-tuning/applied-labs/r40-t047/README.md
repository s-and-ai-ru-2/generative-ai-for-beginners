# Trainable-parameter accounting

This worked example connects the lesson's discussion of fine-tuning choices and its note that Foundry uses LoRA to a small parameter-budget calculation. It shows how a named-parameter manifest can be counted and how a literal name prefix can mark entries as frozen.

## Run it

Prerequisite: Python 3.9 or later. The example uses only the Python standard library and local fixture data; it does not download a model, contact a provider, or require a GPU.

From the repository root, run:

```bash
python3 18-fine-tuning/applied-labs/r40-t047/example.py
```

The fixture is the local manifest `[("encoder.weight", 100), ("head.weight", 20)]` with freeze prefixes `encoder.` and `decoder.`. Each count is an illustrative number of parameters supplied by the fixture.

The `encoder.` prefix matches `encoder.weight`, so those 100 parameters are counted in the total but not as trainable. The `head.weight` entry does not match a freeze prefix and remains trainable. The `decoder.` prefix matches no manifest entry and is reported as unmatched.

Expected output:

```json
{
  "total_parameters": 120,
  "trainable_parameters": 20,
  "freeze_prefixes": [
    "encoder.",
    "decoder."
  ],
  "matched_freeze_prefixes": [
    "encoder."
  ],
  "unmatched_freeze_prefixes": [
    "decoder."
  ]
}
```

The totals come directly from the fixture: `100 + 20 = 120`; after freezing the encoder entry, `20` remain trainable. Matching uses Python's literal `str.startswith` rule.

## Scope and limitations

This is a bookkeeping simulation over integer counts. It does not load a model, inspect real tensor shapes, freeze framework parameters, implement LoRA, run an optimizer, or demonstrate training results. A prefix rule is only a simplified local selection rule; it does not reproduce any specific framework or cloud service configuration. The fixture values say nothing about real model sizes, hardware needs, service behavior, or trained-model performance.

Run the regression checks from the repository root:

```bash
python3 -m unittest discover -s 18-fine-tuning/applied-labs/r40-t047 -p "test_*.py"
```
