# Study design and generation protocol

## Field roster and unit of analysis

The roster $F$ contains {{FS_STUDY_FIELDS}} synthetic field descriptions. The generator assigns each description to both the source and target roles in a fixed design. For $K=|F|$, @eq:ordered-design gives the planned cohort $\mathcal{P}$. Its off-diagonal cells are cross-field directions and its diagonal cells are self-pairs. In a self-pair, the same description occupies both roles in the shared framing prompt.

$$
\mathcal{P}=F\times F,\qquad |\mathcal{P}|=K^2,\qquad
|\{(i,j)\in\mathcal{P}:i\ne j\}|=K(K-1).
$$ {#eq:ordered-design}

The public field-input manifest lists 31 field identifiers, so the browser has
$31^2=961$ ordered cells: $31\times30=930$ cross-field directions and 31
self-pairs. To trace a pair, use the **{{FS_CORPUS_EXAMPLE_SOURCE}}** source row
and **{{FS_CORPUS_EXAMPLE_TARGET}}** target column (`Synthetic_Astronomy` and
`Synthetic_Cooking` in the manifest). That cell opens
**{{FS_CORPUS_EXAMPLE_SOURCE}} → {{FS_CORPUS_EXAMPLE_TARGET}}**. Its reverse opens
**{{FS_CORPUS_EXAMPLE_TARGET}} → {{FS_CORPUS_EXAMPLE_SOURCE}}**, with the source
and target exchanged. The **{{FS_CORPUS_EXAMPLE_SOURCE}} →
{{FS_CORPUS_EXAMPLE_SOURCE}}** self-pair is on the diagonal and has no separate
reverse page.
These examples locate public stage records, not evidence of draft quality.

## Stage coverage and artifact admission

::: {.definition #def:admitted-artifact title="Admitted stage artifact"}
An artifact is admitted at an observation time when the verified snapshot indexes it by ordered pair and stage, its stored content matches the recorded digest and word count, and the pair has its prerequisite artifacts in the same snapshot.
:::

Let $I_s(i,j)$ equal one when the snapshot contains an artifact for ordered pair $(i,j)$ at stage $s$ that meets the [admission rule](#def:admitted-artifact), and zero otherwise. The count $N_s$ and coverage $C_s$ at that observation time follow @eq:stage-coverage.

$$
N_s=\sum_{(i,j)\in\mathcal{P}} I_s(i,j),\qquad C_s=\frac{N_s}{|\mathcal{P}|}.
$$ {#eq:stage-coverage}

A zero records that the stage has no admitted artifact. That can arise from unattempted work, unmet prerequisites, a rejected response or an incomplete assembly. The complete matrix contains an admitted artifact for every pair at every reported stage.

::: {.proposition #prop:stage-nesting title="Stage coverage is nested"}
For a verified snapshot, $N_{\mathrm{grant}}\leq N_{\mathrm{dissertation}}\leq N_{\mathrm{outline}}\leq N_{\mathrm{shift}}$. The admission rule applies to each pair, and summing its stage indicators gives the ordering in the counts. The common planned denominator carries the same ordering to the coverage fractions.
:::

## Building the research drafts

Each pair begins with two role-labeled excerpts from the pinned field descriptions and a shared framing prompt. The first request asks for a mapping between fields, falsifiable hypotheses and evidence that would refute them. The second request builds a PhD dissertation outline from the accepted field shift. The workflow constructs ten chapters, each from six separately generated sections. Section prompts carry forward the shift and outline along with limited excerpts of earlier chapters and preceding sections. The completed dissertation draft assembles all chapters in order.

The grant stage generates six sections using the outline and excerpts from the assembled chapters. The sections cover aims and significance, research design, feasibility, evaluation, ethics and resources. The workflow produces one application-style proposal per pair for a generic opportunity.

## Hosted generation and verification

The hosted run records the requested OpenRouter alias and the concrete model identifier returned by the provider. The first accepted response establishes the identifier for subsequent requests. Generation settings govern reasoning effort and the output budget. A response is accepted after a normal stop when it has a positive completion-token count and meets the minimum word count for that step.

Each accepted response is checkpointed with its text, content digest, word count, token count and client-recorded request time. An assembled artifact sums the times and token counts of its component requests. Before rendering, the build matches the expected roster, reconstructs stage counts from pair records, checks file contents against their records and verifies prerequisite ordering. These checks establish whether each draft exists in the recorded form. Accuracy, coherence and scientific validity require review of the content.
