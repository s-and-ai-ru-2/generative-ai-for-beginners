"""R40-T037 - Prompt templates with declared variables and literal user data.

Local, offline example: it only builds prompt *text*. No model or API is
called. Rendering a template safely does NOT make a prompt safe from prompt
injection: the model still reads whatever the user typed (see the README).

Contract
--------
declared_fields(template) -> list of field names, in first-seen order.
    Only plain names such as {topic} are allowed. Positional ``{}``, attribute
    or index access (``{a.b}``, ``{a[0]}``), conversions (``{a!r}``) and
    format specs (``{a:>10}``) raise TemplateError.

render(template, values) -> str
    * every declared field must be supplied           -> otherwise TemplateError
    * no value may be supplied that is not declared   -> otherwise TemplateError
    * every value must be a str                       -> otherwise TemplateError
    * values are substituted in ONE pass, so braces inside user data stay
      literal and are never treated as new placeholders.
    * literal braces in the fixed template text are written as {{ and }}.

Run:  python3 example.py
"""
import string

TEMPLATE = "You are a tutor. Explain {topic} to {name} in two sentences."

SCENARIOS = [
    {"name": "Asha", "topic": "tokenization"},                  # normal
    {"name": "Asha"},                                           # missing topic
    {"name": "Asha", "topic": "the {name} placeholder"},        # braces in user data
    {"name": "Asha", "topic": "tokens", "role": "admin"},       # unknown key
]


class TemplateError(ValueError):
    """Raised when a template or its values break the contract."""


def declared_fields(template):
    fields = []
    try:
        parsed = list(string.Formatter().parse(template))
    except ValueError as exc:  # e.g. a single unmatched "{"
        raise TemplateError(f"malformed template: {exc}") from None
    for _literal, field, spec, conversion in parsed:
        if field is None:
            continue
        if not field.isidentifier():
            raise TemplateError(f"field must be a plain name, got {{{field}}}")
        if spec or conversion:
            raise TemplateError(f"format specs/conversions are not allowed in {{{field}}}")
        if field not in fields:
            fields.append(field)
    return fields


def render(template, values):
    fields = declared_fields(template)
    missing = [f for f in fields if f not in values]
    if missing:
        raise TemplateError("missing field(s): " + ", ".join(missing))
    unknown = sorted(set(values) - set(fields))
    if unknown:
        raise TemplateError("unknown field(s): " + ", ".join(unknown))
    for key, value in values.items():
        if not isinstance(value, str):
            raise TemplateError(f"value for {key!r} must be a string")
    # Single pass: the *template* is parsed, the *values* are not.
    return template.format_map(values)


def main():
    print("template:", TEMPLATE)
    print("declared fields:", declared_fields(TEMPLATE))
    for number, values in enumerate(SCENARIOS, start=1):
        print(f"{number}) values={values}")
        try:
            print("   ->", render(TEMPLATE, values))
        except TemplateError as exc:
            print(f"   -> TemplateError: {exc}")


if __name__ == "__main__":
    main()
