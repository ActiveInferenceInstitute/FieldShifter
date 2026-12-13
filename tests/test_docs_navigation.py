"""The public study guide must lead to each authored chapter and its sources."""

import re
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_reading_guide_covers_chapters_and_resolves_local_links():
    text = (DOCS / "README.md").read_text(encoding="utf-8")
    targets = {
        (DOCS / link).resolve()
        for link in re.findall(r"\]\(([^)]+)\)", text)
        if not link.startswith("https://")
    }
    chapters = set((DOCS / "manuscript").glob("[0-9][0-9]*_*.md"))
    assert chapters and chapters <= targets
    assert all(target.is_file() for target in targets)
