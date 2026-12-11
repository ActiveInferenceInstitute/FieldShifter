# FieldShifter — agent guidance

Repository-level operating contract for the FieldShifter study snapshot. This
file is the short, normative summary for agents working in this repository.
Read [`RIGHTS.md`](RIGHTS.md) and [`docs/manuscript/README.md`](docs/manuscript/README.md)
before changing anything.

## What this repository is

FieldShifter is a study of directed research transfer across 31 fields: 961
ordered field pairs, including 31 self-pairs. The run retained 961 model-generated
dissertation drafts and 961 grant proposals. This public snapshot carries the
manuscript source, the analysis and render scripts, pair-level measurements
(stage counts, word counts, request times, verification digests) and the
searchable matrix browser. The retained drafts, upstream field-description text
and original deployment files are outside it.

- Repository: `FieldShifter`
- Distribution: `fieldshifter-study` (not installable; `package = false`)
- Python: 3.14, pinned by [`.python-version`](.python-version)

## Rights are reserved on purpose

[`RIGHTS.md`](RIGHTS.md) states that rights in the original manuscript, figures
and study material are reserved, and that public access grants no additional
reuse rights. There is deliberately no `LICENSE` file granting more.

- Do not propose, add or apply a permissive licence, and do not add SPDX
  headers that imply one. This is not an oversight to fix.
- Do not copy retained dissertation or grant text into this snapshot.
- Third-party material (cited works, linked software, fonts) keeps its own
  terms; record them where they already are rather than restating them.

## Layout

| Path | Responsibility |
|---|---|
| `docs/manuscript/` | Numbered manuscript sections, preamble, config, bibliography, `art/` and browser assets |
| `scripts/` | Corpus, figure, matrix-browser and manuscript render scripts |
| `data/` | Field-input manifest for the fixed 31-field roster |
| `tests/` | Snapshot checks that need only committed files |
| `.github/workflows/tests.yml` | The snapshot test job that runs on pull requests |

## Rules

1. **Measured values stay measured.** Manuscript numbers come from the retained
   run and are bound by digests. Do not hand-edit reported summaries or
   regenerate fingerprints to make a check pass; a changed fingerprint is a
   changed claim.
2. **The roster is fixed.** The 31 fields and 961 ordered pairs are the study
   design. Do not add, drop or rename fields to simplify a script.
3. **Checks that need the retained run stay local.** The public snapshot tests
   are the merge gate; the manuscript render additionally needs the run summary
   and the pinned Template checkout.
4. **Preserve provenance.** Keep the field, pair and artifact references that
   identify where material came from, including descriptive upstream names.
5. **Preserve user work.** Repository writes use topic branch → PR; never
   force-push or rewrite published history.

## Commands

```bash
uv sync --locked          # install the development group (pytest)
uv run --locked pytest    # the snapshot checks; CI runs this same command
```

`uv run --locked pytest` covers the field-input manifest, well-formed manuscript
variable tokens, the `validate_variables` contract and a compile sweep of every
script. It passes on a clean checkout and needs no retained artifacts.

Rendering the manuscript is not reproducible from this snapshot alone. It needs
the run summary beside its artifact tree and Template at
`8b2af45ba858e8419e1d9452610c261344ee8e6c`:

```bash
uv sync --locked --extra analysis --python 3.14.10
uv run --no-sync python scripts/render_manuscript.py \
  --template /path/to/pinned/template --matrix-run /path/to/summary.json --public-edition
```

CI is [`.github/workflows/tests.yml`](.github/workflows/tests.yml): one
`snapshot` job on `pull_request` and `workflow_dispatch`, running the pytest
command above. Do not report a snapshot pass as a full manuscript reproduction.
