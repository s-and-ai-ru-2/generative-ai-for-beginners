# R40-T034: Invoice flow state trace

Run the local fixture and tests with Python 3:

```bash
python3 10-building-low-code-ai-applications/applied-labs/r40-t034/example.py
python3 -m unittest discover -s 10-building-low-code-ai-applications/applied-labs/r40-t034 -p "test_*.py"
```

The example records intake, extraction, validation, and routing states for three local invoice fixtures. A complete amount below 500 routes to standard approval; the exact 500 boundary routes to manager approval; a missing invoice ID is held for correction. The final decision must equal the decision recorded in the last trace state.

The `local fixture` extraction step stands in for the AI Builder invoice extraction described in the lesson. The 500 threshold and routing policy are invented for this teaching example; they are not Power Platform defaults. It does not call AI Builder, Dataverse, or Power Automate.
