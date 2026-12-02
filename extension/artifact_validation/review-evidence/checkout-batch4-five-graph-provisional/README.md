# Checkout Batch 4 five-case graph provisional contracts

This inactive evidence-first checkpoint combines the five remaining Checkout Batch 4 graph-dependent cases: `co-sem-027`, `co-sem-102`, `co-sem-089`, `co-sem-104`, and `co-sem-103`. Each contract remains individually bound to its taxonomy, candidate, source mutation, trigger, and destination evidence.

| Case | Taxonomy | Candidate | Source and observed destination |
|---|---|---|---|
| `co-sem-027` | `link-text-mismatch` | `cand_25d9625c1eed` | Products -> Returns and refunds; link name changes |
| `co-sem-102` | `link-text-mismatch` | `cand_7dda73bffe32` | Products -> Shipping clean / Returns seeded |
| `co-sem-089` | `button-label-mismatch` | `cand_fe645c58a91c` | Cart -> delivery estimate clean / Shipping dialog seeded |
| `co-sem-104` | `button-label-mismatch` | `cand_6424c2229c4d` | Two-item Cart -> Desk increment clean / Notebook increment seeded |
| `co-sem-103` | `button-label-mismatch` | `cand_113eac03307e` | Address -> Payment clean / Cart seeded |

The checkpoint reuses two independently verified external acquisition/offline packages. No browser acquisition, candidate generation, or scoring was repeated. Bounded repository evidence retains each selected source and destination state together with the original run metadata, graph, and transitions. Full immutable runs remain external and digest-bound.

The production artifact-isolation validator passes source DOM/AX isolation and transition identity for every contract. Equivalent destination isolation passes for `co-sem-027`. For the four intentionally different-outcome cases, both destination invariants pass but complete production destination isolation remains `INSUFFICIENT_EVIDENCE` until independently reviewed clean destination references are bound. The external technical graph checks pass for all five. `co-sem-089` uses explicit delivery-panel and Shipping-dialog invariants because both outcomes remain on `/cart`; `co-sem-102` uses distinct Shipping and Returns destination invariants despite the shared `CO-S008` state class; and `co-sem-104` binds the two different quantity outcomes even though both retain the dynamic `CO-S019` state class. Required transitions are never treated as `NOT_APPLICABLE`.

Seeded artifacts were consulted, so no clean-first claim is made. Historical absolute paths remain truthful but may not be portable. Candidate recovery is deterministic pipeline evidence, not LLM confirmation or formal semantic judgment. This checkpoint creates no formal assessment, authoritative approval, policy acceptance, or activation.
