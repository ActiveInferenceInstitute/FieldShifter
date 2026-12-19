# .aii — InstituteOS sidecar

This folder is the committed InstituteOS sidecar for **`ActiveInferenceInstitute/FieldShifter`**.
It records curated institutional metadata that the GitHub
API cannot provide — identity, category, maturity, ecosystem relations, key artifacts,
provenance, and portable tasks — so InstituteOS can federate a unified view across
Institute repositories without touching this project's own content. The schema is
`aii-sidecar/v1`.

## Contents

| File | Purpose |
| --- | --- |
| [`config.yaml`](config.yaml) | Machine-readable metadata; the single source of truth. |
| [`docs/`](docs/README.md) | Sidecar documents: the [`README.md`](docs/README.md) · [`AGENTS.md`](docs/AGENTS.md) folder guides, and [`INTEGRATION.md`](docs/INTEGRATION.md) — how this repository is federated, validated, and operated through InstituteOS. |
| [`README.md`](README.md) · [`AGENTS.md`](AGENTS.md) | Human and agent guidance for this folder. |

## Repository profile

| Field | Value |
| --- | --- |
| Repository | `ActiveInferenceInstitute/FieldShifter` |
| Category | `research` |
| Status | `active` |
| Maturity | `released` |
| License | `MIT (code) and CC-BY-4.0 (written material); see RIGHTS.md` |
| Default branch | `main` |
| Homepage | — |
| Tags | `research-transfer`, `manuscript`, `reproducibility`, `data`, `python` |

## Capabilities

- python-package
- tested
- publication
- data

## Portable tasks

| Task | Command | Working directory | Description |
| --- | --- | --- | --- |
| `test` | `uv run --locked pytest` | `.` | Run the public-snapshot checks declared in the README. |

## Links

- **doi:** <https://doi.org/10.5281/zenodo.24878255>
- **github:** <https://github.com/ActiveInferenceInstitute/FieldShifter>

## Validate

The authoritative validator ships in the private `aii-platform` kernel:

```bash
python -m aii_platform.aii_sidecar.validate <repo> --completeness
python -m aii_platform.aii_sidecar docs <repo> --overwrite
python -m aii_platform.aii_sidecar.run <repo> --list
```

If the private environment is unavailable, review `config.yaml` as plain YAML and
check that every declared path exists in the repository.
