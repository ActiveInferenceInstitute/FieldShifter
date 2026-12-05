# Matrix results

{{FS_MATRIX_STATUS}}

{{FS_MATRIX_PROVENANCE}}

## Stage coverage

The counts in @tbl:matrix-coverage use the entire roster as the planned denominator at each stage, as in @eq:stage-coverage. A dissertation or grant counts once its assembled document meets the [admission rule](#def:admitted-artifact). Pairs qualify for successive rows according to the [stage-nesting property](#prop:stage-nesting).

| Stage | Verified outputs | Planned outputs |
|:--|--:|--:|
| Domain shift | {{FS_MATRIX_SHIFT_COMPLETED}} | {{FS_MATRIX_EXPECTED}} |
| Dissertation outline | {{FS_MATRIX_OUTLINE_COMPLETED}} | {{FS_MATRIX_EXPECTED}} |
| Dissertation draft | {{FS_MATRIX_DISSERTATION_COMPLETED}} | {{FS_MATRIX_EXPECTED}} |
| Grant proposal draft | {{FS_MATRIX_GRANT_COMPLETED}} | {{FS_MATRIX_EXPECTED}} |

Table: Verified artifacts and planned counts by stage in the supplied run snapshot. {#tbl:matrix-coverage}

{{FS_MATRIX_COVERAGE_XREF}}

{{FS_MATRIX_FIG_COVERAGE}}

## Variation in artifact size and request time

{{FS_MATRIX_LENGTH_SUMMARY}}

Length is the whitespace-delimited word count of a verified artifact, including headings in assembled documents. The client records elapsed time for each accepted request. An assembled document sums those times across its components. Run wall time measures the calendar interval from launch to the terminal observation. That interval can include rejected attempts and pauses, and concurrent requests can contribute to summed request time over the same part of the run.

{{FS_MATRIX_DISTRIBUTIONS_XREF}}

{{FS_MATRIX_FIG_DISTRIBUTIONS}}

The dissertation and grant protocols prescribe different numbers of sections. The length and request-time summaries describe each format under its own protocol.

## Cross-field and within-field drafts

We compare word counts between cross-field directions and self-pairs separately for dissertation and grant drafts. Self-pairs occupy the matrix diagonal and use the same field description in both prompt roles. All other cells use different descriptions. In the full grid, each field appears equally often as a source and a target within each group. The cross-field group contains more pairs.

{{FS_MATRIX_ROLE_COMPARISON}}

{{FS_MATRIX_ROLE_COMPARISON_XREF}}

{{FS_MATRIX_FIG_ROLE_COMPARISON}}

These distributions describe the corpus under the shared prompt. The groups differ in whether the two supplied descriptions match. Their lengths can reflect prompt repetition, subject matter or how the model handles a proposed mapping. The comparison leaves open whether a draft formulates a valid or useful transfer.

## Reciprocal comparisons

For each pair of distinct fields with artifacts in both directions at stage $s$, let $w_s(i,j)$ and $w_s(j,i)$ be their verified word counts. The signed contrast in @eq:reciprocal-length expresses the length difference relative to the mean of the two directions. The figure reports it as a percentage.

$$
d_s(i,j)=\frac{w_s(i,j)-w_s(j,i)}{\operatorname{mean}\{w_s(i,j),w_s(j,i)\}},\qquad
i\ne j,\quad I_s(i,j)I_s(j,i)=1.
$$ {#eq:reciprocal-length}

The absolute contrast describes the size of the difference once per matched unordered pair. The signed contrast retains which direction is longer. For a focal field, a positive value means its outgoing artifact is longer than its reciprocal artifact. Field summaries use the median and the tenth to ninetieth percentile across matched partners. Each matched pair contributes opposite signs to the summaries of the two fields, and comparisons with a common field share its description.

{{FS_MATRIX_BALANCE_XREF}}

{{FS_MATRIX_FIG_BALANCE}}
