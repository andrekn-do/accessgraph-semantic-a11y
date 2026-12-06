# Booking Batch C historical-v2 loader compatibility

Status is `TECHNICAL_VALIDATION_PASS_PENDING_INDEPENDENT_REVIEW`.

The original acquisition checkpoint is preserved byte-for-byte. Its statement
that the production loader was v1-only records the state at acquisition time.
This separate checkpoint adds strict production-loader support for the sealed
historical-v2 package without changing the package, its acquisition driver, or
the acquisition checkpoint.

The loader selects v2 policy only for the four trusted historical-v2 reference
IDs. It then requires the exact package manifest, canonical package tree,
complete 61-entry declared inventory and 63-file physical inventory, packaged
driver path and digest, historical Booking source, current tooling source, and
the exact recipe verified against trusted SHA-256 and package-tree digest
bindings. Unknown or incompatible Booking references fail closed and do not
fall through to generic or v1 provenance.

The retained external package is:

```text
D:/Thesis/accessgraph-acquisition-workspace-v2/accessgraph-booking-batch-c-matching-context-historical-v2
```

Its manifest SHA-256 is
`5fe2fb8ebd2408f8779082ac090065eefcc590886625a13e595331c2f16825d1`
and its canonical package-tree SHA-256 is
`20220abd137a7a4d93a8d00c3e5340d86de63f82c2be81b6dee673c343b89831`.
The packaged driver is `payload/acquisition_driver.py`, SHA-256
`74998da48d99b1b63101b5c81c2bafdec070166cb299a9c86564b0ea06a1cb17`.

Historical application provenance remains distinct from tooling provenance.
The historical source is commit
`ce5a0a10a221a57d6103241a1137f28445239f32`, full tree
`efd73a9830c46631ba7657664767d54032a94099`, and Booking subtree
`517a65aadffcd65ae9a2f4e2197d657a3368db5c`. The acquisition tooling is commit
`e6f146d9e511ff57e5a5cfefd5e9005fa01267eb`, tree
`c17e0daffcebdacaff0fbc7389a5e6963e124236`.

All four references pass the existing production validation entry point. Each
has `PASS` for provenance, source identity, transition, destination invariant,
and overall status. `bs-sem-115` owns Schedule and Services; `bs-sem-124` owns
Confirmation and Details. The Confirmation recipe and capture retain explicit
JSON `null` canonical identity. The sealed run metadata uses its normalizer's
expected empty-string representation, which is accepted only when the field is
present and the recipe and capture match their trusted package digest bindings
and contain the explicit null.

Focused negative coverage rejects manifest, package-tree, driver, source,
tooling, script, ownership, cross-reference, and canonical-identity
substitutions. Existing v1 behavior remains separately dispatched and its
24-test support suite passes unchanged. The combined focused run completed with
80 tests passing. One warning concerned an inherited protected-workspace pytest
temporary directory from an earlier test and did not affect this checkpoint.

This checkpoint performs technical validation only. It creates no reference
approval, semantic assessment, contract change, registry entry, graph
requirement, policy configuration, or activation. `bs-sem-115` and
`bs-sem-124` remain inactive and their contracts retain their existing
outcomes. Independent implementation review and a separate reference-approval
workflow remain pending.
