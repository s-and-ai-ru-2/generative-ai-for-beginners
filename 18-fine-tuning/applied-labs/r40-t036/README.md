# Applied lab R40-T036: trainable-parameter accounting

> **Simulation.** This lab uses a small hand-written manifest of parameter names and counts. It does not download, load or train a model, and it needs no GPU, cloud account or API key. It only reproduces the bookkeeping a fine-tuning tool does when you freeze layers.

## How this connects to the lesson

The lesson explains that fine-tuning can update only part of a model, for example by freezing the pretrained encoder and training a small task head. Before you start a job, you should know how many parameters will actually be trained, and whether your freeze configuration did what you meant. A misspelled layer name usually freezes **nothing** without any warning.

Where the simplification stops: real models have millions of tensors, and frameworks decide "trainable" per tensor (`requires_grad`), not per name. Techniques like LoRA add new parameters instead of only freezing old ones. This lab models only the prefix-based freeze rule.

## Contract

`count_parameters(manifest, freeze_prefixes)` returns `total`, `trainable`, `frozen` and `unmatched`.

- A prefix freezes a parameter if the name **equals** the prefix or starts with `prefix + "."`. So `encoder` freezes `encoder.layer0.weight`, but not `encoder2` or `enc`.
- `unmatched` lists freeze prefixes that matched no parameter. This is how a configuration typo is reported.
- Counts must be non-negative integers. Anything else raises `ValueError`.

## Refactoring focus

`count_parameters_baseline` is the first, all-inline version. `count_parameters` extracts one named responsibility, the freeze rule, into `matching_prefixes(name, freeze_prefixes)`, and keeps the same contract. The test `RefactorEquivalence` proves that both versions return identical results on 8 fixtures (normal, boundary and typo cases).

## Run it

Prerequisites: Python 3.8+ (standard library only).

```bash
python3 18-fine-tuning/applied-labs/r40-t036/example.py
```

Fixture: `manifest = {"encoder": 100, "head": 20}`, `freeze = ["encoder"]`

Expected output:

```text
manifest={'encoder': 100, 'head': 20} freeze=['encoder']
total=120 trainable=20 frozen=100 unmatched=[]
freeze=['encoder', 'decoder'] -> unmatched=['decoder'] (warning: 'decoder' froze nothing)
```

## Tests

```bash
python3 -m unittest discover -s 18-fine-tuning/applied-labs/r40-t036 -p "test_*.py"
```

There are 11 tests:
- **Normal:** the fixture gives `total=120`, `trainable=20`, and the unmatched `decoder` prefix is reported.
- **Boundary:** nothing frozen, everything frozen, an empty manifest, and whole-segment prefix matching.
- **Failure:** negative or non-integer counts are rejected, and a deliberately wrong expectation (`trainable=120`) is detected.
- **Refactor equivalence** and a **fresh-process** run of the CLI.
