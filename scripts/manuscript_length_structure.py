"""Describe text volume across the complete directed cohort."""

from __future__ import annotations

import json
import math
from itertools import product
from pathlib import Path
from statistics import correlation, fmean

DOCUMENTS = {"dissertation": "Dissertation drafts", "grant": "Grant proposals"}
ROLE_NAMES = ("Source average", "Target average", "Remainder")
ROLE_COLORS = ("#7E2949", "#2A6C70", "#E5C78D")
FIGURE_STEM = "fieldshift-length-structure"


def _role_shares(rows: list[list[int]]) -> dict[str, float] | None:
    """Compute orthogonal sums of squares of a balanced matrix in word units."""
    side = len(rows)
    grand = fmean(value for row in rows for value in row)
    source = [fmean(row) - grand for row in rows]
    target = [fmean(column) - grand for column in zip(*rows, strict=True)]
    remainder = (
        value - grand - source[i] - target[j]
        for i, row in enumerate(rows)
        for j, value in enumerate(row)
    )
    sums = (
        side * math.fsum(value**2 for value in source),
        side * math.fsum(value**2 for value in target),
        math.fsum(value**2 for value in remainder),
    )
    total = math.fsum((value - grand)**2 for row in rows for value in row)
    if not total:
        return None
    if not math.isclose(math.fsum(sums), total, rel_tol=1e-10):
        raise ValueError("Balanced length components did not reconstruct total squared dispersion.")
    return dict(zip(("source_pct", "target_pct", "remainder_pct"),
                    (round(100 * subtotal / total, 1) for subtotal in sums), strict=True))


def complete_length_structure(summary: dict | None) -> dict | None:
    """Return display-ready measures only when both document grids are complete."""
    if summary is None:
        return None
    fields = [record["id"] for record in summary["fields"]]
    coordinates = {(pair["source"], pair["target"]): pair["stages"] for pair in summary["pairs"]}
    if len(fields) < 2 or coordinates.keys() != set(product(fields, repeat=2)):
        return None
    if any(stage not in documents for documents in coordinates.values() for stage in DOCUMENTS):
        return None
    matrices = {
        stage: [[coordinates[source, target][stage]["words"] for target in fields] for source in fields]
        for stage in DOCUMENTS
    }
    volumes = {stage: [value for row in rows for value in row] for stage, rows in matrices.items()}
    diss, grants = volumes.values()
    pearson = round(correlation(diss, grants), 2) if len(set(diss)) > 1 and len(set(grants)) > 1 else None
    return {
        "schema": "fieldshifter.length-structure.v1",
        "fields": len(fields),
        "matched_pairs": len(coordinates),
        "stages": {stage: _role_shares(rows) for stage, rows in matrices.items()},
        "pearson_r": pearson,
    }


def write_length_figure(summary: dict, metrics: dict, directory: Path, caption: str) -> None:
    """Show role decomposition and same-pair length association in one figure."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.ticker import FuncFormatter, MultipleLocator, PercentFormatter

    pairs = summary["pairs"]
    lengths = {stage: [pair["stages"][stage]["words"] for pair in pairs] for stage in DOCUMENTS}
    fig = Figure(figsize=(7.4, 3.55), facecolor="#FFFCF8")
    FigureCanvasAgg(fig)
    fig.text(.02, .978, "Structure in draft length", fontsize=15, weight="bold",
             va="top", color="#2A2425")
    fig.text(.02, .893, "Balanced field roles and the two documents written for each direction",
             fontsize=9.4, va="top", color="#594E4E")
    bars = fig.add_axes((.085, .30, .379, .42), facecolor="#FFFCF8")
    bars.set_title("A   Share of squared length dispersion", loc="left",
                   fontsize=9.8, weight="bold", pad=10)
    bars.set_xlim(0, 100)
    bars.set_ylim(-.54, 1.46)
    bars.xaxis.set_major_locator(MultipleLocator(25))
    bars.xaxis.set_major_formatter(PercentFormatter(decimals=0))
    bars.grid(axis="x", linewidth=.55, color="#E6DFD8")
    bars.set_axisbelow(True)
    bars.set_yticks([])
    for idx, (stage, label) in enumerate(DOCUMENTS.items()):
        y = 1 - idx
        bars.text(0, y + .29, label, fontsize=8.1, color="#2A2425")
        shares = metrics["stages"][stage]
        if shares is None:
            bars.text(0, y - .07, "Constant word counts", fontsize=8, color="#594E4E")
            continue
        start = 0.0
        for value, color in zip(shares.values(), ROLE_COLORS, strict=True):
            bars.barh(y, value, left=start, height=.22, color=color, edgecolor="#FFFCF8", linewidth=.4)
            if value >= 18:
                contrast = "#2A2425" if color == ROLE_COLORS[-1] else "#FFFFFF"
                bars.text(start + value / 2, y, f"{value:.1f}%", color=contrast,
                          va="center", ha="center", weight="bold", fontsize=7.4)
            start += value
    for index, (role, color) in enumerate(zip(ROLE_NAMES, ROLE_COLORS, strict=True)):
        x = .085 + .143 * index
        fig.text(x, .14, "■", fontsize=8.4, color=color)
        fig.text(x + .018, .141, role, fontsize=7.4, color="#2A2425")
    bars.tick_params(axis="x", length=0, labelsize=7.2, pad=3, colors="#594E4E")

    points = fig.add_axes((.602, .295, .312, .425), facecolor="#FFFCF8")
    points.set_title("B   Same-pair word counts", loc="left",
                     fontsize=9.8, weight="bold", pad=10)
    points.scatter(lengths["dissertation"], lengths["grant"], s=9, alpha=.24,
                   color="#7E2949", edgecolors="none")
    points.xaxis.set_major_locator(MultipleLocator(2000))
    points.yaxis.set_major_locator(MultipleLocator(400))
    thousands = FuncFormatter(lambda value, _: f"{value / 1000:g}k")
    points.xaxis.set_major_formatter(thousands)
    points.yaxis.set_major_formatter(thousands)
    points.set(xlabel="Dissertation words", ylabel="Grant proposal words")
    points.xaxis.label.set_fontsize(8)
    points.yaxis.label.set_fontsize(8)
    points.grid(linewidth=.55, color="#E6DFD8")
    points.set_axisbelow(True)
    points.tick_params(length=0, labelsize=7.2, pad=3, colors="#594E4E")
    pearson = metrics["pearson_r"]
    descriptor = f"Pearson r = {pearson:.2f}" if pearson is not None else "Pearson r undefined"
    fig.text(.602, .14, f"{metrics['matched_pairs']:,} directions  ·  {descriptor}",
             fontsize=7.7, color="#594E4E")
    for axes in (bars, points):
        axes.spines[["top", "right", "left"]].set_visible(False)
        axes.spines["bottom"].set_color("#C3B9B4")

    filename = f"{FIGURE_STEM}.png"
    fig.savefig(directory / filename, dpi=320, metadata={"Title": "Structure in draft length",
                                                        "Description": caption})
    registry_path = directory / "figure_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry["figures"].append({
        "label": f"fig:{FIGURE_STEM}",
        "filename": filename,
        "caption": caption,
        "generated_by": "scripts/manuscript_length_structure.py",
        "metadata": {"alt_text": "Two stacked role-dispersion bars and a same-pair word-count scatterplot."},
    })
    registry_path.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
