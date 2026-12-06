# Booking Batch C destination-reference proposal

This checkpoint proposes four independently acquired clean-baseline destination
references for `bs-sem-115` and `bs-sem-124`. It does not approve or activate
them.

| Reference | Case side | Independent workflow | Destination | Status |
|---|---|---|---|---|
| `booking-bs-sem-115-clean-schedule` | clean | Services, select Consultation, Continue to schedule | `/schedule`, `BS-S002` | `TECHNICALLY_CHECKED`, `PENDING_INDEPENDENT_REVIEW` |
| `booking-bs-sem-115-clean-services` | seeded destination | Complete booking, Book another appointment | `/services`, `BS-S001` | `TECHNICALLY_CHECKED`, `PENDING_INDEPENDENT_REVIEW` |
| `booking-bs-sem-124-clean-confirmation` | clean | Review, Confirm booking | `/confirmation`, canonical state `null` | `TECHNICALLY_CHECKED`, `PENDING_INDEPENDENT_REVIEW` |
| `booking-bs-sem-124-clean-details` | seeded destination | Schedule, select date and time, Continue to details | `/details`, `BS-S003` | `TECHNICALLY_CHECKED`, `PENDING_INDEPENDENT_REVIEW` |

Every capture used profile `booking-clean` in a separate browser context. The
captures came from current Booking application subtree
`d32dc6ecf3465abee7353c8834b556033d0d71df`, whose runtime equivalence to the
historical case-evidence subtree
`517a65aadffcd65ae9a2f4e2197d657a3368db5c` was established by the committed
Booking recovery checkpoint. These are new current-source captures, not
historical evidence and not copies of either case's retained run.

The immutable raw package is identified by package id
`accessgraph-booking-batch-c-four-destination-references-4c1559c2-v1`, manifest
SHA-256 `88e43e2e7bb1eb7c8b6e02cde69b4f9b014dd5147f20457445c1a3f0fda8bea1`,
and package-tree SHA-256
`d60e9b9fdb8cc5e55140fb5e9eb1ab707d0d1b36c392f19e885a5be2d71111c7`.
All repository bindings use package-relative paths.

The generic destination validator passes all four references. Negative probes
reject wrong destination routes and missing transitions; the Confirmation
probe also rejects an invented canonical identity. The focused recorder uses
an empty internal sentinel in state metadata when no canonical identity is
available, while the proposal and capture declaration retain schema-level
`null`. No state identity was invented.

Production binding remains separate work. The graph-reference recipe loader
does not yet support `booking-scheduler`, its current application-source
layout, or a `null` source canonical identity. Independent review, explicit
approval, bounded loader compatibility, authoritative contract/reference
binding, graph-requirement registration, and production revalidation are all
still required. The active 54-reference registry and 286-case policy are
unchanged.
