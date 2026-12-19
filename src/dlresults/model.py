"""Core data types: sources, problems, parameters, results and bounds."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from .orders import Order

Direction = Literal["monotone", "antitone", "none"]
BoundKind = Literal["upper", "lower"]
UNDECIDABLE = "undecidable"


@dataclass(frozen=True)
class Source:
    ref: str | None = None  # BibTeX key
    where: str | None = None  # e.g. "Thm. 3"
    text: str | None = None  # free-text citation


@dataclass
class Parameter:
    name: str
    kind: Order
    direction: Direction
    values: list[str]  # displayed values, sorted by linear extension


@dataclass(frozen=True)
class Bound:
    kind: BoundKind
    cls: str  # complexity class id, or UNDECIDABLE for the undecidable lower bound
    result: Result = field(compare=False, hash=False, repr=False)


@dataclass(eq=False)
class Result:
    problem_id: str
    index: int  # position in the problem's result list (0-based)
    params: tuple[str, ...]  # element ids, in parameter order
    claim: str  # normalised claim text
    bounds: list[Bound]
    source: Source | None = None
    note: str | None = None

    @property
    def id(self) -> str:
        return f"{self.problem_id}-r{self.index + 1}"

    @property
    def sourced(self) -> bool:
        return self.source is not None


@dataclass
class Problem:
    id: str
    name: str
    description: str
    parameters: list[Parameter]
    tags: list[str] = field(default_factory=list)
    results: list[Result] = field(default_factory=list)
    file: str = ""
