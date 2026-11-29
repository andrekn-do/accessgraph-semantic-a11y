# tm-sem-015 Graph-v2 Formal Approval

Status: `authoritative-contract-approved-policy-inactive`

The graph-v2 contract has authoritative verdict `PASS` with source-review
verdict `PASS_WITH_DOCUMENTED_LIMITATIONS`. The reviewed contract is a
byte-identical copy of the independently reviewed source contract at SHA-256
`f85a0800eda62ba6a532b708a18101d03ac87f86924208b090d0a0595236baa7`.
Its proposal remains bound at SHA-256
`9edba41bc467ecabbfd27c69921d80bac908d03431253561994205c9ef8ba5cf`.

The approval covers the unchanged button-label mutation and the corrected
graph requirement:

- source `state_0000` at `/tasks/completed`, canonical state `TM-S11`;
- clean `Delete` and seeded `Save changes` trigger identities for
  `delete-task-dialog-confirm`;
- destination `state_0001` at `/tasks/completed`, canonical state `TM-S13`;
- equivalent destination comparison `completed-empty-destination`.

The reviewed copy intentionally retains the source contract's embedded draft
metadata because byte identity is part of the approval. Authority comes from
the separate `artifact-contract-review-v1` record, not from rewriting those
review-time bytes.

Historical v1 contract and approval records remain immutable and do not
authorize graph-v2. The graph-v2 reviewed manifest is inactive. Current policy
still contains 129 cases, and none of the 17 Task Manager cases is selected.

Documented limitations remain: seeded evidence was consulted and no clean-first
claim is made; historical acquisition paths remain preserved; the Task Manager
README mixed-EOL source-pin limitation remains; complete replay and
counterfactual material remains external and digest-bound; the retained npm
audit reports eight advisories; and deterministic candidate recovery is not
LLM-confirmed semantic judgment.

Before activation, production current-policy membership and graph-requirement
loading must explicitly support Task Manager case identities, and a separately
reviewed authoritative graph requirement must bind this exact reviewed
contract. No activation is authorized by this approval.
