"""Inference: transfer of bounds within and between problems, best results with
provenance, consistency checks (SPEC §4)."""

from __future__ import annotations

import itertools
from collections import deque
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal

from .claims import bound_text
from .model import UNDECIDABLE, Bound, Parameter, Problem, Result, Rule
from .orders import DECIDABLE, TRIVIAL, ComplexityOrder

if TYPE_CHECKING:
    from .load import Database

Status = Literal["complete", "undecidable", "bounds", "open"]
Severity = Literal["error", "warning", "info"]


# -- transfer within a problem -----------------------------------------------------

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


def at_least_as_good(classes: ComplexityOrder, kind: str, a: str, b: str) -> bool:
    """Is bound class a at least as informative as b (for bounds of the given kind)?"""
    if kind == "upper":
        return classes.leq(a, b)
    if a == UNDECIDABLE:
        return True
    if b == UNDECIDABLE:
        return False
    return classes.leq(b, a)


def all_tuples(problem: Problem, displayed_only: bool = False) -> list[tuple[str, ...]]:
    lists = [p.values if displayed_only else p.kind.linear_extension() for p in problem.parameters]
    return list(itertools.product(*lists))


def fmt_tuple(problem: Problem, t: tuple[str, ...]) -> str:
    return "(" + ", ".join(f"{p.name} = {v}" for p, v in zip(problem.parameters, t)) + ")"


# -- derivations -------------------------------------------------------------------

@dataclass
class Step:
    """One step of a derivation. After the step, the bound holds for `problem` at `tuple`.

    kind "origin": the original result itself;
    kind "move":   parameter transfer within `problem`, from tuple `frm`;
    kind "rule":   application of `rule`, from tuple `frm` of the rule's other problem.
    """
    kind: Literal["origin", "move", "rule"]
    problem: Problem
    tuple: tuple[str, ...]
    frm: tuple[str, ...] | None = None
    rule: Rule | None = None


@dataclass
class Support:
    """An original bound together with a derivation of it at some tuple."""
    bound: Bound
    steps: tuple[Step, ...]

    @property
    def result(self) -> Result:
        return self.bound.result

    @property
    def exact(self) -> bool:
        return len(self.steps) == 1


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
    tight_upper: bool = False  # complete by a tight upper bound alone (e.g. "in AC0")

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
            if self.tight_upper:
                return [self.uppers[0].text]
            return [f"{self.uppers[0].cls}-complete"]
        return [b.text for b in self.lowers + self.uppers]


@dataclass
class Analysis:
    problem: Problem
    cells: dict[tuple[str, ...], Cell]
    issues: list[Issue]


# -- the fixpoint (SPEC §4.1, §4.2) --------------------------------------------------

Facts = dict[tuple[str, ...], dict[tuple[str, str], dict[str, Support]]]


class Engine:
    """Materialises, for each problem and tuple, all bounds with one derivation per
    original result."""

    def __init__(self, db: Database):
        self.db = db
        self.classes = db.classes
        self.tuples = {p.id: all_tuples(p) for p in db.problems}
        self.facts: dict[str, Facts] = {p.id: {t: {} for t in self.tuples[p.id]} for p in db.problems}
        self.rules_by_easier: dict[str, list[Rule]] = {}
        self.rules_by_harder: dict[str, list[Rule]] = {}
        self.preimage: dict[str, dict[tuple, list[tuple]]] = {}
        for r in db.rules:
            self.rules_by_easier.setdefault(r.easier.id, []).append(r)
            self.rules_by_harder.setdefault(r.harder.id, []).append(r)
            pre: dict[tuple, list[tuple]] = {}
            for u in self.tuples[r.easier.id]:
                pre.setdefault(r.map(u), []).append(u)
            self.preimage[r.id] = pre
        self._run()

    def _run(self) -> None:
        queue: deque = deque()
        for p in self.db.problems:
            for res in p.results:
                for b in res.bounds:
                    queue.append((p, res.params, b, (Step("origin", p, res.params),)))
        while queue:
            p, s, bound, deriv = queue.popleft()
            if not self._add(p, s, bound, deriv):
                continue  # already known at s, hence everywhere it transfers to from s
            self._apply_rules(p, s, bound, deriv, queue)
            for t in self.tuples[p.id]:
                if t == s:
                    continue
                ok = (tuple_leq(p.parameters, t, s) if bound.kind == "upper"
                      else tuple_leq(p.parameters, s, t))
                if ok:
                    d = deriv + (Step("move", p, t, frm=s),)
                    if self._add(p, t, bound, d):
                        self._apply_rules(p, t, bound, d, queue)

    def _add(self, p: Problem, t: tuple, bound: Bound, deriv: tuple[Step, ...]) -> bool:
        slot = self.facts[p.id][t].setdefault((bound.kind, bound.cls), {})
        rid = bound.result.id
        if rid in slot:
            return False
        slot[rid] = Support(bound, deriv)
        return True

    def _apply_rules(self, p: Problem, t: tuple, bound: Bound, deriv, queue: deque) -> None:
        if bound.kind == "upper":  # upper bounds go from `harder` to `easier`
            for rule in self.rules_by_harder.get(p.id, []):
                for u in self.preimage[rule.id].get(t, []):
                    queue.append((rule.easier, u, bound,
                                  deriv + (Step("rule", rule.easier, u, frm=t, rule=rule),)))
        else:  # lower bounds go from `easier` to `harder`
            for rule in self.rules_by_easier.get(p.id, []):
                u = rule.map(t)
                queue.append((rule.harder, u, bound,
                              deriv + (Step("rule", rule.harder, u, frm=t, rule=rule),)))

    # -- results -------------------------------------------------------------------

    def cell(self, p: Problem, t: tuple[str, ...]) -> Cell:
        facts = self.facts[p.id][t]
        classes = self.classes
        ups = [c for (k, c) in facts if k == "upper"]
        lows = [c for (k, c) in facts if k == "lower"]
        best_up = classes.sort(classes.minima(ups))
        best_low = [UNDECIDABLE] if UNDECIDABLE in lows else classes.sort(classes.maxima(lows))

        def make(kind, best):
            return [BestBound(kind, c, _sort_supports(p, facts[(kind, c)].values())) for c in best]

        uppers, lowers = make("upper", best_up), make("lower", best_low)
        if best_low == [UNDECIDABLE]:
            status: Status = "undecidable"
        elif len(best_up) == 1 and best_up[0] not in (TRIVIAL, DECIDABLE) and (
                best_up[0] in best_low or best_up[0] in classes.tight_upper_bounds):
            status = "complete"
        elif uppers or lowers:
            status = "bounds"
        else:
            status = "open"
        tight = status == "complete" and best_up[0] not in best_low
        return Cell(t, uppers, lowers, status, tight_upper=tight)

    def analyze(self, problem: Problem) -> Analysis:
        classes = self.classes
        cells = {t: self.cell(problem, t) for t in self.tuples[problem.id]}
        issues: list[Issue] = []

        # contradictions and collapses (SPEC §4.5), grouped by the pair of original results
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

        # redundancy (SPEC §4.6)
        for r in problem.results:
            facts = self.facts[problem.id][r.params]
            implied: dict[str, list[Result]] = {}
            for b in r.bounds:
                for (kind, c), slot in facts.items():
                    if kind != b.kind or not at_least_as_good(classes, kind, c, b.cls):
                        continue
                    for rid, sup in slot.items():
                        if rid != r.id and sup.result not in implied.get(kind, []):
                            implied.setdefault(kind, []).append(sup.result)
            if not implied:
                continue
            ids = {k: ", ".join(x.id for x in xs) for k, xs in implied.items()}
            head = f"{r.id} {fmt_tuple(problem, r.params)} {r.claim}:"
            if len(implied) == len(r.bounds) == 1:
                msg = f"{head} implied by {next(iter(ids.values()))}"
            elif len(implied) == len(r.bounds):
                msg = f"{head} lower bound implied by {ids['lower']}; upper bound implied by {ids['upper']}"
            else:
                kind = next(iter(implied))
                msg = f"{head} {kind} bound implied by {ids[kind]}"
            issues.append(Issue("info", "redundant", msg, problem.id, (r,), [r.params]))

        for r in problem.results:
            if not r.sourced:
                issues.append(Issue("warning", "unsourced",
                                    f"{r.id} {fmt_tuple(problem, r.params)} {r.claim}: no source",
                                    problem.id, (r,), [r.params]))

        order = {"error": 0, "warning": 1, "info": 2}
        issues.sort(key=lambda i: order[i.severity])
        return Analysis(problem, cells, issues)


def _sort_supports(p: Problem, supports) -> list[Support]:
    return sorted(supports, key=lambda s: (not s.exact, len(s.steps), not s.result.sourced,
                                           s.result.problem_id != p.id, s.result.problem_id,
                                           s.result.index))


def analyze_all(db: Database) -> dict[str, Analysis]:
    engine = Engine(db)
    return {p.id: engine.analyze(p) for p in db.problems}
