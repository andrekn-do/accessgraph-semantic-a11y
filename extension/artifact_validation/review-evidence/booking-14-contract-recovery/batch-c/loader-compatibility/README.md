# Booking Batch C graph-reference loader compatibility

Status: `IMPLEMENTATION_PENDING_INDEPENDENT_REVIEW`

This checkpoint adds the minimum production loader compatibility needed to
parse and technically validate four independently acquired Booking Scheduler
destination references. It does not approve a reference, change either Batch C
contract verdict, or add a reference to the current policy.

## Package identity reconciliation

The retained external package is:

`D:\Thesis\checkpoint-reviews\accessgraph-booking-batch-c-four-destination-references-4c1559c2-v1`

Independent byte hashing and complete manifest verification established these
authoritative identities:

- package manifest: `88e43e2e7bb1eb7c8b6e02cde69b4f9b014dd5147f20457445c1a3f0fda8bea1`
- canonical package tree: `d60e9b9fdb8cc5e55140fb5e9eb1ab707d0d1b36c392f19e885a5be2d71111c7`
- technical checks: `f51a3558e23a9c9b389e539a71c7a61af3d49948251b2570f4f9ce0544cbe524`
- acquisition driver: `4e29b09cea0c7c218bff18510fa649281a6bdfeafa762d70ffcdb5cb89deb140`
- source provenance: `9715df760a06e17eaf3f24f74e4e8e0541d8a797ae7250b697f061cf79246710`

All 62 declared files match their recorded sizes and SHA-256 values. The
canonical manifest inventory is byte-identical to `package-tree.txt`; no files
are missing or unexpected. A later report printed different suffixes for the
first three digests while preserving their correct eight-character prefixes.
Those values occur in neither the package nor repository records and are a
report transcription error, not another hashing convention or a package
content change.

## Loader corrections

| Gap | Previous behavior | Correction |
| --- | --- | --- |
| Booking profile and dispatch | `booking-scheduler` / `booking-clean` rejected | Registers the existing clean profile, runner, and SPA dispatch |
| Booking source layout | Assumed `extension/apps/<application>` | Resolves `benchmarks/local-spas/booking-scheduler` and its 29 tracked files |
| Explicit canonical null | Source identity required a nonempty string and `None` could skip comparison | Requires field presence; explicit `null` accepts only absent recorder identity |
| External acquisition provenance | Accepted only the production capture script | The four reviewed Booking reference identities require the exact reviewed package and `payload/acquisition_driver.py` provenance |

Provenance policy is selected from the trusted Booking application, profile,
and four-reference identity binding, never from the run's mutable
`source_script` value. Once that binding requires Booking package provenance,
the loader verifies the complete package manifest and tree, exact driver and
source-provenance digests, package-relative run ownership, current source
content, runner and SPA identities, routes, state identities, and acquisition
metadata. Substituting the generic repository capture-script value therefore
fails inside the Booking-specific path and cannot select generic validation.
Unknown Booking references and incompatible application/profile bindings fail
closed. Existing non-Booking applications, including Checkout, retain the
production capture-script rule.

## Technical outcomes

The production parser, provenance verifier, transition validator, and
destination-invariant validator each return `PASS` for:

- `booking-bs-sem-115-clean-schedule`
- `booking-bs-sem-115-clean-services`
- `booking-bs-sem-124-clean-confirmation`
- `booking-bs-sem-124-clean-details`

These are technical diagnostics using the provisional contracts. Technical
loading is not authoritative approval. The four references remain absent from
the 54 configured references, no approval record exists, and both Batch C
contracts retain `INSUFFICIENT_EVIDENCE` pending reference approval and formal
semantic review.

## Verification

- focused Booking and existing Checkout graph-reference tests: 82 passed,
  including rejection of generic-script substitution while retaining the
  Booking package binding
- isolation, Checkout binding, Booking Batch C, and Finance graph regressions:
  166 passed
- Python syntax, JSON parsing, control-byte, and Git whitespace checks: PASS

No browser evidence was acquired or regenerated. The external package and the
original seven-file Batch C checkpoint remain byte-identical.
