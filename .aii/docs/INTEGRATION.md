# InstituteOS integration — FieldShifter

## Identity

| Field | Value |
| --- | --- |
| Repository | `ActiveInferenceInstitute/FieldShifter` |
| Affiliation | `institute` |
| Category | `research` |
| Status | `active` |
| Maturity | `released` |
| Steward | Active Inference Institute |
| Default branch | `main` |
| Current release | 0.3.0 |
| License | `MIT (code) and CC-BY-4.0 (written material); see RIGHTS.md` |
| Citation | FieldShifter - Directed research transfer across 31 fields (study companion 0.3.0). |

## Federation

| Setting | Value |
| --- | --- |
| Dashboard mode | `repos` |
| Analytics | `true` |
| Dashboard | `true` |
| Sync policy | `pull` |
| Registries | — |
| Tags | research-transfer, manuscript, reproducibility, data, python |

## Ecosystem relations

| Repository | Relation | Note |
| --- | --- | --- |
| `ActiveInferenceInstitute/InstituteOS` | `referenced-by` | Federated via the InstituteOS .aii manifest. |

## Key artifacts

| Path | Kind | Description |
| --- | --- | --- |
| `README.md` | `doc` | Study overview and public checks. |
| `CITATION.cff` | `citation` | Citation metadata. |
| `RIGHTS.md` | `doc` | Rights and provenance statement. |
| `pyproject.toml` | `code` | Python project configuration for the public checks. |
| `docs/manuscript` | `publication` | Versioned manuscript source. |
| `scripts` | `code` | Manuscript, figure and browser render code. |
| `data` | `data` | Public numerical evidence and artifact fingerprints. |
| `tests` | `test` | Public-snapshot checks. |

## Portable tasks

| Task | Command | Working directory | Description |
| --- | --- | --- | --- |
| `test` | `uv run --locked pytest` | `.` | Run the public-snapshot checks declared in the README. |

## Validation

```bash
python -m aii_platform.aii_sidecar.validate <repo> --completeness
python -m aii_platform.aii_sidecar docs <repo> --overwrite
python -m aii_platform.aii_sidecar.run <repo> --list
```

The sidecar is valid when `validate` prints `OK` and reports no missing artifact,
manifest, link, or declared-doc path. Completeness is a curation target, not a
runtime requirement.

## Data boundary

This sidecar carries metadata only. It does not grant execution permission, does not
replace the repository's own documentation, and must not be used to move private
content into a public repository. Task execution is limited to trusted checkouts.
