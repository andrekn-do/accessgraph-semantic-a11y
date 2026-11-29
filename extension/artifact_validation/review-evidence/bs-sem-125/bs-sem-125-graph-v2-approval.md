# bs-sem-125 Graph-v2 Formal Approval

Status: `authoritative-contract-approved-policy-inactive`

The graph-v2 contract has authoritative verdict `PASS` with source-review
verdict `PASS_WITH_DOCUMENTED_LIMITATIONS`. The reviewed contract is a
byte-identical copy of the independently reviewed source contract at SHA-256
`c944a152a38ed5658a6caf8f2656aba9e4d1784aaaf176be9c9335088b0bf5f6`.
Its proposal remains bound at SHA-256
`9c540f5872fa1d424fa8b52969b37f67d74ea0b8071caf7a04ce4561717e2c54`.

The approval covers the unchanged button-label mutation and corrected graph
requirement:

- source `state_0000` at `/confirmation`, with no canonical identity;
- clean `Book another appointment` and seeded `View appointment` trigger
  identities for `book-another-appointment`;
- destination `state_0001` at `/services`, canonical state `BS-S001`;
- equivalent destination comparison `observed-destination`.

The reviewed copy intentionally retains the source contract's embedded draft
metadata because byte identity is part of the approval. Authority comes from
the separate `artifact-contract-review-v1` record, not from rewriting those
review-time bytes.

The historical v1 contract and proposal remain immutable and do not authorize
graph-v2. No historical v1 approval exists. The graph-v2 reviewed manifest is
inactive, the active policy remains at 146 cases, and no Booking case is
selected.

Documented limitations remain: seeded evidence was consulted and no clean-first
claim is made; historical acquisition paths remain preserved; complete replay
and counterfactual material remains external and digest-bound; package controls
remain `NOT_CONFIGURED`; and deterministic candidate recovery is not
LLM-confirmed semantic judgment.

Before activation, production current-policy membership and graph-requirement
loading must explicitly support Booking Scheduler case identities. Separately
reviewed authoritative graph requirements must bind `bs-sem-123` and
`bs-sem-125` to their exact approved contracts. No activation is authorized by
this approval.
