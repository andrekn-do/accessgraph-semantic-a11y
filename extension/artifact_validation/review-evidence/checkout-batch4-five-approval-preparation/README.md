# Checkout Batch 4 Five-Case Approval Preparation

This inactive checkpoint prepares formal review inputs for exactly `co-sem-027`,
`co-sem-089`, `co-sem-102`, `co-sem-103`, and `co-sem-104`. Each contract copy
is byte-identical to its reviewed technical source and each pending proposal is
bound to the committed semantic assessment at `74c5d00f`.

The five cases have clean `0/1` and seeded `1/1` candidate recovery, strict
DOM/AX isolation, required transition validation, destination validation, and
production contract validation. `co-sem-027` uses equivalent captured Returns
destinations. The other four cases bind eight independently captured,
case-owned destination references through the production graph requirements.

`co-sem-089` deliberately retains MODERATE confidence. Shipping and delivery
are related topics, but the observed Shipping information dialog supplies no
delivery estimate or range, and a separate Shipping information control exists.

`co-sem-092` is explicitly excluded. Its raw evidence is sufficient, but its
committed semantic judgment is `INSUFFICIENT_EVIDENCE`, its confidence is LOW,
and its approval recommendation is `NEEDS_ADDITIONAL_EVIDENCE` because the
general-topic heading interpretation remains unresolved.

`co-sem-027` passes direct production contract validation with equivalent
captured Returns destinations. It is not yet listed in the authoritative
graph-requirement registry, so a future activation checkpoint must add and
review that compatibility binding; this preparation does not alter production
requirements.

The repository's 98 committed Checkout approvals are predecessors and are not
modified. These five proposals remain `pending-formal-decision`, their mappings
and manifests remain inactive, and none is selected by the 233-case policy.
Independent review and separate authorization are required before authoritative
approval records may be created. Approval preparation is not activation.

Focused reproduction:

```powershell
python -m pytest extension/tests/test_checkout_batch4_five_approval_preparation.py -q
```
