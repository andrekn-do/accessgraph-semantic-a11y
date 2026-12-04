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

Previous validation, before the independent authorization review:

- `python -m pytest extension/tests/test_artifact_isolation.py extension/tests/test_booking_14_contract_recovery.py -q --disable-warnings --maxfail=1`: 131 passed.
- The affected legacy selection: 353 passed and three inherited failures.

Corrected validation:

- The same focused command: 139 passed, including eight new authorization
  negatives.
- An earlier run of `python -m pytest extension/tests/test_artifact_contract_tools.py extension/tests/test_booking_scaled_batch.py extension/tests/test_booking_33_formal_review_checkpoint.py extension/tests/test_booking_validator_support.py extension/tests/test_booking_14_contract_recovery.py -q --disable-warnings` reported 353 passed and the same three inherited failures. That broader selection was not rerun after the final checkpoint-status reconciliation.

The inherited failures are missing historical `cp-sem-066` and `fp-sem-058`
initial-contract copies and a stale Booking pilot assertion that all historical
50 cases remain inactive. They fail outside the relationship-tracing path and
were not modified. No full active-policy validation was run.

Technical evidence does not decide semantic accessibility validity. Seeded
evidence was consulted, candidate recovery is not LLM confirmation, and no
clean-first claim, semantic assessment, approval proposal, authoritative
approval, graph requirement, or policy activation is created. These are
technical PASS results pending independent review, not accessibility judgments.

Batch B and C source contracts remain byte-identical. Future Batch C work must
correct `bs-sem-124`'s empty clean canonical-state value to schema-consistent
`null` and validate both transition cases separately. The immediate next gate
is independent Batch A technical and production-code review.
