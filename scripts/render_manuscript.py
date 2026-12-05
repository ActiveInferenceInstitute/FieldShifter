"""Render and validate a committed FieldShifter checkout through native Template stages."""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp

from manuscript_corpus import copy_documents
from z_generate_manuscript_variables import (
    FIELD_INPUT_MANIFEST,
    MATRIX_FILENAME,
    PUBLIC_EDITION_ENV,
    _verify_matrix_artifact,
    read_matrix_summary,
)

TEMPLATE_REVISION = "8b2af45ba858e8419e1d9452610c261344ee8e6c"
WEB_LAYOUT = """<style id="fieldshifter-manuscript-layout">
body { width: min(100%, 960px); max-width: 960px; padding-inline: 12px; box-sizing: border-box; }
.fieldshifter-corpus-jump { display: flex; justify-content: flex-end; margin: .75rem 0 1.25rem; }
.fieldshifter-corpus-link { display: inline-block; padding: .5rem .85rem; border: 1px solid #a3294e;
  border-radius: .25rem; color: #8a1f43; background: #fbf3ef; font-weight: 700; }
.fieldshifter-corpus-link:focus-visible { outline: 2px solid #8a1f43; outline-offset: 3px; }
.fieldshifter-frontmatter { margin-bottom: 2rem; }
.fieldshifter-frontmatter img { display: block; width: 100%; height: auto; }
.fieldshifter-cover { width: min(100%, 36rem); margin-inline: auto; }
.fieldshifter-authors { text-align: center; margin-block: 1.2rem 1.8rem; }
.fieldshifter-authors p { margin-block: .35rem; }
.fieldshifter-abstracts { display: grid; gap: 12px; grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr)); }
.fieldshifter-abstracts figure { margin: 0; min-width: 0; }
.fieldshifter-abstracts figure img { border: 1px solid #e8ddd6; }
.fieldshifter-abstracts figcaption { text-align: left; padding: .45rem .15rem; font-size: .9rem; line-height: 1.4; }
</style>
"""
WEB_FRONTMATTER = """<section class="fieldshifter-frontmatter" aria-label="Cover and graphical abstracts">
<img class="fieldshifter-cover" src="frontmatter/fieldshifter-cover.png"
     alt="Crimson lines transfer between differently oriented grids">
FIELD_SHIFTER_AUTHORS
<h2>Graphical abstracts</h2>
<div class="fieldshifter-abstracts">
<figure><a href="frontmatter/fieldshift-abstract-01.png"><img src="frontmatter/fieldshift-abstract-01.png"
    alt="Indexed source and target fields with one reciprocal pair highlighted"></a>
    <figcaption><strong>Read the direction.</strong> Swapping the row and column reverses the research question.
    The roster labels both axes.</figcaption></figure>
<figure><a href="frontmatter/fieldshift-abstract-02.png"><img src="frontmatter/fieldshift-abstract-02.png"
    alt="One field pair traced through a shift, outline, dissertation and grant proposal"></a>
    <figcaption><strong>Trace one pair.</strong> Follow the documents and their recorded request times.
    Each stage has an artifact check and a separate question for research review.</figcaption></figure>
<figure><a href="frontmatter/fieldshift-abstract-03.png"><img src="frontmatter/fieldshift-abstract-03.png"
    alt="Verified stage coverage and, when available, observed length and request-time measurements"></a>
    <figcaption><strong>Check the result.</strong> Coverage measures what was retained.
    Length and request time describe the generated text and the workflow.</figcaption></figure>
</div>
</section>
"""
READ_PUBLICATION = """
import json
import sys
from pathlib import Path

import yaml

config = yaml.safe_load(Path(sys.argv[1]).read_text(encoding="utf-8"))
print(json.dumps({key: config.get(key) for key in ("authors", "publication")}))
"""
VERIFY_RECEIPT = """
import sys
from pathlib import Path
from infrastructure.validation.publication.rendered_provenance import (
    validate_current_rendered_provenance,
)

receipt = validate_current_rendered_provenance(Path.cwd(), sys.argv[1])
for issue in receipt.issues:
    print(f"{issue.code} {issue.message}")
if not receipt.valid:
    raise SystemExit(1)
print("Native rendered provenance matches the current source and artifacts.")
"""


def _git(root: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-C", root, *args], stdin=subprocess.DEVNULL, text=True
    ).strip()


def _web_authors(metadata: dict) -> str:
    """Render the same author identity and DOI status used by the PDF."""
    lines = ['<div class="fieldshifter-authors" aria-label="Authors and publication information">']
    for author in metadata["authors"]:
        lines.append(f'<p><strong>{html.escape(author["name"])}</strong></p>')
        affiliations = author.get("affiliations", author.get("affiliation", []))
        if isinstance(affiliations, str):
            affiliations = [affiliations]
        lines.extend(f"<p>{html.escape(affiliation)}</p>" for affiliation in affiliations)
        orcid = author.get("orcid", "")
        if re.fullmatch(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]", orcid):
            lines.append(f'<p><a href="https://orcid.org/{orcid}">ORCID {orcid}</a></p>')
    publication = metadata["publication"]
    doi = publication.get("doi", "")
    if re.fullmatch(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", doi):
        lines.append(f'<p>DOI <a href="https://doi.org/{doi}">{doi}</a></p>')
    elif status := publication.get("doi_status"):
        lines.append(f"<p>Paper DOI · {html.escape(status)}</p>")
    return "\n".join([*lines, "</div>"])


def _apply_web_layout(directory: Path, metadata: dict) -> None:
    pages = sorted(directory.glob("*.html"))
    if not pages:
        raise ValueError("The renderer produced no manuscript HTML pages.")
    shutil.copytree(directory.parent / "data" / "frontmatter", directory / "frontmatter")
    for page in pages:
        text = page.read_text(encoding="utf-8")
        before, head_end, after = text.partition("</head>")
        if not head_end:
            raise ValueError(f"The rendered page has no HTML head: {page.name}")
        text = before + WEB_LAYOUT + head_end + after
        if page.name == "index.html":
            frontmatter = WEB_FRONTMATTER.replace("FIELD_SHIFTER_AUTHORS", _web_authors(metadata))
            if (directory / "matrix" / "index.html").is_file():
                frontmatter = (
                    '<nav class="fieldshifter-corpus-jump" aria-label="Field-pair matrix">'
                    '<a class="fieldshifter-corpus-link" href="matrix/index.html">'
                    'Browse the field-pair matrix</a></nav>\n' + frontmatter
                )
            text, count = re.subn(
                r"<body\b[^>]*>", lambda m: m.group() + "\n" + frontmatter, text, count=1
            )
            if count != 1:
                raise ValueError("The manuscript index has no HTML body.")
        page.write_text(text, encoding="utf-8")


def render(
    project: Path, template: Path, *, matrix_run: Path, public_edition: bool = False,
) -> Path:
    if _git(template, "rev-parse", "HEAD") != TEMPLATE_REVISION:
        raise ValueError(f"Template checkout must be at {TEMPLATE_REVISION}.")
    if _git(template, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Template has modified tracked files. Use an exact renderer checkout.")
    python = (template / ".venv").resolve() / "bin" / "python"
    if not python.is_file():
        raise ValueError(
            "Install the pinned Template environment using uv sync --locked --no-default-groups."
        )
    if _git(project, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Commit FieldShifter source changes before rendering an exact revision.")

    revision = _git(project, "rev-parse", "HEAD")
    env = os.environ.copy()
    env.setdefault("SOURCE_DATE_EPOCH", _git(project, "show", "-s", "--format=%ct", revision))
    env.setdefault("MPLBACKEND", "Agg")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env[PUBLIC_EDITION_ENV] = "1" if public_edition else "0"
    env.pop("VIRTUAL_ENV", None)
    working = template / "projects" / "working"
    working.mkdir(parents=True, exist_ok=True)

    # The native analysis worker requires real project ownership under Template's
    # projects directory, so use a physical checkout for the supervised build.
    with TemporaryDirectory(prefix="fieldshifter-render-", dir=working) as temporary:
        staged = Path(temporary) / "FieldShifter"
        subprocess.run(
            ["git", "clone", "--quiet", "--no-checkout", "--no-hardlinks", project, staged],
            stdin=subprocess.DEVNULL,
            check=True,
        )
        _git(staged, "checkout", "--quiet", "--detach", revision)
        field_manifest = json.loads((staged / FIELD_INPUT_MANIFEST).read_text(encoding="utf-8"))
        payload, summary = read_matrix_summary(matrix_run, field_manifest, verify_artifacts=True)
        data = staged / "output" / "data"
        data.mkdir(parents=True, exist_ok=True)
        (data / MATRIX_FILENAME).write_bytes(payload)
        subprocess.run(
            [
                "uv",
                "sync",
                "--locked",
                "--no-dev",
                "--extra",
                "analysis",
                "--no-python-downloads",
                "--python",
                sys.executable,
            ],
            cwd=staged,
            env=env,
            check=True,
        )
        selector = staged.relative_to(template / "projects").as_posix()

        def stage(name: str) -> None:
            try:
                subprocess.run(
                    [python, "-B", Path("scripts/pipeline") / name, "--project", selector],
                    cwd=template,
                    env=env,
                    check=True,
                )
            except subprocess.CalledProcessError:
                log = staged / "output/pdf/_combined_manuscript.log"
                if name == "stage_03_render.py" and log.is_file():
                    errors = [line for line in log.read_text(errors="replace").splitlines()
                              if line.startswith(("!", "l."))]
                    for error in errors[:12]:
                        print(error[:300], file=sys.stderr)
                raise

        from manuscript_matrix_web import build_matrix_web

        # Native HTML rendering resolves authored links against the output directory.
        browser = staged / "output" / "web" / "matrix"
        if not public_edition:
            copy_documents(summary, matrix_run.parent.resolve(strict=True), browser, _verify_matrix_artifact)
        build_matrix_web(
            browser, summary, staged / "docs" / "manuscript" / "browser", public_edition=public_edition,
        )

        stage("stage_03_render.py")
        publication = json.loads(subprocess.check_output(
            [python, "-B", "-c", READ_PUBLICATION, staged / "docs/manuscript/config.yaml"],
            cwd=template, env=env, stdin=subprocess.DEVNULL, text=True,
        ))
        _apply_web_layout(staged / "output" / "web", publication)
        stage("stage_04_validate.py")
        subprocess.run(
            [python, "-B", "-c", VERIFY_RECEIPT, selector], cwd=template, env=env, check=True
        )

        builds = project / "output" / "manuscript-build"
        builds.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".staging-", dir=builds) as publication:
            prepared = Path(publication) / "output"
            shutil.copytree(staged / "output", prepared)
            destination = Path(mkdtemp(prefix=f"{revision[:12]}-", dir=builds))
            prepared.replace(destination)
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--template", type=Path, required=True, help="Pinned docxology/template checkout"
    )
    parser.add_argument("--matrix-run", type=Path, required=True, help="Path to a verified run summary.json")
    parser.add_argument(
        "--public-edition", action="store_true",
        help="Verify the complete run and render the pair evidence without distributing draft text",
    )
    args = parser.parse_args()
    try:
        project = Path(__file__).resolve().parents[1]
        output = render(
            project, args.template.resolve(strict=True),
            matrix_run=args.matrix_run.resolve(strict=True), public_edition=args.public_edition,
        )
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"FieldShifter manuscript: {exc}\n")
    print(f"Manuscript and validation reports are in {output}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
