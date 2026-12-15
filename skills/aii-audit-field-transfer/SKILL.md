---
name: aii-audit-field-transfer
description: "Verify the FieldShifter Zenodo deposit and recalculate ordered-pair coverage, stage completion, or draft length summaries from the public numerical evidence."
---


# Audit FieldShifter’s public aggregate evidence

Use this skill to verify a scope-limited result from the original, versioned FieldShifter study ZIP. Follow the artifact-reproduction prerequisite to bind the archive and its matrix before analyzing either. Work from original bytes in a separate workspace and cite the deposit. The companion repository's rights notice reserves the manuscript, figures, and original study material. Retain derived counts, digests, and method details in the audit.

## Procedure

1. Record the versioned deposit DOI, ZIP name, byte size, and SHA-256. Hash the raw matrix member before parsing or reserializing it and compare with the evidence member. If either check fails, return that mismatch and hold the aggregate conclusion.
2. Enumerate the field IDs and construct their full ordered Cartesian product. Check repeated, missing, unexpected, and diagonal pairs against that roster. Count each stage separately using the same completion rule as the deposited evidence.
3. Match rows by the ordered pair key, then extract dissertation and grant word counts from the same row. Record any excluded or missing values and the resulting matched denominator. Recompute Pearson correlation at full available precision and compare using the deposit's rounding.
4. Keep the study revision, archive digest, raw matrix digest, and companion code revision distinct. Check text hashes as stored identifiers. The aggregate workflow needs public numeric fields and no generation calls.

## First check

Use the deposited matrix identity and report unique ordered pairs, completed stages, and the matched sample for correlation. The retained result has 961 unique pairs and places the correlation at 0.24 to two places. If one row is duplicated and another disappears, the overall row count can still be 961. Report both pair defects before interpreting the aggregate.

## Return a record

Include the DOI and identities, roster size, missing and duplicate keys, each stage's expected and observed completion count, and the recomputed statistic with units, matching rule, denominator, and precision. This verifies an aggregate for the deposited rows. Draft regeneration, evidence of writing quality, and causal claims require separate studies and permissions.

## Choose a reference

- [Audit the deposited transfer matrix](references/deposited-matrix.md). Locate the exact members, digests, pair checks, and expected aggregate.

## Inputs

- Exact downloaded FieldShifter study archive from the versioned Zenodo record
- Archive digest and declared matrix source revision

## Expected outputs

- Verified matrix binding and expected unique-pair counts
- One recalculated aggregate with its analysis population and scope

## Skill prerequisites

- aii-reproduce-artifact

## Sources

- <https://github.com/ActiveInferenceInstitute/FieldShifter/blob/8ec2501ba25c100b8163cd53c2376c3b4da65789/README.md>
- <https://github.com/ActiveInferenceInstitute/FieldShifter/blob/8ec2501ba25c100b8163cd53c2376c3b4da65789/RIGHTS.md>
- <https://doi.org/10.5281/zenodo.24878255>
