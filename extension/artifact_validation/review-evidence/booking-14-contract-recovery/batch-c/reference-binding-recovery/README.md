# Booking Batch C reference binding recovery

This checkpoint applies the existing production artifact-contract validator to
the two inactive Batch C contracts through an isolated prospective overlay. It
does not modify the active graph-reference registry, graph requirements,
current-policy plan, provisional contracts, or retained evidence.

## Lifecycle boundary

The four destination references have authoritative maintainer approval. This
checkpoint separately configures those references for prospective technical
validation. Technical PASS establishes contract and graph-evidence
compatibility only; semantic assessment, contract approval, policy activation,
and post-activation validation remain pending.

## Bindings

| Case | Contract transition | Clean destination reference | Seeded destination reference |
| --- | --- | --- | --- |
| `bs-sem-115` | `/review` (`BS-S004`) via `change-appointment`: `/schedule` (`BS-S002`) vs `/services` (`BS-S001`) | `booking-bs-sem-115-clean-schedule` | `booking-bs-sem-115-clean-services` |
| `bs-sem-124` | `/review` (`BS-S004`) via `confirm-booking`: `/confirmation` (`null`) vs `/details` (`BS-S003`) | `booking-bs-sem-124-clean-confirmation` | `booking-bs-sem-124-clean-details` |

The acquisition transitions for the references are independent evidence paths.
They establish destination identities and are not represented as the benchmark
transition for either case.

## Prospective validation

`prospective-graph-requirements.json` contains exactly two inactive
`paired_transition_invariants` requirements. `prospective-tracker.csv` is a
disposable loader fixture for those requirements, and
`acquisition-recipes.json` is byte-identical to the independently verified
external package recipe file. The production validator consumes these files,
the retained clean/seeded case corpus, and the external reference runs.

The historical Batch C checkpoint and contract `draft_review` fields continue
to record `INSUFFICIENT_EVIDENCE`. The reports in `production-validation/` are
the next recovery checkpoint and do not rewrite that history.

## Actual outcome

The production run validated all four configured references as `PASS`, including
their source identity, acquisition transition, destination invariant, package
provenance, and case ownership. Both case transitions and both contract-side
destination invariants also passed.

The final technical result is nevertheless `FAIL` for both cases. The existing
destination-reference comparator requires complete DOM and AX equality between
the independently acquired destination and the historical observed destination.
The independently acquired Schedule, Services, and Details states carry
different workflow context. The independently acquired Confirmation state is AX
equivalent but differs in the built script asset URL because it came from the
current capture source rather than the historical retained source. These are not
authorized contract mutation differences, so the validator correctly rejects
them instead of treating destination identity alone as full isolation evidence.

| Case | Historical outcome | Recovery run | Reference validation | Blocking comparison |
| --- | --- | --- | --- | --- |
| `bs-sem-115` | `INSUFFICIENT_EVIDENCE` | `FAIL` | 2/2 `PASS` | Schedule and Services workflow-context DOM/AX differences |
| `bs-sem-124` | `INSUFFICIENT_EVIDENCE` | `FAIL` | 2/2 `PASS` | Confirmation asset URL and Details workflow-context differences |

The aggregate remains 12/14 technically recovered cases. Reaching 14/14 would
require new independently acquired destination states that match the retained
workflow context, or a separately reviewed production comparison model that
strictly authorizes the non-semantic context differences. Neither is introduced
by this checkpoint.

## Provenance and limitations

- Retained Booking source tree: `517a65aadffcd65ae9a2f4e2197d657a3368db5c`.
- Current reference-capture source tree: `d32dc6ecf3465abee7353c8834b556033d0d71df`.
- External reference package: `D:/Thesis/checkpoint-reviews/accessgraph-booking-batch-c-four-destination-references-4c1559c2-v1`.
- The package remains external and path-bound on the review workstation.
- Seeded evidence was consulted; no clean-first provenance is claimed.
- No LLM semantic judgment or accessibility approval is recorded here.
- Both cases remain inactive.
- Active reference and requirement counts remain 54 and 35; this overlay adds
  no production configuration.
