# Booking 33-case inactive formal-review checkpoint

This checkpoint prepares 33 independently traceable Booking Scheduler artifact
contracts for a later formal decision. Every proposal remains
`pending-formal-decision`, every observed-run mapping remains inactive, and no
Booking case is selected by the active 146-case artifact policy.

The retained repository evidence contains the original clean and seeded state
artifacts, graphs, transitions, and acquisition metadata required by each
contract. The complete candidate, counterfactual, replay, and focused-test
outputs remain in the immutable external package:

`D:\Thesis\checkpoint-reviews\accessgraph-booking-50-scaled-batch-ce5a0a10-v3`

Materialize one case into an existing short external directory:

```powershell
$Root = 'D:\ag-review\bs-sem-112'
New-Item -ItemType Directory -Path $Root | Out-Null
python extension/tools/materialize_observed_evidence.py `
  --mapping extension/artifact_validation/bs-sem-112-observed-runs-v1.json `
  --artifact-root $Root
```

The raw run metadata intentionally retains historical absolute paths. Seeded
evidence was consulted during scaled preparation and review, so no clean-first
provenance claim is made. Candidate recovery is deterministic taxonomy-guided
scoring and is not LLM-confirmed judgment.

Package-level negative controls are configured and passing only for
`bs-sem-113`, `bs-sem-137`, `bs-sem-151`, and `bs-sem-152`. The other 29 cases
truthfully remain `NOT_CONFIGURED`; focused tests may provide additional
case-specific counterfactual coverage without changing that package-level
status. `bs-sem-123` and `bs-sem-125` retain their required graph transition,
trigger, destination, and destination-isolation evidence.

The 16 insufficient-evidence cases and blocked `bs-sem-116` remain outside this
checkpoint. Their original dispositions and diagnostics remain in the external
package and are summarized by the checkpoint index.
