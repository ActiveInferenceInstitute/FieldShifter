# FieldShifter manuscript

The manuscript describes the directed study, the generation workflow and the
draft corpus in the supplied run snapshot. The cover is followed by three
graphical abstracts showing the field design, one pair's document sequence
and the observed outputs.

## Render from source

Use a committed FieldShifter checkout, the locked Python analysis environment,
and Template at `8b2af45ba858e8419e1d9452610c261344ee8e6c`. The Template guide
documents the required Pandoc, crossref and XeTeX tools.
[Pinned Template source](https://github.com/docxology/template/tree/8b2af45ba858e8419e1d9452610c261344ee8e6c)

```bash
uv sync --locked --extra analysis --python 3.14.10
uv run --no-sync python scripts/render_manuscript.py \
  --template /path/to/pinned/template --matrix-run /path/to/summary.json --public-edition
```

Supply the run snapshot with `--matrix-run`. The wrapper checks the field roster,
all ordered pairs, stage counts, and the digests and word counts of admitted
artifacts. Keep the summary beside its artifact tree so those checks can be
repeated.

The build injects measured values and renders the graphics locally. It does not
call a model. The printed build directory contains the combined PDF, the
complete HTML edition, the figure assets, the run summary and
validation and provenance reports.

## Browse the study matrix

Download the companion archive from the [Zenodo record](https://doi.org/10.5281/zenodo.24878255).
Open `web/index.html` and select **Browse the field-pair matrix**. Rows are
source fields and columns are target fields. Each pair page shows the verified
stage records and links to its reverse direction.

Keep the `pdf/` and `web/` directories together so PDF links resolve. If the
viewer blocks file links, open `web/matrix/index.html` directly.
