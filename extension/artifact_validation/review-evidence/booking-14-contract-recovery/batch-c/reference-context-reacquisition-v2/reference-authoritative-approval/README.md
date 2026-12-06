# Booking Batch C historical-v2 authoritative reference approvals

Status: `MAINTAINER_APPROVED_WITH_DOCUMENTED_LIMITATIONS`

This checkpoint records four individual technical graph-reference approvals
under the established `MAINTAINER_APPROVAL` route. Andre Khoi Nguyen Do, acting
as AccessGraph dataset maintainer, explicitly affirmed the displayed
four-reference attestation in the current project conversation. The attribution
is organizational and repository-controlled, not cryptographic or independent
human sign-off.

## Approved references

| Reference | Case | Transition | Decision |
| --- | --- | --- | --- |
| `booking-bs-sem-115-clean-schedule-historical-v2` | `bs-sem-115` | `/review` (`BS-S004`) -> `/schedule` (`BS-S002`) via `change-appointment` | `APPROVED` |
| `booking-bs-sem-115-clean-services-historical-v2` | `bs-sem-115` | `/review` (`BS-S004`) -> `/services` (`BS-S001`) via `change-service` | `APPROVED` |
| `booking-bs-sem-124-clean-confirmation-historical-v2` | `bs-sem-124` | `/review` (`BS-S004`) -> `/confirmation` (`null`) via `confirm-booking` | `APPROVED` |
| `booking-bs-sem-124-clean-details-historical-v2` | `bs-sem-124` | `/review` (`BS-S004`) -> `/details` (`BS-S003`) via `edit-details` | `APPROVED` |

The proposal workflow marker is `TECHNICALLY_CHECKED`; the independently bound
production technical result remains `PASS`. The status correction only aligns
the proposal lifecycle representation with the existing approval validator and
does not alter evidence, source, transition, or technical-result bindings.

Each approval binds one corrected proposal digest, one exact v2 reference and
case, its own acquisition run and graph evidence, the historical application
revision, and the committed production-loader result. The generic production
approval validator returns `VALID_AUTHORITATIVE_REFERENCE_APPROVAL` for each
record separately. The Confirmation canonical state remains literal JSON
`null`.

Accepted limitations are organizational reviewer authentication, absolute
Windows-path portability for the retained external package, and screenshot
integrity without a pixel-equality claim. These approvals establish technical
graph-reference suitability only. They do not establish semantic accessibility
violations, configure references, add graph requirements, approve the Batch C
contracts, or activate benchmark cases.
