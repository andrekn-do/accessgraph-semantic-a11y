# Booking bs-sem-115 Change service revision

This contract uses the existing artifact-isolation schema and is **inactive and
review-pending**. It replaces the scenario only for this prospective check. The
historical Booking Batch C contract and its evidence and verdict are unchanged.

Both benchmark runs click Change service at Review (BS-S004). The link retains
its text, accessible name, and /services href. The only configured seeded
effect changes its activation route to /schedule.

| Contract side | Benchmark destination | Independent clean reference action |
| --- | --- | --- |
| Clean | /services (BS-S001) | change-service |
| Seeded | /schedule (BS-S002) | change-appointment |

The Schedule acquisition action is not the benchmark action. Both references
were independently acquired with booking-clean; their approved use is pinned
by exact reference ID, approval ID, and file digest. The sealed acquisition
recipes retain their historical parser-only contract pointer; validation uses
this overlay's contract and requirements for the actual destination checks.

The one-case tracker is derived from the current benchmark row and carries
the validator's graph-context marker, consistent with the production registry.
The committed tracker, graph inventory, policies, and reference configuration
are unchanged. The production CLI validated the new overlay against the
sealed packages in place; see validation-results.json for reproducibility
and reports/bs-sem-115.json for the unmodified report. Exact reference
validation was performed separately using the generic approval validator.

Technical PASS does not assign a semantic verdict or approve the contract.
The revised case still needs fresh semantic assessment and subsequent formal
review; neither it nor bs-sem-124 is active.
