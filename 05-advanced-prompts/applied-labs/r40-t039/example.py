"""R40-T039 - Evaluating three ways to fill a prompt template.

Local, offline experiment: it only builds prompt *text*. No model or API is
called, so the results say nothing about model accuracy. They only measure
whether each renderer follows the template contract below. Rendering a
template correctly does NOT protect against prompt injection; the model still
reads the user's text.

Contract (what "correct" means)
-------------------------------
* every declared field ({name}, {topic}) must be supplied, else an error
* a value for an undeclared field is an error, not silently ignored
* braces inside user data stay literal (never expanded as placeholders)

Configurations compared
-----------------------
A naive_replace : str.replace for each value, in dict order, no checks
B format_map    : str.format_map, no extra checks
C validated     : declare fields, reject missing/unknown/non-str, then a
                  single format_map pass

Metric: number of fixture cases (out of 5) whose outcome matches the
contract, plus how many inputs each configuration rejects and how many it
gets wrong *silently* (returns text instead of the required error, or
returns different text).

Run:  python3 example.py
"""
import string

TEMPLATE = "You are a tutor. Explain {topic} to {name} in two sentences."

# (label, values, expected) - expected is the exact text or "ERROR"
CASES = [
    ("normal", {"name": "Asha", "topic": "recursion"},
     "You are a tutor. Explain recursion to Asha in two sentences."),
    ("missing topic", {"name": "Asha"}, "ERROR"),
    ("unknown key", {"name": "Asha", "topic": "loops", "role": "admin"}, "ERROR"),
    ("braces naming a field", {"topic": "the {name} placeholder", "name": "Asha"},
     "You are a tutor. Explain the {name} placeholder to Asha in two sentences."),
    ("braces naming no field", {"name": "{secret}", "topic": "sets"},
     "You are a tutor. Explain sets to {secret} in two sentences."),
]


class TemplateError(ValueError):
    pass


def declared_fields(template):
    fields = []
    try:
        parsed = list(string.Formatter().parse(template))
    except ValueError as exc:
        raise TemplateError(f"malformed template: {exc}") from None
    for _literal, field, spec, conversion in parsed:
        if field is None:
            continue
        if not field.isidentifier() or spec or conversion:
            raise TemplateError(f"only plain {{name}} fields are allowed, got {{{field}}}")
        if field not in fields:
            fields.append(field)
    return fields


def naive_replace(template, values):
    text = template
    for key, value in values.items():
        text = text.replace("{" + key + "}", value)
    return text


def format_map(template, values):
    return template.format_map(values)


def validated(template, values):
    fields = declared_fields(template)
    missing = [f for f in fields if f not in values]
    if missing:
        raise TemplateError("missing field(s): " + ", ".join(missing))
    unknown = sorted(set(values) - set(fields))
    if unknown:
        raise TemplateError("unknown field(s): " + ", ".join(unknown))
    if not all(isinstance(v, str) for v in values.values()):
        raise TemplateError("all values must be strings")
    return template.format_map(values)


CONFIGURATIONS = [("A naive_replace", naive_replace),
                  ("B format_map", format_map),
                  ("C validated", validated)]


def outcome(renderer, values):
    try:
        return renderer(TEMPLATE, values)
    except (KeyError, ValueError):
        return "ERROR"


def evaluate(renderer):
    correct = rejected = silent_wrong = 0
    for _label, values, expected in CASES:
        got = outcome(renderer, values)
        rejected += got == "ERROR"
        if got == expected:
            correct += 1
        elif got != "ERROR":
            silent_wrong += 1
    return {"correct": correct, "rejected": rejected, "silent_wrong": silent_wrong}


def main():
    print(f"template: {TEMPLATE}")
    print("case                     | A naive_replace | B format_map | C validated")
    for label, values, expected in CASES:
        marks = ["ok" if outcome(r, values) == expected else "WRONG"
                 for _name, r in CONFIGURATIONS]
        print(f"{label:<24} | {marks[0]:<15} | {marks[1]:<12} | {marks[2]}")
    for name, renderer in CONFIGURATIONS:
        r = evaluate(renderer)
        print(f"{name}: correct={r['correct']}/{len(CASES)} "
              f"rejected={r['rejected']} silent_wrong={r['silent_wrong']}")


if __name__ == "__main__":
    main()
