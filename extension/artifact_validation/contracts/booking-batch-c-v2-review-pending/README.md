# Booking Batch C historical-v2 prospective validation

Status: `review-pending`. Both cases passed targeted production technical
validation, bringing Booking technical recovery to 14/14 prospectively.
Neither contract is active or semantically assessed.

## Overlay

The Batch C Group 1 cohort, manifest, and draft-provenance convention is
combined with the existing Booking v1 recovery checkpoint's explicit
requirements and tracker inputs. Each case has an independent manifest and
cohort and a byte-identical copy of its historical contract definition.
The copied contract's original draft review records the earlier
`INSUFFICIENT_EVIDENCE`; the v1 binding checkpoint later recorded `FAIL`.
Neither historical result is changed.

The overlay uses the digest-pinned sealed v2 recipe file directly with
`--graph-recipes`, not a rewritten or copied recipe. The existing Booking
v1 overlay directory supplies the relative recipe contract-resolution root
and its two-case tracker fixture. Only the new prospective requirement
rows and manifests select the v2 references. No active registry, tracker,
or manifest is edited.

Both benchmark transitions start at `state_0000`, `/review`, `BS-S004`.

| Case | Benchmark trigger | Clean destination | Seeded destination |
| --- | --- | --- | --- |
| `bs-sem-115` | `change-appointment` | `/schedule`, `BS-S002` | `/services`, `BS-S001` |
| `bs-sem-124` | `confirm-booking` | `/confirmation`, JSON `null` | `/details`, `BS-S003` |

The acquisition triggers for the independently captured Services and Details
references are `change-service` and `edit-details`, respectively. They are
not benchmark triggers. The Confirmation canonical identity in the contract,
requirement, and sealed recipe is literal JSON `null`. The unmodified production
report retains the original empty capture metadata sentinel.

## Results and provenance

`validation-results.json` records the exact argument vectors, exit codes, and
digests for the two separate production CLI runs. The unmodified case reports
are under `reports/`. Both runs returned `PASS` for ownership and provenance,
transition, DOM and AX isolation, and full destination-reference comparison.
Both reported zero unexpected differences and zero missing evidence.
The generic Task Manager capture-metadata check is not applicable to Booking;
Booking source identity and package provenance passed for all four references.

`draft-provenance.json` pins the saved runs, score summaries, package identity,
four prior approval validations, and corresponding proposal and approval IDs
and digests. The saved candidate evidence still yields clean 0 and seeded 1
for each case, with the original candidate and element IDs. Candidate recovery
was checked against retained score summaries, not recomputed by the contract
validator. Evidence was read in place. No browser, candidate generation,
semantic assessment, new approval, or activation was performed.

The active policy remains 286 cases across 174 manifests, 54 configured
references, 35 requirements, and 107 Checkout approvals, with 284 PASS,
0 FAIL, and 2 INSUFFICIENT_EVIDENCE. The four v2 references remain unconfigured
in active policy. `bs-sem-115`, `bs-sem-124`, and `co-sem-092` remain inactive.
Reproduction requires the pinned external packages at the recorded paths.
Contract review and any subsequent approval and activation are separate.
