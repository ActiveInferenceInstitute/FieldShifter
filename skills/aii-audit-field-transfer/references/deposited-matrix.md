# Audit the deposited transfer matrix

1. Record the exact DOI and ZIP filename, byte count, and SHA-256. The inspected deposit had SHA-256 `e0fae7352ee3923bc27340c1ecdcd1b6764e59ada800a0c6d624bf5fe9a66c48`. Stop if the bytes differ from the intended deposit so the discrepancy can be reviewed.
2. Read `data/matrix_summary.json`, `data/evidence.json` and `data/length_structure.json` directly from the archive. Confirm that the raw matrix digest matches the evidence record. Record the upstream study revision independently of the repository checkout.
3. Confirm the matrix contains one row for each ordered pair of the 31 field IDs, including all 31 diagonal pairs. Check type and presence of per-stage measurements and compare derived completion counts for shift, outline, dissertation, and grant with the evidence report.
4. Independently compute one length summary over the exact matched population defined in the deposit. Include the sample count, units, aggregation method, and tolerance. Keep reciprocal pairs and shared field membership in mind when interpreting an aggregate.

## Compare with the retained check

The catalogue receipt `field-aggregate` for the [versioned Zenodo deposit](https://doi.org/10.5281/zenodo.24878255) records 961 unique ordered pairs, including 31 diagonal pairs, and 961 completed records at each of the four stages. It records Pearson `r = 0.24090223421677023` for the matched dissertation and grant word lengths, which rounds to the deposited `0.24`. Compare these values only after verifying the archive and raw matrix digests. Report any mismatch with its exact member, aggregation population and precision.

## Identity and comparison fields

- Versioned deposit `10.5281/zenodo.24878255`, archive digest `e0fae7352ee3923bc27340c1ecdcd1b6764e59ada800a0c6d624bf5fe9a66c48`.
- Raw `data/matrix_summary.json` digest `e3bec1f33048122a586e23b2a6e5cdaaaf39c4c16bb20a1a8ec1a002bfe0907d` in the retained audit.
- Study revision `1002160ce911755df15454f6954036d460bc80ed` from the matrix and companion checkout `8ec2501ba25c100b8163cd53c2376c3b4da65789` from the audit receipt.

Recompute Pearson correlation by taking the dissertation and grant word counts together for each `(source, target)` record. Joining the two variables by position after independently sorting them changes the comparison. Preserve the row relationship, exact matched count and exclusions, observed value, and the stored value's rounding to two decimal places. An aggregate audit addresses these deposited values without assessing causal transfer quality.

## Detect a duplicate with the expected row count

For synthetic fields A and B, the ordered roster is A→A, A→B, B→A, and B→B. Replacing B→A with a second A→B row preserves the count of four and keeps both diagonal rows. Compare exact pair keys and report the missing and repeated pairs separately before computing the aggregate.

## Retain the matched denominator for the reported statistic

After verifying the ordered keys, select rows that have both dissertation and grant word counts in the same pair. Retain the keys with a missing count and exclude them from both vectors under the matched-pair rule. If a recalculation uses a different missing-value filter, report its denominator and statistic separately. An apparent discrepancy caused by comparing differently filtered rows cannot establish that the deposited arithmetic is wrong.
