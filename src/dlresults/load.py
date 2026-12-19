"""Loading and validating the data directory (SPEC §2)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import bibtex
from .claims import ClaimError, parse_claim
from .model import Bound, Parameter, Problem, Result, Source
from .orders import ComplexityOrder, Element, Order, OrderError

CLASS_ORDER = "complexity_class"
DIRECTIONS = ("monotone", "antitone", "none")


class DataError(ValueError):
    def __init__(self, errors: list[str]):
        super().__init__("\n".join(errors))
        self.errors = errors


@dataclass
class Database:
    orders: dict[str, Order]  # all orders, including the complexity classes
    classes: ComplexityOrder
    problems: list[Problem]
    references: dict[str, bibtex.BibEntry] = field(default_factory=dict)

    @property
    def kinds(self) -> dict[str, Order]:
        return {k: v for k, v in self.orders.items() if k != CLASS_ORDER}


def _read_yaml(path: Path):
    try:
        with path.open(encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except yaml.YAMLError as e:
        raise DataError([f"{path}: invalid YAML: {e}"]) from None


def _source(raw, where: str) -> Source | None:
    if raw is None:
        return None
    if isinstance(raw, str):
        return Source(text=raw)
    if not isinstance(raw, dict) or not (raw.get("ref") or raw.get("text")):
        raise ValueError(f"{where}: source must be {{ref: key, where: ...}} or {{text: ...}}")
    extra = set(raw) - {"ref", "where", "text"}
    if extra:
        raise ValueError(f"{where}: unknown source fields {sorted(extra)}")
    return Source(ref=raw.get("ref"), where=_str(raw.get("where")), text=_str(raw.get("text")))


def _str(x):
    return None if x is None else str(x)


def _load_order(path: Path) -> Order:
    raw = _read_yaml(path)
    oid = path.stem
    try:
        elements = []
        for i, e in enumerate(raw.get("elements") or []):
            if isinstance(e, (str, int, float)):
                e = {"id": e}
            if "id" not in e:
                raise ValueError(f"element #{i + 1} has no id")
            elements.append(Element(
                id=str(e["id"]), label=_str(e.get("label")), description=_str(e.get("description")),
                aliases=[str(a) for a in e.get("aliases") or []],
                source=_source(e.get("source"), f"element {e['id']}")))
        inclusions = []
        for chain in raw.get("inclusions") or []:
            if not isinstance(chain, list) or len(chain) < 2:
                raise ValueError(f"inclusion {chain!r} must be a list of at least two elements")
            inclusions += list(zip(map(str, chain), map(str, chain[1:])))
        name = raw.get("name") or oid.replace("_", " ").title()
        desc = _str(raw.get("description"))
        if oid == CLASS_ORDER:
            seps = []
            for s in raw.get("separations") or []:
                if not isinstance(s, list) or len(s) != 2:
                    raise ValueError(f"separation {s!r} must be a pair [A, B]")
                seps.append((str(s[0]), str(s[1])))
            return ComplexityOrder(oid, name, elements, inclusions, desc, seps)
        if raw.get("separations"):
            raise ValueError("'separations' are only allowed for complexity classes")
        return Order(oid, name, elements, inclusions, desc)
    except (ValueError, OrderError) as e:
        raise DataError([f"{path}: {e}"]) from None


def _load_problem(path: Path, db: Database, errors: list[str]) -> Problem | None:
    raw = _read_yaml(path)
    where = str(path)
    pid = raw.get("id")
    if pid != path.stem:
        errors.append(f"{where}: id '{pid}' must equal the file name '{path.stem}'")
        return None
    for key in ("name", "parameters"):
        if not raw.get(key):
            errors.append(f"{where}: missing '{key}'")
            return None
    known = {"id", "name", "description", "tags", "parameters", "results"}
    if set(raw) - known:
        errors.append(f"{where}: unknown fields {sorted(set(raw) - known)}")

    params: list[Parameter] = []
    for i, p in enumerate(raw["parameters"]):
        pw = f"{where}: parameter #{i + 1}"
        name, kind, direction = p.get("name"), p.get("kind"), p.get("direction", "none")
        if not name:
            errors.append(f"{pw}: missing name")
            continue
        if kind not in db.kinds:
            errors.append(f"{pw} ({name}): unknown kind '{kind}' (known: {', '.join(db.kinds)})")
            continue
        if direction not in DIRECTIONS:
            errors.append(f"{pw} ({name}): direction must be one of {', '.join(DIRECTIONS)}")
            continue
        order = db.kinds[kind]
        try:
            values = [order.resolve(v) for v in p["values"]] if p.get("values") else None
        except OrderError as e:
            errors.append(f"{pw} ({name}): {e}")
            continue
        params.append(Parameter(str(name), order, direction, order.linear_extension(values)))
    if len(params) != len(raw["parameters"]):
        return None
    names = [p.name for p in params]
    if len(set(names)) != len(names):
        errors.append(f"{where}: duplicate parameter names")
        return None

    problem = Problem(id=pid, name=str(raw["name"]), description=str(raw.get("description") or ""),
                      parameters=params, tags=[str(t) for t in raw.get("tags") or []], file=where)
    for i, r in enumerate(raw.get("results") or []):
        rw = f"{where}: result #{i + 1}"
        try:
            given = r.get("params") or {}
            if set(given) != set(names):
                missing, extra = set(names) - set(given), set(given) - set(names)
                raise ValueError(f"params must be exactly {names}"
                                 + (f"; missing {sorted(missing)}" if missing else "")
                                 + (f"; unknown {sorted(extra)}" if extra else ""))
            values = tuple(p.kind.resolve(given[p.name]) for p in params)
            claim, parts = parse_claim(r.get("claim", ""), db.classes)
            source = _source(r.get("source"), "source")
            if source and source.ref and source.ref not in db.references:
                raise ValueError(f"unknown reference key '{source.ref}'")
            extra = set(r) - {"params", "claim", "source", "note"}
            if extra:
                raise ValueError(f"unknown fields {sorted(extra)}")
            result = Result(pid, i, values, claim, [], source, _str(r.get("note")))
            result.bounds = [Bound(k, c, result) for k, c in parts]
            problem.results.append(result)
        except (ValueError, OrderError, ClaimError, AttributeError) as e:
            errors.append(f"{rw}: {e}")
    return problem


def load(data_dir: str | Path) -> Database:
    data = Path(data_dir)
    errors: list[str] = []

    orders: dict[str, Order] = {}
    for path in sorted((data / "orders").glob("*.yaml")):
        try:
            orders[path.stem] = _load_order(path)
        except DataError as e:
            errors += e.errors
    if CLASS_ORDER not in orders and not errors:
        errors.append(f"{data / 'orders'}: missing {CLASS_ORDER}.yaml")

    references = {}
    bib = data / "references.bib"
    if bib.exists():
        try:
            references = bibtex.parse(bib.read_text(encoding="utf-8"))
        except bibtex.BibError as e:
            errors.append(f"{bib}: {e}")
    if errors:
        raise DataError(errors)

    db = Database(orders, orders[CLASS_ORDER], [], references)

    for order in orders.values():
        for el in order.elements.values():
            if el.source and el.source.ref and el.source.ref not in references:
                errors.append(f"{data / 'orders' / order.id}.yaml: element {el.id}: "
                              f"unknown reference key '{el.source.ref}'")

    for path in sorted((data / "problems").glob("*.yaml")):
        p = _load_problem(path, db, errors)
        if p:
            db.problems.append(p)
    if errors:
        raise DataError(errors)
    return db
