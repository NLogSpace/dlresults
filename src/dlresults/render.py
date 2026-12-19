"""Static site generation (SPEC §5)."""

from __future__ import annotations

import html
import itertools
import re
import shutil
from html import escape
from importlib import resources
from pathlib import Path

import jinja2
from markupsafe import Markup

from .inference import Analysis, Cell, Support, fmt_tuple
from .load import CLASS_ORDER, Database
from .model import UNDECIDABLE, Problem, Result, Rule, Source
from .orders import DECIDABLE, TRIVIAL, Order

DEFAULT_SITE = {
    "title": "DL Complexity Results",
    "tagline": "Computational complexity of reasoning in description logics",
    "intro": "",
    "repository": None,
}


class Renderer:
    def __init__(self, db: Database, analyses: dict[str, Analysis], site: dict | None = None):
        self.db = db
        self.analyses = analyses
        self.site = {**DEFAULT_SITE, **(site or {})}
        self.env = jinja2.Environment(
            loader=jinja2.PackageLoader("dlresults", "templates"),
            autoescape=True, trim_blocks=True, lstrip_blocks=True,
            undefined=jinja2.StrictUndefined)
        self.env.globals.update(site=self.site, db=self.db, nav_orders=self.nav_orders())

    # -- helpers used by templates ----------------------------------------------

    def nav_orders(self) -> list[Order]:
        """Parameter kinds (most used first), then the complexity classes."""
        uses = {k: sum(any(q.kind is o for q in p.parameters) for p in self.db.problems)
                for k, o in self.db.kinds.items()}
        kinds = sorted(self.db.kinds.values(), key=lambda o: (-uses[o.id], o.name.lower()))
        return kinds + [self.db.classes]

    def source_html(self, source: Source | None, root: str) -> Markup:
        if source is None:
            return Markup('<span class="unsourced" title="No source given">unsourced</span>')
        if source.ref:
            entry = self.db.references[source.ref]
            s = Markup('<a class="cite" href="{}references.html#ref-{}" title="{}">{}</a>').format(
                root, source.ref, Markup(entry.html()).striptags(), entry.short)
            if source.where:
                s += Markup(", {}").format(source.where)
            return s
        return Markup('<span class="cite-text">{}</span>').format(source.text)

    def inclusion_html(self, param, x: str, y: str) -> Markup:
        order = param.kind
        a, b = (x, y) if order.leq(x, y) else (y, x)
        return Markup("{} ⊑ {}").format(Markup(order.html(a)), Markup(order.html(b)))

    def tuple_html(self, problem: Problem, t: tuple[str, ...]) -> Markup:
        return Markup("({})").format(Markup(", ").join(
            Markup("<var>{}</var> = {}").format(p.name, Markup(p.kind.html(v)))
            for p, v in zip(problem.parameters, t)))

    def result_link(self, res: Result, current: Problem, root: str) -> Markup:
        if res.problem_id == current.id:
            return Markup('<a href="#{}" data-close>{}</a>').format(res.id, res.id)
        return Markup('<a href="{}problems/{}.html#{}">{}</a>').format(
            root, res.problem_id, res.id, res.id)

    def problem_link(self, p: Problem, root: str) -> Markup:
        return Markup('<a href="{}problems/{}.html">{}</a>').format(root, p.id, p.name)

    def derivation_html(self, s: Support, current: Problem, root: str) -> Markup:
        """Human-readable derivation of a bound (SPEC §4.4, provenance)."""
        res, origin = s.result, s.steps[0]
        link = self.result_link(res, current, root)
        if s.exact:
            return Markup('<span class="tag tag-orig">original</span> {}: {}').format(link, res.claim)
        where = Markup("")
        if origin.problem.id != current.id:
            where = self.problem_link(origin.problem, root) + Markup(" ")
        out = Markup('<span class="tag">derived</span> from {}{} {}: {}').format(
            where, link, self.tuple_html(origin.problem, origin.tuple), res.claim)
        steps = []
        for st in s.steps[1:]:
            if st.kind == "move":
                diffs = [self.inclusion_html(q, a, b) for q, a, b
                         in zip(st.problem.parameters, st.frm, st.tuple) if a != b]
                steps.append(Markup("{} since {}").format(
                    self.tuple_html(st.problem, st.tuple), Markup(", ").join(diffs)))
            else:
                steps.append(Markup('{} {} by rule <a href="{}about.html#{}">{}</a>').format(
                    self.problem_link(st.problem, root), self.tuple_html(st.problem, st.tuple),
                    root, st.rule.id, st.rule.name))
        if steps:
            out += Markup('<ol class="d-steps">') + Markup("").join(
                Markup("<li>→ {}</li>").format(x) for x in steps) + Markup("</ol>")
        return out

    def related_rules(self, p: Problem) -> list[tuple[str, Rule]]:
        out = []
        for rule in self.db.rules:
            if rule.easier is p:
                out.append(("reduces to", rule))
            elif rule.harder is p:
                out.append(("reduced from", rule))
        return out

    def mapping_html(self, rule: Rule) -> Markup:
        """The parameter map, or empty if it maps each parameter to the one with the same name."""
        if all(k == "param" and rule.easier.parameters[v].name == hp.name
               for hp, (k, v) in zip(rule.harder.parameters, rule.mapping)):
            return Markup("")
        parts = []
        for hp, (k, v) in zip(rule.harder.parameters, rule.mapping):
            src = Markup("<var>{}</var>").format(rule.easier.parameters[v].name) if k == "param" \
                else Markup(hp.kind.html(v))
            parts.append(Markup("<var>{}</var> = {}").format(hp.name, src))
        return Markup(", ").join(parts)

    def cell_style(self, cell: Cell) -> str:
        c = cell.main_class
        if c is None or c == UNDECIDABLE:
            return ""
        return f"--h:{self.db.classes.hue(c)}"

    def class_hue(self, cls: str) -> int:
        return self.db.classes.hue(cls)

    # -- pages ------------------------------------------------------------------

    def write(self, out: Path, name: str, template: str, root: str, **ctx) -> None:
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        html = self.env.get_template(template).render(root=root, r=self, page=name, **ctx)
        path.write_text(html, encoding="utf-8")

    def build(self, out: str | Path) -> list[Path]:
        out = Path(out)
        if out.exists():
            shutil.rmtree(out)
        out.mkdir(parents=True)
        static = resources.files("dlresults") / "static"
        (out / "static").mkdir()
        for f in static.iterdir():
            if f.is_file():
                (out / "static" / f.name).write_bytes(f.read_bytes())

        self.write(out, "index.html", "index.html", "", groups=self.problem_groups())
        for p in self.db.problems:
            self.write(out, f"problems/{p.id}.html", "problem.html", "../",
                       problem=p, **self.problem_context(p))
        for o in self.nav_orders():
            self.write(out, f"orders/{o.id}.html", "order.html", "../", order=o,
                       svg=Markup(hasse_svg(o)), is_classes=(o.id == CLASS_ORDER),
                       usage=self.order_usage(o))
        self.write(out, "references.html", "references.html", "", refs=self.reference_list())
        self.write(out, "about.html", "about.html", "",
                   n_results=sum(len(p.results) for p in self.db.problems), rules=self.db.rules)
        (out / ".nojekyll").write_text("")
        return sorted(out.rglob("*.html"))

    def problem_groups(self) -> list[tuple[str, list[Problem]]]:
        groups: dict[str, list[Problem]] = {}
        for p in sorted(self.db.problems, key=lambda p: p.name.lower()):
            groups.setdefault(p.tags[0] if p.tags else "Other problems", []).append(p)
        return sorted(groups.items(), key=lambda kv: (kv[0] == "Other problems", kv[0].lower()))

    def order_usage(self, order: Order) -> list[Problem]:
        return [p for p in self.db.problems if any(q.kind is order for q in p.parameters)]

    def reference_list(self):
        citing: dict[str, list[Result]] = {k: [] for k in self.db.references}
        for p in self.db.problems:
            for r in p.results:
                if r.source and r.source.ref:
                    citing[r.source.ref].append(r)
        defining: dict[str, list[tuple[Order, str]]] = {k: [] for k in self.db.references}
        for o in self.db.orders.values():
            for el in o.elements.values():
                if el.source and el.source.ref:
                    defining[el.source.ref].append((o, el.id))
        entries = sorted(self.db.references.values(), key=lambda e: (e.short.lower(), e.key))
        problems = {p.id: p for p in self.db.problems}
        return [(e, [(problems[r.problem_id], r) for r in citing[e.key]], defining[e.key])
                for e in entries]

    def problem_context(self, p: Problem) -> dict:
        a = self.analyses[p.id]
        params = p.parameters
        tuples = list(itertools.product(*[q.values for q in params]))
        index = {t: i for i, t in enumerate(tuples)}
        cells = [a.cells[t] for t in tuples]

        extras = params[2:]
        extra_combos = list(itertools.product(*[q.values for q in extras])) or [()]
        orients = ["normal", "transposed"] if len(params) >= 2 else ["normal"]
        tables = []
        for combo in extra_combos:
            for orient in orients:
                if len(params) == 1:
                    rows, cols = params[0], None
                else:
                    rows, cols = (params[0], params[1]) if orient == "normal" else (params[1], params[0])
                grid = []
                for rv in rows.values:
                    line = []
                    for cv in (cols.values if cols else [None]):
                        if cols is None:
                            t = (rv,)
                        elif orient == "normal":
                            t = (rv, cv, *combo)
                        else:
                            t = (cv, rv, *combo)
                        line.append(index[t])
                    grid.append(line)
                row_empty = [all(cells[i].status == "open" for i in line) for line in grid]
                col_empty = [all(cells[line[j]].status == "open" for line in grid)
                             for j in range(len(grid[0]))] if grid else []
                tables.append(dict(extra="|".join(combo), orient=orient, rows=rows, cols=cols,
                                   grid=grid, row_empty=row_empty, col_empty=col_empty,
                                   default=(combo == extra_combos[0] and orient == "normal")))

        used = {c.main_class for c in cells if c.main_class and c.main_class != UNDECIDABLE}
        legend = [c for c in self.db.classes.linear_extension() if c in used]
        issues = [i for i in a.issues if i.kind in ("contradiction", "collapse")]
        notes = [i for i in a.issues if i.kind not in ("contradiction", "collapse")]
        return dict(analysis=a, tuples=tuples, related=self.related_rules(p), cells=cells, tables=tables, extras=extras,
                    legend=legend, has_undecidable=any(c.status == "undecidable" for c in cells),
                    issues=issues, notes=notes, fmt_tuple=lambda t: fmt_tuple(p, t))


# -- Hasse diagrams ------------------------------------------------------------------

def label_width(label: str) -> float:
    """Rough rendered width (px) of a display label: HTML, possibly with $...$ math."""
    text = re.sub(r"<[^>]+>", "", label)
    width = 0.0
    for i, part in enumerate(text.split("$")):
        if i % 2 == 0:
            width += len(html.unescape(part)) * 7.6
            continue
        # inside math: \text{} is normal width; drop other commands and braces;
        # scripts are small, calligraphic letters wide
        texts = re.findall(r"\\text\{([^}]*)\}", part)
        width += sum(len(t) for t in texts) * 7.6
        core = re.sub(r"\\text\{[^}]*\}|\\[a-zA-Z]+|[{}]", "", part)
        small = sum(len(t) for t in re.findall(r"[_^]([^_^]*)", core))
        big = len(core) - core.count("_") - core.count("^") - small
        width += big * 10.5 + small * 6.5
    return width


def hasse_svg(order: Order) -> str:
    heights = order.heights()
    layers: dict[int, list[str]] = {}
    for x in order.elements:  # declaration order as the initial order within a layer
        layers.setdefault(heights[x], []).append(x)
    covers = order.covers()
    below = {x: [a for a, b in covers if b == x] for x in order.elements}
    above = {x: [b for a, b in covers if a == x] for x in order.elements}

    # barycentre heuristic to reduce crossings
    def pos():
        return {x: i - (len(layer) - 1) / 2 for layer in layers.values() for i, x in enumerate(layer)}
    levels = sorted(layers)
    for _ in range(4):
        for sweep, nbrs in ((levels[1:], below), (levels[-2::-1], above)):
            for lvl in sweep:
                p = pos()
                layers[lvl].sort(key=lambda x: (sum(p[n] for n in nbrs[x]) / len(nbrs[x]))
                                 if nbrs[x] else p[x])

    pad, node_h, gap_x, gap_y = 22, 30, 18, 46
    node_w = max(label_width(order.html(x)) for x in order.elements) + pad
    widest = max(len(layer) for layer in layers.values())
    width = widest * node_w + (widest - 1) * gap_x + 20
    top = max(levels)
    height = (top + 1) * node_h + top * gap_y + 20
    coords = {}
    for lvl, layer in layers.items():
        lw = len(layer) * node_w + (len(layer) - 1) * gap_x
        x0 = (width - lw) / 2
        y = 10 + (top - lvl) * (node_h + gap_y)
        for i, x in enumerate(layer):
            coords[x] = (x0 + i * (node_w + gap_x), y)

    out = [f'<svg class="hasse" viewBox="0 0 {width:.0f} {height:.0f}" width="{width:.0f}" '
           f'role="img" aria-label="Hasse diagram of {escape(order.name)}">']
    for a, b in covers:
        (xa, ya), (xb, yb) = coords[a], coords[b]
        out.append(f'<line x1="{xa + node_w / 2:.1f}" y1="{ya:.1f}" '
                   f'x2="{xb + node_w / 2:.1f}" y2="{yb + node_h:.1f}"/>')
    for x, (cx, cy) in coords.items():
        special = " special" if order.id == CLASS_ORDER and x in (TRIVIAL, DECIDABLE) else ""
        style = ""
        if order.id == CLASS_ORDER and not special:
            style = f' style="--h:{order.hue(x)}"'
        out.append(f'<g class="node{special}"{style}>'
                   f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{node_w:.1f}" height="{node_h}" rx="6"/>'
                   f'<foreignObject x="{cx:.1f}" y="{cy:.1f}" width="{node_w:.1f}" height="{node_h}">'
                   f'<a xmlns="http://www.w3.org/1999/xhtml" class="hasse-label" href="#el-{escape(x)}" '
                   f'title="{escape(x)}">{order.html(x)}</a></foreignObject></g>')
    out.append("</svg>")
    return "".join(out)
