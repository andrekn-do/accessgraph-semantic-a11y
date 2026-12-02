# Checkout Batch 4 Group 3 approval preparation

This checkpoint prepares inactive formal-review inputs for `co-sem-060`, `co-sem-087`, and `co-sem-088`. All three prior semantic decisions are `APPROVABLE_WITH_DOCUMENTED_LIMITATIONS`; the proposals remain `pending-formal-decision` and are not authoritative `PASS` records.

One physical clean acquisition follows Products to Cart to Address to Payment and supplies state-specific bounded baselines. `co-sem-087` binds Address `state_0002` at `/checkout/address`; `co-sem-060` and `co-sem-088` bind Payment `state_0003` at `/checkout/payment`. The bounded Address and Payment trees remain distinct even though they share physical workflow provenance.

`co-sem-060` is a page-level document-title candidate and intentionally has no semantic element ID. Its DOM title mutation is isolated while the AX snapshots remain equal, so no synthetic AX replacement is claimed. `co-sem-087` and `co-sem-088` retain their input controls as semantic targets; their associated label text nodes are the narrowly authorized DOM mutation targets and their computed accessible names change accordingly.

The original DOM isolation results for `co-sem-087` and `co-sem-088` were `INSUFFICIENT_EVIDENCE`. Commit `5ae22a04ce50aca82c9240c9748037eeed081652` added exact `validation_target_dom_path` declarations, after which corrected DOM/AX isolation passed. The original outcomes remain preserved separately.

Seeded evidence was consulted, no clean-first or independent human-expert review is claimed, candidate recovery is deterministic rather than LLM confirmation, and historical absolute paths may not be portable. Formal semantic approvability does not itself authorize approval or activation. No Group 3 manifest is selected by the 233-case current policy.
