"""Count total and trainable sizes in a local named-parameter manifest."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict, dataclass
import json


@dataclass(frozen=True)
class ParameterAccounting:
    """Summary of a manifest and the prefixes selected for freezing."""

    total_parameters: int
    trainable_parameters: int
    freeze_prefixes: tuple[str, ...]
    matched_freeze_prefixes: tuple[str, ...]
    unmatched_freeze_prefixes: tuple[str, ...]


EXAMPLE_MANIFEST = (
    ("encoder.weight", 100),
    ("head.weight", 20),
)
EXAMPLE_FREEZE_PREFIXES = ("encoder.", "decoder.")


def account_parameters(
    named_parameters: Iterable[tuple[str, int]],
    freeze_prefixes: Iterable[str],
) -> ParameterAccounting:
    """Count manifest entries, freezing names that start with a requested prefix.

    Counts are supplied by the caller; this function does not load tensors or a model.
    A freeze prefix is matched literally with ``str.startswith``.
    """
    if isinstance(named_parameters, (str, bytes)):
        raise TypeError("named_parameters must be an iterable of (name, count) pairs")
    try:
        parameter_items = iter(named_parameters)
    except TypeError as error:
        raise TypeError("named_parameters must be an iterable of (name, count) pairs") from error

    parameters: list[tuple[str, int]] = []
    seen_names: set[str] = set()
    for item in parameter_items:
        if not isinstance(item, (tuple, list)) or len(item) != 2:
            raise ValueError("each parameter entry must contain a name and a count")
        name, count = item
        if not isinstance(name, str) or not name.strip():
            raise ValueError("parameter names must be non-empty strings")
        if name in seen_names:
            raise ValueError(f"duplicate parameter name: {name}")
        if isinstance(count, bool) or not isinstance(count, int):
            raise TypeError(f"parameter count for {name!r} must be an integer")
        if count < 0:
            raise ValueError(f"parameter count for {name!r} must be non-negative")
        seen_names.add(name)
        parameters.append((name, count))

    if isinstance(freeze_prefixes, (str, bytes)):
        raise TypeError("freeze_prefixes must be an iterable of non-empty strings")
    try:
        prefixes = tuple(freeze_prefixes)
    except TypeError as error:
        raise TypeError("freeze_prefixes must be an iterable of non-empty strings") from error
    for prefix in prefixes:
        if not isinstance(prefix, str) or not prefix:
            raise ValueError("freeze prefixes must be non-empty strings")
    if len(set(prefixes)) != len(prefixes):
        raise ValueError("freeze prefixes must not contain duplicates")

    matched_prefixes = tuple(
        prefix
        for prefix in prefixes
        if any(name.startswith(prefix) for name, _ in parameters)
    )
    unmatched_prefixes = tuple(
        prefix for prefix in prefixes if prefix not in matched_prefixes
    )
    total = sum(count for _, count in parameters)
    trainable = sum(
        count
        for name, count in parameters
        if not any(name.startswith(prefix) for prefix in prefixes)
    )

    return ParameterAccounting(
        total_parameters=total,
        trainable_parameters=trainable,
        freeze_prefixes=prefixes,
        matched_freeze_prefixes=matched_prefixes,
        unmatched_freeze_prefixes=unmatched_prefixes,
    )


def main() -> None:
    """Print the worked fixture as JSON for an easy input-to-output check."""
    report = account_parameters(EXAMPLE_MANIFEST, EXAMPLE_FREEZE_PREFIXES)
    print(json.dumps(asdict(report), indent=2))


if __name__ == "__main__":
    main()
