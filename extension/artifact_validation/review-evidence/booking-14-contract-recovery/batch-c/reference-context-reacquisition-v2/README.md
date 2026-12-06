# Booking Batch C matching-context reference reacquisition v2

Status is `ACQUIRED_PENDING_INDEPENDENT_REVIEW`.

This checkpoint records the successful acquisition of four independent clean
Booking destination references from the fixed historical source revision. The
full external package remains outside Git at:

```text
D:/Thesis/accessgraph-acquisition-workspace-v2/accessgraph-booking-batch-c-matching-context-historical-v2
```

The acquisition used the detached exact-byte tooling clone at
`D:/Thesis/accessgraph-tooling-exact-eol-e6f146d9`. Its HEAD is
`e6f146d9e511ff57e5a5cfefd5e9005fa01267eb` and its tree is
`c17e0daffcebdacaff0fbc7389a5e6963e124236`. All 25 execution-path files were
byte-identical to their committed blobs and Git status was clean under the
process-scoped `core.autocrlf=false` override. No persistent Git configuration
was changed.

The driver preflight passed before browser acquisition. It bound the historical
repository commit `ce5a0a10a221a57d6103241a1137f28445239f32`, Booking subtree
`517a65aadffcd65ae9a2f4e2197d657a3368db5c`, runtime and dependency closure,
protected workspace ACL, original v1 package, and exact tooling provenance.

The sealed package contains four unique references, four unique run IDs, and
four unique graph hashes. Each reference has two states and one transition,
with DOM, AX, accessibility-context, screenshot, metadata, graph, transition,
and capture records present. No seeded mutation was activated.

Strict SHA-256 comparison of each independently acquired destination against
the corresponding retained observed destination passed for both `dom.html` and
`aria_snapshot.json`:

- `bs-sem-115` clean: `/schedule`, `BS-S002`.
- `bs-sem-115` seeded destination reference: `/services`, `BS-S001`.
- `bs-sem-124` clean: `/confirmation`, no canonical state.
- `bs-sem-124` seeded destination reference: `/details`, `BS-S003`.

The screenshot artifacts are retained and integrity-bound but are not used to
claim strict destination equivalence. The package remains
`ACQUIRED_PENDING_TECHNICAL_CHECK`; no v2 production-loader binding, formal
approval, contract change, graph-requirement change, or activation is created
by this checkpoint.

`acquisition-summary.json` records package and provenance identities.
`reference-mappings.json` records the four reference bindings and exact DOM/AX
comparisons. Independent package review and the later approval workflow remain
pending.
