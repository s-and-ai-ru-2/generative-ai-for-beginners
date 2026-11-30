# R40-T035: Image batch preprocessing adapter

Run the local fixture and tests with Python 3:

```bash
python3 09-building-image-applications/applied-labs/r40-t035/example.py
python3 -m unittest discover -s 09-building-image-applications/applied-labs/r40-t035 -p "test_*.py"
```

For `[[[0, 255], [128, 64]]]`, the example preserves shape `(1, 2, 2)`, maps `0` to `0.0`, and maps `255` to `1.0`. Negative and above-255 values are rejected. A callable adapter receives only the normalized local batch; the included adapter deterministically reports its shape and pixel count.

This is preprocessing validation and a local service test double. It does not establish a real image service's request format, acceptance rules, safety behavior, latency, or generated-image quality. Check the actual model/API contract before connecting a real service; this fixture does not make a service request.
