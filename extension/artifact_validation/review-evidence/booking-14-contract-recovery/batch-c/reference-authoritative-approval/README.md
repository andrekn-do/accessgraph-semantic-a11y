# Booking Batch C graph-reference maintainer approvals

Status: `MAINTAINER_APPROVED_WITH_DOCUMENTED_LIMITATIONS`

This checkpoint records four individual `graph-reference-approval-v1`
decisions by AccessGraph dataset maintainer Andre Khoi Nguyen Do. The decisions
approve the integrity and suitability of independently acquired destination
graph-reference evidence. They do not approve semantic accessibility
violations, configure references, add graph requirements, or activate cases.

The maintainer selected the `MAINTAINER_APPROVAL` workflow in the current
project review conversation. The records use organizational and repository
attribution rather than a cryptographic signature and do not claim independent
human sign-off. The formal decision-recording timestamp is
`2026-12-06T14:55:45.593Z`; it is not presented as the timestamp of the earlier
workflow selection.

| Reference | Case | Transition | Decision |
| --- | --- | --- | --- |
| `booking-bs-sem-115-clean-schedule` | `bs-sem-115` | `/services` (`BS-S001`) -> `continue-to-schedule` -> `/schedule` (`BS-S002`) | `APPROVED` |
| `booking-bs-sem-115-clean-services` | `bs-sem-115` | `/confirmation` (`null`) -> `book-another-appointment` -> `/services` (`BS-S001`) | `APPROVED` |
| `booking-bs-sem-124-clean-confirmation` | `bs-sem-124` | `/review` (`BS-S004`) -> `confirm-booking` -> `/confirmation` (`null`) | `APPROVED` |
| `booking-bs-sem-124-clean-details` | `bs-sem-124` | `/schedule` (`BS-S002`) -> `continue-to-details` -> `/details` (`BS-S003`) | `APPROVED` |

Each record binds one committed approval proposal, the retained technical
result, source and destination artifacts, acquisition provenance, and the
distinct current and historical Booking source identities. The retained
62-file evidence package remains external at its recorded absolute Windows
path. The generic validator verifies immutable bindings but does not establish
every domain-specific semantic independently.

All four references remain unconfigured. `bs-sem-115` and `bs-sem-124` remain
technically `INSUFFICIENT_EVIDENCE` and inactive pending subsequent reference
binding, contract validation, semantic assessment, and separately reviewed
activation work.
