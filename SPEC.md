# DL Complexity Results — Specification

## 1. Goal

A curated, citable collection of computational complexity results for reasoning
problems in description logics (DLs). Results are entered once, with a source,
and the tool **infers** further results using inclusions between logics and
query languages, and between complexity classes. The output is a **static
website**: choose a problem, see a table of the best known bounds for every
parameter combination, with sources and an explanation of how each entry
was derived.

Non-goals (for now): a web backend, user accounts, editing in the browser,
problems with more than two displayed parameters.

## 2. Data model

All data lives in human-editable text files under `data/` (proposed format:
YAML), one file per entity kind, plus one file per problem for its results.

### 2.1 Partially ordered sets ("orders")

Logics, query languages and complexity classes are each a **poset**. An order
is given by a list of elements and a list of *declared* inclusions `a ⊑ b`.
The tool uses the reflexive–transitive closure of the declared inclusions.

Validation:
- every name in an inclusion must be a declared element;
- the closure must be antisymmetric (no cycles) — cycles are an error, since
  they almost always mean a typo or two names for the same thing (use an
  `aliases` field instead).

Each element has:

| field         | required | meaning                                             |
|---------------|----------|-----------------------------------------------------|
| `id`          | yes      | stable identifier used in data files (e.g. `ALCI`)  |
| `label`       | no       | display name, may contain HTML/MathML (e.g. `𝓔𝓛`)  |
| `description` | no       | short text shown on hover / in a glossary           |
| `aliases`     | no       | alternative ids accepted in result files            |
| `source`      | no       | reference defining it                               |

### 2.2 Logics

Ontology languages, ordered by syntactic containment ("every L-ontology is an
L'-ontology"). Example: `none ⊑ EL ⊑ ELI ⊑ Horn-ALCI ⊑ ALCI ⊑ ALCIO ⊑ … ⊑ FO`.
A bottom element "no ontology" is allowed and useful.

### 2.3 Query languages

Ordered by containment. Example: `AQ ⊑ ELQ ⊑ ELIQ ⊑ rootedCQ ⊑ CQ ⊑ UCQ ⊑ Datalog`.

### 2.4 Complexity classes

Ordered by known inclusion (`P ⊑ NP`, `P ⊑ coNP`, `NP ⊑ PSpace`, …).
Two special elements are part of the model rather than ordinary classes:

- `decidable` — top of all decidable classes; usable only as an upper bound.
- `undecidable` — usable only as a lower bound ("undecidable"); it is
  above every class and contradicts every upper bound.

Optionally (later): a list of **known separations** (e.g. `P ≠ ExpTime`)
used for consistency checking (§4.4).

### 2.5 Parameter kinds

A parameter kind names the poset its values range over. Initially: `logic`,
`query_language`. The design must allow adding new kinds (e.g. `data_complexity`
vs `combined_complexity`, number encodings, …) by adding a new order file,
without code changes.

### 2.6 Problems

| field         | meaning                                                         |
|---------------|-----------------------------------------------------------------|
| `id`          | identifier, used in URLs (`omq-answering`)                      |
| `name`        | display name ("Ontology-mediated query answering")              |
| `description` | definition of the problem; may refer to parameters by name     |
| `parameters`  | ordered list of parameters (see below)                          |
| `tags`        | optional, for grouping on the index page                        |

Each parameter has:

| field       | meaning                                                            |
|-------------|--------------------------------------------------------------------|
| `name`      | name used in the description, e.g. `L`, `Q`                         |
| `kind`      | parameter kind (`logic`, `query_language`)                          |
| `monotone`  | `true` / `false` (see §3)                                           |
| `values`    | optional subset of the poset to display (default: all elements)     |

### 2.7 Results

A result is a statement about one parameter tuple of one problem:

```yaml
- params: { L: ALC, Q: UCQ }
  claim: coNP-complete        # forms: "in C", "C-hard", "C-complete",
                              #        "decidable", "undecidable"
  source: { ref: lutz2008, where: "Thm. 3" }
  note: "optional free text"
```

`C-complete` is shorthand for the two results `in C` and `C-hard`.
`source` refers to an entry in `data/references.bib` (BibTeX, so it can be
copied from DBLP). `source` is optional but results without a source are
visibly marked as "unsourced" on the website.

Results entered in the data files are **original** results. All others are
**derived**.

## 3. Semantics of monotonicity

For a problem P with a monotone parameter of kind K, the intended meaning is:
if `a ⊑ b` in K, then P with value `a` reduces to P with value `b` (all other
parameters fixed) — informally, "larger is at least as hard". This is true for
containment of ontology languages and query languages in OMQ answering,
satisfiability, etc.

A non-monotone parameter gives no transfer at all: results stay on that exact
value.

(Possible later extension: `antitone` parameters, where smaller is harder,
e.g. a parameter that restricts the input. The inference engine should treat
direction per parameter so this is a small change.)

## 4. Inference

### 4.1 Transfer along parameters

For tuples `s = (s_1..s_n)` and `t = (t_1..t_n)` define `t ≤ s` iff for every
parameter i: `t_i ⊑ s_i` if parameter i is monotone, and `t_i = s_i` otherwise.

- An upper bound `in C` at `s` holds at every `t ≤ s`.
- A lower bound `C-hard` (or `undecidable`) at `s` holds at every `t ≥ s`.

Note that `≤` is reflexive in every component: (ALC, UCQ) in coNP must yield
(EL, UCQ) and (ALC, CQ) in coNP, not only (EL, CQ).

### 4.2 Transfer along complexity classes

- `in C` and `C ⊑ D` ⇒ `in D`.
- `C-hard` and `D ⊑ C` ⇒ `D-hard` (assuming the standard reductions; we do
  not model reduction types for now).

These are not materialised; they are used to pick the *best* bounds.

### 4.3 Best known result per tuple

For each tuple collect all upper and lower bounds (original and derived).

- Best upper bounds = the ⊑-minimal classes among the upper bounds.
- Best lower bounds = the ⊑-maximal classes among the lower bounds.
- If there is a single best upper bound C and C is also among the best lower
  bounds, the result is **C-complete**.
- Otherwise display all best lower bounds and all best upper bounds, e.g.
  "NP-hard, coNP-hard, in PSpace". Incomparable classes may both appear.
- `undecidable` is displayed as "undecidable"; `decidable` as "decidable";
  never "in decidable" / "undecidable-hard".
- No bounds: the cell is empty / "open".

For each best bound keep its **provenance**: the original result(s) it
comes from. If several original results give the same best bound, keep all of
them (prefer showing original results at this exact tuple first).

### 4.4 Consistency checking

The build reports (and the site visibly flags) a tuple where:
- `undecidable` coexists with any upper bound (error), or
- a lower bound `C-hard` and an upper bound `in D` with `C ⋢ D` — this is
  either an error in the data or would imply a collapse (warning). With a list
  of known separations this can be upgraded to an error.

Also warn about original results that are already implied by other original
results (redundant entries), as a curation aid.

### 4.5 Implementation notes

Posets are tiny (tens of elements); compute the closure once as a set of
pairs or as per-element up/down sets. Do the transfer by iterating over the
original results and the Cartesian product of the parameter values (at most a
few hundred tuples per problem) — no clever algorithm needed. The inference
must be deterministic so that the generated site is reproducible.

## 5. Website

Static HTML/CSS (+ small vanilla JS, no framework required), generated by
one command into `site/`, deployable to GitHub Pages.

### 5.1 Pages

- **Index**: title, short intro, list/cards of problems (grouped by tags),
  each with description and number of original results. A problem selector
  (dropdown or search) at the top.
- **Problem page** (`/problems/<id>.html`):
  - name, formal description, parameters with their kinds and monotonicity;
  - the results table (§5.2);
  - a legend of the colour scale;
  - a list of all original results with sources (sortable by tuple).
- **Logics / query languages / complexity classes**: glossary pages that also
  render each poset as a Hasse diagram (generated SVG).
- **References**: bibliography; each reference links to the results citing it.
- **About**: how inference works, how to contribute (pull request with a
  data-file change).

### 5.2 Results table

- 1 parameter: one column of results, rows = parameter values.
- 2 parameters: rows = first parameter, columns = second (with a toggle to
  transpose).
- Rows/columns are ordered by a linear extension of the poset (topological
  sort, ties broken by declaration order), so "easier" logics come first.
- Each cell shows the best result in compact form ("coNP-c.", "in ExpTime",
  "PSpace-h.") and is colour-coded by complexity: complete = solid colour of
  the class, only bounds = lighter/striped, open = empty, undecidable = dark.
- Cell markers: original vs. derived (e.g. a small dot for original results),
  warning marker for inconsistencies, "unsourced" marker.
- Clicking (or hovering) a cell opens a detail panel: full bounds, each with
  its source and derivation ("follows from (ALC, UCQ) in coNP [Lutz 2008,
  Thm. 3] since EL ⊑ ALC").
- Option to hide rows/columns without any result.
- Problems with more than two parameters: not supported in the table yet;
  build should fail with a clear message (or later: fix extra parameters via
  selectors).

### 5.3 Design

Clean, academic look: readable serif or humanist sans font, generous
whitespace, responsive (table scrolls horizontally on small screens), light
and dark mode, accessible colours (colour is never the only signal — the text
is always there). Proper DL typography where useful (calligraphic letters for
logic names via `label`).

## 6. Tooling

- Language: Python 3.12, dependencies managed with a `pyproject.toml`
  (PyYAML, Jinja2, a BibTeX parser). No venv checked in.
- `python -m dlresults build` → validates data, runs inference, writes `site/`.
- `python -m dlresults check` → validation + consistency report only (for CI).
- Unit tests (pytest) for: poset closure and cycle detection, transfer rules
  (incl. the reflexivity case from §4.1), best-result computation, rendering
  of claims.
- CI (GitHub Actions): run tests and `check` on every PR, deploy `site/` to
  GitHub Pages on `main`.

## 7. Proposed repository layout

```
data/
  logics.yaml
  query_languages.yaml
  complexity_classes.yaml
  references.bib
  problems/
    omq-answering.yaml       # problem definition + its results
    tbox-satisfiability.yaml
    query-by-example.yaml
dlresults/                   # Python package
  model.py  poset.py  inference.py  load.py  render.py  __main__.py
templates/                   # Jinja2 templates
static/                      # CSS, JS
tests/
site/                        # generated, git-ignored
```

## 8. Open questions

1. Should reduction types matter (e.g. LogSpace vs. polynomial-time reductions
   for P-hardness)? Proposal: no, for now.
2. Do we need antitone parameters, or other parameter kinds (data vs. combined
   complexity) soon? Data vs. combined complexity could be a parameter kind
   or simply two separate problems.
3. Should results be able to carry conditions (e.g. "unless P = NP",
   "for unary encoding")? Proposal: free-text `note` for now.
4. Hosting: GitHub Pages under which name/domain?
