"""Partially ordered sets of named elements (logics, query languages, classes, ...)."""

from __future__ import annotations

from dataclasses import dataclass, field
from html import escape

from .model import Source

TRIVIAL = "trivial"
DECIDABLE = "decidable"


class OrderError(ValueError):
    pass


@dataclass
class Element:
    id: str
    label: str | None = None  # display HTML; None means "use id"
    description: str | None = None
    aliases: list[str] = field(default_factory=list)
    source: Source | None = None
    # syntax rules as (heading, display HTML) pairs, e.g. ("Concepts", "$C ::= A \\mid ...$")
    syntax: list[tuple[str, str]] = field(default_factory=list)

    @property
    def html(self) -> str:
        return self.label if self.label is not None else escape(self.id)


class Order:
    """A finite poset given by elements and declared inclusions.

    `leq` holds the reflexive-transitive closure as a set of pairs.
    """

    def __init__(self, id: str, name: str, elements: list[Element],
                 inclusions: list[tuple[str, str]], description: str | None = None,
                 syntax_note: str | None = None):
        self.id = id
        self.name = name
        self.description = description
        self.syntax_note = syntax_note  # conventions for the elements' syntax rules
        self.elements: dict[str, Element] = {}
        self._names: dict[str, str] = {}
        for el in elements:
            self._add_element(el)
        self.declared: list[tuple[str, str]] = []
        for a, b in inclusions:
            self.declared.append((self.resolve(a), self.resolve(b)))
        self._compute_closure()

    # -- construction -------------------------------------------------------

    def _add_element(self, el: Element) -> None:
        for name in [el.id, *el.aliases]:
            if name in self._names:
                raise OrderError(f"{self.id}: duplicate element name or alias '{name}'")
            self._names[name] = el.id
        self.elements[el.id] = el

    def _compute_closure(self) -> None:
        ids = list(self.elements)
        up: dict[str, set[str]] = {x: {x} for x in ids}
        changed = True
        succ: dict[str, set[str]] = {x: set() for x in ids}
        for a, b in self.declared:
            succ[a].add(b)
        # simple fixpoint; orders are tiny
        while changed:
            changed = False
            for x in ids:
                new = set(up[x])
                for y in list(up[x]):
                    new |= succ[y]
                if new != up[x]:
                    up[x] = new
                    changed = True
        for x in ids:
            for y in up[x]:
                if y != x and x in up[y]:
                    raise OrderError(f"{self.id}: cycle in inclusions involving '{x}' and '{y}'")
        self._up = up
        self.leq_pairs = {(x, y) for x in ids for y in up[x]}

    # -- queries ------------------------------------------------------------

    def resolve(self, name: str) -> str:
        try:
            return self._names[str(name)]
        except KeyError:
            raise OrderError(f"{self.id}: unknown element '{name}'") from None

    def has(self, name: str) -> bool:
        return str(name) in self._names

    def leq(self, a: str, b: str) -> bool:
        return (a, b) in self.leq_pairs

    def lt(self, a: str, b: str) -> bool:
        return a != b and (a, b) in self.leq_pairs

    def html(self, id: str) -> str:
        return self.elements[id].html

    def minima(self, xs) -> list[str]:
        xs = list(dict.fromkeys(xs))
        return [x for x in xs if not any(self.lt(y, x) for y in xs)]

    def maxima(self, xs) -> list[str]:
        xs = list(dict.fromkeys(xs))
        return [x for x in xs if not any(self.lt(x, y) for y in xs)]

    def linear_extension(self, subset=None) -> list[str]:
        """Topological sort (smallest first), ties broken by declaration order."""
        decl = list(self.elements)
        items = decl if subset is None else [x for x in decl if x in set(subset)]
        remaining = list(items)
        result = []
        while remaining:
            for x in remaining:
                if not any(self.lt(y, x) for y in remaining):
                    result.append(x)
                    remaining.remove(x)
                    break
        return result

    def covers(self) -> list[tuple[str, str]]:
        """Covering pairs (a, b): a < b with nothing strictly between (Hasse edges)."""
        ids = list(self.elements)
        return [(a, b) for a in ids for b in ids if self.lt(a, b)
                and not any(self.lt(a, c) and self.lt(c, b) for c in ids)]

    def heights(self) -> dict[str, int]:
        """Length of the longest chain from a minimal element to each element."""
        h: dict[str, int] = {}
        for x in self.linear_extension():
            below = [h[y] for y in h if self.lt(y, x)]
            h[x] = 1 + max(below) if below else 0
        return h


class ComplexityOrder(Order):
    """The order of complexity classes, with reserved `trivial`/`decidable` and separations."""

    def __init__(self, id, name, elements, inclusions, description=None, separations=(),
                 tight_upper_bounds=()):
        ids = {e.id for e in elements}
        elements = list(elements)
        if TRIVIAL not in ids:
            elements.insert(0, Element(TRIVIAL, description="The problem has a constant answer."))
        if DECIDABLE not in ids:
            elements.append(Element(DECIDABLE, description="Some algorithm decides the problem."))
        inclusions = list(inclusions)
        for e in elements:
            if e.id not in (TRIVIAL, DECIDABLE):
                inclusions.append((TRIVIAL, e.id))
                inclusions.append((e.id, DECIDABLE))
        inclusions.append((TRIVIAL, DECIDABLE))
        super().__init__(id, name, elements, inclusions, description)
        self._heights = self.heights()
        self._rank = {c: i for i, c in enumerate(self.linear_extension())}
        self.separations = [(self.resolve(a), self.resolve(b)) for a, b in separations]
        for a, b in self.separations:
            if not self.lt(a, b):
                raise OrderError(f"{self.id}: separation {a} ⊊ {b} requires {a} ⊑ {b} to be declared")
        # classes for which a membership result alone counts as complete (no meaningful
        # lower bounds are proven for them, e.g. AC0)
        self.tight_upper_bounds = {self.resolve(c) for c in tight_upper_bounds}
        if self.tight_upper_bounds & {TRIVIAL, DECIDABLE}:
            raise OrderError(f"{self.id}: tight_upper_bounds cannot contain {TRIVIAL}/{DECIDABLE}")

    def sort(self, classes) -> list[str]:
        """Sort classes by the linear extension (easiest first)."""
        return sorted(classes, key=lambda c: self._rank.get(c, len(self._rank)))

    def known_not_leq(self, lower: str, upper: str) -> tuple[str, str] | None:
        """Return a separation (A, B) proving lower ⊄ upper, if one exists.

        lower ⊆ upper ⊆ A ⊊ B ⊆ lower would be a contradiction.
        """
        for a, b in self.separations:
            if self.leq(upper, a) and self.leq(b, lower):
                return (a, b)
        return None

    def hue(self, cls: str) -> int:
        """Colour hue for a class: green (easy) to red (hard) by height."""
        h = self._heights
        top = max((v for k, v in h.items() if k != DECIDABLE), default=1) or 1
        rank = min(h[cls], top)
        return round(140 - 140 * rank / top)
