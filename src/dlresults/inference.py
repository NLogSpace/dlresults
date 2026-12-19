"""Inference: transfer of bounds, best results with provenance, consistency checks."""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Literal

from .claims import bound_text
from .model import UNDECIDABLE, Bound, Parameter, Problem, Result
from .orders import DECIDABLE, TRIVIAL, ComplexityOrder

Status = Literal["complete", "undecidable", "bounds", "open"]
Severity = Literal["error", "warning", "info"]


# -- transfer ------------------------------------------------------------------

def tuple_leq(params: list[Parameter], t: tuple[str, ...], s: tuple[str, ...]) -> bool:
    """t ≼ s: the problem at t is at most as hard as at s (SPEC §4.1)."""
    for p, ti, si in zip(params, t, s):
        if p.direction == "monotone":
            if not p.kind.leq(ti, si):
                return False
        elif p.direction == "antitone":
            if not p.kind.leq(si, ti):
                return False
        elif ti != si:
            return False
    return True


def transfers(params: list[Parameter], bound: Bound, t: tuple[str, ...]) -> bool:
    """Does `bound` (stated at its result's tuple) hold at tuple t?"""
    s = bound.result.params
    return tuple_leq(params, t, s) if bound.kind == "upper" else tuple_leq(params, s, t)


def at_least_as_good(classes: ComplexityOrder, kind: str, a: str, b: str) -> bool:
    """Is bound class a at least as informative as b (for bounds of the given kind)?"""
    if kind == "upper":
        return classes.leq(a, b)
    if a == UNDECIDABLE:
        return True
    if b == UNDECIDABLE:
        return False
    return classes.leq(b, a)


# -- results -------------------------------------------------------------------

@dataclass
class Support:
    """An original bound that justifies a best bound at some tuple."""
    bound: Bound
    exact: bool  # stated at exactly this tuple
    steps: list[tuple[Parameter, str, str]]  # (parameter, value here, value in the result)

    @property
    def result(self) -> Result:
        return self.bound.result


@dataclass
class BestBound:
    kind: str
    cls: str
    supports: list[Support]

    @property
    def text(self) -> str:
        return bound_text(self.kind, self.cls)

    @property
    def sourced(self) -> bool:
        return any(s.result.sourced for s in self.supports)


@dataclass
class Issue:
    severity: Severity
    kind: str  # contradiction | collapse | redundant | unsourced
    message: str
    problem_id: str
    results: tuple[Result, ...] = ()
    tuples: list[tuple[str, ...]] = field(default_factory=list)


@dataclass
class Cell:
    tuple: tuple[str, ...]
    uppers: list[BestBound]
    lowers: list[BestBound]
    status: Status
    issues: list[Issue] = field(default_factory=list)

    @property
    def has_original(self) -> bool:
        return any(s.exact for b in self.uppers + self.lowers for s in b.supports)

    @property
    def unsourced(self) -> bool:
        return any(not b.sourced for b in self.uppers + self.lowers)

    @property
    def main_class(self) -> str | None:
        """The class determining the cell colour."""
        if self.status == "undecidable":
            return UNDECIDABLE
        if self.status == "complete":
            return self.uppers[0].cls
        if self.lowers:
            return self.lowers[0].cls
        if self.uppers:
            return self.uppers[0].cls
        return None

    @property
    def summary(self) -> list[str]:
        """Display lines, e.g. ['coNP-complete'] or ['NP-hard', 'in PSpace']."""
        if self.status == "undecidable":
            return [UNDECIDABLE]
        if self.status == "complete":
            return [f"{self.uppers[0].cls}-complete"]
        return [b.text for b in self.lowers + self.uppers]


@dataclass
class Analysis:
    problem: Problem
    cells: dict[tuple[str, ...], Cell]
    issues: list[Issue]


def _support(params: list[Parameter], bound: Bound, t: tuple[str, ...]) -> Support:
    s = bound.result.params
    steps = [(p, ti, si) for p, ti, si in zip(params, t, s) if ti != si]
    return Support(bound, exact=(s == t), steps=steps)


def _sort_supports(supports: list[Support]) -> list[Support]:
    return sorted(supports, key=lambda s: (not s.exact, not s.result.sourced, s.result.index))


def best_for_tuple(problem: Problem, classes: ComplexityOrder, t: tuple[str, ...]) -> Cell:
    params = problem.parameters
    applicable = [b for r in problem.results for b in r.bounds if transfers(params, b, t)]
    ups = [b for b in applicable if b.kind == "upper"]
    lows = [b for b in applicable if b.kind == "lower"]

    best_up = classes.sort(classes.minima(b.cls for b in ups))
    if any(b.cls == UNDECIDABLE for b in lows):
        best_low = [UNDECIDABLE]
    else:
        best_low = classes.sort(classes.maxima(b.cls for b in lows))

    def make(kind, best, pool):
        return [BestBound(kind, c, _sort_supports([_support(params, b, t) for b in pool if b.cls == c]))
                for c in best]

    uppers, lowers = make("upper", best_up, ups), make("lower", best_low, lows)
    if best_low == [UNDECIDABLE]:
        status: Status = "undecidable"
    elif len(best_up) == 1 and best_up[0] in best_low and best_up[0] not in (TRIVIAL, DECIDABLE):
        status = "complete"
    elif uppers or lowers:
        status = "bounds"
    else:
        status = "open"
    return Cell(t, uppers, lowers, status)


def all_tuples(problem: Problem, displayed_only: bool = False):
    lists = [p.values if displayed_only else p.kind.linear_extension() for p in problem.parameters]
    return list(itertools.product(*lists))


def fmt_tuple(problem: Problem, t: tuple[str, ...]) -> str:
    return "(" + ", ".join(f"{p.name} = {v}" for p, v in zip(problem.parameters, t)) + ")"


def analyze(problem: Problem, classes: ComplexityOrder) -> Analysis:
    cells = {t: best_for_tuple(problem, classes, t) for t in all_tuples(problem)}
    issues: list[Issue] = []

    # contradictions and collapses (SPEC §4.4), grouped by the pair of original results
    groups: dict[tuple, Issue] = {}
    for t, cell in cells.items():
        for lo in cell.lowers:
            for up in cell.uppers:
                if lo.cls == UNDECIDABLE:
                    sev, kind, why = "error", "contradiction", "undecidable, but has an upper bound"
                elif classes.leq(lo.cls, up.cls):
                    continue
                elif sep := classes.known_not_leq(lo.cls, up.cls):
                    sev, kind = "error", "contradiction"
                    why = (f"{lo.text} and {up.text} contradict the known separation "
                           f"{sep[0]} ⊊ {sep[1]}")
                else:
                    sev, kind = "warning", "collapse"
                    why = f"{lo.text} and {up.text} would imply {lo.cls} ⊆ {up.cls}"
                for ls in lo.supports:
                    for us in up.supports:
                        key = (kind, ls.result.id, us.result.id, lo.cls, up.cls)
                        if key not in groups:
                            groups[key] = Issue(sev, kind, why, problem.id, (ls.result, us.result))
                            issues.append(groups[key])
                        issue = groups[key]
                        if t not in issue.tuples:
                            issue.tuples.append(t)
                        if issue not in cell.issues:
                            cell.issues.append(issue)

    # redundancy (SPEC §4.5)
    params = problem.parameters
    for r in problem.results:
        implied: dict[str, list[Result]] = {}
        for b in r.bounds:
            for r2 in problem.results:
                if r2 is r:
                    continue
                for b2 in r2.bounds:
                    if (b2.kind == b.kind and transfers(params, b2, r.params)
                            and at_least_as_good(classes, b.kind, b2.cls, b.cls)):
                        implied.setdefault(b.kind, [])
                        if r2 not in implied[b.kind]:
                            implied[b.kind].append(r2)
        if implied and len(implied) == len(r.bounds):
            by = sorted({x.id for xs in implied.values() for x in xs})
            what = "implied by " + ", ".join(by)
            if len(r.bounds) == 2:
                what = (f"lower bound implied by {', '.join(x.id for x in implied['lower'])}; "
                        f"upper bound implied by {', '.join(x.id for x in implied['upper'])}")
            issues.append(Issue("info", "redundant",
                                f"{r.id} {fmt_tuple(problem, r.params)} {r.claim}: {what}",
                                problem.id, (r,), [r.params]))
        elif implied:
            for kind, xs in implied.items():
                issues.append(Issue("info", "redundant",
                                    f"{r.id} {fmt_tuple(problem, r.params)} {r.claim}: {kind} bound "
                                    f"implied by {', '.join(x.id for x in xs)}",
                                    problem.id, (r,), [r.params]))

    for r in problem.results:
        if not r.sourced:
            issues.append(Issue("warning", "unsourced",
                                f"{r.id} {fmt_tuple(problem, r.params)} {r.claim}: no source",
                                problem.id, (r,), [r.params]))

    order = {"error": 0, "warning": 1, "info": 2}
    issues.sort(key=lambda i: order[i.severity])
    return Analysis(problem, cells, issues)
