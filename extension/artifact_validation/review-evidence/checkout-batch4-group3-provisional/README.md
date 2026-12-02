# Checkout Batch 4 Group 3 provisional contracts

This checkpoint contains evidence-first provisional contracts for `co-sem-060`, `co-sem-087`, and `co-sem-088`. All three remain review-pending, unapproved, and inactive.

One verified physical clean workflow supplies the bounded clean evidence. The run follows Products to Cart through `nav-cart`, Cart to Address through `continue-to-address`, and Address to Payment through `continue-to-payment`. The cases do not share one logical target state: `co-sem-087` binds Address `state_0002` (`CO-S003`, `/checkout/address`), while `co-sem-060` and `co-sem-088` bind Payment `state_0003` (`CO-S004`, `/checkout/payment`). Each bounded copy retains the original graph, transitions, run metadata, and only its required target-state artifacts.

`co-sem-060` is a page-level title candidate. It has no semantic element ID and none is invented here. Its contract requires the exact title change from `Payment | Brightlane Checkout` to `Shipping address | Brightlane Checkout`. The captured accessibility snapshots are equal, so the contract declares no synthetic AX mutation.

`co-sem-087` and `co-sem-088` retain their input controls as semantic candidates. Their source mutations occur in exact associated label-text nodes. Candidate evidence establishes each label through its `for` relationship to the control ID, and the contracts bind the resulting accessible-name changes. The exact label paths come from correction commit `5ae22a04ce50aca82c9240c9748037eeed081652`; no containing form, field group, or sibling label is authorized.

The immutable original offline package still records DOM `INSUFFICIENT_EVIDENCE` for `co-sem-087` and `co-sem-088`. The separate correction package records the root cause, exact registry correction, corrected DOM/AX PASS results, and rejected negative probes. This checkpoint references both histories and does not rewrite the original outcomes.

Seeded evidence was consulted during technical preparation. One physical clean workflow is reused across state-specific baselines, historical absolute paths remain in provenance, and some profile details rely on sealed acquisition records. Candidate recovery is deterministic matching, not LLM confirmation. No clean-first semantic review, human accessibility-expert confirmation, formal assessment, authoritative approval, policy acceptance, or activation is claimed.
