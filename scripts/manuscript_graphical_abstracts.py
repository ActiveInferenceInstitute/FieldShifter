#!/usr/bin/env python3
"""Render three FieldShifter graphical abstracts from the verified study snapshot."""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime
from itertools import combinations, product
from pathlib import Path
from statistics import median, quantiles

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import ListedColormap
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Rectangle
from matplotlib.ticker import FixedLocator, FuncFormatter

PAPER = "#FCF8F3"
INK = "#282225"
MUTED = "#65545B"
RULE = "#D8C7CD"
PALE = "#F0E5E8"
GRID = "#E7DDDE"
WINE = "#971C43"
DARK_WINE = "#691A36"
BLUE = "#21677B"
PALE_BLUE = "#E1EDF0"
SERIF = "DejaVu Serif"
SANS = "DejaVu Sans"
RUN_STAGES = {
    "shift": "Field shift",
    "outline": "Dissertation outline",
    "dissertation": "Dissertation draft",
    "grant": "Grant proposal",
}
EXAMPLE = ("Synthetic_Astronomy", "Synthetic_Cooking")


def read_study(path: Path) -> tuple[dict, dict[str, str]]:
    matrix = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(matrix, dict):
        raise ValueError(f"Expected a JSON object in {path}.")
    fields = {entry["id"]: entry["label"] for entry in matrix["fields"]}
    expected = len(fields) ** 2
    if (
        len(fields) < 2
        or len(fields) != len(matrix["fields"])
        or matrix["expected_pairs"] != expected
    ):
        raise ValueError("The study roster and directed-cohort dimensions disagree.")
    pairs = [(entry["source"], entry["target"]) for entry in matrix["pairs"]]
    if set(pairs) != set(product(fields, repeat=2)) or len(pairs) != expected:
        raise ValueError("The study snapshot must describe every ordered field pair once.")
    for stage in RUN_STAGES:
        measures = matrix["stages"][stage]
        records = [pair["stages"][stage] for pair in matrix["pairs"] if stage in pair["stages"]]
        if measures != {"completed": len(records), "expected": expected}:
            raise ValueError(f"The study snapshot and pair records disagree for {stage}.")
        for record in records:
            if (
                type(record["words"]) is not int
                or record["words"] < 1
                or not math.isfinite(record["seconds"])
                or record["seconds"] < 0
            ):
                raise ValueError(f"Invalid word count or elapsed time for {stage}.")
    return matrix, fields


def example_pair(fields: dict[str, str]) -> tuple[str, str]:
    if all(field in fields for field in EXAMPLE):
        return EXAMPLE
    return tuple(fields)[:2]


def study_footer(matrix: dict) -> str:
    recorded = datetime.fromisoformat(matrix["observed_at"])
    model = matrix["model"].get("served_id") or matrix["model"]["id"]
    return f"Snapshot · {recorded:%Y-%m-%d %H:%M %Z} · {model}"


def text(
    fig: Figure, x: float, y: float, value: str, *, size: float = 10,
    color: str = INK, bold: bool = False, serif: bool = False, **kwargs,
) -> None:
    fig.text(
        x, y, value, fontsize=size, fontfamily=SERIF if serif else SANS,
        color=color, fontweight="bold" if bold else "normal", va="top", **kwargs,
    )


def line(
    fig: Figure, x_start: float, x_end: float, y: float, *, color: str = RULE, thickness: float = 0.65
) -> None:
    fig.add_artist(Line2D(
        [x_start, x_end], [y, y], transform=fig.transFigure, color=color,
        linewidth=thickness, solid_capstyle="butt",
    ))


def box(fig: Figure, x: float, y: float, width: float, height: float, color: str) -> None:
    fig.add_artist(Rectangle((x, y), width, height, transform=fig.transFigure, color=color, lw=0))


def page(subject: str, heading: str, subtitle: str, footer: str) -> Figure:
    fig = Figure(figsize=(7.4, 9.9), facecolor=PAPER)
    FigureCanvasAgg(fig)
    line(fig, 0.064, 0.938, 0.963, color=WINE, thickness=2.0)
    text(fig, 0.064, 0.943, subject.upper(), size=9, color=DARK_WINE, bold=True)
    text(fig, 0.062, 0.904, heading, size=29, serif=True)
    text(fig, 0.065, 0.850, subtitle, size=10.5, color=MUTED)
    line(fig, 0.064, 0.938, 0.047)
    text(fig, 0.065, 0.036, footer, size=7.8, color=MUTED)
    text(fig, 0.936, 0.036, "FIELDSHIFTER", size=7.8, color=DARK_WINE, bold=True, ha="right")
    return fig


def axis_style(axis) -> None:
    for spine in axis.spines.values():
        spine.set_visible(False)
    axis.tick_params(which="both", length=0, labelsize=8.1, colors=MUTED, pad=3)


def orientation_grid(fig: Figure, count: int, example: tuple[int, int]) -> None:
    axis = fig.add_axes((0.098, 0.349, 0.500, 0.376), facecolor=PAPER)
    tiles = [[int(row == column) for column in range(count)] for row in range(count)]
    axis.imshow(tiles, cmap=ListedColormap([GRID, WINE]), vmin=0, vmax=1, interpolation="none")
    labels = [0, *range(4, count - 3, 5), count - 1]
    axis.set_xticks(labels, [f"{index + 1:02d}" for index in labels])
    axis.set_yticks(labels, [f"{index + 1:02d}" for index in labels])
    axis.set_xticks([index - 0.5 for index in range(count + 1)], minor=True)
    axis.set_yticks([index - 0.5 for index in range(count + 1)], minor=True)
    axis.grid(which="minor", color=PAPER, linewidth=0.4)
    axis.set_xlabel("Target field → column", color=INK, fontsize=9.3, labelpad=6)
    axis.set_ylabel("Source field → row", color=INK, fontsize=9.3, labelpad=6)
    axis_style(axis)
    for (row, col), marker, color in ((example, "o", BLUE), (example[::-1], "D", DARK_WINE)):
        axis.plot(col, row, marker, color=color, markersize=7, markeredgecolor=PAPER, markeredgewidth=0.55)


def orientation_example(
    fig: Figure, fields: dict[str, str], example: tuple[int, int], matrix: dict
) -> None:
    names = list(fields.values())
    identities = list(fields)
    entries = {
        (record["source"], record["target"]): record["stages"] for record in matrix["pairs"]
    }

    text(fig, 0.658, 0.716, "Read a transposed pair", size=12.5, serif=True)
    text(fig, 0.661, 0.679, "Swapping row and column\nreverses the question.", size=9.2, color=MUTED)
    observed = [
        entries.get((identities[a], identities[b]), {}).get("outline")
        for a, b in (example, example[::-1])
    ]
    lengths = [result["words"] if result else None for result in observed]
    largest = max((length for length in lengths if length is not None), default=1)
    for index, ((a, b), color, length, mark) in enumerate(zip(
        (example, example[::-1]), (BLUE, DARK_WINE), lengths, ("●", "◆"), strict=True
    )):
        top = 0.619 - index * 0.111
        text(fig, 0.662, top, f"{mark}  ROW {a + 1:02d} · COLUMN {b + 1:02d}", size=8, color=color, bold=True)
        text(fig, 0.662, top - 0.026, f"{names[a]} → {names[b]}", size=10.5, bold=True)
        if length is not None:
            box(fig, 0.662, top - 0.066, 0.253 * length / largest, 0.006, color)
            text(fig, 0.662, top - 0.076, f"{length:,} outline words", size=8.8, color=color)
        else:
            text(fig, 0.662, top - 0.062, "No outline in this snapshot", size=8.3, color=MUTED)

    line(fig, 0.661, 0.937, 0.398)
    box(fig, 0.662, 0.365, 0.015, 0.011, WINE)
    text(fig, 0.687, 0.379, "Same-field cell", size=8.4)
    box(fig, 0.662, 0.339, 0.015, 0.011, GRID)
    text(fig, 0.687, 0.353, "Cross-field cell", size=8.4)


def orientation_page(fields: dict[str, str], matrix: dict) -> Figure:
    names = list(fields.values())
    fig = page(
        "Study design", "The direction is the question",
        "Each cell asks how its source field applies to its target field.",
        study_footer(matrix),
    )
    count = len(fields)
    expected = matrix["expected_pairs"]
    for x, value, label in (
        (0.068, count, "fields"), (0.279, expected, "ordered directions"),
        (0.514, expected - count, "cross-field cells"), (0.763, count, "same-field cells"),
    ):
        text(fig, x, 0.801, f"{value:,}", size=26, color=DARK_WINE, serif=True)
        text(fig, x + 0.002, 0.757, label, size=9.1, color=MUTED)
    source, target = example_pair(fields)
    roster = list(fields)
    forward = roster.index(source), roster.index(target)
    orientation_grid(fig, len(names), forward)
    orientation_example(fig, fields, forward, matrix)

    line(fig, 0.064, 0.937, 0.301)
    text(fig, 0.065, 0.284, "FIELD ROSTER", size=9, color=DARK_WINE, bold=True)
    column_height = (len(names) + 2) // 3
    for index, label in enumerate(names):
        column, row = divmod(index, column_height)
        x = 0.066 + column * 0.298
        y = 0.256 - row * 0.0188
        text(fig, x, y, f"{index + 1:02d}", size=8, color=DARK_WINE, bold=True)
        text(fig, x + 0.040, y, label, size=8.35)
    return fig


def select_case(matrix: dict, fields: dict[str, str]) -> dict:
    example = example_pair(fields)
    return max(
        matrix["pairs"],
        key=lambda row: (len(row["stages"]), (row["source"], row["target"]) == example),
    )


def trace_diagram(fig: Figure, records: dict) -> None:
    stages = (
        ("inputs", "Input framing", "Combine role-labeled excerpts and the shared prompt."),
        ("shift", "Field shift", "State the proposed transfer and falsifiable hypotheses."),
        ("outline", "Dissertation outline", "Develop a study plan from the admitted shift."),
        ("dissertation", "Dissertation draft", "Use the shift and outline to develop and assemble chapters."),
        ("grant", "Grant proposal", "Draft from the outline and dissertation chapter excerpts."),
    )
    text(fig, 0.747, 0.707, "WORDS", size=8.5, color=DARK_WINE, bold=True, ha="right")
    text(fig, 0.924, 0.707, "SECONDS", size=8.5, color=BLUE, bold=True, ha="right")
    line(fig, 0.066, 0.936, 0.685)
    positions = [0.666 - index * 0.059 for index in range(len(stages))]
    for index, ((stage, title, detail), y) in enumerate(zip(stages, positions, strict=True)):
        mark = "◇" if stage == "inputs" else f"{index:02d}"
        text(fig, 0.067, y - 0.002, mark, size=8.7, bold=True, color=WINE)
        text(fig, 0.124, y, title, size=11.2, bold=True)
        text(fig, 0.124, y - 0.024, detail, size=8.5, color=MUTED)
        if stage in records:
            record = records[stage]
            text(fig, 0.747, y - 0.005, f"{record['words']:,}", size=11, color=DARK_WINE, ha="right")
            text(fig, 0.924, y - 0.005, f"{record['seconds']:,.1f}", size=11, color=BLUE, ha="right")
        elif stage != "inputs":
            text(fig, 0.924, y - 0.005, "No verified artifact", size=8.4, color=MUTED, ha="right")
    for upper, lower in zip(positions[:-1], positions[1:], strict=True):
        fig.add_artist(FancyArrowPatch(
            (0.079, upper - 0.019), (0.079, lower + 0.008), transform=fig.transFigure,
            color=WINE, arrowstyle="-|>", mutation_scale=7, linewidth=0.8,
        ))


def trace_shares(fig: Figure, records: dict) -> None:
    line(fig, 0.064, 0.937, 0.376)
    if len(records) != len(RUN_STAGES):
        text(fig, 0.065, 0.355, "Verified artifacts in this pair", size=16.5, serif=True)
        text(
            fig, 0.066, 0.306,
            f"{len(records)} of {len(RUN_STAGES)} verified stage artifacts at this checkpoint.",
            size=10, color=MUTED,
        )
        return
    text(fig, 0.065, 0.355, "Dissertation share of this pair", size=16.5, serif=True)
    text(
        fig, 0.066, 0.320, "Share of totals across the four admitted artifacts.",
        size=9, color=MUTED,
    )
    for y, metric, label, color in (
        (0.280, "words", "Document words", WINE),
        (0.239, "seconds", "Request seconds", BLUE),
    ):
        total = sum(record[metric] for record in records.values())
        text(fig, 0.067, y + 0.008, label, size=9.3)
        if total:
            share = records["dissertation"][metric] / total
            box(fig, 0.296, y - 0.005, 0.522, 0.012, GRID)
            box(fig, 0.296, y - 0.005, 0.522 * share, 0.012, color)
            text(fig, 0.922, y + 0.009, f"{share:.1%}", size=10.5, color=color, bold=True, ha="right")
        else:
            text(fig, 0.296, y + 0.008, "No positive observed total", size=9, color=MUTED)


def workflow_page(matrix: dict, fields: dict[str, str]) -> Figure:
    selected = select_case(matrix, fields)
    records = selected["stages"]
    source, target = selected["source"], selected["target"]
    field_order = list(fields)
    title = f"{fields[source]} → {fields[target]}"
    fig = page(
        "From prompt to evidence", "One direction, four stages",
        "Each stage carries forward specific inputs. The example shows their measured outputs.",
        study_footer(matrix),
    )
    box(fig, 0.065, 0.738, 0.870, 0.066, DARK_WINE)
    size = 17 if len(title) <= 28 else 12
    text(fig, 0.084, 0.778, title, size=size, color=PAPER, bold=True)
    text(
        fig, 0.915, 0.771, f"ROW {field_order.index(source) + 1:02d} · COLUMN {field_order.index(target) + 1:02d}",
        size=8.2, color=PAPER, bold=True, ha="right",
    )
    trace_diagram(fig, records)
    trace_shares(fig, records)

    box(fig, 0.065, 0.077, 0.413, 0.107, PALE)
    text(fig, 0.079, 0.163, "ARTIFACT VERIFICATION", size=8.8, bold=True, color=DARK_WINE)
    text(
        fig, 0.079, 0.137, "Check pair, stage and prerequisites.\nMatch SHA-256 digest and word count.",
        size=8.6, linespacing=1.4,
    )
    box(fig, 0.513, 0.077, 0.422, 0.107, PALE_BLUE)
    text(fig, 0.526, 0.163, "SCIENTIFIC EVALUATION", size=8.8, bold=True, color=BLUE)
    text(
        fig, 0.526, 0.137, "Assess validity, coherence and merit\nwith domain expert review.",
        size=8.6, linespacing=1.4,
    )
    return fig


def extent(values: list[float]) -> tuple[float, float, float, float, float]:
    if len(values) == 1:
        return (values[0],) * 5
    cut = quantiles(values, n=100, method="inclusive")
    return cut[9], cut[24], median(values), cut[74], cut[89]


def tick_numbers(low: float, high: float) -> list[float]:
    log_low, log_high = math.log10(low), math.log10(high)
    floor, ceiling = math.floor(log_low), math.ceil(log_high)
    candidates = [
        multiplier * 10**power for power in range(floor, ceiling + 1) for multiplier in (1, 3)
        if low <= multiplier * 10**power <= high
    ]
    if len(candidates) < 2:
        # Narrow checkpoints need spaced ticks rather than nearly identical observed extrema.
        return [
            float(f"{10 ** (log_low + fraction * (log_high - log_low)):.2g}")
            for fraction in (0.18, 0.5, 0.82)
        ]
    return candidates


def metric_tick(value: float, _position: int) -> str:
    return f"{value / 1000:g}k" if value >= 1000 else f"{value:g}"


def distribution_axis(
    fig: Figure, left: float, samples: dict[str, list[float]], color: str, precision: int
) -> None:
    axis = fig.add_axes((left, 0.257, 0.284, 0.260), facecolor=PAPER)
    values = [value for stage in samples.values() for value in stage]
    use_log = bool(values) and min(values) > 0
    if use_log:
        axis.set_xscale("log")
        low, high = min(values) / 1.6, max(values) * 1.6
        axis.set_xlim(low, high)
        axis.xaxis.set_major_locator(FixedLocator(tick_numbers(low, high)))
        axis.xaxis.set_major_formatter(FuncFormatter(metric_tick))
        axis.minorticks_off()
    else:
        axis.set_xlim(0, max(values, default=1) * 1.05 or 1)
        if not values:
            axis.set_xticks([])
    axis.grid(axis="x", color=GRID, linewidth=0.65)
    for index, stage in enumerate(RUN_STAGES):
        if samples[stage]:
            low, q1, center, q3, high = extent(samples[stage])
            axis.hlines(index, low, high, color=color, linewidth=1.0)
            axis.hlines(index, q1, q3, color=color, linewidth=3.5)
            axis.plot(center, index, "o", markersize=3.4, color=PAPER, markeredgecolor=color, markeredgewidth=1.0)
            axis.annotate(
                f"{center:,.{precision}f}", (center, index), xytext=(0, 5), textcoords="offset points",
                ha="center", va="bottom", fontsize=8, color=color, fontweight="bold",
            )
        else:
            axis.text(
                0.018, index, "No verified output", transform=axis.get_yaxis_transform(),
                color=MUTED, fontsize=8, va="center",
            )
    axis.set_yticks([])
    axis.set_ylim(3.52, -0.52)
    axis_style(axis)


def reciprocal_gaps(matrix: dict, stage: str) -> list[float]:
    words = {
        (pair["source"], pair["target"]): pair["stages"][stage]["words"]
        for pair in matrix["pairs"] if stage in pair["stages"]
    }
    return [
        200 * abs(words[a, b] - words[b, a]) / (words[a, b] + words[b, a])
        for a, b in combinations((entry["id"] for entry in matrix["fields"]), 2)
        if (a, b) in words and (b, a) in words
    ]


def results_page(matrix: dict) -> Figure:
    expected = matrix["expected_pairs"]
    counts = {stage: matrix["stages"][stage]["completed"] for stage in RUN_STAGES}
    verified = sum(counts.values())
    planned = expected * len(RUN_STAGES)
    fig = page(
        "Generation results", "Coverage, length and time",
        "Counts describe verified documents. Length and time describe the outputs in the snapshot.",
        study_footer(matrix),
    )
    state = "Complete stage coverage" if verified == planned else "Partial stage coverage"
    text(fig, 0.064, 0.797, f"{verified:,} / {planned:,}", size=28, color=DARK_WINE, serif=True)
    text(fig, 0.066, 0.746, "verified planned outputs", size=10, color=MUTED)
    text(fig, 0.936, 0.784, state, size=10, color=BLUE, bold=True, ha="right")
    for index, stage in enumerate(RUN_STAGES):
        x = 0.066 + index * 0.220
        count = counts[stage]
        box(fig, x, 0.657, 0.196, 0.005, GRID)
        box(fig, x, 0.657, 0.196 * count / expected, 0.005, WINE)
        text(fig, x, 0.706, RUN_STAGES[stage], size=8.6, bold=True)
        text(fig, x, 0.682, f"{count:,} / {expected:,}", size=8.9, color=DARK_WINE)

    line(fig, 0.064, 0.938, 0.627)
    text(fig, 0.065, 0.603, "Measured distributions", size=17, serif=True)
    text(fig, 0.066, 0.561, "Dot median  ·  thick line middle 50%  ·  thin line 10th–90th percentile", size=9, color=MUTED)
    text(fig, 0.312, 0.530, "Words per document", size=9.8, bold=True, color=WINE)
    text(fig, 0.641, 0.530, "Recorded seconds", size=9.8, bold=True, color=BLUE)
    rows = matrix["pairs"]
    for field, left, color, precision in (("words", 0.311, WINE, 0), ("seconds", 0.640, BLUE, 1)):
        samples = {
            stage: [pair["stages"][stage][field] for pair in rows if stage in pair["stages"]]
            for stage in RUN_STAGES
        }
        distribution_axis(fig, left, samples, color, precision)
    for index, stage in enumerate(RUN_STAGES):
        y = 0.497 - index * 0.0645
        text(fig, 0.065, y, RUN_STAGES[stage], size=9.1)
        text(fig, 0.066, y - 0.019, f"n = {counts[stage]:,}", size=8.1, color=MUTED)

    text(
        fig, 0.065, 0.224,
        "A panel uses a log scale when all its plotted values are positive.\n"
        "Assembled outputs sum accepted request times.",
        size=8.7, color=MUTED, linespacing=1.3,
    )
    line(fig, 0.065, 0.937, 0.181)
    text(fig, 0.065, 0.158, "WORD-COUNT GAPS BETWEEN OPPOSITE DIRECTIONS", size=8.7, color=BLUE, bold=True)
    for x, stage in ((0.066, "dissertation"), (0.510, "grant")):
        gaps = reciprocal_gaps(matrix, stage)
        text(fig, x, 0.131, RUN_STAGES[stage], size=9.0, bold=True)
        if gaps:
            detail = f"{median(gaps):.1f}% median gap · {len(gaps):,} reciprocal pairs"
        else:
            detail = "0 pairs with both directions verified"
        text(fig, x, 0.109, detail, size=8.8, color=INK)
    text(
        fig, 0.066, 0.078, "Absolute word-count difference divided by the two directions’ mean.",
        size=8.4, color=MUTED,
    )
    return fig


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    matrix, fields = read_study(args.matrix)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    pages = (orientation_page(fields, matrix), workflow_page(matrix, fields), results_page(matrix))
    for index, figure in enumerate(pages, 1):
        output = args.output_dir / f"fieldshift-abstract-{index:02d}.png"
        figure.savefig(output, dpi=215, facecolor=PAPER)


if __name__ == "__main__":
    main()
