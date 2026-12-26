"""Checks that run on the public snapshot alone, without the retained research run."""

from __future__ import annotations

import json
import py_compile
import re
import sys
from html import escape, unescape
from html.parser import HTMLParser
from itertools import product
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import manuscript_matrix_web as matrix_web  # noqa: E402
import z_generate_manuscript_variables as variables  # noqa: E402

SHA256 = re.compile(r"[0-9a-f]{64}")
GIT_OBJECT = re.compile(r"[0-9a-f]{40}")
SECTIONS = sorted((ROOT / "docs/manuscript").glob("[0-9][0-9]*_*.md"))


def test_field_input_manifest_names_the_31_field_roster() -> None:
    manifest = json.loads((ROOT / variables.FIELD_INPUT_MANIFEST).read_text(encoding="utf-8"))
    assert set(manifest) == {"archive_subtree", "fields", "prompt"}
    assert GIT_OBJECT.fullmatch(manifest["archive_subtree"])
    assert SHA256.fullmatch(manifest["prompt"])
    fields = manifest["fields"]
    assert len(fields) == 31
    assert all(SHA256.fullmatch(digest) for digest in fields.values())
    assert len(set(fields.values())) == len(fields), "field inputs must be distinct"


class MatrixPage(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.cell: dict[str, str | None] | None = None
        self.links: list[tuple[dict[str, str | None], str, str, bool]] = []
        self.controls: dict[str | None, tuple[str, list[tuple[str | None, str]]]] = {}
        self.axes = ""
        self.in_corner = False
        self.label: str | None = None
        self.options: list[tuple[str | None, str]] | None = None
        self.option: tuple[str | None, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "td":
            self.cell = attributes
        elif tag == "a" and self.cell is not None:
            self.links.append((
                self.cell,
                attributes.get("href") or "",
                (attributes.get("aria-label") or "").partition(" · ")[0],
                "same-field" in (attributes.get("class") or "").split(),
            ))
        elif tag == "th" and "matrix-corner" in (attributes.get("class") or "").split():
            self.in_corner = True
        elif tag == "label":
            self.label = ""
        elif tag == "select" and self.label is not None:
            control = attributes.get("id")
            assert control not in self.controls, f"Duplicate control: {control}"
            self.options = []
            self.controls[control] = (self.label.strip(), self.options)
        elif tag == "option" and self.options is not None:
            self.option = (attributes.get("value"), "")

    def handle_data(self, data: str) -> None:
        if self.in_corner:
            self.axes += data
        elif self.option is not None:
            value, text = self.option
            self.option = (value, text + data)
        elif self.label is not None and self.options is None:
            self.label += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "td":
            self.cell = None
        elif tag == "th":
            self.in_corner = False
        elif tag == "option" and self.option is not None and self.options is not None:
            value, text = self.option
            self.options.append((value, text.strip()))
            self.option = None
        elif tag == "select":
            self.options = None
        elif tag == "label":
            self.label = None


def test_public_matrix_preserves_ordered_pairs(tmp_path: Path) -> None:
    manifest = json.loads((ROOT / variables.FIELD_INPUT_MANIFEST).read_text(encoding="utf-8"))
    source_label = "Astronomical sciences"
    target_label = "Cooking & food studies"
    example_labels = {
        "Synthetic_Astronomy": source_label,
        "Synthetic_Cooking": target_label,
    }
    fields = [
        {"id": name, "label": example_labels.get(name, f"Field {number}")}
        for number, name in enumerate(manifest["fields"], start=1)
    ]
    # Exercise public navigation with the manifest roster, not invented output records.
    pairs = [
        {"source": source["id"], "target": target["id"], "stages": {}}
        for source, target in product(fields, repeat=2)
    ]
    summary = {
        "schema": "fieldshifter.matrix-summary.v1",
        "archive_subtree": manifest["archive_subtree"],
        "fields": fields,
        "pairs": pairs,
        "expected_pairs": len(pairs),
        "stages": {
            stage: {"completed": 0, "expected": len(pairs)} for stage in variables.MATRIX_STAGES
        },
        "model": {"id": "test-model"},
        "run_id": "navigation-test",
        "source_revision": "0" * 40,
        "started_at": "2000-01-01T00:00:00+00:00",
        "observed_at": "2000-01-01T00:00:00+00:00",
    }
    # An integral JSON float would compare equal but print as a fractional pair count.
    path = tmp_path / variables.MATRIX_FILENAME
    path.write_text(json.dumps({**summary, "expected_pairs": float(len(pairs))}), encoding="utf-8")
    with pytest.raises(ValueError, match="planned pair count"):
        variables.read_matrix_summary(path, manifest)

    path.write_text(json.dumps(summary), encoding="utf-8")
    _, summary = variables.read_matrix_summary(path, manifest)
    matrix_web.build_matrix_web(
        tmp_path, summary, ROOT / "docs/manuscript/browser", public_edition=True,
    )

    values = variables._matrix_variables(summary, variables._role_comparison(summary), public_edition=True)
    values.update(variables._length_structure_variables(None))
    values["FS_SOURCE_REVISION"] = summary["source_revision"]
    variables.validate_variables({path.name: path.read_text(encoding="utf-8") for path in SECTIONS}, values)
    assert unescape(values["FS_CORPUS_EXAMPLE_SOURCE"]) == source_label
    assert unescape(values["FS_CORPUS_EXAMPLE_TARGET"]) == target_label

    def check_matrix(html: str) -> None:
        parser = MatrixPage()
        parser.feed(html)
        assert " ".join(parser.axes.split()) == "Source ↓ Target →", "Wrong matrix axes"
        options = [("", "Choose a field")] + [
            (str(number), f'{number:02d} · {field["label"]}')
            for number, field in enumerate(fields, start=1)
        ]
        assert parser.controls == {
            "source-field": ("Source field", options),
            "target-field": ("Target field", options),
        }, "Wrong pair-finder control bindings"
        assert len(parser.links) == len(fields) ** 2
        for index, (cell, href, label, same_field) in enumerate(parser.links):
            row, column = divmod(index, len(fields))
            code = f"p{row + 1:02d}-{column + 1:02d}"
            direction = f'{fields[row]["label"]} → {fields[column]["label"]}'
            assert cell.get("id") == code
            assert (cell.get("data-row"), cell.get("data-column")) == (str(row + 1), str(column + 1))
            assert href == f"pairs/{code}.html"
            assert label == direction, f"Wrong direction for {code}: {label}"
            assert same_field == (row == column)

    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    check_matrix(html)

    for row, source in enumerate(fields, start=1):
        for column, target in enumerate(fields, start=1):
            page = tmp_path / "pairs" / f"p{row:02d}-{column:02d}.html"
            pair_html = page.read_text(encoding="utf-8")
            direction = escape(f'{source["label"]} → {target["label"]}')
            assert f"<h1>{direction}</h1>" in pair_html
            if row == column:
                assert "Reverse direction" not in pair_html
            else:
                assert f'href="p{column:02d}-{row:02d}.html">Reverse direction' in pair_html

    # Leave the cell and destination intact; transpose just one direction label.
    swapped = html.replace(
        f'aria-label="{escape(f"{source_label} → {target_label}")} ·',
        f'aria-label="{escape(f"{target_label} → {source_label}")} ·',
        1,
    )
    with pytest.raises(AssertionError, match="Wrong direction"):
        check_matrix(swapped)

    # Keep the select IDs and options intact while reversing the reader-facing roles.
    swapped = html.replace("<label>Source field", "<label>Target field", 1).replace(
        '<label>Target field<select id="target-field"',
        '<label>Source field<select id="target-field"', 1,
    )
    with pytest.raises(AssertionError, match="Wrong pair-finder control bindings"):
        check_matrix(swapped)

    swapped = html.replace("Source ↓ <span>Target →", "Target ↓ <span>Source →", 1)
    with pytest.raises(AssertionError, match="Wrong matrix axes"):
        check_matrix(swapped)


def test_manuscript_sections_use_only_well_formed_variable_names() -> None:
    assert SECTIONS, "numbered manuscript sections are missing"
    tokens = {
        key
        for section in SECTIONS
        for key in variables.TOKEN.findall(section.read_text(encoding="utf-8"))
    }
    assert tokens, "the manuscript declares no measured variables"
    assert sorted(key for key in tokens if not variables.KEY.fullmatch(key)) == []


def test_validate_variables_accepts_exact_values() -> None:
    files = {"a.md": "{{FS_ONE}} and {{FS_TWO}} then {{FS_ONE}}"}
    assert variables.validate_variables(files, {"FS_ONE": "1", "FS_TWO": "2"}) == 3


@pytest.mark.parametrize(
    ("files", "values", "message"),
    [
        ({"a.md": "no tokens"}, {}, "declare no measured variables"),
        ({"a.md": "{{fs_lower}}"}, {"fs_lower": "1"}, "Unsupported manuscript token names"),
        ({"a.md": "{{FS_ONE}}"}, {}, "Missing \\['FS_ONE'\\]"),
        ({"a.md": "{{FS_ONE}}"}, {"FS_ONE": "1", "FS_STALE": "2"}, "Unused \\['FS_STALE'\\]"),
        ({"a.md": "{{FS_ONE}}"}, {"FS_ONE": " "}, "single nonempty string"),
        ({"a.md": "{{FS_ONE}}"}, {"FS_ONE": "{{FS_ONE}}"}, "single nonempty string"),
    ],
)
def test_validate_variables_refuses_mismatches(
    files: dict[str, str], values: dict[str, str], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        variables.validate_variables(files, values)


@pytest.mark.parametrize("script", sorted((ROOT / "scripts").glob("*.py")), ids=lambda p: p.name)
def test_scripts_compile(script: Path, tmp_path: Path) -> None:
    py_compile.compile(str(script), cfile=str(tmp_path / "out.pyc"), doraise=True)


def test_matrix_artifact_rejects_a_zero_word_count() -> None:
    record = {
        "path": "docs/manuscript/99_matrix.md",
        "words": 0,
        "tokens": 0,
        "seconds": 0.0,
        "sha256": "0" * 64,
    }
    with pytest.raises(ValueError, match="word or token count"):
        variables._matrix_artifact_path(record)
    record["words"] = 1
    assert variables._matrix_artifact_path(record) == Path("docs/manuscript/99_matrix.md")
