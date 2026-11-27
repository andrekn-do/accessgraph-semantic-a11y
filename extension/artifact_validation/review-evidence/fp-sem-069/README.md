# fp-sem-069 formal contract review evidence

Formal artifact-contract review is complete. The human-authorized authoritative
record `extension/artifact_validation/finance-fp-sem-069-review.json` records
`PASS`; the source technical assessment remains
`PASS_WITH_DOCUMENTED_LIMITATIONS`. The reviewed contract and retained evidence
remain unchanged. A later, separately reviewed activation commit added the case
to the 122-case feature-branch policy, and actual post-activation validation is
now recorded in `fp-sem-069-artifact-policy-activation-results.json`.

## Evidence identity

The retained runs originate from external package
`accessgraph-fp-sem-069-evidence-6aa63228` at repository commit
`6aa63228805f925e998cc335f33858dbe756d381` and tree
`d425a4bdb252d539afbc8546b72b142bd9b98391`.

| Role | Files | Bytes | Packaged raw tree SHA-256 | Original complete run tree SHA-256 |
|---|---:|---:|---|---|
| clean | 8 | 402101 | `c67c85e4e8c8cbc3328110ca1c90fff77a6395279c3f42a3d40cbe8606b10b26` | `a2d1a6044120c41bdd253212d4a9a25f4b3bb6774697f33a3444eb409ce1b5f5` |
| seeded | 8 | 402124 | `111cf570af7916ea7b60d28e4770aed17843d62b78e239e477d3fcd6fd5822db` | `9207a59219179a8f2b0cfcffcf7776141316e5ca4df2364ea084c587df29b80e` |

The complete-run identities cover the original combined acquisition and
offline outputs. The committed directories cover the exact packaged raw
acquisition subsets only. Sibling, genuine-monthly, clean-after-seeded,
offline recovery, and replay evidence remain bound by the external package
and provenance-supplement digests in the pending proposal record.

## Case boundary

Both retained runs represent `/accounts`, canonical state `FP-S001`, focused
state `accounts-yearly-view`. Clean uses `finance-portal-clean`; seeded uses
`finance-portal-fp-sem-069`. Only the spending chart `alt` and corresponding
AX image name differ. The annual SVG, selected Yearly control, `This year`
caption, heading, legend, route, behavior, and screenshot remain unchanged.

The contract has `transition: null`, and the registry declares
`graph_context_needed: not_required`. Empty `transitions.json` is acceptable
for this state-local case only and is not a precedent for graph-dependent
cases. Candidate recovery is production matching, not LLM confirmation.

## Materialization

Materialize into a new disposable artifact root with the existing safe tool:

```powershell
New-Item -ItemType Directory .validation-artifacts\fp-sem-069-review | Out-Null
python -m extension.tools.materialize_observed_evidence `
  --mapping extension\artifact_validation\fp-sem-069-observed-runs-v1.json `
  --artifact-root .validation-artifacts\fp-sem-069-review
```

The mapping remains inactive and is not the default mapping. It verifies
source and destination trees, rejects unsafe or overlapping paths, and does
not replace mismatching destinations.

## Counterfactual replay

The provenance supplement contains the parameterized replay script. On the
independent review host, direct `.ps1` execution was blocked by local policy.
Where a reviewer is permitted to use a process-local override, the successful
fallback was:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File `
  D:\Thesis\checkpoint-reviews\accessgraph-fp-sem-069-provenance-review-6aa63228\replay\replay.ps1 `
  -Repository D:\Thesis\accessgraph-semantic-a11y `
  -OriginalEvidencePackage D:\Thesis\checkpoint-reviews\accessgraph-fp-sem-069-evidence-6aa63228 `
  -SupplementRoot D:\Thesis\checkpoint-reviews\accessgraph-fp-sem-069-provenance-review-6aa63228 `
  -OutputRoot D:\Thesis\checkpoint-reviews\fp-sem-069-replay-disposable `
  -PythonExecutable python
```

This does not change persistent execution policy and may still be prohibited
in a more restricted environment. The output directory must not already
exist. The replay uses retained states and candidates only; it performs no
browser acquisition, candidate generation, or LLM judgment.

## Remaining limitations

- Original transient counterfactual input bytes were not retained.
- Reconstructed inputs are deterministic equivalents, not authenticated
  historical inputs.
- The original mixed-shell transcript remains historically unresolved.
- The replacement PowerShell replay procedure was independently verified.
- Process-local execution-policy bypass was necessary on the review host.
- Browser-context UUIDs were not retained.
- The normalized state-local runs contain no transition records; this is
  acceptable only because this contract has `transition: null` and does not
  require graph context.
- Windows long-temporary-path portability remains a limitation.

The proposal record is preserved byte-for-byte as the immutable pre-decision
review input. Human authorization for the formal contract decision was supplied
on 2026-11-26 without a fabricated reviewer identity or cryptographic signature.
Activation commit `d7f6ed4a3fb6774d03ea87c48bcb44b15dc89069` selects the reviewed contract in
the 122-case feature-branch policy. Actual validation against that commit
produced 120 PASS, zero FAIL, and two `INSUFFICIENT_EVIDENCE` outcomes
(`fp-sem-029` and `fp-sem-063`); `fp-sem-069` is PASS. The historical inactive
mapping retains its original 121-case boundary metadata, while the active plan
selects its reviewed manifest. Graph requirements and all 46 reference
identities remain unchanged.
