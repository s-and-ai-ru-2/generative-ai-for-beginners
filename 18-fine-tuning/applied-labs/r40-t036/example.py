"""R40-T036 - Trainable-parameter accounting with a prefix-based freeze rule.

SIMULATION: this lab works on a small, hand-written *manifest* that maps
parameter names to parameter counts. It does not load, download or train a
real model. It only shows the bookkeeping that fine-tuning tools do when you
freeze layers ("how many parameters will actually be updated?").

Contract
--------
count_parameters(manifest, freeze_prefixes) -> dict with keys
    total       : sum of all parameter counts
    trainable   : parameters NOT matched by any freeze prefix
    frozen      : parameters matched by at least one freeze prefix
    unmatched   : freeze prefixes that matched no parameter (likely a typo
                  or configuration mistake), in the order given

A prefix matches a parameter name if the name equals the prefix or starts
with ``prefix + "."``. So "encoder" freezes "encoder" and
"encoder.layer0.weight", but not "encoder2" or "enc".

Counts must be non-negative integers; anything else raises ValueError.

Run:  python3 example.py
"""

FIXTURE_MANIFEST = {"encoder": 100, "head": 20}
FIXTURE_FREEZE = ["encoder"]


def _validate(manifest):
    for name, count in manifest.items():
        if not isinstance(name, str) or not name:
            raise ValueError(f"parameter name must be a non-empty string: {name!r}")
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError(f"parameter count for {name!r} must be a non-negative int: {count!r}")


# --- Baseline: everything inline ---------------------------------------------

def count_parameters_baseline(manifest, freeze_prefixes):
    """Straightforward first version: all logic in one loop."""
    _validate(manifest)
    total = trainable = frozen = 0
    used = set()
    for name, count in manifest.items():
        total += count
        hit = False
        for prefix in freeze_prefixes:
            if name == prefix or name.startswith(prefix + "."):
                used.add(prefix)
                hit = True
        if hit:
            frozen += count
        else:
            trainable += count
    unmatched = [p for p in freeze_prefixes if p not in used]
    return {"total": total, "trainable": trainable, "frozen": frozen,
            "unmatched": unmatched}


# --- Refactored: the freeze rule is one named responsibility -----------------

def matching_prefixes(name, freeze_prefixes):
    """Return the freeze prefixes that apply to one parameter name."""
    return [p for p in freeze_prefixes
            if name == p or name.startswith(p + ".")]


def count_parameters(manifest, freeze_prefixes):
    """Same contract as the baseline, with the freeze rule extracted."""
    _validate(manifest)
    total = trainable = 0
    used = set()
    for name, count in manifest.items():
        total += count
        hits = matching_prefixes(name, freeze_prefixes)
        used.update(hits)
        if not hits:
            trainable += count
    unmatched = [p for p in freeze_prefixes if p not in used]
    return {"total": total, "trainable": trainable,
            "frozen": total - trainable, "unmatched": unmatched}


def main():
    result = count_parameters(FIXTURE_MANIFEST, FIXTURE_FREEZE)
    print(f"manifest={FIXTURE_MANIFEST} freeze={FIXTURE_FREEZE}")
    print(f"total={result['total']} trainable={result['trainable']} "
          f"frozen={result['frozen']} unmatched={result['unmatched']}")

    typo = count_parameters(FIXTURE_MANIFEST, ["encoder", "decoder"])
    print(f"freeze=['encoder', 'decoder'] -> unmatched={typo['unmatched']} "
          f"(warning: 'decoder' froze nothing)")


if __name__ == "__main__":
    main()
