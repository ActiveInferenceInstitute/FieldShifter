"""Bind the browser and print matrix to verified document coordinates."""

from __future__ import annotations

from itertools import product
from pathlib import Path

DOCUMENT_STAGES = ("dissertation", "grant")
TEX_ESCAPES = {
    "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
    "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    "\\": r"\textbackslash{}",
}


def document_pairs(summary: dict):
    """Use the displayed roster order for both HTML paths and PDF annotations."""
    fields = summary["fields"]
    entries = {(entry["source"], entry["target"]): entry["stages"] for entry in summary["pairs"]}
    for (row, source), (column, target) in product(enumerate(fields, 1), repeat=2):
        pair_id = f"p{row:02d}-{column:02d}"
        available = entries[source["id"], target["id"]]
        yield row, column, pair_id, {stage: available[stage] for stage in DOCUMENT_STAGES if stage in available}


def copy_documents(summary: dict, run: Path, directory: Path, verified_bytes) -> None:
    """Copy the exact bytes that pass verification into the portable edition."""
    for _, _, pair, stages in document_pairs(summary):
        if not stages:
            continue
        output = directory / "documents" / pair
        output.mkdir(parents=True)
        for stage, record in stages.items():
            data = verified_bytes(run, Path(record["path"]), record)
            (output / f"{stage}.md").write_bytes(data)


def _tex(text: str) -> str:
    return "".join(TEX_ESCAPES.get(character, character) for character in text)


def pdf_matrix_tex(summary: dict) -> str:
    """Build a vector grid whose active cells open the matching companion page."""
    fields = summary["fields"]
    side = len(fields)
    cells = [[""] * side for _ in range(side)]
    for row, column, pair, stages in document_pairs(summary):
        if len(stages) == len(DOCUMENT_STAGES):
            color = "701B36" if row == column else "AC526B"
        elif stages:
            color = "D5AA77"
        else:
            color = "EDE9E5"
        ink = "FFFFFF" if len(stages) == len(DOCUMENT_STAGES) else "47322A"
        dot = rf"\textcolor[HTML]{{{ink}}}{{\textbullet}}" if stages else ""
        mark = rf"\colorbox[HTML]{{{color}}}{{\makebox[8pt]{{{dot}}}\rule[-1pt]{{0pt}}{{5.5pt}}}}"
        if stages:
            mark = rf"\href{{../web/matrix/pairs/{pair}.html}}{{{mark}}}"
        cells[row - 1][column - 1] = mark
    rows = [
        " & ".join([rf"\textbf{{{row:02d}}}", *marks]) + r" \\"
        for row, marks in enumerate(cells, 1)
    ]
    heading = " & ".join(["", *(f"{i:02d}" for i in range(1, side + 1))]) + r" \\"
    lines = [
        r"\par\medskip\noindent",
        r"\begin{minipage}{\linewidth}\centering",
        r"\small\textbf{Target field (columns)}\par\smallskip",
        r"\begingroup\scriptsize\setlength{\fboxsep}{1pt}\setlength{\tabcolsep}{.7pt}",
        r"\renewcommand{\arraystretch}{.95}",
        rf"\begin{{tabular}}{{@{{}}r*{{{side}}}{{c}}@{{}}}}",
        heading,
        *rows,
        r"\end{tabular}\endgroup",
        r"\par\smallskip\footnotesize Source field (rows) \enspace"
        r"\textcolor[HTML]{701B36}{\rule{6pt}{6pt}}\ self \enspace"
        r"\textcolor[HTML]{AC526B}{\rule{6pt}{6pt}}\ both drafts \enspace"
        r"\textcolor[HTML]{D5AA77}{\rule{6pt}{6pt}}\ one draft \enspace"
        r"\textcolor[HTML]{EDE9E5}{\rule{6pt}{6pt}}\ unavailable",
        r"\par\smallskip",
    ]
    column_size = (side + 2) // 3
    for start in range(0, side, column_size):
        lines.append(r"\begin{minipage}[t]{.318\linewidth}\raggedright\scriptsize")
        lines.extend(
            rf"\textbf{{{number:02d}}}\enspace {_tex(field['label'])}\par"
            for number, field in enumerate(fields[start:start + column_size], start + 1)
        )
        lines.append(r"\end{minipage}\hfill")
    lines.extend([r"\end{minipage}", r"\par\medskip", ""])
    return "\n".join(lines)
