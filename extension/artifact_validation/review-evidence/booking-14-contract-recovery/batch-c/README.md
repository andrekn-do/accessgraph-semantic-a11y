# Booking Batch C graph-dependent technical contract recovery

This checkpoint prepares `bs-sem-115` and `bs-sem-124`, the two graph-dependent
members of the fixed fourteen-case Booking recovery cohort. It performs no
semantic accessibility assessment, creates no approval, and does not add either
case to the active policy or graph-requirement registry.

Both retained clean and seeded runs start from byte-identical `/review`
(`BS-S004`) DOM and accessibility snapshots. Their single recorded graph edges
are owned by the intended controls:

| Case | Action | Clean destination | Seeded destination |
| --- | --- | --- | --- |
| `bs-sem-115` | click `change-appointment`, Change appointment | `state_0001`, `/schedule`, `BS-S002` | `state_0001`, `/services`, `BS-S001` |
| `bs-sem-124` | click `confirm-booking`, Confirm booking | `state_0001`, `/confirmation`, no canonical ID | `state_0001`, `/details`, `BS-S003` |

Production provenance, source DOM/AX isolation, both transition sides, and both
per-side destination DOM/AX invariants pass. The `bs-sem-124` clean canonical
identity is represented as `null`; retained metadata reports no canonical ID,
so this checkpoint does not invent one. Its clean destination includes the
`Booking confirmed` heading and retained confirmation UI, while its seeded
destination includes the `Booking details` heading. These observations establish
the captured route and UI states, but technical recovery is not semantic or LLM
confirmation.

The overall production outcome for both contracts remains
`INSUFFICIENT_EVIDENCE`. Divergent-destination validation requires independently
acquired clean references for both observed destination states. No approved
Booking graph-reference captures exist for these cases. The nearest separate
clean `/schedule`, `/services`, and `/details` states differ in genuine workflow
progress, selections, or status content and cannot be substituted. Separate
clean `/confirmation` snapshots are byte-identical to the observed clean state,
but they are state snapshots rather than an approved reference transition for
the Confirm booking action. Self-referencing either case run would make the
comparison circular and is intentionally not used.

Candidate recovery remains correctly scoped: both clean runs recover zero
candidates; seeded `bs-sem-115` recovers `cand_45c7c1baf58a` once and seeded
`bs-sem-124` recovers `cand_d09e1c6c32d1` once. Candidate recovery does not
replace graph validation.

Retained browser evidence remains bound to historical Booking tree
`517a65aadffcd65ae9a2f4e2197d657a3368db5c` and its Windows CRLF `effects.js`
SHA-256 `252e75d3bb39026785580f409eece7f7ab4893b89afd3e9ea303bca4354bb593`.
Current target validation remains bound to tree
`d32dc6ecf3465abee7353c8834b556033d0d71df` and `effects.js` SHA-256
`015a384443c60985774c036c35a01fbe3ec4d9c2390e508828e442d1b8bb291a`.
The retained evidence is not relabelled as current-source acquisition, and no
clean-first claim is made.

The minimum prerequisite for technical PASS is a separately reviewed clean
graph-reference acquisition for each clean and seeded destination, preserving
the relevant workflow state. Browser acquisition is outside this checkpoint.
