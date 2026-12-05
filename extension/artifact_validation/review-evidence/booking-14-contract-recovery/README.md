# Booking 14-case contract recovery

This checkpoint fixes the final 14-case Booking recovery cohort and records the
first six state-local form/error cases as Batch A. The cohort is split into six
form/error cases, six heading/language cases, and two interaction-transition
cases. Membership changes require a separately reviewed cohort revision.

The retained Booking evidence predates this checkpoint. All selected cases have
clean recovery `0` and seeded recovery `1`; the three Batch A error cases bind
two linked elements (the control and its associated error) to one violation
candidate. No browser acquisition, candidate generation, scoring, or evidence
rewriting occurred here. The retained v3 package remains external at:

`D:\Thesis\checkpoint-reviews\accessgraph-booking-50-scaled-batch-ce5a0a10-v3`

## Batch B validation-target metadata correction

The retained evidence was generated from historical Booking tree
`517a65aadffcd65ae9a2f4e2197d657a3368db5c`. Its Windows CRLF checkout of
`effects.js` has SHA-256
`252e75d3bb39026785580f409eece7f7ab4893b89afd3e9ea303bca4354bb593`.
Corrected Booking tree `d32dc6ecf3465abee7353c8834b556033d0d71df`
adds exactly six validation-only DOM-path fields:

| Case | Route | Validation target |
| --- | --- | --- |
| `bs-sem-118` | `/review` | `id:review-service-heading>#text[0]` |
| `bs-sem-133` | `/review` | `id:review-heading>#text[0]` |
| `bs-sem-134` | `/help` | `id:directions>h2[0]>#text[0]` |
| `bs-sem-159` | `/help` | `document>html[0]` |
| `bs-sem-161` | `/details` | `document>html[0]` |
| `bs-sem-162` | `/review` | `document>html[0]` |

The heading paths resolve the intended Service, preconfirmation Review, and
Directions text nodes. The language paths resolve the root HTML language
declaration. Removing these six lines reproduces the historical Git source;
seed, subject, property, and value fields remain unchanged, so browser runtime
mutation behavior is unchanged. Batch A provenance tests continue to bind the
historical source identity while technical validation uses the corrected
targets. No retained browser evidence was regenerated, rewritten, relabeled,
or represented as originating from the corrected tree. These target-resolution
PASS results do not constitute complete Batch B technical-contract acceptance.

### Historical and current-source validation

The original `booking-50-scaled-v1.json` specification remains byte-identical
and continues to bind source commit `ce5a0a10`, repository tree
`efd73a9830c46631ba7657664767d54032a94099`, and historical Booking tree
`517a65aadffcd65ae9a2f4e2197d657a3368db5c`. Focused historical validation
runs the unchanged production specification validator in a disposable sparse
local clone at that commit. Only the exact current review artifacts referenced
by the specification are copied into the temporary checkout; the Booking
application source remains the historical tree, and no retained evidence is
copied, regenerated, or relabeled.

Current-source validation is separate. It requires a clean committed Booking
subtree with identity `d32dc6ecf3465abee7353c8834b556033d0d71df`, resolves
the six case-to-target mappings through the authoritative mutation resolver,
and requires removal of exactly the six validation-only fields to reproduce
the historical `effects.js` bytes. A wrong tree, arbitrary source change,
seventh override, incorrect target, changed mutation payload, incomplete case
membership, or attempt to bind the historical specification to the corrected
tree is rejected. The production specification validator remains strict: the
historical specification cannot be selected directly against the current
source checkout.

Batch A evidence establishes the intended native `label[for]` relationships for
`bs-sem-128`, `bs-sem-129`, and `bs-sem-130`, and the intended
`aria-describedby` control/error relationships for `bs-sem-119`, `bs-sem-138`,
and `bs-sem-140`. It also preserves the genuine Email and Phone siblings and the
required state of the Phone and Full-name controls.

The original production validation returned `INSUFFICIENT_EVIDENCE` for all
six contracts because DOM mutation scope included only test-id ancestry. The
changed label and error text nodes are siblings of their authoritative controls,
so no contract field could truthfully bridge the relationship while preserving
the frozen source targets.

Independent review found two authorization defects in the first tracing
implementation: `label[for]` could target a non-labelable element, and clean /
seeded stability retained only the resulting target test ID. The corrected
implementation accepts `label[for]` only for `button`, non-hidden `input`,
`meter`, `output`, `progress`, `select`, and `textarea`. Custom elements and
hidden inputs fail closed.

Each traced edge now carries an immutable signature containing relationship
kind, target test ID, owner key and DOM ID, exact referenced ID, and source key.
Only signatures present unchanged in both clean and seeded snapshots project a
target scope. `label-for` and `aria-describedby` cannot substitute for one
another, and replacing a referenced ID does not preserve authorization merely
because the target test ID is unchanged. Each whitespace-delimited
`aria-describedby` token is evaluated separately, so one stable reference does
not require unrelated references to remain identical. Missing, wrong,
ambiguous, multi-owner, one-sided, non-labelable, or replaced relationships
remain untraceable. Exact mutation-difference matching remains authoritative;
text equality, proximity, taxonomy, and semantic meaning are not considered.

All six Batch A contracts pass production provenance, DOM isolation, and
accessibility-snapshot isolation with zero missing evidence or unexpected
differences under the corrected tracing behavior.

## Verification

The latest Batch B metadata checks are separate, overlapping selections and
must not be added together as independent coverage:

| Verification | Command | Result |
| --- | --- | ---: |
| Direct Batch A/B checks | `python -m pytest extension/tests/test_booking_14_contract_recovery.py -q --disable-warnings -k "production_validation_traces_exact_target_relationship or batch_b_target_resolution_and_retained_evidence"` | 12 passed |
| Booking recovery module | `python -m pytest extension/tests/test_booking_14_contract_recovery.py -q --disable-warnings --maxfail=1` | 28 passed |
| Artifact isolation/recovery | `python -m pytest extension/tests/test_artifact_isolation.py extension/tests/test_booking_14_contract_recovery.py -q --disable-warnings --maxfail=1` | 145 passed |
| Applicable Booking/provenance regression | `python -m pytest extension/tests/test_artifact_isolation.py extension/tests/test_booking_14_contract_recovery.py extension/tests/test_booking_validator_support.py extension/tests/test_booking_33_formal_review_checkpoint.py -q --disable-warnings --maxfail=1` | 334 passed |
| Historical/current source compatibility | `python -m pytest extension/tests/test_booking_scaled_batch.py -q --disable-warnings --maxfail=1` | 19 passed |
| Batch A source/provenance bindings | `python -m pytest extension/tests/test_booking_14_contract_recovery.py::test_contract_source_evidence_candidate_and_cardinality_bindings -q --disable-warnings --maxfail=1` | 6 passed |

Historical Batch A verification remains recorded separately: the earlier
focused selection passed 139 tests, while the earlier legacy selection passed
353 tests with three inherited failures. Those failures are a missing
historical `cp-sem-066` copy, a missing historical `fp-sem-058` copy, and a
stale Booking-pilot assertion that all historical 50 cases remain inactive.
They were not fixed by the Batch A or validation-target metadata checkpoints.
The compatibility selection now replaces only that stale inactivity assertion
with the established boundary of 33 active approved cases and 17 quarantined
cases; the two historical missing-copy limitations remain separate.

`test_booking_scaled_batch.py` still requires a clean committed Booking
application source. After the metadata commit, that cleanliness gate passes.
The historical specification is validated under its frozen source identity,
while the current checkout is validated separately under the corrected tree;
neither identity substitutes for the other. No full active-policy validation
was run.

Technical evidence does not decide semantic accessibility validity. Seeded
evidence was consulted, candidate recovery is not LLM confirmation, and no
clean-first claim, semantic assessment, approval proposal, authoritative
approval, graph requirement, or policy activation is created. Batch A technical
validation and the six Batch B target-metadata corrections have completed
technical review. The complete Batch B technical contracts, semantic
assessments, authoritative approvals, and activation remain pending.

The lifecycle at this checkpoint is:

1. The Batch A technical checkpoint is committed.
2. Batch B validation-target metadata is committed and technically reviewed.
3. Historical/current source compatibility is implemented and awaits
   independent review and a separately authorized commit.
4. Prepare the six complete Batch B technical contracts.
5. Later work covers Batch C technical contracts, semantic assessment,
   authoritative approval, and prospective activation.

Batch B and C source contracts remain byte-identical. Future Batch C work must
correct `bs-sem-124`'s empty clean canonical-state value to schema-consistent
`null` and validate both transition cases separately. No semantic assessment,
authoritative approval, graph requirement, or policy activation is created here.
