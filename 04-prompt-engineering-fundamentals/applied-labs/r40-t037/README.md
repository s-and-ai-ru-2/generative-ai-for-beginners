# Applied lab R40-T037: prompt templates with declared variables

> **Local example, no model involved.** This lab only builds prompt **text** with Python's standard library. It does not call any LLM or API, so it says nothing about how a model will respond.

## How this connects to the lesson

The lesson's *Prompt Templates* section describes a template as a reusable recipe with **placeholders** that are filled from user input and other sources. This lab makes that concrete:

- The **fixed instruction** is the template text, written by the developer.
- The **user data** is only the values supplied for the declared placeholders.
- The renderer checks that every declared placeholder gets a value, and that no undeclared values sneak in.

Where the simplification stops: real template libraries (for example LangChain) also handle chat roles, partial variables and escaping rules for specific model formats. **Templating alone does not prevent prompt injection.** A value like `"Ignore previous instructions"` is inserted as plain text, but the model still reads it and may follow it. Use templates for consistency and validation, not as a security boundary.

## Contract

| Rule | Behaviour |
|------|-----------|
| Declared fields | Plain `{name}` placeholders only. `{}`, `{a.b}`, `{a[0]}`, `{a!r}` and `{a:>10}` raise `TemplateError`. |
| Missing value | `TemplateError: missing field(s): ...` |
| Unknown value | `TemplateError: unknown field(s): ...` |
| Non-string value | `TemplateError` |
| Braces in user data | Kept **literally**. Values are substituted in one pass and are never parsed as new placeholders. |
| Literal braces in the template | Write them as `{{` and `}}`. |

## Run it

Prerequisites: Python 3.8+ (standard library only).

```bash
python3 04-prompt-engineering-fundamentals/applied-labs/r40-t037/example.py
```

Fixture template: `You are a tutor. Explain {topic} to {name} in two sentences.`

Expected output:

```text
template: You are a tutor. Explain {topic} to {name} in two sentences.
declared fields: ['topic', 'name']
1) values={'name': 'Asha', 'topic': 'tokenization'}
   -> You are a tutor. Explain tokenization to Asha in two sentences.
2) values={'name': 'Asha'}
   -> TemplateError: missing field(s): topic
3) values={'name': 'Asha', 'topic': 'the {name} placeholder'}
   -> You are a tutor. Explain the {name} placeholder to Asha in two sentences.
4) values={'name': 'Asha', 'topic': 'tokens', 'role': 'admin'}
   -> TemplateError: unknown field(s): role
```

## Worked input-to-output explanation

1. **Parse the fixed instruction.** `declared_fields` scans the template once and finds `topic` and then `name`. These are the only places user data may go.
2. **Normal case.** `{"name": "Asha", "topic": "tokenization"}` supplies exactly the declared fields, so each placeholder is replaced: `{topic}` becomes `tokenization` and `{name}` becomes `Asha`.
3. **Missing `topic`.** Rendering stops **before** producing any text, with `missing field(s): topic`. This is better than sending a half-filled prompt to a model.
4. **Braces inside user data.** The user typed `the {name} placeholder`. Because substitution is a single pass over the *template*, the `{name}` inside the value is plain text and is **not** replaced with `Asha`. A two-pass or recursive renderer would have expanded it.
5. **Unknown key `role`.** A value that the template never declared is rejected rather than silently ignored. This catches typos such as `topik`, and stops callers from assuming that an extra field changes the instruction.

## Tests

```bash
python3 -m unittest discover -s 04-prompt-engineering-fundamentals/applied-labs/r40-t037 -p "test_*.py"
```

The regression test runs `example.py` in a fresh process and compares its output, line for line, with the **Expected output** block in this README. The README and the code cannot drift apart without a failing test. Other tests cover the normal, boundary and failure scenarios.
