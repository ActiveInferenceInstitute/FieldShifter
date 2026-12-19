# FieldShifter

**Directed research transfer across 31 fields** is a study of 961 ordered field
pairs, including 31 self-pairs. The run retained 961 model-generated dissertation
drafts and 961 grant proposals. The public study companion provides pair-level
stage counts, word counts, request times and verification digests.

- [Preprint and study companion](https://doi.org/10.5281/zenodo.24878255)
- [Study guide and evidence map](docs/README.md)
- [Versioned manuscript source](docs/manuscript/)
- [Citation](CITATION.cff)
- [Rights and provenance](RIGHTS.md): code is MIT ([`LICENSE`](LICENSE)); written material is CC-BY-4.0 ([`LICENSE-CC-BY-4.0`](LICENSE-CC-BY-4.0))

Download `FieldShifter-study.zip` from the Zenodo record and open
`web/index.html` to use the searchable matrix. The PDF in the archive shares
relative links with that browser. The numerical evidence is in the archive's
`data/` directory.

The figure and browser code lives in `scripts/`. The render instructions
describe the original build from retained research artifacts. The deposit includes
the numerical evidence needed to recalculate the paper's reported summaries.

The public snapshot's own checks (field roster manifest, manuscript variable
names, script syntax) run without the retained artifacts:

```sh
uv run --locked pytest
```

## Active Inference Skills

See the [repository skill bundle](skills/README.md) for portable procedures, their source revisions, and installation instructions.
