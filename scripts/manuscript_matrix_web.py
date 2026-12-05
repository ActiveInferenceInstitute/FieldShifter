"""Build the portable HTML atlas from the manuscript's verified corpus files."""

from __future__ import annotations

import re
import shutil
from html import escape
from itertools import product
from pathlib import Path

DOCUMENTS = {"dissertation": "Dissertation draft", "grant": "Grant proposal draft"}
STAGE_LABELS = {"shift": "Field shift", "outline": "Dissertation outline", **DOCUMENTS}
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def _page(title: str, body: str, *, subpage: str = "", script: bool = False) -> str:
    matrix = f"{subpage}index.html"
    manuscript = f"{subpage}../index.html"
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>{escape(title)} · FieldShifter</title>
<link rel="stylesheet" href="{subpage}matrix.css">
{'<script src="matrix.js" defer></script>' if script else ''}
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
<header class="masthead">
  <div class="masthead-inner">
    <a class="wordmark" href="{matrix}">FieldShifter</a>
    <nav aria-label="Corpus navigation"><a href="{matrix}">Pair matrix</a>
    <a href="{manuscript}">Manuscript ↗</a></nav>
  </div>
</header>
{body}
</body>
</html>
'''


def _length_thresholds(counts: list[int]) -> tuple[int, ...]:
    """Use ordered, deduplicated quartile boundaries within the observed range."""
    if not counts:
        return ()
    counts = sorted(counts)
    positions = ((len(counts) * quartile + 3) // 4 - 1 for quartile in (1, 2, 3))
    return tuple(sorted({counts[index] for index in positions if counts[index] < counts[-1]}))


def _legend(counts: list[int], thresholds: tuple[int, ...], pairs: dict) -> str:
    colors = []
    if counts:
        lower = min(counts)
        for index, upper in enumerate((*thresholds, max(counts))):
            label = f"{lower:,}" if lower == upper else f"{lower:,}–{upper:,}"
            colors.append(f'<span class="legend-item"><i class="length-{index}"></i>{label}</span>')
            lower = upper + 1
    lengths = f'<strong>Dissertation words</strong>{"".join(colors)}' if colors else ""
    marks = ['<span class="legend-item"><i class="same-field"></i>Same field</span>']
    if any("grant" in p["stages"] and "dissertation" not in p["stages"] for p in pairs.values()):
        marks.append('<span class="legend-item"><i class="grant-only"></i>Grant only</span>')
    if any(not any(kind in p["stages"] for kind in DOCUMENTS) for p in pairs.values()):
        marks.append('<span class="legend-item"><i class="unavailable"></i>Unavailable</span>')
    return f'<div class="legend" aria-label="Matrix key">{lengths}{"".join(marks)}</div>'


def _attributes(row: int, column: int, code: str) -> str:
    return f'id="{code}" data-row="{row}" data-column="{column}"'


def _cell(
    row: int, column: int, source: str, target: str, stages: dict, thresholds: tuple[int, ...],
    *, public_edition: bool,
) -> str:
    code = f"p{row:02d}-{column:02d}"
    description = f"{source} → {target}"
    for kind in DOCUMENTS:
        if kind in stages:
            description += f" · {DOCUMENTS[kind]}, {stages[kind]['words']:,} words"
    attributes = _attributes(row, column, code)
    has_draft = any(kind in stages for kind in DOCUMENTS)
    if not has_draft:
        description += " · No verified final-stage drafts"
    if not has_draft and not public_edition:
        return f'''<td {attributes} title="{escape(description)}"><span class="unavailable">
        <span class="sr-only">{escape(description)}</span></span></td>'''

    if "dissertation" in stages:
        words = stages["dissertation"]["words"]
        color = f"length-{sum(words > limit for limit in thresholds)}"
    elif "grant" in stages:
        color = "grant-only"
    else:
        color = "unavailable"
    diagonal = " same-field" if row == column else ""
    return f'''<td {attributes}>
    <a class="{color}{diagonal}" href="pairs/{code}.html" aria-label="{escape(description)}"
       title="{escape(description)}"></a></td>'''


def _index(fields: list[dict], pairs: dict, words: list[int], *, public_edition: bool) -> str:
    thresholds = _length_thresholds(words)
    indexed = list(enumerate(fields, start=1))
    options = ['<option value="">Choose a field</option>']
    columns = ['<th class="matrix-corner" scope="col">Source ↓ <span>Target →</span></th>']
    rows = []
    for number, field in indexed:
        label = escape(field["label"])
        options.append(f'<option value="{number}">{number:02d} · {label}</option>')
        columns.append(f'''<th scope="col" data-column="{number}" title="{label}">
        <span aria-hidden="true">{number:02d}</span><span class="sr-only">{number:02d} {label}</span></th>''')
        heading = f'''<th scope="row"><span>{number:02d}</span> {label}</th>'''
        cells = [
            _cell(number, column, field["label"], target["label"],
                  pairs[(field["id"], target["id"])]["stages"], thresholds,
                  public_edition=public_edition)
            for column, target in indexed
        ]
        rows.append(f'<tr data-row="{number}">{heading}{"".join(cells)}</tr>')

    grants = sum("grant" in pair["stages"] for pair in pairs.values())
    options_html = "".join(options)
    destination = "verified stage evidence" if public_edition else "verified documents"
    body = f'''<main id="main" class="atlas" tabindex="-1">
<section class="lede" aria-labelledby="page-title">
  <div>
    <h1 id="page-title">Field pair matrix</h1>
    <p class="deck">How does one field apply to another? Choose a source row and target column to open the {destination} for that direction.</p>
  </div>
  <dl class="key-numbers">
    <div><dt>Ordered pairs</dt><dd>{len(pairs):,}</dd></div>
    <div><dt>Dissertations</dt><dd>{len(words):,}</dd></div>
    <div><dt>Grant proposals</dt><dd>{grants:,}</dd></div>
  </dl>
</section>
<section aria-label="Browse the corpus matrix" class="matrix-region">
  <form class="pair-finder" hidden aria-label="Find a field pair">
    <label>Source field<select id="source-field">{options_html}</select></label>
    <label>Target field<select id="target-field">{options_html}</select></label>
    <button id="open-pair" type="submit" disabled>Open pair <span aria-hidden="true">↗</span></button>
    <p class="selection-status" id="selection-status" aria-live="polite">Choose two fields or select a cell below.</p>
  </form>
  {_legend(words, thresholds, pairs)}
  <div class="matrix-scroll" tabindex="0" aria-label="Scrollable field pair table">
    <table class="matrix" id="pair-matrix">
    <caption class="sr-only">Ordered pairs across {len(fields)} fields. Row is source. Column is target.</caption>
    <thead><tr>{"".join(columns)}</tr></thead>
    <tbody>{"".join(rows)}</tbody>
    </table>
  </div>
  <p class="matrix-note">The same field codes label both axes.</p>
</section>
</main>'''
    return _page("Field pair matrix", body, script=True)


def _pair_page(
    code: str, reverse: str | None, source: str, target: str, stages: dict,
    *, public_edition: bool,
) -> str:
    direction = f"{source} → {target}"
    cards = []
    for kind, label in (STAGE_LABELS if public_edition else DOCUMENTS).items():
        if kind not in stages:
            cards.append(f'<section class="document-choice unavailable-doc"><h2>{label}</h2>'
                         '<p class="document-meta">No verified record</p></section>')
            continue
        record = stages[kind]
        if public_edition:
            cards.append(f'''<section class="document-choice">
              <h2>{label}</h2>
              <p class="document-meta">{record['words']:,} words · {record['tokens']:,} recorded tokens</p>
              <p class="document-meta">{record['seconds']:,.3f} s recorded request time</p>
              <details class="reader-footer"><summary>SHA-256</summary>
              <code>{escape(record['sha256'])}</code></details>
            </section>''')
        else:
            action = "Read dissertation" if kind == "dissertation" else "Read grant proposal"
            cards.append(f'''<section class="document-choice">
              <h2>{label}</h2><p class="document-meta">{record['words']:,} words · Verified output</p>
              <a class="button" href="../documents/{code}/{kind}.html">{action} ↗</a>
              <a href="../documents/{code}/{kind}.md" download>Markdown</a>
            </section>''')
    note = (
        "These records describe the verified outputs for this direction."
        if public_edition else
        "These model-generated drafts are research materials for independent review."
    )
    reciprocal = f'<a href="{reverse}.html">Reverse direction ↗</a>' if reverse else ""
    body = f'''<main id="main" class="pair-page" tabindex="-1">
<nav class="volume-nav" aria-label="Pair navigation"><a href="../index.html#{code}">← Matrix</a>{reciprocal}</nav>
<header class="pair-lede"><p class="eyebrow">Source → target · {code.removeprefix('p')}</p>
<h1>{escape(direction)}</h1><p class="deck">How does {escape(source)} apply to {escape(target)}?</p></header>
<div class="document-choices">{"".join(cards)}</div>
<p class="matrix-note">{note}</p>
</main>'''
    return _page(direction, body, subpage="../")


def _format_text(text: str) -> tuple[str, list[tuple[int, str, str]]]:
    blocks = []
    headings = []
    buffer = []
    fence = ""

    def flush() -> None:
        body = "".join(buffer).strip("\n")
        if body.strip():
            blocks.append(f'<pre class="prose">{escape(body, quote=False)}</pre>')
        buffer.clear()

    for line in text.splitlines(keepends=True):
        clean = line.rstrip("\r\n")
        if fence_match := FENCE.fullmatch(clean):
            marker, tail = fence_match.groups()
            if not fence:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence) and not tail.strip():
                fence = ""
            buffer.append(line)
        elif not fence and (heading := HEADING.fullmatch(clean)):
            flush()
            depth, title = len(heading[1]), heading[2]
            level = min(6, depth + 1)
            identifier = f"section-{len(headings) + 1}"
            headings.append((depth, identifier, title))
            blocks.append(f'<h{level} id="{identifier}">{escape(title)}</h{level}>')
        else:
            buffer.append(line)
    flush()
    return "\n".join(blocks), headings


def _reader_page(markdown: Path, source: str, target: str, kind: str, record: dict) -> str:
    label = DOCUMENTS[kind]
    code = markdown.parent.name
    document, headings = _format_text(markdown.read_text(encoding="utf-8"))
    sections = [(identifier, name) for depth, identifier, name in headings if depth == 2]
    if not sections:
        sections = [(identifier, name) for depth, identifier, name in headings if depth <= 3]
    contents = "".join(f'<li><a href="#{identifier}">{escape(name)}</a></li>' for identifier, name in sections)
    sidebar = (f'<nav class="reader-contents" aria-label="Document contents"><h2>Contents</h2>'
               f'<ol>{contents}</ol></nav>') if contents else ""
    body = f'''<main id="main" class="reader" tabindex="-1">
<nav class="volume-nav" aria-label="Document navigation">
  <a href="../../pairs/{code}.html">← {escape(source)} → {escape(target)}</a>
  <a href="{kind}.md" download>Download Markdown</a>
</nav>
<header class="reader-heading"><h1>{label}</h1>
<p class="document-meta">{escape(source)} → {escape(target)} · {record['words']:,} words</p></header>
<div class="reading-layout">{sidebar}<article aria-label="Full document">{document}</article></div>
<footer class="reader-footer"><details><summary>Verification record</summary>
<p>SHA-256 <code>{escape(record['sha256'])}</code></p></details></footer>
</main>'''
    return _page(f"{source} → {target} · {label}", body, subpage="../../")


def build_matrix_web(directory: Path, summary: dict, assets: Path, *, public_edition: bool = False) -> None:
    """Write relative, script-optional pages for the evidence or full-text edition."""
    fields = summary["fields"]
    pairs = {(pair["source"], pair["target"]): pair for pair in summary["pairs"]}
    codes = {field["id"]: index for index, field in enumerate(fields, start=1)}
    words = [pair["stages"]["dissertation"]["words"] for pair in pairs.values()
             if "dissertation" in pair["stages"]]
    pair_directory = directory / "pairs"
    pair_directory.mkdir(parents=True, exist_ok=True)
    for name in ("matrix.css", "matrix.js"):
        shutil.copyfile(assets / name, directory / name)
    for source, target in product(fields, repeat=2):
        row, column = codes[source["id"]], codes[target["id"]]
        code = f"p{row:02d}-{column:02d}"
        reverse_stages = pairs[(target["id"], source["id"])]["stages"]
        reverse = (
            f"p{column:02d}-{row:02d}"
            if row != column and (public_edition or any(kind in reverse_stages for kind in DOCUMENTS))
            else None
        )
        source_label, target_label = source["label"], target["label"]
        stages = pairs[(source["id"], target["id"])]["stages"]
        if not public_edition:
            for kind in DOCUMENTS:
                if kind not in stages:
                    continue
                markdown = directory / "documents" / code / f"{kind}.md"
                markdown.with_suffix(".html").write_text(
                    _reader_page(markdown, source_label, target_label, kind, stages[kind]), encoding="utf-8",
                )
        (pair_directory / f"{code}.html").write_text(
            _pair_page(code, reverse, source_label, target_label, stages, public_edition=public_edition),
            encoding="utf-8",
        )
    (directory / "index.html").write_text(
        _index(fields, pairs, words, public_edition=public_edition), encoding="utf-8",
    )
