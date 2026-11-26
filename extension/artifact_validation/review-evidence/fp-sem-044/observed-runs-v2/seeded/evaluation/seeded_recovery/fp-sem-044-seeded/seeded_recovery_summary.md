# Seeded Recovery Summary

- Config: `finance-portal-fp-sem-044`
- App: `finance-portal`
- Expected seeds: 1
- Recovered seeds: 1
- Matched candidates: 1
- Candidate recovery rate: 1.000

This is private evaluation output for known seeded cases. It is not a general recall metric.

## Seed Results

| Seed | Type | Status | State | Evidence | Candidate | Matches |
| --- | --- | --- | --- | --- | --- | ---: |
| `fp-sem-044` | `autocomplete-purpose-mismatch` | `recovered_to_candidate` | `state_acquired` | `evidence_found` | `candidate_recovered` | 1 |

## Boundaries

- Candidate-level recovery is counted once per seed.
- Confirmation, report, static-baseline, graph-ablation, and baseline-negative scoring are not included.
- Seed IDs and expected labels must stay out of crawler artifacts, candidates, review packets, confirmations, and reports.
