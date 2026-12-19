"""Parsing and displaying complexity claims ("in C", "C-hard", "C-complete", ...)."""

from __future__ import annotations

from .model import UNDECIDABLE, BoundKind
from .orders import DECIDABLE, TRIVIAL, ComplexityOrder, OrderError


class ClaimError(ValueError):
    pass


def parse_claim(text: str, classes: ComplexityOrder) -> tuple[str, list[tuple[BoundKind, str]]]:
    """Parse a claim into (normalised text, [(kind, class id), ...])."""
    t = " ".join(str(text).split())

    def cls(name: str) -> str:
        if name == UNDECIDABLE:
            raise ClaimError(f"'{t}': 'undecidable' is a claim of its own, not a class")
        try:
            return classes.resolve(name)
        except OrderError:
            raise ClaimError(f"'{t}': unknown complexity class '{name}'") from None

    if t == UNDECIDABLE:
        return t, [("lower", UNDECIDABLE)]
    if t in (TRIVIAL, DECIDABLE):
        return t, [("upper", t)]
    if t.startswith("in "):
        c = cls(t[3:].strip())
        return (c if c in (TRIVIAL, DECIDABLE) else f"in {c}"), [("upper", c)]
    for suffix, kinds in (("-hard", ("lower",)), ("-complete", ("lower", "upper"))):
        if t.endswith(suffix):
            c = cls(t[: -len(suffix)].strip())
            if c in (TRIVIAL, DECIDABLE):
                raise ClaimError(f"'{t}': '{c}' can only be an upper bound")
            return f"{c}{suffix}", [(k, c) for k in kinds]
    raise ClaimError(f"'{t}': expected 'in C', 'C-hard', 'C-complete', 'trivial', "
                     "'decidable' or 'undecidable'")


def bound_text(kind: BoundKind, cls: str) -> str:
    if cls in (TRIVIAL, DECIDABLE, UNDECIDABLE):
        return cls
    return f"in {cls}" if kind == "upper" else f"{cls}-hard"
