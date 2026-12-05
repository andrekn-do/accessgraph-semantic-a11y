# Booking Batch B technical contract recovery

This checkpoint prepares six state-local Booking contracts for independent
technical review: `bs-sem-118`, `bs-sem-133`, `bs-sem-134`, `bs-sem-159`,
`bs-sem-161`, and `bs-sem-162`. It does not perform semantic accessibility
assessment, create an approval, or select a case for the active policy.

The original provisional heading contracts had no mutation target. The three
language contracts targeted `document-title` although the observed difference
is the root HTML `lang` attribute. Under the current authoritative resolver all
six originals therefore fail provenance and leave their DOM differences
untraceable. The corrected contracts use the reviewed targets below.

| Case | Route / state | Corrected target | Observed mutation |
| --- | --- | --- | --- |
| `bs-sem-118` | `/review`, `BS-S004` | `id:review-service-heading>#text[0]` | `Service` to `Date and time` |
| `bs-sem-133` | `/review`, `BS-S004` | `id:review-heading>#text[0]` | `Review appointment details` to `Your appointment is confirmed` |
| `bs-sem-134` | `/help`, no canonical ID | `id:directions>h2[0]>#text[0]` | `Directions` to `Email and phone` |
| `bs-sem-159` | `/help`, no canonical ID | `document>html[0]` | `lang=en` to `lang=de` |
| `bs-sem-161` | `/details`, `BS-S003` | `document>html[0]` | `lang=en` to `lang=de` |
| `bs-sem-162` | `/review`, `BS-S004` | `document>html[0]` | `lang=en` to `lang=fr` |

Retained browser evidence remains bound to historical Booking tree
`517a65aadffcd65ae9a2f4e2197d657a3368db5c` and its Windows CRLF
`effects.js` SHA-256
`252e75d3bb39026785580f409eece7f7ab4893b89afd3e9ea303bca4354bb593`.
Technical validation separately binds current target-metadata tree
`d32dc6ecf3465abee7353c8834b556033d0d71df` and `effects.js` SHA-256
`015a384443c60985774c036c35a01fbe3ec4d9c2390e508828e442d1b8bb291a`.
The target-only metadata correction does not change runtime mutation behavior,
and the retained evidence is not represented as originating from that current
tree.

Each contract passes production provenance, DOM isolation, AX isolation, and
state identity checks with zero unexpected differences or missing evidence.
Transition and destination checks are `NOT_APPLICABLE` because every retained
comparison is state-local. Heading bindings preserve the genuine schedule
heading, the unconfirmed-review notice, and the separate Contact section.
The root HTML target permits only the recorded `lang` attribute change; an
unrelated root attribute is rejected.

The three language cases legitimately reuse candidate
`cand_b8c79c76f420`. The checkpoint never treats that ID as globally unique:
each binding also requires its case-specific clean and seeded score-run IDs,
retained run trees, route, state, recovered element identity, and summary
digests. All six cases record clean recovery `0`, seeded recovery `1`, and one
seeded linked element.

Focused verification passed 35 tests in
`extension/tests/test_booking_14_contract_recovery_batch_b.py`, including the
six production validations and negatives for wrong heading ownership,
Directions/Contact confusion, confirmation-state substitution, route swaps,
candidate-ID-only reuse, unrelated HTML attributes, and incorrect language
values. The six existing Batch B target-resolution checks also passed, as did
three narrow historical/current source-provenance checks.

Seeded evidence was consulted, so no clean-first claim is made. Candidate
recovery is not semantic or LLM confirmation. Independent technical review,
semantic assessment, authoritative approval, Batch C recovery, and any policy
activation remain pending.
