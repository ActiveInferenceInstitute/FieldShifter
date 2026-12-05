# Text volume across field roles

## A balanced decomposition

The directed matrix repeats each field equally often as source and as target. This makes it possible to describe how much length dispersion is summarized by each role's average while keeping the same roster for both roles. Apply the decomposition separately to dissertation and grant word counts and retain the self-pairs. Write $w_{ij}$ for the count in row $i$ and column $j$, $\mu$ for the grand mean, $a_i$ for the centered source mean, and $b_j$ for the centered target mean. Equation @eq:length-components defines the remainder $e_{ij}$.

$$
w_{ij}=\mu+a_i+b_j+e_{ij},\qquad
a_i=\overline{w}_{i\cdot}-\mu,\qquad
b_j=\overline{w}_{\cdot j}-\mu.
$$ {#eq:length-components}

The centered source and target terms each sum to zero. Each row and column of the remainder also sums to zero. The cross-products therefore vanish, giving the squared-dispersion identity in @eq:length-identity for $K$ fields. Dividing each term on the right by the total gives its share when the total is nonzero.

$$
\sum_{i,j}(w_{ij}-\mu)^2
=K\sum_i a_i^2+K\sum_j b_j^2+\sum_{i,j}e_{ij}^2.
$$ {#eq:length-identity}

## Length across the two document types

{{FS_LENGTH_STRUCT_FINDINGS}}

{{FS_LENGTH_STRUCT_FIGURE}}

The remainder includes any departure from additive role averages, including pairing-specific structure and variation across completions. With one realized document per cell, those sources of variation cannot be estimated separately. The paired-length association is descriptive for the fixed roster. Both documents inherit elements of the same generation chain, and each field appears in many pairs. The figure reports their observed association without treating pairs as independent experimental replicates. Substantive depth, feasibility, and evidentiary quality require direct review of the drafts.
