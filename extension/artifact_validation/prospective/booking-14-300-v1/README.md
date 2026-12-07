# Prospective Booking 300-case configuration

This overlay adds the 14 approved Booking recovery cases to the unchanged
286-case active policy. It is not selected by the active plan or an
accepted-dataset manifest. The historical results remain 284 PASS, 0 FAIL,
and 2 INSUFFICIENT_EVIDENCE.

- `tracker-additions.csv`: exactly 14 implemented rows.
- `booking-manifest.json`: one cohort using the exact approved contracts.
- `configuration.json`: pinned baseline inputs, approvals, graph requirement
  sources, and the four destination references. Only the revised Change service
  version of `bs-sem-115` is selected; `bs-sem-124` retains its historical-v2
  confirmation and details destinations.

The stale `bs-sem-115` wording is corrected in the prospective tracker.
The source tracker and link-text-mismatch registry themselves are byte-pinned
by the revised Stage A source provenance. Their wording remains untouched;
the revision's committed approval records are authoritative for its status.

## Configuration check

Use an archive directory with these three already-reviewed packages as siblings.
The directory may contain exact copies; do not rename, flatten, or reseal them.

- `booking-bs-sem-115-change-service-matching-context-v1`
- `accessgraph-booking-bs-sem-115-change-service-schedule-v1`
- `accessgraph-booking-batch-c-matching-context-historical-v2`

```powershell
python -B -m extension.tools.prepare_booking_300_configuration --booking-archive-root <archive-root> --output <fresh-external-directory>
```

The command merges the prospective inputs into a new external bundle, runs
the production configuration loaders, and verifies the four new references.
On Windows, choose a short output path to accommodate the sealed nested paths.
It does not evaluate the 300 cases. `booking-capture-bindings.json` maps each
new run path to its existing approved capture identity; materialize those
captures into an isolated evaluation corpus before a separate production run.
Reference IDs and acquisition interactions do not substitute for benchmark
actions or paired benchmark evidence.
