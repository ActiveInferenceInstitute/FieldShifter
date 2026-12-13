# Reading the FieldShifter study

The study asks what a research draft looks like when a method from one
field is applied to a problem in another. Start with the
[abstract](manuscript/00_abstract.md) and [background](manuscript/01_background.md).
The [field manifest](../data/fieldshift2-field-inputs.json) identifies
the 31 inputs by name and digest.

## How to read a pair

Rows give the source field and columns give the target. Swapping them
changes the research question. The 31 diagonal entries pair a field
with itself. The other 930 entries form 465 reciprocal comparisons.
A diagonal entry still uses a transfer prompt, so it cannot serve as a
target-only experiment.

| Question | Where to look |
| --- | --- |
| Which documents qualify for a stage count? | [Design and admission rules](manuscript/02_methods.md) |
| How do the two directions compare? | [Matrix results and reciprocal comparisons](manuscript/03c_matrix_results.md) |
| How much of the variation in length is associated with source and target roles? | [Balanced decomposition](manuscript/03d_corpus_structure.md) and [analysis code](../scripts/manuscript_length_structure.py) |
| What would establish whether the proposed research is testable? | [Interpretation and prospective benchmark](manuscript/04_reproducibility.md) |
| How can I inspect an individual pair? | [Study matrix](manuscript/05_corpus.md) and [browser instructions](manuscript/README.md) |
| Which work does the study cite? | [References section](manuscript/99_references.md) and [bibliography](manuscript/references.bib) |

## Choose the evidence you have

- **Public checkout.** Run `uv run --locked pytest` at the repository root
  to check the roster, manuscript variables, navigation and script syntax.
- **Published companion.** Download the [Zenodo archive](https://doi.org/10.5281/zenodo.24878255).
  Keep the PDF and web folders together. Use the numerical records to
  recalculate summaries. A word count measures length and cannot establish
  scientific accuracy.
- **Retained study run.** Follow the [pinned render guide](manuscript/README.md)
  with the summary and underlying artifacts. The [render script](../scripts/render_manuscript.py)
  checks inputs before building the publication. The [rights statement](../RIGHTS.md)
  describes which material is outside the public snapshot.

## Does reversing a field pair preserve the research question?

Choose an ordered source and destination in the
[transfer procedure](manuscript/02_methods.md). Find the corresponding cell and its
transpose in the [matrix results](manuscript/03c_matrix_results.md). Compare what each
proposal transfers, what the receiving field must supply and which observation could
falsify the proposal.
