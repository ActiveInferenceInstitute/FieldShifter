"""Checks that run on the public snapshot alone, without the retained research run."""

from __future__ import annotations

import json
import py_compile
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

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
