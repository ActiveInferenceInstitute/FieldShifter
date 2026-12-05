#!/usr/bin/env python3
"""Render the measured FieldShifter manuscript figures and their Template registry."""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from statistics import median, quantiles
from typing import Any

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, LogLocator, MaxNLocator, NullLocator

MATRIX_STAGES = {
    "shift": "Domain shift",
    "outline": "PhD outline",
    "dissertation": "Dissertation",
    "grant": "Grant proposal",
}
STUDY_INK = "#292522"
STUDY_MUTED = "#645650"
STUDY_TEAL = "#21595B"
STUDY_BURGUNDY = "#A42343"
STUDY_RULE = "#D8C7BF"
STUDY_GRID = "#E9DFD9"
MATRIX_STYLES = (
    ("#688270", "--"),
    ("#846A47", ":"),
    (STUDY_TEAL, "-"),
    (STUDY_BURGUNDY, "-."),
)
Pair = tuple[str, str]


@dataclass(frozen=True)
class Chart:
    figure: Figure
    stem: str
    title: str
    caption: str
    alt_text: str


@dataclass(frozen=True)
class MatrixEvidence:
    fields: tuple[str, ...]
    labels: tuple[str, ...]
    expected: int
    words: dict[str, dict[Pair, int]]
    seconds: dict[str, dict[Pair, float]]


def _study_figure(title: str, subtitle: str, *, height: float) -> Figure:
    figure = Figure(figsize=(7.2, height), facecolor="white")
    FigureCanvasAgg(figure)
    figure.text(
        0.049, 0.946, title, color=STUDY_INK, fontsize=16, family="DejaVu Serif", va="top"
    )
    figure.text(0.050, 0.858, subtitle, color=STUDY_MUTED, fontsize=8.7, va="top")
    figure.add_artist(
        Line2D(
            (0.05, 0.95), (0.814, 0.814), transform=figure.transFigure,
            color=STUDY_RULE, linewidth=0.65,
        )
    )
    return figure


def _study_axes(axes: Any) -> None:
    axes.set_axisbelow(True)
    axes.tick_params(axis="both", length=0, colors=STUDY_MUTED, labelsize=8, pad=4)
    for spine in axes.spines.values():
        spine.set_visible(False)


def _study_note(figure: Figure, note: str) -> None:
    figure.text(0.05, 0.037, note, color=STUDY_MUTED, fontsize=7.8, va="bottom")


def _read_matrix(path: Path) -> MatrixEvidence:
    summary = json.loads(path.read_text(encoding="utf-8"))
    if summary["schema"] != "fieldshifter.matrix-summary.v1":
        raise ValueError("unsupported matrix summary schema")
    fields = tuple(row["id"] for row in summary["fields"])
    labels = tuple(row["label"] for row in summary["fields"])
    expected = summary["expected_pairs"]
    if (
        not fields
        or not all(isinstance(value, str) and value.strip() for value in (*fields, *labels))
        or len(fields) != len(set(fields))
        or type(expected) is not int
        or expected != len(fields) ** 2
    ):
        raise ValueError("matrix summary must identify a unique field roster and square denominator")
    words: dict[str, dict[Pair, int]] = {stage: {} for stage in MATRIX_STAGES}
    seconds: dict[str, dict[Pair, float]] = {stage: {} for stage in MATRIX_STAGES}
    field_ids = set(fields)
    seen = set()
    for row in summary["pairs"]:
        pair = row["source"], row["target"]
        if pair in seen or not set(pair) <= field_ids:
            raise ValueError(f"matrix summary contains an invalid or repeated ordered pair: {pair}")
        seen.add(pair)
        for stage, observed in row["stages"].items():
            if stage not in MATRIX_STAGES:
                raise ValueError(f"unknown matrix stage: {stage}")
            word_count, elapsed = observed["words"], observed["seconds"]
            if (
                type(word_count) is not int
                or word_count <= 0
                or type(elapsed) not in (int, float)
                or not math.isfinite(elapsed)
                or elapsed < 0
            ):
                raise ValueError(f"invalid {stage} word count or runtime for {pair}")
            words[stage][pair] = word_count
            seconds[stage][pair] = elapsed
    for stage in MATRIX_STAGES:
        totals = summary["stages"][stage]
        if (
            type(totals["expected"]) is not int
            or totals["expected"] != expected
            or type(totals["completed"]) is not int
            or totals["completed"] != len(words[stage])
        ):
            raise ValueError(f"matrix summary {stage} totals disagree with the recorded pairs")
    return MatrixEvidence(fields, labels, expected, words, seconds)


def _role_comparison(evidence: MatrixEvidence) -> Chart:
    title = "Draft lengths by pairing type"
    figure = _study_figure(
        title, "Same-field pairs sit on the diagonal. Cross-field pairs include both directions.",
        height=3.30,
    )
    descriptions = []
    groups = (
        (True, "Same field", STUDY_BURGUNDY, "o"),
        (False, "Different fields", STUDY_TEAL, "D"),
    )
    for column, stage in enumerate(("dissertation", "grant")):
        axes = figure.add_axes((0.215 + column * 0.39, 0.275, 0.27, 0.43))
        label = MATRIX_STAGES[stage]
        axes.set_title(label, color=STUDY_INK, fontsize=9, fontweight="semibold", loc="left", pad=8)
        axes.set_yticks((0, 1), (groups[0][1], groups[1][1]))
        axes.set_ylim(1.48, -0.48)
        axes.set_xlabel("Words", color=STUDY_MUTED, fontsize=8, labelpad=5)
        axes.xaxis.set_major_locator(MaxNLocator(3, integer=True))
        axes.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.0f}"))
        axes.grid(axis="x", color=STUDY_GRID, linewidth=0.6)
        _study_axes(axes)
        axes.tick_params(axis="y", labelleft=column == 0)

        visible = []
        for row, (same_field, role, color, marker) in enumerate(groups):
            values = tuple(
                count for (source, target), count in evidence.words[stage].items()
                if (source == target) == same_field
            )
            if not values:
                axes.text(
                    0.03, row, "No outputs", transform=axes.get_yaxis_transform(),
                    va="center", color=STUDY_MUTED, fontsize=8,
                )
                descriptions.append(f"{label}, {role.lower()}: n=0")
                continue
            if len(values) >= 4:
                low, high = _interval(values)
                q1, _, q3 = quantiles(values, n=4, method="inclusive")
                axes.hlines(row, low, high, color=color, lw=0.9)
                axes.hlines(row, q1, q3, color=color, lw=4, alpha=0.55)
                visible.extend((low, high))
            else:
                axes.scatter(values, [row] * len(values), color=color, s=9, alpha=0.4)
                visible.extend(values)
            midpoint = median(values)
            axes.scatter(
                midpoint, row, color=color, marker=marker, s=34,
                edgecolors="white", linewidths=0.75, zorder=3,
            )
            formatted = f"{midpoint:,.1f}".removesuffix(".0")
            axes.text(
                1.04, row, f"{formatted}\n$n$ = {len(values):,}", color=color,
                transform=axes.get_yaxis_transform(), va="center", fontsize=8.2,
            )
            descriptions.append(f"{label}, {role.lower()}: n={len(values):,}, median {formatted} words")
        if visible:
            span = max(visible) - min(visible)
            pad = max(span * 0.14, 1)
            axes.set_xlim(max(0, min(visible) - pad), max(visible) + pad)
        else:
            axes.set_xticks([])
    _study_note(
        figure,
        "Markers show medians. Thick lines span the middle half. Thin lines span the 10th–90th percentiles.\n"
        "Groups with fewer than four outputs show observed points alongside the median.",
    )
    return Chart(
        figure,
        "fieldshift-matrix-role_comparison",
        title,
        "Word counts for same-field and cross-field pairs on stage-specific scales. "
        "Markers show medians, thick lines span the interquartile range, and thin lines span "
        "the 10th–90th percentiles.",
        ". ".join(descriptions) + ".",
    )


def _matrix_coverage(evidence: MatrixEvidence) -> Chart:
    title = "Which pairings produce longer texts?"
    figure = _study_figure(
        title,
        "Cells show percentage differences from each stage median. Rows are sources, columns are targets.",
        height=4.30,
    )
    size = len(evidence.fields)
    divisions = min(size - 1, 6)
    ticks = [round(index * (size - 1) / max(1, divisions)) for index in range(divisions + 1)]
    tick_labels = [str(index + 1) for index in ticks]
    colormap = LinearSegmentedColormap.from_list(
        "matrix_deviation", (STUDY_TEAL, "#FBF7F1", STUDY_BURGUNDY)
    ).with_extremes(bad="#D6D5D6")
    stages = ("dissertation", "grant")
    matrices = {}
    medians = {}
    for stage in stages:
        observed = evidence.words[stage]
        center = median(observed.values()) if observed else math.nan
        medians[stage] = center
        matrices[stage] = [
            [100 * (observed.get((source, target), math.nan) / center - 1)
             for target in evidence.fields]
            for source in evidence.fields
        ]
    deviations = [
        deviation
        for matrix in matrices.values()
        for row in matrix
        for deviation in row
        if math.isfinite(deviation)
    ]
    absolute = [abs(value) for value in deviations]
    # A shared robust limit preserves texture and signals saturation on the legend.
    edge = (
        quantiles(absolute, n=100, method="inclusive")[97]
        if len(absolute) >= 50
        else max(absolute, default=1)
    )
    limit = max(1, math.ceil(edge))
    above_limit = max(deviations, default=0) > limit
    below_limit = min(deviations, default=0) < -limit
    extension = {
        (False, False): "neither", (False, True): "max",
        (True, False): "min", (True, True): "both",
    }[below_limit, above_limit]
    ranges = []
    for column, stage in enumerate(stages):
        left = 0.116 + column * 0.45
        bottom, width = 0.206, 0.292
        height = width * figure.get_figwidth() / figure.get_figheight()
        matrix = matrices[stage]
        axes = figure.add_axes((left, bottom, width, height))
        image = axes.imshow(matrix, cmap=colormap, vmin=-limit, vmax=limit, interpolation="none")
        axes.scatter(
            range(size), range(size), marker="s", facecolors="none", edgecolors="#5A4D48",
            s=(width * 72 * figure.get_figwidth() * 0.76 / size) ** 2,
            linewidths=0.38, alpha=0.56,
        )
        target = figure.add_axes((left, bottom + height + 0.008, width, 0.026))
        source = figure.add_axes((left + width + 0.006, bottom, 0.019, height))
        target.imshow(
            [[_finite_median(column_values) for column_values in zip(*matrix, strict=True)]],
            cmap=colormap, vmin=-limit, vmax=limit, aspect="auto", interpolation="none",
        )
        source.imshow(
            [[_finite_median(row)] for row in matrix],
            cmap=colormap, vmin=-limit, vmax=limit, aspect="auto", interpolation="none",
        )
        target.set_axis_off()
        source.set_axis_off()
        observed = evidence.words[stage]
        label = MATRIX_STAGES[stage]
        center_label = f"{medians[stage]:,.1f}".removesuffix(".0")
        detail = f"{center_label} words median" if observed else "no observations"
        figure.text(
            left, 0.777, f"{label} · {detail}", color=STUDY_INK, fontsize=9,
            fontweight="semibold",
        )
        figure.text(left, 0.742, "Target medians", color=STUDY_MUTED, fontsize=7.5)
        figure.text(
            left + width + 0.031, bottom + height / 2, "Source medians",
            rotation=-90, va="center", color=STUDY_MUTED, fontsize=7.5,
        )
        ranges.append(
            f"{label}: {len(observed):,} of {evidence.expected:,} artifacts ({detail})"
        )
        axes.set_xticks(ticks, tick_labels)
        axes.set_yticks(ticks, tick_labels)
        _study_axes(axes)
        if not observed:
            axes.text(
                0.5, 0.5, "No completed outputs", ha="center", va="center",
                transform=axes.transAxes, color=STUDY_MUTED, fontsize=8,
            )
    legend = figure.add_axes((0.311, 0.101, 0.378, 0.022))
    bar = figure.colorbar(
        image, cax=legend, orientation="horizontal", extend=extension,
        ticks=(-limit, 0, limit),
    )
    bar.set_ticklabels((f"−{limit}%", "Stage median", f"+{limit}%"))
    bar.outline.set_visible(False)
    bar.ax.tick_params(length=0, labelsize=8, colors=STUDY_MUTED, pad=3)
    _study_note(
        figure,
        "Gray marks missing observations. Outlined cells are self-pairs. Legend ends mark color limits.",
    )
    return Chart(
        figure,
        "fieldshift-matrix-coverage",
        title,
        "Dissertation and grant text lengths relative to each stage median on a shared percent scale. "
        "Top and right strips summarize target and source medians.",
        f"Two {size}-by-{size} grids with source rows and target columns. "
        f"{'. '.join(ranges)}. Outlined diagonal cells identify self-pairs. Gray indicates "
        "missing observations. Values outside "
        f"±{limit}% use the end colors of the scale.",
    )


def _finite_median(values: list[float] | tuple[float, ...]) -> float:
    observed = [value for value in values if math.isfinite(value)]
    return median(observed) if observed else math.nan


def _interval(values: tuple[int | float, ...]) -> tuple[float, float]:
    if len(values) == 1:
        return values[0], values[0]
    cuts = quantiles(values, n=10, method="inclusive")
    return cuts[0], cuts[-1]


def _ecdf(axes: Any, values: tuple[int | float, ...], color: str, style: str) -> None:
    ordered = sorted(values)
    percentages = [100 * index / len(ordered) for index in range(len(ordered) + 1)]
    axes.step([ordered[0], *ordered], percentages, where="post", color=color, linestyle=style, lw=1.4)
    axes.scatter(median(ordered), 50, color=color, edgecolors="white", linewidths=0.55, s=17, zorder=4)


def _ecdf_axes(axes: Any) -> None:
    axes.set_ylim(0, 102)
    axes.set_yticks((0, 25, 50, 75, 100))
    axes.grid(axis="y", color=STUDY_GRID, linewidth=0.6)
    _study_axes(axes)


def _matrix_distributions(evidence: MatrixEvidence) -> Chart:
    title = "How much the stages write and how long they take"
    figure = _study_figure(
        title, "Cumulative distributions show the fraction of artifacts at or below each value.",
        height=3.55,
    )
    words = {stage: tuple(values.values()) for stage, values in evidence.words.items()}
    seconds = {
        stage: tuple(value for value in values.values() if value > 0)
        for stage, values in evidence.seconds.items()
    }
    reports = []
    for column, (metric, heading, unit) in enumerate(
        ((words, "Text generated", "Words per artifact"),
         (seconds, "Model requests", "Summed accepted-call time (s)"))
    ):
        axes = figure.add_axes((0.114 + column * 0.44, 0.30, 0.38, 0.40))
        all_values = tuple(value for observed in metric.values() for value in observed)
        axes.set_xscale("log")
        axes.set_xlim(min(all_values, default=1) * 0.8, max(all_values, default=10) * 1.23)
        axes.xaxis.set_major_locator(LogLocator(base=10, subs=(1, 2, 5)))
        axes.xaxis.set_major_formatter(
            FuncFormatter(lambda value, _: f"{value / 1_000:g}k" if value >= 1_000 else f"{value:g}")
        )
        axes.xaxis.set_minor_locator(NullLocator())
        _ecdf_axes(axes)
        axes.set_title(heading, color=STUDY_INK, fontsize=9, fontweight="semibold", loc="left", pad=7)
        axes.set_xlabel(f"{unit} · log scale", color=STUDY_MUTED, fontsize=8, labelpad=5)
        if column:
            axes.tick_params(labelleft=False)
        else:
            axes.set_ylabel("Cumulative share (%)", color=STUDY_MUTED, fontsize=8)
        for stage, (color, style) in zip(MATRIX_STAGES, MATRIX_STYLES, strict=True):
            if metric[stage]:
                _ecdf(axes, metric[stage], color, style)
        if not all_values:
            axes.text(
                0.5, 0.5, "No observations", color=STUDY_MUTED, fontsize=8, ha="center",
                transform=axes.transAxes,
            )
        reports.append(
            ". ".join(
                f"{label}: n={len(observed)}, median {median(observed):.2f}"
                if observed else f"{label}: n=0 observations"
                for label, observed in zip(MATRIX_STAGES.values(), metric.values(), strict=True)
            )
        )
    handles = []
    for (stage, label), (color, style) in zip(MATRIX_STAGES.items(), MATRIX_STYLES, strict=True):
        count = len(words[stage])
        timed = len(seconds[stage])
        count_label = f"{count:,}" if count == timed else f"{count:,}/{timed:,}"
        handles.append(Line2D([], [], color=color, linestyle=style, label=f"{label} ({count_label})"))
    figure.legend(
        handles=handles, ncols=4, loc="lower center", bbox_to_anchor=(0.50, 0.105),
        frameon=False, labelcolor=STUDY_INK, fontsize=7.8,
        handlelength=2.5, columnspacing=1.35,
    )
    _study_note(
        figure,
        "Dots mark medians. Counts give text/time n when unequal. Timing includes positive values only.",
    )
    return Chart(
        figure,
        "fieldshift-matrix-distributions",
        title,
        "Cumulative distributions of artifact words and summed accepted-call time by stage. "
        "Dots mark medians on logarithmic x-axes.",
        f"Word counts: {reports[0]}. Summed request seconds: {reports[1]}. "
        "Zero timing values, if present, do not appear on the logarithmic axis.",
    )


def _reciprocal_gaps(
    fields: tuple[str, ...], words: dict[Pair, int]
) -> dict[Pair, float]:
    gaps = {}
    for left, right in combinations(fields, 2):
        forward = words.get((left, right))
        reverse = words.get((right, left))
        if forward is not None and reverse is not None:
            gaps[left, right] = 200 * (forward - reverse) / (forward + reverse)
    return gaps


def _field_gaps(gaps: dict[Pair, float]) -> dict[str, list[float]]:
    differences: dict[str, list[float]] = {}
    for (left, right), gap in gaps.items():
        differences.setdefault(left, []).append(gap)
        differences.setdefault(right, []).append(-gap)
    return differences


def _matrix_balance(evidence: MatrixEvidence) -> Chart:
    title = "How much does reversing direction change length?"
    figure = _study_figure(
        title, "Each comparison uses two drafts of the same type, with source and target reversed.",
        height=3.75,
    )
    stages = ("dissertation", "grant")
    gaps = {
        stage: _reciprocal_gaps(evidence.fields, evidence.words[stage])
        for stage in stages
    }
    data = {stage: _field_gaps(gaps[stage]) for stage in stages}
    median_gaps = {
        field: max(abs(median(rows[field])) for rows in data.values() if field in rows)
        for field in evidence.fields
        if any(field in rows for rows in data.values())
    }
    fields = sorted(median_gaps, key=median_gaps.get, reverse=True)[:8]
    labels = dict(zip(evidence.fields, evidence.labels, strict=True))
    intervals = {
        stage: {field: _interval(tuple(rows[field])) for field in fields if field in rows}
        for stage, rows in data.items()
    }
    edge = max(
        (abs(x) for rows in intervals.values() for segment in rows.values() for x in segment),
        default=1,
    )
    overall = figure.add_axes((0.113, 0.268, 0.322, 0.423))
    profile = figure.add_axes((0.654, 0.268, 0.291, 0.423))
    _ecdf_axes(overall)
    overall.set_xlim(
        0, max(1, max((abs(value) for stage in stages for value in gaps[stage].values()), default=0) * 1.04)
    )
    overall.set_title("All matched pairs", color=STUDY_INK, fontsize=9, fontweight="semibold", loc="left", pad=7)
    overall.set_xlabel("Absolute relative difference (%)", fontsize=8, color=STUDY_MUTED)
    overall.set_ylabel("Cumulative share (%)", fontsize=8, color=STUDY_MUTED)
    overall.xaxis.set_major_locator(MaxNLocator(5))
    profile.set_xlim(-max(1, edge * 1.06), max(1, edge * 1.06))
    profile.set_ylim(max(len(fields) - 0.5, 0.5), -0.5)
    profile.set_yticks(range(len(fields)), [labels[field] for field in fields])
    profile.xaxis.set_major_locator(MaxNLocator(5, symmetric=True))
    profile.set_title(
        "Largest field medians", color=STUDY_INK, fontsize=9, fontweight="semibold", loc="left",
        pad=7,
    )
    profile.set_xlabel("Relative difference (%) · source minus target", fontsize=8, color=STUDY_MUTED)
    profile.grid(axis="x", color=STUDY_GRID, linewidth=0.6)
    profile.axvline(0, color=STUDY_RULE, linewidth=1.0)
    _study_axes(profile)
    matches = []
    handles = []
    for stage, (color, style), marker, offset in zip(
        stages, MATRIX_STYLES[2:], ("o", "D"), (-0.13, 0.13), strict=True
    ):
        observed = gaps[stage]
        if observed:
            _ecdf(overall, tuple(abs(value) for value in observed.values()), color, style)
        for position, field in enumerate(fields):
            if field in intervals[stage]:
                low, high = intervals[stage][field]
                profile.hlines(position + offset, low, high, color=color, lw=0.9, alpha=0.67)
                profile.scatter(
                    median(data[stage][field]), position + offset,
                    color=color, marker=marker, s=14, linewidths=0, zorder=3,
                )
        pair_count = len(observed)
        matches.append(f"{MATRIX_STAGES[stage]}: {pair_count:,} matched unordered pairs")
        handles.append(
            Line2D(
                [], [], color=color, linestyle=style, marker=marker, markersize=3.3,
                label=f"{MATRIX_STAGES[stage]} ({pair_count:,} pairs)",
            )
        )
    if not fields:
        for axes in (overall, profile):
            axes.text(
                0.5, 0.58, "No reciprocal matches", color=STUDY_MUTED, fontsize=8, ha="center",
                transform=axes.transAxes,
            )
    figure.legend(
        handles=handles, ncols=2, loc="lower center", bbox_to_anchor=(0.5, 0.103),
        frameon=False, labelcolor=STUDY_INK, fontsize=8, columnspacing=2,
    )
    _study_note(
        figure,
        "Field markers show medians and lines span the 10th–90th percentiles across matched counterparts.\n"
        "Each gap is scaled by the mean of its two lengths. Self-pairs are excluded.",
    )
    return Chart(
        figure,
        "fieldshift-matrix-balance",
        title,
        "Absolute reciprocal word-count differences for all matched pairs, and signed profiles "
        "for the eight fields with largest absolute stage medians.",
        "Positive differences indicate longer texts when the field is the source. "
        f"Self-pairs and unmatched directions are excluded. {'. '.join(matches)}.",
    )


def _write_figures(charts: tuple[Chart, ...], directory: Path, *, vector_pdf: bool) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    entries = []
    for chart in charts:
        png = f"{chart.stem}.png"
        chart.figure.savefig(
            directory / png, dpi=320, metadata={"Title": chart.title, "Description": chart.alt_text}
        )
        if vector_pdf:
            chart.figure.savefig(
                directory / f"{chart.stem}.pdf",
                metadata={"Title": chart.title, "Subject": chart.alt_text, "CreationDate": None},
            )
        entries.append(
            {
                "label": f"fig:{chart.stem}",
                "filename": png,
                "caption": chart.caption,
                "generated_by": "scripts/manuscript_figures.py",
                "metadata": {"alt_text": chart.alt_text},
            }
        )
        chart.figure.clear()
    registry = {"schema_version": "template-infrastructure-figure-registry-v1", "figures": entries}
    (directory / "figure_registry.json").write_text(
        json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument(
        "--pdf", action="store_true", help="also export standalone vector PDF figures"
    )
    args = parser.parse_args()
    try:
        matrix = _read_matrix(args.evidence_dir / "matrix_summary.json")
        charts = (
            _role_comparison(matrix), _matrix_coverage(matrix),
            _matrix_distributions(matrix), _matrix_balance(matrix),
        )
        _write_figures(charts, args.output_dir, vector_pdf=args.pdf)
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.exit(2, f"Figure generation failed: {error}\n")


if __name__ == "__main__":
    main()
