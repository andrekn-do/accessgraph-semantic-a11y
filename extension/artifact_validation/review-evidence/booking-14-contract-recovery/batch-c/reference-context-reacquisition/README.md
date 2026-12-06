# Booking Batch C matching-context reference reacquisition

This checkpoint records the bounded historical-source reacquisition attempt for
`bs-sem-115` and `bs-sem-124`. The attempt is blocked before browser acquisition
because the previously verified acquisition driver cannot target either a
detached historical checkout or a new output package without changing the
driver's behavior.

## Why reacquisition was selected

The four existing approved references validate their own source identity,
transition, destination invariant, package provenance, and case ownership. They
fail only the strict comparison against the retained destination states. The
complete inventory in `original-difference-inventory.json` confirms that the
differences are caused by source revision and by missing Booking workflow data,
not by an authorized benchmark mutation. The production comparator remains
unchanged.

The retained workflow context is reproducible in principle through clean user
interactions. It consists of the Consultation service, June 16, 2026, the 09:00
slot, and customer details for Jordan Lee. From the completed Review state, the
application exposes clean links to Services, Schedule, and Details; Confirmation
is reached by the clean Confirm booking action. No seeded accessibility mutation
is needed to reach any of the four destinations.

## Historical source

The local Git object `ce5a0a10a221a57d6103241a1137f28445239f32` exists, and
its `benchmarks/local-spas/booking-scheduler` subtree is exactly
`517a65aadffcd65ae9a2f4e2197d657a3368db5c`. The current Booking source remains
separately identified as `d32dc6ecf3465abee7353c8834b556033d0d71df`.

Historical-source acquisition would naturally address the one script asset URL
difference in the clean `bs-sem-124` Confirmation state, because the retained
asset `/assets/index-BYVQANvt.js` belongs to the historical build while the
current-source references contain `/assets/index-CeDJIfVp.js`.

## Acquisition blocker

The verified driver at
`accessgraph-booking-batch-c-four-destination-references-4c1559c2-v1/payload/acquisition_driver.py`
has SHA-256
`4e29b09cea0c7c218bff18510fa649281a6bdfeafa762d70ffcdb5cb89deb140`.
It derives the repository root from its own file location, derives the Booking
application below that root, hard-codes the already-existing original package
path, and exits when that package exists. An operational probe exited 1 with:

```text
package already exists: D:\Thesis\checkpoint-reviews\accessgraph-booking-batch-c-four-destination-references-4c1559c2-v1
```

The driver has no command-line option for a repository root, application root,
or package root. Running the retained copy uses the package payload as the
repository root. Copying it unchanged into a detached checkout would correct
that root but would still target and refuse to overwrite the original package.
Monkey-patching its globals, editing it, or wrapping it to replace those values
would change driver behavior, which this task explicitly forbids.

Accordingly, no browser was launched, no temporary checkout was required, no
new external package was created, and no new reference IDs or proposals exist.
There are no new DOM/AX comparison or prospective contract results to report.

## Lifecycle boundary

Status is `BLOCKED_ACQUISITION_DRIVER_INCOMPATIBLE`. Both Batch C contracts
remain `INSUFFICIENT_EVIDENCE` and inactive. The existing four approvals and the
earlier `reference-binding-recovery` checkpoint remain unchanged. No semantic
assessment, LLM confirmation, approval, configuration change, activation,
staging, or commit occurred.

The predecessor's 11 file SHA-256 values, proposed tree, and canonical binary
patch reproduce exactly. Its previously reported ordinal inventory
`b8c8e9d8...` does not reproduce under this task's explicit
`path<TAB>mode<TAB>blob<LF>` serialization; that canonical digest is
`45d8035d...`. This is a reporting-identity discrepancy, not a content change.

The minimum next task is a separately reviewed driver-portability change that
adds explicit historical checkout and output-package parameters while retaining
the existing provenance and package-integrity checks. Only after that change is
committed and reviewed can the four independent captures be reacquired.
