# Checkout Batch 3 combined approval checkpoint

This checkpoint binds exactly 27 Checkout Batch 3 cases that completed independent technical review, formal semantic assessment, and an independently reviewed inactive approval-preparation checkpoint. Authorized `artifact-contract-review-v1` records now record authoritative `PASS` decisions with documented limitations.

- Track A: co-sem-064, co-sem-065, co-sem-074, co-sem-075, co-sem-093, co-sem-110, co-sem-120, co-sem-121, co-sem-122, co-sem-123, co-sem-124, co-sem-125, co-sem-126, co-sem-131.
- Track B: co-sem-128 and co-sem-132.
- Track C: co-sem-076, co-sem-077, co-sem-078, co-sem-079, co-sem-080, co-sem-081, co-sem-086, co-sem-111, co-sem-134, co-sem-135, co-sem-136.

Each case has a byte-identical reviewed contract copy, inactive one-case cohort and manifest, digest-pinned observed-run mapping, immutable pending formal-decision proposal, and separate authoritative `PASS` review record. The proposals remain `pending-formal-decision` as historical preparation records. They bind the committed Track A/B/C source checkpoints and truthfully record that the semantic assessment exists only as a prior Codex read-only report in task context, without inventing a standalone artifact or digest.

The coordinated requirements for co-sem-086, co-sem-128, and co-sem-132 remain complete. The nine error-message cases preserve their input target, id-anchored error target, aria-describedby relationship, two mandatory evidence projections, and one logical grouped candidate. The stale-error cases retain their empty-submit-to-malformed-value histories.

Seeded evidence was consulted; no clean-first provenance is claimed. Independent controls remain `NOT_CONFIGURED` where recorded. Historical absolute paths are provenance references only. Deterministic candidate recovery is not LLM confirmation, no independent human accessibility-expert confirmation is claimed, formal approvability is not authoritative approval, and approval is not activation.

The mappings can be materialized independently with the existing production tool, for example:

```powershell
$env:PYTHONPATH = (Get-Location).Path
python -m extension.tools.materialize_observed_evidence --mapping extension/artifact_validation/co-sem-064-observed-runs-v1.json --artifact-root D:\ag-b3-064
```

No Batch 3 manifest is selected by the current 206-case policy. Approval accepts the benchmark contracts under the documented procedure; it neither establishes LLM detection correctness nor activates a case.
