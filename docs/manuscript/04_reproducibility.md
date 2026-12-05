# Reproducibility and interpretation

## Reconstructing the reported results

The run records the generation revision, field-description hashes, framing prompt and model configuration. Its summary indexes completed artifacts by ordered pair and stage. Readers can recalculate coverage, lengths and paired comparisons from that summary. The [study matrix](#browse-corpus) locates the records for each direction. The artifact digests identify the exact underlying documents.

This manuscript renders from FieldShifter revision `{{FS_SOURCE_REVISION}}`. The [versioned study source](https://github.com/ActiveInferenceInstitute/FieldShifter/tree/v0.3.0) provides the manuscript and analysis code. The final build validated the retained artifacts, recomputed the figures and injected the observed values into the paper. The artifact manifest and rendered provenance identify the PDF and HTML outputs [@docxologytemplate2026]. Repeating generation requires the recorded model, prompt and input bindings. The hosted service can change both generated text and elapsed time.

## Scope of inference

The measured outcomes describe this finite roster and generation protocol. Using a different description under the same field name or changing the prompt could change its apparent role in the matrix. Reciprocal outputs share the same descriptions with roles reversed. Other pairs can share a source or target, and dissertation and grant drafts from one pair share earlier generated material. Generalizing beyond the roster would require a sampling model that accounts for these dependencies, as in analyses of dyadic data [@aronow2015].

Word counts capture how much text the workflow generated under its prescribed document structure. Claim accuracy, agreement with cited evidence, consistency across sections and budget feasibility are separate properties that require content review. The same distinction applies to balancing the roster. Every field has a self-pair, but its prompt still assigns two roles and explicitly asks for a mapping. A target-only baseline must be generated under its own prespecified conditions.

## Prospective benchmark for transfer

The benchmark asks whether a proposal can formulate a more testable hypothesis when given a specific source method. Before generation and scoring, freeze the field descriptions, target briefs, prompt templates, model identifier, completion budget, acceptance rules and sampling plan. Sample across both field roles and keep both directions of selected cross-field pairs together. The unit of evaluation is the pair of drafts generated for the same target brief under the two conditions. A manifest binds the assignments, input files and artifacts by digest so reviewers can trace each score to the underlying text.

In the transfer condition, give the assigned source description and ask for a mapping to the target problem. In the target-only condition, give the target brief and the same document outline with a general request for a research plan. Both conditions use the same target materials, model and completion budget. Mask condition labels and generation provenance from independent target-domain raters, present the same sections within a common review budget and randomize presentation order. Ask raters to guess the condition before unmasking so the study can report how well blinding held.

The primary comparison is the paired difference in testability for the same target brief. Prespecify rubric items for a measurable outcome, an informative comparator and an observation that would count against the main hypothesis. Have raters identify the passage supporting each score. Rate feasibility and prior-art novelty separately, using an independent literature search for novelty. For transfer drafts, assess how faithfully the proposed mechanism preserves the specified source relation. Report agreement among raters, generation and review attrition by condition, and the number of brief comparisons that can be scored. Preserve reciprocal pairing and account for shared fields and repeated raters when estimating uncertainty.

The contrast jointly tests supplying a source and asking the model to transfer it. The benchmark outcome is a rating of a written plan. A separate execution assessment would record implementation costs, protocol deviations and results against measurable success criteria for a prespecified subset. Blinded expert review and separate execution follow-up have precedent in research-ideation studies [@si2025ideation; @si2026execution].
