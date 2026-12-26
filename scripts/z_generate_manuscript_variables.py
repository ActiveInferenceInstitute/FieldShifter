"""Prepare measured evidence and hydrate FieldShifter's native Template manuscript."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from itertools import product
from pathlib import Path
from statistics import median, quantiles
from string import punctuation
from typing import Any

TOKEN = re.compile(r"\{\{([^{}\n]+)\}\}")
KEY = re.compile(r"FS_[A-Z0-9_]+")
MATRIX_FILENAME = "matrix_summary.json"
PUBLIC_EDITION_ENV = "FIELDSHIFTER_PUBLIC_EDITION"
FIELD_INPUT_MANIFEST = Path("data/fieldshift2-field-inputs.json")
MATRIX_STAGES = ("shift", "outline", "dissertation", "grant")
MATRIX_SUMMARY_LIMIT = 8 * 1024 * 1024
MATRIX_ARTIFACT_LIMIT = 4 * 1024 * 1024
MATRIX_TEXT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,199}")
MATRIX_MODEL = re.compile(r"~?[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,199}")
_MARKDOWN_PUNCTUATION = str.maketrans({char: f"&#{ord(char)};" for char in punctuation})
MATRIX_FIGURES = {
    "role_comparison": "Word counts for same-field and cross-field pairs, with each document type on its own word scale. Markers show medians, thick bands span the interquartile range and thin lines span the tenth to ninetieth percentiles. Each row reports its number of admitted drafts.",
    "coverage": "Draft length by direction. Each cell shows the percent difference from the median word count for its document type. Marginal strips summarize target columns above and source rows at right on the same scale. Diagonals are self-pairs and grey denotes an unavailable document. Colorbar extensions identify values beyond the display limits.",
    "distributions": "Cumulative distributions of verified word counts and summed accepted request time. At any horizontal value, the height of a curve gives the share of available stage artifacts at or below that value. Logarithmic axes accommodate different output scales. Dots mark medians.",
    "balance": "Reciprocal length differences. The cumulative curves count each unordered pair of distinct fields once when both directions are available. Signed profiles show medians and the tenth to ninetieth percentile for fields with the largest absolute stage medians. Positive values indicate longer drafts with the indicated field as source.",
}
LENGTH_STRUCTURE_CAPTION = (
    "Structure in draft length. Panel A partitions the total squared deviation from each document "
    "type's grand mean into source averages, target averages, and the remainder. Panel B pairs "
    "the dissertation and grant word counts for the same ordered direction. The association "
    "summarizes text volume across the observed roster."
)


def validate_variables(files: dict[str, str], values: dict[str, str]) -> int:
    """Require explicit values for every occurrence and reject stale keys."""
    occurrences = [key for text in files.values() for key in TOKEN.findall(text)]
    if not occurrences:
        raise ValueError("Manuscript sections declare no measured variables.")
    malformed = sorted({key for key in occurrences if not KEY.fullmatch(key)})
    if malformed:
        raise ValueError(f"Unsupported manuscript token names: {malformed}")
    required = set(occurrences)
    missing = sorted(required - values.keys())
    unused = sorted(values.keys() - required)
    if missing or unused:
        raise ValueError(f"Manuscript variables mismatch. Missing {missing}. Unused {unused}.")
    for key, value in values.items():
        if (
            not isinstance(value, str)
            or not value.strip()
            or not value.isprintable()
            or TOKEN.search(value)
        ):
            raise ValueError(f"{key} must be a single nonempty string without placeholder tokens.")
    return len(occurrences)


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _matrix_int(value: object) -> bool:
    return type(value) is int and value >= 0


def _matrix_positive_int(value: object) -> bool:
    return type(value) is int and value > 0


def _matrix_timestamp(value: object) -> datetime:
    if not isinstance(value, str):
        raise ValueError("Matrix timestamps must be ISO 8601 strings.")
    timestamp = datetime.fromisoformat(value)
    if timestamp.utcoffset() is None:
        raise ValueError("Matrix timestamps must include a UTC offset.")
    return timestamp


def _bounded_read(path: Path, limit: int) -> bytes:
    if not path.is_file():
        raise ValueError(f"Expected a regular file: {path}")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"File exceeds the manuscript evidence size limit: {path}")
    return data


def _verify_matrix_artifact(root: Path, relative: Path, record: dict[str, Any]) -> bytes:
    path = root / relative
    if path.resolve(strict=True) != path:
        raise ValueError(f"Matrix artifact must be a regular file inside the run: {relative}")
    data = _bounded_read(path, MATRIX_ARTIFACT_LIMIT)
    if hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise ValueError(f"Matrix artifact digest mismatch: {relative}")
    if len(data.decode("utf-8").split()) != record["words"]:
        raise ValueError(f"Matrix artifact word count mismatch: {relative}")
    return data


def _matrix_artifact_path(record: object) -> Path:
    if not isinstance(record, dict):
        raise ValueError("Matrix artifact records must be objects.")
    label = record.get("path")
    if not isinstance(label, str) or not label or "\\" in label:
        raise ValueError("Matrix artifact must use a relative Markdown path.")
    path = Path(label)
    if path.is_absolute() or ".." in path.parts or path.as_posix() != label or path.suffix != ".md":
        raise ValueError(f"Matrix artifact must use a canonical relative Markdown path: {label}")
    if not _matrix_positive_int(record.get("words")) or not _matrix_int(record.get("tokens")):
        raise ValueError(f"Invalid matrix artifact word or token count: {label}")
    seconds = record.get("seconds")
    if type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds < 0:
        raise ValueError(f"Invalid matrix artifact elapsed time: {label}")
    checksum = record.get("sha256")
    if not isinstance(checksum, str) or not re.fullmatch(r"[0-9a-f]{64}", checksum):
        raise ValueError(f"Invalid matrix artifact digest: {label}")
    return path


def _matrix_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Matrix summary contains a duplicated JSON key.")
    return result


def read_matrix_summary(
    path: Path,
    field_manifest: dict[str, Any],
    *,
    verify_artifacts: bool = False,
) -> tuple[bytes, dict[str, Any]]:
    """Check the pinned cohort and stage totals before admitting matrix-run evidence."""
    raw = _bounded_read(path, MATRIX_SUMMARY_LIMIT)
    summary = json.loads(raw, object_pairs_hook=_matrix_object)
    if not isinstance(summary, dict) or summary.get("schema") != "fieldshifter.matrix-summary.v1":
        raise ValueError("Unsupported FieldShifter matrix summary schema.")
    if summary.get("archive_subtree") != field_manifest["archive_subtree"]:
        raise ValueError("Matrix summary input identity disagrees with the pinned field manifest.")
    field_ids = set(field_manifest["fields"])
    revision = summary.get("source_revision")
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Matrix summary requires a full generation source revision.")
    model = summary.get("model")
    run_id = summary.get("run_id")
    model_id = model.get("id") if isinstance(model, dict) else None
    if (not isinstance(run_id, str) or MATRIX_TEXT.fullmatch(run_id) is None
            or not isinstance(model_id, str) or MATRIX_MODEL.fullmatch(model_id) is None):
        raise ValueError("Matrix summary requires safe run and model identifiers.")
    served_id = model.get("served_id")
    if served_id is not None and (
        not isinstance(served_id, str) or MATRIX_MODEL.fullmatch(served_id) is None
    ):
        raise ValueError("Matrix summary requires a safe served model identifier.")
    seed = summary.get("seed")
    if seed is not None:
        if not isinstance(seed, dict):
            raise ValueError("Matrix checkpoint provenance must be an object.")
        for key, pattern in (
            ("run_id", MATRIX_TEXT), ("revision", re.compile(r"[0-9a-f]{40}")),
            ("db_sha256", re.compile(r"[0-9a-f]{64}")),
        ):
            value = seed.get(key)
            if not isinstance(value, str) or pattern.fullmatch(value) is None:
                raise ValueError(f"Invalid matrix checkpoint provenance: {key}.")
        if seed.get("stages") != ["shift", "outline"]:
            raise ValueError("Matrix checkpoint provenance must identify eligible early stages.")
    start = _matrix_timestamp(summary.get("started_at"))
    observed = _matrix_timestamp(summary.get("observed_at"))
    if observed < start:
        raise ValueError("Matrix observation must not precede the start time.")

    fields = summary.get("fields")
    if not isinstance(fields, list) or len(fields) != len(field_ids):
        raise ValueError("Matrix field roster size disagrees with the pinned field manifest.")
    ids = set()
    for field in fields:
        if not isinstance(field, dict):
            raise ValueError("Matrix field records must be objects.")
        field_id, label = field.get("id"), field.get("label")
        if not isinstance(field_id, str) or MATRIX_TEXT.fullmatch(field_id) is None or field_id in ids:
            raise ValueError("Matrix field identifiers must be safe and unique.")
        if not isinstance(label, str) or not label.strip() or not label.isprintable():
            raise ValueError("Matrix fields require printable labels.")
        ids.add(field_id)
    if ids != field_ids:
        raise ValueError("Matrix field identifiers disagree with the pinned field roster.")
    expected = set(product(ids, repeat=2))
    planned = summary.get("expected_pairs")
    if not _matrix_int(planned) or planned != len(expected):
        raise ValueError("Matrix planned pair count disagrees with its field roster.")

    pairs = summary.get("pairs")
    counts = dict.fromkeys(MATRIX_STAGES, 0)
    if not isinstance(pairs, list) or len(pairs) != len(expected):
        raise ValueError("Matrix summary must contain every directed pair, including unfinished pairs.")
    seen_artifacts = set()
    root = path.parent.resolve(strict=True)
    for pair in pairs:
        if not isinstance(pair, dict):
            raise ValueError("Matrix pair records must be objects.")
        source, target = pair.get("source"), pair.get("target")
        if not isinstance(source, str) or not isinstance(target, str) or (source, target) not in expected:
            raise ValueError("Matrix pair is unknown or duplicated.")
        expected.remove((source, target))
        stages = pair.get("stages")
        if not isinstance(stages, dict) or stages.keys() - counts.keys():
            raise ValueError("Matrix pair has an invalid set of stages.")
        if stages.keys() != set(MATRIX_STAGES[: len(stages)]):
            raise ValueError("Matrix pair has an output without its prerequisite stage.")
        for stage, record in stages.items():
            relative = _matrix_artifact_path(record)
            if relative != Path("artifacts") / source / target / f"{stage}.md":
                raise ValueError(f"Matrix artifact does not identify its pair and stage: {relative}.")
            if relative in seen_artifacts:
                raise ValueError(f"Matrix artifact path is duplicated: {relative}")
            seen_artifacts.add(relative)
            if verify_artifacts:
                _verify_matrix_artifact(root, relative, record)
            counts[stage] += 1

    stages = summary.get("stages")
    if not isinstance(stages, dict) or stages.keys() != counts.keys():
        raise ValueError("Matrix summary must report all stage totals.")
    for stage, completed in counts.items():
        total = stages[stage]
        if (
            not isinstance(total, dict)
            or not _matrix_int(total.get("completed"))
            or not _matrix_int(total.get("expected"))
            or total["completed"] != completed
            or total["expected"] != len(pairs)
        ):
            raise ValueError(f"Reported matrix totals disagree with the pair records: {stage}")
    return raw, summary


def _matrix_variables(
    summary: dict[str, Any], roles: dict[str, Any], *, public_edition: bool = False,
) -> dict[str, str]:
    expected_pairs = summary["expected_pairs"]
    observed = _matrix_timestamp(summary["observed_at"]).isoformat(sep=" ", timespec="seconds")
    counts = {stage: summary["stages"][stage]["completed"] for stage in MATRIX_STAGES}
    complete = all(count == expected_pairs for count in counts.values())
    model = summary["model"]
    model_id = model["id"]
    model_text = f"`{model_id}`"
    if model_id.startswith("~"):
        model_text = f"the [OpenRouter alias](https://openrouter.ai/{model_id})"
    if model.get("served_id") and model["served_id"] != model["id"]:
        model_text += f" (served as `{model['served_id']}`)"
    values = {
        "FS_STUDY_FIELDS": str(len(summary["fields"])),
        "FS_MATRIX_EXPECTED": str(expected_pairs),
        "FS_MATRIX_STATUS": (
            f"The verified corpus covers all {expected_pairs:,} ordered pairs at each stage."
            if complete else "This partial snapshot records the verified outputs available at the observation time."
        ),
        "FS_MATRIX_PROVENANCE": (
            f"Run `{summary['run_id']}` uses {model_text} and generation "
            f"revision `{summary['source_revision']}`. Observed at `{observed}`."
        ),
        "FS_MATRIX_ABSTRACT": (
            f"The {'completed' if complete else 'observed'} corpus contains {counts['shift']:,} field shifts, "
            f"{counts['outline']:,} outlines, {counts['dissertation']:,} dissertation drafts "
            f"and {counts['grant']:,} grant proposals."
        ),
        "FS_MATRIX_LENGTH_SUMMARY": _length_summary(summary),
        "FS_MATRIX_ROLE_COMPARISON": _role_comparison_text(roles),
    }
    for stage, completed in counts.items():
        values[f"FS_MATRIX_{stage.upper()}_COMPLETED"] = str(completed)
    values.update(_corpus_variables(summary, public_edition=public_edition))
    for name, caption in MATRIX_FIGURES.items():
        figure = f"fieldshift-matrix-{name}"
        values[f"FS_MATRIX_FIG_{name.upper()}"] = (
            f"![{caption}](../../output/figures/{figure}.png){{#fig:{figure} width=98%}}"
        )
        values[f"FS_MATRIX_{name.upper()}_XREF"] = f"See @fig:{figure}."
    return values


def _role_comparison(summary: dict[str, Any]) -> dict[str, Any]:
    """Group the verified word counts by equality of source and target."""
    groups = {stage: {"same": [], "cross": []} for stage in ("dissertation", "grant")}
    for pair in summary["pairs"]:
        group = "same" if pair["source"] == pair["target"] else "cross"
        for stage in groups.keys() & pair["stages"].keys():
            groups[stage][group].append(pair["stages"][stage]["words"])
    return {
        "schema": "fieldshifter.role-comparison.v1",
        "stages": {
            stage: {
                group: {"n": len(words), "median_words": median(words) if words else None}
                for group, words in values.items()
            }
            for stage, values in groups.items()
        },
    }


def _role_comparison_text(roles: dict[str, Any]) -> str:
    sentences = []
    for stage, label in (("dissertation", "Dissertation drafts"), ("grant", "Grant proposals")):
        groups = roles["stages"][stage]
        summaries = []
        for kind, group_label in (("same", "same-field"), ("cross", "cross-field")):
            count = groups[kind]["n"]
            if count:
                value = f"{groups[kind]['median_words']:,.1f}".removesuffix(".0")
                summaries.append(f"{value} words for {group_label} pairs ($n={count:,}$)")
        if summaries:
            sentences.append(f"{label} had a median length of {' and '.join(summaries)}.")
    return " ".join(sentences) or "No assembled drafts were available for the role comparison."


def _length_summary(summary: dict[str, Any]) -> str:
    descriptions = []
    for stage, label in (("dissertation", "Dissertation drafts"), ("grant", "Grant proposals")):
        counts = [
            pair["stages"][stage]["words"]
            for pair in summary["pairs"]
            if stage in pair["stages"]
        ]
        if counts:
            low, center, high = quantiles(counts, n=4, method="inclusive") if len(counts) > 1 else counts * 3
            descriptions.append(
                f"{label} had a median length of {center:,.0f} words "
                f"(middle half {low:,.0f}–{high:,.0f}, n = {len(counts):,})."
            )
    return " ".join(descriptions) or "<!-- No assembled drafts were available for length analysis. -->"


def _corpus_variables(summary: dict[str, Any], *, public_edition: bool = False) -> dict[str, str]:
    fields = summary["fields"]
    source = next(field["label"] for field in fields if field["id"] == "Synthetic_Astronomy")
    target = next(field["label"] for field in fields if field["id"] == "Synthetic_Cooking")
    side = len(fields)
    destination = "evidence" if public_edition else "document"
    html_label = f"Open the {side} × {side} {destination} matrix"
    contents = (
        "Rows supply the source field and columns identify the target field. Each pair page reports "
        "stage word counts, recorded token counts, request times and SHA-256 digests. "
        "The reversed direction is linked from each off-diagonal pair page. "
        "Open the PDF from the extracted companion archive to use the cell links. "
        "The paper DOI leads to the archive download."
        if public_edition else
        "Rows supply the source field and columns identify the target field. Select a cell to open the "
        "page for that question, with full-text reading links and the original Markdown for each "
        "available document. The reversed pair is linked from each pair page. Keep the PDF and its "
        "companion web directory together when moving the build."
    )
    return {
        "FS_CORPUS_ACCESS": (
            f'`<a class="fieldshifter-corpus-link" href="matrix/index.html">{html_label}</a>`{{=html}}'
            " "
            rf"`\href{{../web/matrix/index.html}}{{Open the companion {destination} matrix}}`{{=latex}}"
        ),
        "FS_CORPUS_CONTENTS": contents,
        "FS_CORPUS_EXAMPLE_SOURCE": source.strip().translate(_MARKDOWN_PUNCTUATION),
        "FS_CORPUS_EXAMPLE_TARGET": target.strip().translate(_MARKDOWN_PUNCTUATION),
        "FS_CORPUS_GRID": r"`\input{../data/fieldshifter-corpus-matrix.tex}`{=latex}",
    }


def _length_structure_variables(metrics: dict[str, Any] | None) -> dict[str, str]:
    abstract = "<!-- No balanced length results for this edition. -->"
    if metrics is None:
        return {
            "FS_LENGTH_STRUCT_ABSTRACT": abstract,
            "FS_LENGTH_STRUCT_FINDINGS": "The balanced comparison requires a complete dissertation and grant grid.",
            "FS_LENGTH_STRUCT_FIGURE": "<!-- No balanced length structure figure for this edition. -->",
        }
    diss = metrics["stages"]["dissertation"]
    grant = metrics["stages"]["grant"]
    if diss is not None and grant is not None:
        abstract = (
            f"Source and target averages left {diss['remainder_pct']:.1f}% of squared word-count "
            f"dispersion in the remainder for dissertation drafts and {grant['remainder_pct']:.1f}% "
            "for grant proposals."
        )
    descriptions = []
    for stage, label in (("dissertation", "Dissertation length"), ("grant", "Grant proposal length")):
        share = metrics["stages"][stage]
        if share is None:
            descriptions.append(f"{label} was constant across directions.")
            continue
        descriptions.append(
            f"{label} had {share['source_pct']:.1f}% of its squared dispersion in source averages "
            f"and {share['target_pct']:.1f}% in target averages. "
            f"The remainder accounted for {share['remainder_pct']:.1f}%."
        )
    if (pearson := metrics["pearson_r"]) is not None:
        descriptions.append(
            f"Across ordered directions, paired dissertation and grant word counts had "
            f"a Pearson correlation of {pearson:.2f}."
        )
    return {
        "FS_LENGTH_STRUCT_ABSTRACT": abstract,
        "FS_LENGTH_STRUCT_FINDINGS": " ".join(descriptions),
        "FS_LENGTH_STRUCT_FIGURE": (
            f"![{LENGTH_STRUCTURE_CAPTION}](../../output/figures/fieldshift-length-structure.png)"
            "{#fig:fieldshift-length-structure width=98%}"
        ),
    }


def hydrate(project: Path, template: Path) -> None:
    """Run analyses, build the figure set, and hand verified values to Template."""
    from manuscript_corpus import pdf_matrix_tex
    from manuscript_length_structure import complete_length_structure, write_length_figure

    sys.path.insert(0, str(template))
    from infrastructure.rendering.manuscript_injection import (
        EXCLUDED_DOC_FILENAMES,
        substitute_manuscript_text,
        write_resolved_manuscript_tree,
    )

    source = project / "docs" / "manuscript"
    sections = {
        path.name: path.read_text(encoding="utf-8")
        for path in sorted(source.glob("*.md"))
        if path.name not in EXCLUDED_DOC_FILENAMES and path.name != "preamble.md"
    }
    for path in [source / "config.yaml", source / "preamble.md", *source.glob("*.bib")]:
        if path.is_file() and any(
            token.strip().startswith("FS_")
            for token in TOKEN.findall(path.read_text(encoding="utf-8"))
        ):
            raise ValueError(f"Keep measured variables in manuscript sections, not {path.name}.")

    data = project / "output" / "data"
    figures = project / "output" / "figures"
    scripts = project / "scripts"
    field_manifest = json.loads((project / FIELD_INPUT_MANIFEST).read_text(encoding="utf-8"))
    matrix_path = data / MATRIX_FILENAME
    if not matrix_path.is_file():
        raise ValueError("Stage a verified matrix snapshot with render_manuscript.py --matrix-run.")
    _, summary = read_matrix_summary(matrix_path, field_manifest)
    (data / "fieldshifter-corpus-matrix.tex").write_text(pdf_matrix_tex(summary), encoding="utf-8")
    frontmatter = data / "frontmatter"
    frontmatter.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source / "art" / "fieldshifter-cover.png", frontmatter / "fieldshifter-cover.png")
    commands = (
        [scripts / "manuscript_figures.py", "--evidence-dir", data, "--output-dir", figures],
        [scripts / "manuscript_graphical_abstracts.py", "--matrix", matrix_path, "--output-dir", frontmatter],
    )
    for command in commands:
        subprocess.run([sys.executable, *command], cwd=project, stdin=subprocess.DEVNULL, check=True)

    length_structure = complete_length_structure(summary)
    if length_structure is not None:
        (data / "length_structure.json").write_text(
            json.dumps(length_structure, indent=2) + "\n", encoding="utf-8"
        )
        write_length_figure(summary, length_structure, figures, LENGTH_STRUCTURE_CAPTION)

    revision = subprocess.check_output(
        ["git", "--no-optional-locks", "rev-parse", "HEAD"],
        cwd=project, stdin=subprocess.DEVNULL, text=True,
    ).strip()
    roles = _role_comparison(summary)
    evidence = {
        "run_id": summary["run_id"],
        "matrix_summary_sha256": _hash(matrix_path),
        "field_count": len(summary["fields"]),
        "expected_pairs": summary["expected_pairs"],
        "stages": summary["stages"],
        "role_comparison": roles,
    }
    evidence_path = data / "evidence.json"
    evidence_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    values = {"FS_SOURCE_REVISION": revision}
    public_edition = os.environ.get(PUBLIC_EDITION_ENV) == "1"
    values.update(_matrix_variables(summary, roles, public_edition=public_edition))
    values.update(_length_structure_variables(length_structure))
    occurrences = validate_variables(sections, values)
    for name, raw in sections.items():
        text, unresolved = substitute_manuscript_text(raw, values)
        if unresolved or TOKEN.search(text):
            raise ValueError(f"Template left unresolved variables in {name}.")

    variables_path = data / "manuscript_variables.json"
    variables_path.write_text(json.dumps(values, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    destination = write_resolved_manuscript_tree(project, values)
    resolved = {}
    for name in sections:
        path = destination / name
        if TOKEN.search(path.read_text(encoding="utf-8")):
            raise ValueError(f"Resolved manuscript still contains a token in {name}.")
        resolved[name] = _hash(path)

    manifest = {
        "schema": "fieldshifter.manuscript-injection.v1",
        "evidence_sha256": _hash(evidence_path),
        "variables_sha256": _hash(variables_path),
        "variable_count": len(values),
        "occurrence_count": occurrences,
        "sections": {
            name: {"source_sha256": _hash(source / name), "resolved_sha256": digest}
            for name, digest in resolved.items()
        },
    }
    manifest["matrix_summary_sha256"] = evidence["matrix_summary_sha256"]
    manifest["frontmatter"] = {image.name: _hash(image) for image in sorted(frontmatter.glob("*.png"))}
    (data / "manuscript_injection.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"Hydrated {occurrences} occurrences of {len(values)} measured variables.")


if __name__ == "__main__":
    template_root = os.environ.get("TEMPLATE_REPO_ROOT")
    if not template_root:
        raise SystemExit("Run through the pinned Template Stage 03 or set TEMPLATE_REPO_ROOT.")
    hydrate(Path(__file__).resolve().parents[1], Path(template_root).resolve())
