# Booking semantic acceptance proposals

Drafts for maintainer review, based on the completed automated evidence review.
No human reviewer is claimed or attributed. These are not approvals, policy
selections, or case activations.

| Cohort measure | Count |
| --- | ---: |
| Technically recovered cases | 14 |
| Parsed positive GPT-5.4 confirmations | 14 |
| Semantically supported by the automated evidence review | 13 |
| Unresolved ambiguous cases | 1 (bs-sem-115) |
| Formal semantic approvals created here | 0 |
| Newly activated cases | 0 |

All 14 saved results are preserved, including the parsed violation at 0.95
for bs-sem-115. This was paired, non-blind model confirmation of controlled
candidates, not blind assessment, human agreement, or an exact reproduction of
thesis RQ1. There was no negative cohort in this experiment, so these results
do not establish precision or a false-positive rate. Model confidence is not
calibrated. The automated semantic rationale in each proposal is separate from
the saved model verdict. A clean run is a local counterfactual, not a claim of
a fully accessible page.

## Draft inventory

All thirteen dispositions are READY_FOR_MAINTAINER_REVIEW. The shared
document-level candidate ID in bs-sem-159, bs-sem-161 and bs-sem-162 is
qualified by case, run, state, route and retained evidence bindings.

| Case | Taxonomy | Automated evidence review | Model confidence |
| --- | --- | --- | ---: |
| [bs-sem-124](proposals/bs-sem-124.json) | button-label-mismatch | SUPPORTED | 0.95 |
| [bs-sem-128](proposals/bs-sem-128.json) | form-label-mismatch | SUPPORTED | 0.98 |
| [bs-sem-129](proposals/bs-sem-129.json) | form-label-mismatch | SUPPORTED | 0.98 |
| [bs-sem-130](proposals/bs-sem-130.json) | form-label-mismatch | SUPPORTED | 0.98 |
| [bs-sem-119](proposals/bs-sem-119.json) | error-message-mismatch | SUPPORTED | 0.98 |
| [bs-sem-138](proposals/bs-sem-138.json) | error-message-mismatch | SUPPORTED | 0.99 |
| [bs-sem-140](proposals/bs-sem-140.json) | error-message-mismatch | SUPPORTED | 0.98 |
| [bs-sem-118](proposals/bs-sem-118.json) | heading-not-descriptive | SUPPORTED | 0.97 |
| [bs-sem-133](proposals/bs-sem-133.json) | heading-not-descriptive | SUPPORTED | 0.97 |
| [bs-sem-134](proposals/bs-sem-134.json) | heading-not-descriptive | SUPPORTED | 0.96 |
| [bs-sem-159](proposals/bs-sem-159.json) | lang-mismatch | SUPPORTED | 0.98 |
| [bs-sem-161](proposals/bs-sem-161.json) | lang-mismatch | SUPPORTED | 0.98 |
| [bs-sem-162](proposals/bs-sem-162.json) | lang-mismatch | SUPPORTED | 0.98 |

## bs-sem-115: Hold and proposed rework

**Hold: AMBIGUOUS. No proposal or approval.** The immutable request and result
describe the original experiment. The frozen runs show Change appointment in
the Date and time region, next to a separate Change service link. Its declared
href stays /schedule. At /review (BS-S004), ordinary activation reaches
/schedule (BS-S002) clean and /services (BS-S001) seeded. The observed Services
page retains the selected service and offers Continue to schedule. This is a
real destination change, but a reasonable user could interpret it as a valid
indirect appointment-edit path. Confidence 0.95 does not settle that question.

The existing ReviewPage and WorkflowLink already separate the anchor href
from the ordinary SPA activation target. The booking-bs-sem-115 profile sets
one activationTargetRoute on booking.review.changeAppointment. The current
prospective paired graph requirement and technical contract bind the two
observed destinations to the approved clean Schedule and Services historical-v2
references. Those references verify the original transition contexts; they
are not semantic decisions and do not cover Help.

| Option | Semantic clarity and isolation | Compatibility, recapture and downstream cost |
| --- | --- | --- |
| A. Say Change appointment date and time | Narrows the promise but /services still offers an immediate Continue to schedule with the current service. A shared clean label change would affect the clean baseline and other profiles; a seed-only wording change would add a second mutation. A special clean/seeded copy would need a new paired baseline and an isolation proof. | ReviewPage/default label or new profile handling, expected names/AX and graph trigger identities would change. Recapture both sides and matching references; revise contract and candidate bindings and obtain a fresh LLM result. Risk to other Review cases is higher. |
| B. Change only seeded activation to /help | Preserves anchor label, accessible name, href, clean scheduling and the shared baseline. /help is the separate Help & policies page, not an appointment editor. It has general rescheduling instructions by contacting staff, but no date/time or service editing workflow and no Continue to schedule action. Do not anchor to the rescheduling advice. | Existing route and link implementation can carry one new effect value. Recapture both cases of the pair on the revised source revision; acquire new matching Schedule and Help references, version the inactive graph/contract, rescore the candidate and obtain a fresh LLM result. App behavior outside this seed should not change; revision/provenance checks still need focused regression coverage. |
| C. Replace the case | A different isolated link-purpose contradiction could be robust if B cannot satisfy capture or adjudication requirements. A replacement must have its own defensible scenario and should not quietly reuse the original result. | Requires finding and declaring a new target/profile, checking collision with existing graph cases, and recreating captures, references, contract, candidate/score, and LLM result. Highest design and integration cost. |

**Recommendation: B, redirect only the seeded ordinary click to the unanchored
/help route.** Unlike /services, Help is informational and is
already advertised separately as Help & policies in the global navigation.
It has no editing flow. Keep the link text Change appointment, data-testid
change-appointment, href /schedule, and the clean /schedule transition.
Expected graph identities are /review (BS-S004), clean /schedule (BS-S002),
and seeded /help (canonical JSON null, to be verified in the new capture).
The existence of a separate staff-contact suggestion does not make this
a transition into an in-app appointment editor. Verify that distinction in the
new evidence before adjudicating. The choice is based on user-facing purpose,
not on keeping the old artifacts usable.

### Bounded implementation plan (not authorized or executed here)

1. Revise the bs-sem-115 activationTargetRoute value in
   benchmarks/local-spas/booking-scheduler/src/benchmark/effects.js and its
   case declaration in benchmarks/registry/families/link-text-mismatch.json.
   Update the matching current entry in benchmarks/case-tracker.csv as needed.
   Preserve the subject and stable seed/profile identity in subjects.js,
   seeds.js and profiles.js unless an explicitly versioned profile is needed
   for compatibility. Archive the old behavior by its existing source commit
   and artifact identities; don't rewrite historical checkpoint manifests.
   No change is expected to ReviewPage.jsx, WorkflowLink.jsx, HelpPage.jsx,
   App.jsx, or utils/routes.js.
2. Update the targeted bs-sem-115 expectation in
   tests/test_booking_accessgraph_integration.py, the matching registry
   expectation in tests/test_benchmark_registry_loader.py, and any directly
   affected effect expectation in tests/test_booking_benchmark_scaffolding.py.
   Verify unchanged source label/name/href and baseline. Observe /help in the
   seeded run with a Help & policies heading and informational contents, and
   verify that side effects do not change unrelated cases. Capture state_0000
   and state_0001 DOM, AX, screenshot, run metadata, graph and transition on
   both sides under new run IDs. Recover/recheck the sampled candidate and its
   score (clean 0, seeded 1); retain a source-only negative check.
3. For independent destination evidence, capture Schedule from the clean
   Review action and Help from the separate global Help & policies link
   starting from a matched clean Review state. Bind the independent Help
   action separately from the benchmark change-appointment action. Use new
   reference IDs and an external package at the verified source revision.
   The historical-v2 driver (extension/tools/booking_reference_acquisition.py)
   and the provenance pin in extension/tools/graph_references.py describe the
   sealed four-reference package, not a configurable Help recipe. Use an
   explicitly versioned recipe/driver (for example
   extension/tools/booking_bs_sem_115_reference_acquisition_v3.py); if the
   production loader needs new provenance support, add a separate strictly
   scoped format/pin in extension/tools/graph_references.py and a focused
   test (for example extension/tests/test_booking_bs_sem_115_help_reference.py).
   Keep the historical-v2 driver, pins, package, and all four existing
   approvals unchanged. Do not reuse the Services approval for Help.
4. Prepare a new inactive directory, for example
   extension/artifact_validation/contracts/booking-bs-sem-115-rework-review-pending/,
   with bs-sem-115.json, bs-sem-115-manifest.json, bs-sem-115-cohort.json,
   prospective-graph-requirements.json, and a fresh technical report. Use the
   existing booking-batch-c-v2-review-pending equivalents only as shape
   references. Bind the fresh seed destination invariant and applicable
   independently reviewed reference records. Capture and score first,
   validate with the unmodified production comparator, then prepare a new
   versioned confirmation request and run it only with separate authorization.
   Do not copy the old result, overwrite any historical records, or touch
   bs-sem-124's active/inactive bindings.

## Preservation

The 46 existing model-run files, 19 committed preparation files, source,
evidence, approvals, contracts, taxonomy, and active-policy files were not
modified. Results and semantic proposals have separate lifecycle decisions.
The active benchmark remains 286 cases across 174 manifests, with 54
configured references, 35 graph requirements, and recorded results of
284 PASS, 0 FAIL, and 2 INSUFFICIENT_EVIDENCE. Both Batch C cases remain inactive.
