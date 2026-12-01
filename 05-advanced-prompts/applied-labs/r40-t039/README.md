# Applied lab R40-T039: evaluating three template renderers

> **Local, controlled experiment. No model involved.** All three configurations only build prompt **text** from the same five fixture cases. The score measures whether each renderer follows the template contract. It is **not** a measure of model accuracy or response quality.

## How this connects to the lesson

The lesson's *Good practices* section recommends: **use templates**, because templates have variables that you replace with real data. How you replace them matters. This lab compares three common ways to fill the same template and checks each against one contract:

- every declared field (`{name}`, `{topic}`) must be supplied, otherwise there is an error;
- a value for an undeclared field is an error, not silently ignored;
- braces inside user data stay literal and are never expanded.

Where the simplification stops: real prompt libraries add chat roles, escaping for specific model formats, and length limits. **A correct template does not prevent prompt injection.** The user's text is still sent to the model, which may follow instructions hidden in it.

## Configurations

| Config | How it fills the template | Checks |
|--------|---------------------------|--------|
| A `naive_replace` | `text.replace("{key}", value)` for each value, in dict order | none |
| B `format_map` | `template.format_map(values)` | only what Python raises on its own (a missing key → `KeyError`) |
| C `validated` | declares the fields, rejects missing/unknown/non-string values, then one `format_map` pass | full contract |

## Run it

Prerequisites: Python 3.8+ (standard library only).

```bash
python3 05-advanced-prompts/applied-labs/r40-t039/example.py
```

Template: `You are a tutor. Explain {topic} to {name} in two sentences.`

Expected output:

```text
template: You are a tutor. Explain {topic} to {name} in two sentences.
case                     | A naive_replace | B format_map | C validated
normal                   | ok              | ok           | ok
missing topic            | WRONG           | ok           | ok
unknown key              | WRONG           | WRONG        | ok
braces naming a field    | WRONG           | ok           | ok
braces naming no field   | ok              | ok           | ok
A naive_replace: correct=2/5 rejected=0 silent_wrong=3
B format_map: correct=4/5 rejected=1 silent_wrong=1
C validated: correct=5/5 rejected=2 silent_wrong=0
```

## Observations and trade-off

- **A `naive_replace` gets 2/5 cases right and fails three times silently.** A missing `topic` leaves a raw `{topic}` in the prompt. The unknown `role` is quietly dropped. Worst, because it replaces values one after another, the user's text `the {name} placeholder` becomes `the Asha placeholder`. User data was treated as template syntax, and the result depends on dict order.
- **B `format_map` gets 4/5 right.** One pass keeps user braces literal, and a missing key raises `KeyError`. But it silently ignores the extra `role` value, so a typo such as `topik` would go unnoticed.
- **C `validated` gets 5/5 right, with no silent errors.** The cost is strictness: it **rejects 2 of the 5 inputs**, so callers must pass exactly the declared fields. That is the trade-off. Each step up catches more mistakes before a prompt is sent, in exchange for refusing input that the looser renderers would accept.

These numbers come from five hand-made cases. They show how the renderers behave on this fixture, not how often such inputs occur in real applications.

## Tests

```bash
python3 -m unittest discover -s 05-advanced-prompts/applied-labs/r40-t039 -p "test_*.py"
```

The tests cover:
- the **contract** for `validated` (normal, missing, unknown, literal braces, non-string values and unsafe template fields);
- the **measured metric** for every configuration, plus the specific failure of each looser renderer;
- a **deliberately wrong result**;
- a **regression** check that the CLI output matches this README and the lesson README.
