"""Invariants for the reported length structure and document bindings."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import manuscript_corpus as corpus  # noqa: E402
import manuscript_length_structure as structure  # noqa: E402


def _summary(dissertation, grant=None, fields=("a", "b")):
    """Roster whose stages carry the supplied word-count grids in roster order."""
    if grant is None:
        grant = [list(column) for column in zip(*dissertation, strict=True)]
    return {
        "fields": [{"id": name, "label": name.upper()} for name in fields],
        "pairs": [
            {
                "source": source,
                "target": target,
                "stages": {
                    "dissertation": {"words": dissertation[row][column]},
                    "grant": {"words": grant[row][column]},
                },
            }
            for row, source in enumerate(fields)
            for column, target in enumerate(fields)
        ],
    }


def test_additive_grid_decomposes_without_an_interaction_remainder():
    # Each entry is a row effect plus a column effect, so a balanced
    # decomposition must leave the interaction term empty.
    additive = [[11, 13, 15], [21, 23, 25], [31, 33, 35]]
    result = structure.complete_length_structure(_summary(additive, fields=("a", "b", "c")))
    for stage in ("dissertation", "grant"):
        shares = result["stages"][stage]
        assert shares["remainder_pct"] == 0.0
        assert shares["source_pct"] + shares["target_pct"] == 100.0


def test_swapping_source_and_target_swaps_the_role_shares():
    words = [[10, 20], [30, 40]]
    direct = structure.complete_length_structure(_summary(words))
    swapped = structure.complete_length_structure(
        _summary([list(column) for column in zip(*words, strict=True)])
    )
    assert direct["stages"]["dissertation"]["source_pct"] == swapped["stages"]["dissertation"]["target_pct"]
    assert direct["stages"]["dissertation"]["target_pct"] == swapped["stages"]["dissertation"]["source_pct"]


def test_constant_word_counts_have_no_defined_shares_or_correlation():
    result = structure.complete_length_structure(_summary([[5, 5], [5, 5]]))
    assert result["stages"] == {"dissertation": None, "grant": None}
    assert result["pearson_r"] is None


def test_one_cell_of_dispersion_splits_evenly_across_all_three_roles():
    result = structure.complete_length_structure(_summary([[1, 0], [0, 0]]))
    assert result["stages"]["dissertation"] == {
        "source_pct": 33.3,
        "target_pct": 33.3,
        "remainder_pct": 33.3,
    }


def test_complete_grid_reports_every_pair_and_the_pair_association():
    result = structure.complete_length_structure(_summary([[10, 20], [30, 40]]))
    assert result["schema"] == "fieldshifter.length-structure.v1"
    assert (result["fields"], result["matched_pairs"]) == (2, 4)
    assert result["pearson_r"] == 0.8


def _drop_a_pair(summary):
    summary["pairs"].pop()


def _drop_a_document_stage(summary):
    del summary["pairs"][0]["stages"]["grant"]


def _leave_one_field(summary):
    summary["fields"] = summary["fields"][:1]


@pytest.mark.parametrize("mutate", [_drop_a_pair, _drop_a_document_stage, _leave_one_field])
def test_incomplete_grids_are_not_reported(mutate):
    summary = _summary([[10, 20], [30, 40]])
    mutate(summary)
    assert structure.complete_length_structure(summary) is None


def test_absent_summary_is_not_reported():
    assert structure.complete_length_structure(None) is None


def test_document_pairs_follow_roster_order_and_keep_only_document_stages():
    summary = {
        "fields": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}],
        "pairs": [
            {
                "source": "a",
                "target": "a",
                "stages": {
                    "dissertation": {"path": "a-diss.md"},
                    "grant": {"path": "a-grant.md"},
                    "extra": {"path": "ignored.md"},
                },
            },
            {"source": "a", "target": "b", "stages": {"grant": {"path": "ab-grant.md"}}},
            {"source": "b", "target": "a", "stages": {}},
            {"source": "b", "target": "b", "stages": {"dissertation": {"path": "b-diss.md"}}},
        ],
    }
    pairs = list(corpus.document_pairs(summary))
    assert [(row, column, pair) for row, column, pair, _ in pairs] == [
        (1, 1, "p01-01"),
        (1, 2, "p01-02"),
        (2, 1, "p02-01"),
        (2, 2, "p02-02"),
    ]
    assert [sorted(stages) for _, _, _, stages in pairs] == [
        ["dissertation", "grant"],
        ["grant"],
        [],
        ["dissertation"],
    ]
    assert pairs[0][3]["dissertation"]["path"] == "a-diss.md"


def test_pdf_matrix_escapes_field_labels_instead_of_emitting_latex():
    summary = _summary([[1, 2], [3, 4]])
    summary["fields"][0]["label"] = "R&D 100%_x"
    tex = corpus.pdf_matrix_tex(summary)
    assert r"R\&D 100\%\_x" in tex
    assert "R&D 100%_x" not in tex


def test_pdf_matrix_links_only_cells_that_have_documents():
    summary = _summary([[10, 20], [30, 40]])
    summary["pairs"][1]["stages"] = {}
    tex = corpus.pdf_matrix_tex(summary)
    assert tex.count(r"\href{../web/matrix/pairs/") == 3
    assert r"\href{../web/matrix/pairs/p01-02.html}" not in tex
