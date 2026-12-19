# DL Complexity Results

Collects complexity results for reasoning problems in description logics, infers
further results from inclusions between logics, query languages and complexity
classes, and generates a static website. See [SPEC.md](SPEC.md) for the full
specification.

## Usage

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv run dlresults check            # validate data, report contradictions and warnings
uv run dlresults check -v         # ... also redundant entries
uv run dlresults build            # write the site to site/
python3 -m http.server -d site    # preview at http://localhost:8000
uv run pytest                     # run the tests
```

## Adding results

Results live in `data/problems/<problem>.yaml`:

```yaml
- params: { L: ALC, Q: UCQ }
  claim: coNP-complete          # or "in C", "C-hard", "trivial", "decidable", "undecidable"
  source: { ref: someKey2008, where: "Thm. 3" }
```

`ref` is a key in `data/references.bib`. Logics, query languages, complexity classes
and other parameter kinds are defined in `data/orders/`.
