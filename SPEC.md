# DL Complexity Results — Specification

## 1. Goal

A curated, citable collection of computational complexity results for reasoning
problems in description logics (DLs). Results are entered once, with a source.
The tool **infers** more results from inclusions between parameter values
(logics, query languages, …), from **reduction rules** between problems, and
from inclusions between complexity classes. The output is a
**static website**: choose a problem, see a table of the best known bounds for
every parameter combination, with sources and an explanation of how each entry
was derived.

Non-goals: a web backend, user accounts, editing in the browser, modelling
reduction types.

## 2. Data model

All data lives in human-editable YAML files under `data/`, plus BibTeX for
references:

```
data/
  orders/
    complexity_class.yaml     # the complexity classes (required, special)
    logic.yaml                # one file per parameter kind
    query_language.yaml
  problems/
    <problem-id>.yaml         # problem definition + its original results
  rules.yaml                  # reduction rules between problems (§2.5)
  references.bib
  site.yaml                   # optional: title, tagline, intro, repository URL
```

### 2.1 Orders (partially ordered sets)

Every file in `data/orders/` defines one **order**: a poset of named elements.
Its file name (without `.yaml`) is the order's id; for all orders except
`complexity_class` this id is also a **parameter kind** that problems can use.
Adding a new parameter kind means adding a file and needs no code change.

```yaml
name: Description logics          # display name (plural), used in navigation
description: Ontology languages, ordered by syntactic containment.
syntax_note: "$A$ ranges over concept names, ..."  # optional, conventions shown with syntax rules
elements:
  - id: EL
    label: '$\mathcal{EL}$'        # optional display HTML with LaTeX math, default: id
    description: "..."            # optional
    aliases: [el]                 # optional alternative ids for result files
    source: { ref: baader2005 }   # optional, reference defining the element
    syntax:                       # optional syntax rules, each a one-key 'heading: rule' pair
      - Concepts: '$C, D ::= \top \mid A \mid C \sqcap D \mid \exists r.C$'
      - Concept inclusions: '$C \sqsubseteq D$'
inclusions:                       # chains: each list a ⊑ b ⊑ c ...
  - [none, EL, ELI, ELHI]
  - [EL, Horn-ALC, ALC]
```

Display text (labels, descriptions, notes) may contain inline LaTeX between `$...$`,
typeset in the browser with KaTeX. Convention for DL names: calligraphic letters via
`\mathcal` (`$\mathcal{ALCI}$`); upright parts go in `\text{}` inside the same math, so the
whole name is set in one font (`$\text{Horn-}\mathcal{SHIQ}$`,
`$\text{DL-Lite}^\mathcal{H}_\mathit{horn}$`, `$\text{DL-Lite}_\mathcal{R}$`).

An element's `syntax` rules are shown in its popup on the order page, under the order's
`syntax_note`. Headings and rules are display text like labels.

The tool uses the reflexive–transitive closure of the declared inclusions.
Element declaration order is used to break ties when sorting (§5.3).

Validation (errors): duplicate ids or aliases, inclusions mentioning unknown
elements, cycles in the closure.

### 2.2 Complexity classes

`complexity_class.yaml` is an order as above, plus:

```yaml
separations:            # known strict inclusions A ⊊ B, used in §4.5
  - [P, ExpTime]
  - [PSpace, ExpSpace]
tight_upper_bounds:     # classes where membership alone counts as complete (§4.4)
  - AC0
```

`tight_upper_bounds` lists classes for which no meaningful lower bounds are
proven in the literature (typically AC0), so an upper bound in such a class is
already the final answer. It must not contain `trivial` or `decidable`.

Reserved ids, added automatically if not declared:

- `trivial`: bottom of the order; the problem has a constant answer. It can
  only be an upper bound.
- `decidable`: top of the order (every class ⊑ `decidable`). It can only be an
  upper bound.

`undecidable` is **not** a class but a separate lower-bound claim (§2.4). It
beats every lower bound and contradicts every upper bound.

### 2.3 Problems

```yaml
id: omq-answering                 # must equal the file name; used in URLs
name: Ontology-mediated query answering
description: >                    # HTML allowed; may refer to parameter names
  Given an <i>L</i>-ontology, a <i>Q</i>-query, an ABox and a tuple, ...
tags: [query answering]           # optional, for grouping on the index page
parameters:
  - name: L
    kind: logic                   # id of an order in data/orders/
    direction: monotone           # monotone | antitone | none
    values: [EL, ALC, ALCI]       # optional subset to display (default: all)
  - name: Q
    kind: query_language
    direction: monotone
results:
  - params: { L: ALC, Q: UCQ }
    claim: coNP-complete
    source: { ref: lutz2008, where: "Thm. 3" }
    note: "optional free text, e.g. conditions such as 'unary encoding'"
```

Parameter **direction** (§3): `monotone` (larger value ⇒ at least as hard),
`antitone` (larger value ⇒ at most as hard), `none` (no transfer).

### 2.4 Results

A result is a **claim** about one parameter tuple of one problem. Claim forms:

| claim            | meaning                                  |
|------------------|------------------------------------------|
| `in C`           | upper bound C                            |
| `C-hard`         | lower bound C                            |
| `C-complete`     | both `in C` and `C-hard`                 |
| `trivial`        | same as `in trivial`                     |
| `decidable`      | same as `in decidable`                   |
| `undecidable`    | the undecidable lower bound              |

`C` is a class id or alias. Invalid: `trivial-hard`, `decidable-hard`,
`*-complete` for `trivial`/`decidable`, `in undecidable`.

`params` must give exactly one value for each parameter; values may be any
element of the parameter's order (also outside the displayed `values`).

**Sources.** `source` is one of:
- `{ ref: <bibtex key>, where: <optional location, e.g. "Thm. 3"> }`
- `{ text: "free-text citation" }` for incomplete citations

`source` is optional. Results without one are **unsourced** and marked as such
on the website.

Results in the data files are **original** results. All others are **derived**.

### 2.5 Reduction rules between problems

Different ways of measuring complexity are **different problems**: e.g.
`omq-answering-data` (data complexity) and `omq-answering-combined` (combined
complexity). Which inputs are fixed is part of the problem definition, so this
scales to problems with more inputs and more ways of fixing them.

A **reduction rule** states that one problem reduces to another, with a map
between their parameter tuples:

```yaml
# data/rules.yaml
- name: Data complexity is at most combined complexity
  easier: omq-answering-data
  harder: omq-answering-combined
  params: { L: L, Q: Q }       # optional; for each parameter of `harder`:
                               #   the name of a parameter of `easier`, or
                               #   { value: <element> } for a constant
  description: "Fixing the ontology and the query is a special case."
  source: { ref: ... }         # optional, like for results
```

Meaning: for every tuple `t` of `easier`, `easier` at `t` reduces to `harder`
at `map(t)`. If `params` is omitted, every parameter of `harder` is mapped to the
parameter of `easier` with the same name. Each mapped pair must have the same
kind; every parameter of `harder` must be mapped. Parameters of `easier` that
aren't used are allowed. Two rules in opposite directions express equivalence.

Validation (errors): unknown problems or parameters, kind mismatches, unmapped
parameters, unknown constants, a rule from a problem to itself.

## 3. Meaning of the parameter directions

For a problem P and a parameter of kind K, with `a ⊑ b` in K and all other
parameters fixed:

- `monotone`: P with `a` reduces to P with `b` ("larger is at least as hard").
  Examples: the ontology language and the query language in OMQ answering.
- `antitone`: P with `b` reduces to P with `a`.
- `none`: no transfer; results stay on the exact value.

## 4. Inference

### 4.1 Transfer along parameters

For tuples `s, t` define `t ≼ s` ("t is at most as hard as s") iff for every
parameter i:
- monotone: `t_i ⊑ s_i`
- antitone: `s_i ⊑ t_i`
- none: `t_i = s_i`

Then:
- an upper bound at `s` holds at every `t ≼ s`;
- a lower bound (including `undecidable`) at `s` holds at every `t ≽ s`.

`⊑` is reflexive, so (ALC, UCQ) in coNP yields (EL, UCQ), (ALC, CQ) and
(EL, CQ) in coNP.

### 4.2 Transfer along reduction rules

For a rule "easier at `t` reduces to harder at `map(t)`":
- an upper bound of `harder` at `map(t)` is an upper bound of `easier` at `t`;
- a lower bound of `easier` at `t` is a lower bound of `harder` at `map(t)`.

Rule transfer and parameter transfer (§4.1) are combined to a fixpoint over all
problems, so results can travel along several rules and parameter steps. The
computation materialises, for each problem and tuple (over all elements of the
parameter orders, not only the displayed ones), the set of bounds that hold and,
for each bound, one derivation per original result that yields it (the first
one found, breadth-first, so short derivations are preferred). It terminates
because the sets only grow and are finite.

### 4.3 Transfer along complexity classes

- `in C` and `C ⊑ D` ⇒ `in D`.
- `C-hard` and `D ⊑ C` ⇒ `D-hard` (we assume the standard reductions).

These are used to pick the *best* bounds and are not stored.

### 4.4 Best known result per tuple

For each tuple collect all upper and lower bounds that transfer to it.

- **Best upper bounds** are the ⊑-minimal upper bound classes. Best bounds are listed
  in the order of a linear extension of the class order (§5.3).
- **Best lower bounds**: `undecidable` if present, otherwise the ⊑-maximal
  lower bound classes.
- **Status**:
  - `undecidable`: the undecidable lower bound is present;
  - `complete`: exactly one best upper bound C, and C is a best lower bound or
    C is listed in `tight_upper_bounds` (§2.2);
  - `bounds`: some bounds are known, but the tuple isn't complete;
  - `open`: no bounds.
- **Display**: "C-complete" ("in C" if complete only because C is a tight
  upper bound), "undecidable", "trivial", "decidable", otherwise
  all best lower bounds ("C-hard") followed by all best upper bounds
  ("in D"). Incomparable classes (e.g. NP-hard, coNP-hard) all appear.

**Provenance.** For each best bound we keep every original result giving
exactly that bound at the tuple, each with its derivation: the original result,
then a sequence of parameter steps (within a problem) and rule applications
(between problems). Results at the tuple itself come first, then shorter
derivations, sourced before unsourced. The website shows the derivation, e.g.
"from OMQ answering (combined) r3 (L = ALC, Q = AQ): ExpTime-complete [Schild
1991] → (L = EL, Q = AQ) since EL ⊑ ALC → OMQ answering (data) by rule 'Data
complexity is at most combined complexity'".

### 4.5 Consistency checking

For every tuple, every best lower bound L and every best upper bound U:

- `L = undecidable` → **contradiction** (error).
- `L ⊑ U` → fine.
- `U ⊑ A` and `B ⊑ L` for a known separation `A ⊊ B` → **contradiction**
  (error): it would mean L ⊆ U ⊆ A ⊊ B ⊆ L.
- otherwise → **collapse warning**: the data implies L ⊆ U, which is not known.

Issues are grouped by the pair of original results that cause them (possibly
from different problems), so one bad entry is reported once per problem. The website shows them on the affected cells and in a
"Data issues" section on the problem page.

### 4.6 Curation checks

- **Redundant** (info): an original bound that is implied by other original
  results, i.e. a bound of the same kind with a class at least as good holds at
  its tuple through a derivation from a different result (also via rules).
- **Unsourced** (warning): an original result without a source.

### 4.7 Errors, warnings, exit codes

- Validation errors (unknown names, bad claims, cycles, unknown reference keys,
  missing or extra parameters, invalid rules, …) abort `build` and `check` with a message
  naming the file and result.
- `check` exits non-zero on contradictions; with `--strict` also on warnings.
- `build` reports contradictions and warnings but still builds; contradictions
  are flagged on the site.
- Inference is deterministic, so the generated site is reproducible.

## 5. Website

Static HTML + CSS + a small vanilla JS file, generated into `site/`. All links
are relative, so the site works from any path (GitHub Pages, a sub-directory,
or `file://`). No external fonts, scripts or trackers.

### 5.1 Pages

- **Index** (`index.html`): title, tagline and intro from `site.yaml`, a problem selector at the top, and problem
  cards grouped by tag, each with its description and number of original
  results.
- **Problem** (`problems/<id>.html`):
  - name, description, parameters with kind and direction;
  - the results table (§5.2) with its controls;
  - a legend for the colour scale and markers;
  - "Data issues" (if any);
  - all original results with their sources;
  - "Related problems": the reduction rules in which the problem occurs, with
    links to the other problems.
- **Order glossaries** (`orders/<id>.html`), one per order (in the navigation: parameter
  kinds by number of problems using them, then the complexity classes): a Hasse diagram
  (generated inline SVG) whose nodes show the element labels; clicking a node opens a
  popup with the element's description, source, direct neighbours, id and aliases.
- **References** (`references.html`): bibliography; each entry links to the
  results citing it.
- **About** (`about.html`): how inference works, all reduction rules, and how to
  contribute.

### 5.2 Results table

- 1 parameter: one column, rows = values.
- 2 parameters: rows = first parameter, columns = second; a **transpose**
  toggle swaps them.
- More than 2 parameters: the first two are the table axes, the others are
  chosen with **selectors** above the table.
- Rows and columns follow a linear extension of the order (§5.3), so easier
  logics come first.
- Each cell shows the best result in compact form and is **colour-coded** by
  complexity (§5.4).
- Markers: a dot for an original result at this tuple, ⚠ for a contradiction or
  collapse warning, "?" when a displayed bound rests only on unsourced results.
- Clicking a cell opens a **detail dialog** with all best bounds, each with its
  provenance, sources and derivation.
- **Hide empty** toggle: hides rows and columns without any result.
- The page is usable without JS: the table renders; only the dialog and toggles
  need JS.

### 5.3 Sorting

Values are sorted by a linear extension of the order (Kahn's algorithm, ties
broken by declaration order).

### 5.4 Design

- Clean, academic look: serif headings, system sans body, generous whitespace,
  max content width, responsive (wide tables scroll horizontally), light and
  dark mode via `prefers-color-scheme`.
- Colour scale: each class gets a hue from its height in the class order (green
  = easy → red = hard); undecidable is a dark slate colour.
  - `complete` / `undecidable`: solid fill;
  - `bounds`: diagonal stripes in the hue of the best lower bound (or the best
    upper bound if there's no lower bound);
  - `open`: empty.
- Colour is never the only signal: the text is always there.

## 6. Tooling

- Python ≥ 3.11 with `uv`; dependencies are PyYAML and Jinja2 (BibTeX is
  parsed by a small built-in parser). Dev: pytest.
- `uv run dlresults build [--data data] [--out site]`
- `uv run dlresults check [--data data] [--strict]`
- Preview: `python -m http.server -d site`.
- Tests: order closure and cycle detection, linear extension, claim parsing,
  transfer (incl. reflexive components and antitone), rule transfer (both
  directions, chains of rules, constants), best result and provenance, contradiction and collapse detection, redundancy, BibTeX parsing,
  and a smoke test that builds the real data.
- CI (`.github/workflows/site.yml`): tests and `check` on every push and pull
  request; deploys `site/` to GitHub Pages from `main`.

## 7. Repository layout

```
data/                 # see §2
src/dlresults/
  orders.py           # Order, ComplexityOrder, closure, Hasse diagram, sorting
  model.py            # Problem, Parameter, Result, Bound, Source, Rule
  claims.py           # claim parsing and display
  load.py             # YAML/BibTeX loading + validation
  bibtex.py           # minimal BibTeX parser + formatting
  inference.py        # transfer, best results, provenance, issues
  render.py           # site generation
  cli.py
  templates/          # Jinja2 templates
  static/             # style.css, app.js
tests/
site/                 # generated, git-ignored
```

## 8. Decisions on former open questions

1. Reduction types are not modelled; hardness transfers down the class order.
2. Antitone parameters are supported. Data vs. combined complexity (and other
   ways of fixing inputs) are separate problems, connected by reduction rules
   (§2.5). Problems with more than two parameters remain supported (selectors).
3. Conditions on results ("unary encoding", …) go in the free-text `note`.
4. Hosting: GitHub Pages; the name/domain is still to be decided.
