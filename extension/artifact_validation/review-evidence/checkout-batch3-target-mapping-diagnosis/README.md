# Checkout Batch 3 target and cardinality diagnosis

This is a diagnosis-only record for eleven cases. No registry, scorer, resolver, validator, contract, approval, or policy correction is implemented here.

Nine error-message cases expose one candidate through two `all_of` evidence projections. The scorer retains both projected records because their element fields differ even though candidate_id and state_id are identical. The narrow shared correction is final candidate-identity normalization while preserving both evidence matches and the all-groups-required condition. A case-specific expected cardinality of two is not recommended.

The nine error-message cases require exact `id:...>#text[0]` targets. Clean and seeded DOM associate those error elements with the intended inputs through `aria-describedby`, and the DOM index can resolve unique `id:` anchors. The two production resolver-validation paths currently accept only `document>` and `testid:`, so a narrow compatibility extension for canonical nonempty `id:` anchors is required. It must reject missing, ambiguous, malformed, or conflicting targets and must not authorize an entire form or unrelated error subtree.

`co-sem-086` and `co-sem-111` use existing-supported `testid:` label-text paths and do not require the `id:` compatibility extension. `co-sem-086` still requires coordinated manual-contract validation after its two paths are corrected.
