"""Command line interface: `dlresults build` and `dlresults check`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from .inference import Analysis, analyze
from .load import DataError, Database, load
from .render import Renderer


def _analyze_all(db: Database) -> dict[str, Analysis]:
    return {p.id: analyze(p, db.classes) for p in db.problems}


def _report(analyses: dict[str, Analysis], verbose: bool) -> tuple[int, int]:
    errors = warnings = 0
    for a in analyses.values():
        for i in a.issues:
            if i.severity == "error":
                errors += 1
            elif i.severity == "warning":
                warnings += 1
            elif not verbose:
                continue
            print(f"{i.severity.upper():8} {a.problem.file}: [{i.kind}] {i.message}"
                  + (f" (affects {len(i.tuples)} entries)" if i.kind in ("contradiction", "collapse") else ""))
    return errors, warnings


def _site_config(data: Path) -> dict:
    path = data / "site.yaml"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="dlresults", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="validate the data, run inference and write the static site")
    b.add_argument("--data", default="data", type=Path)
    b.add_argument("--out", default="site", type=Path)
    b.add_argument("-v", "--verbose", action="store_true", help="also print info-level notes")
    c = sub.add_parser("check", help="validate the data and report consistency issues")
    c.add_argument("--data", default="data", type=Path)
    c.add_argument("--strict", action="store_true", help="fail on warnings too")
    c.add_argument("-v", "--verbose", action="store_true", help="also print info-level notes")
    args = ap.parse_args(argv)

    try:
        db = load(args.data)
    except DataError as e:
        for msg in e.errors:
            print(f"ERROR    {msg}", file=sys.stderr)
        print(f"{len(e.errors)} validation error(s); nothing was built.", file=sys.stderr)
        return 2

    analyses = _analyze_all(db)
    errors, warnings = _report(analyses, args.verbose)
    n = sum(len(p.results) for p in db.problems)
    summary = (f"{len(db.problems)} problems, {n} original results; "
               f"{errors} contradiction(s), {warnings} warning(s).")

    if args.cmd == "check":
        print(summary)
        return 1 if errors or (args.strict and warnings) else 0

    pages = Renderer(db, analyses, _site_config(args.data)).build(args.out)
    print(summary)
    print(f"Wrote {len(pages)} pages to {args.out}/")
    return 0
