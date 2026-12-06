# Booking Batch C historical-v2 reference approval preparation

Preparation-time status: `AUTHORITY_METADATA_REQUIRED`

This checkpoint prepares four individually owned historical-v2 Booking graph
references for the established `MAINTAINER_APPROVAL` route. It does not record
an authoritative decision, configure a reference, add a graph requirement, or
activate `bs-sem-115` or `bs-sem-124`.

## Decision-ready references

| Reference | Case side | Transition | Recommendation | Decision |
| --- | --- | --- | --- | --- |
| `booking-bs-sem-115-clean-schedule-historical-v2` | `bs-sem-115` clean | `/review` (`BS-S004`) -> `/schedule` (`BS-S002`) via `change-appointment` | `READY_FOR_APPROVAL` | Pending |
| `booking-bs-sem-115-clean-services-historical-v2` | `bs-sem-115` seeded | `/review` (`BS-S004`) -> `/services` (`BS-S001`) via `change-service` | `READY_FOR_APPROVAL` | Pending |
| `booking-bs-sem-124-clean-confirmation-historical-v2` | `bs-sem-124` clean | `/review` (`BS-S004`) -> `/confirmation` (`null`) via `confirm-booking` | `READY_FOR_APPROVAL` | Pending |
| `booking-bs-sem-124-clean-details-historical-v2` | `bs-sem-124` seeded | `/review` (`BS-S004`) -> `/details` (`BS-S003`) via `edit-details` | `READY_FOR_APPROVAL` | Pending |

## Technical basis

The retained external package is
`D:/Thesis/accessgraph-acquisition-workspace-v2/accessgraph-booking-batch-c-matching-context-historical-v2`.
Its manifest SHA-256 is
`5fe2fb8ebd2408f8779082ac090065eefcc590886625a13e595331c2f16825d1`
and its canonical package-tree SHA-256 is
`20220abd137a7a4d93a8d00c3e5340d86de63f82c2be81b6dee673c343b89831`.
The acquisition driver SHA-256 is
`74998da48d99b1b63101b5c81c2bafdec070166cb299a9c86564b0ea06a1cb17`.

Each proposal uses `TECHNICALLY_CHECKED` as its workflow status while retaining
the production loader's underlying technical result as `PASS`. The workflow
marker does not replace or reinterpret the bound technical result.

The package binds historical application commit
`ce5a0a10a221a57d6103241a1137f28445239f32`, Booking subtree
`517a65aadffcd65ae9a2f4e2197d657a3368db5c`, acquisition tooling commit
`e6f146d9e511ff57e5a5cfefd5e9005fa01267eb`, and tooling tree
`c17e0daffcebdacaff0fbc7389a5e6963e124236`. Each proposal binds its own run,
graph, transition, capture, source, and destination digests. The committed
production loader reports `PASS` for provenance, source identity, transition,
and destination isolation for all four references.

The Confirmation destination preserves literal JSON `null` as its canonical
state. The recorder's normalized empty metadata value is not used as a
canonical identity.

## Authority boundary

The previously selected maintainer route establishes who may decide, not the
decision itself. The known route is `MAINTAINER_APPROVAL`; the established
maintainer is Andre Khoi Nguyen Do in the role AccessGraph dataset maintainer.
This is organizational and repository attribution, not cryptographic
authentication or independent human sign-off.

At proposal preparation, no attributable outcome had been recorded for any of
the four newly acquired v2 references. Each reference still required an explicit
maintainer outcome, decision-recording timestamp, reference-specific rationale,
and accepted limitations. The preparation index preserves that earlier
zero-approval state.

The four individual maintainer decisions were subsequently recorded in the
[authoritative approval checkpoint](../reference-authoritative-approval/README.md).
Those approvals do not change the active benchmark configuration. The original
v1 approvals remain scoped to their original reference IDs and evidence.

The independent acquisition-package review is a prerequisite supplied by the
task context rather than a standalone signed repository artifact. Screenshot
files are retained and integrity-bound but are not part of the strict DOM/AX
destination-equivalence claim. Reference approval would not establish a
semantic violation, approve either case contract, or activate either case.
