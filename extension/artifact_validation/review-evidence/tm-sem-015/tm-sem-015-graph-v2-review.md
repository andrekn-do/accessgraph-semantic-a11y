# tm-sem-015 Graph-v2 Contract Revision

Status: `pending-independent-review`

The historical reviewed contract and its authoritative `PASS` record remain
unchanged. That contract has SHA-256
`96df571aea31491a1cbb8f655af3edf33dd007f53c1a79bede6f50f8417ccd6c`
and declares `transition: null`, so the production isolation validator treats
it as state-local.

The graph-v2 proposal adds only the contract semantics required by the already
retained evidence:

- source `state_0000` at `/tasks/completed`, canonical state `TM-S11`;
- clean `Delete` and seeded `Save changes` trigger identities for
  `delete-task-dialog-confirm`;
- destination `state_0001` at `/tasks/completed`, canonical state `TM-S13`;
- an equivalent clean/seeded destination comparison named
  `completed-empty-destination`.

The original mutation, target, source-state DOM difference, accessibility
replacement, candidate identity, frozen application source, and raw evidence
remain unchanged. The new contract is
`f85a0800eda62ba6a532b708a18101d03ac87f86924208b090d0a0595236baa7`.
Its pending proposal is
`9edba41bc467ecabbfd27c69921d80bac908d03431253561994205c9ef8ba5cf`.

No approval is inherited. Future activation must use a separately reviewed
copy and approval for graph-v2, select only that version, and leave both the
historical and this pending manifest outside the active policy until then.
