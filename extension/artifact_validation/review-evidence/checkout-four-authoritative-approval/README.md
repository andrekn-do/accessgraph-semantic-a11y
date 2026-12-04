# Four Checkout authoritative approval preparation

This checkpoint prepares four prospective `artifact-contract-review-v1` records from the committed `artifact-contract-review-proposal-v1` inputs for `co-sem-097`, `co-sem-112`, `co-sem-129`, and `co-sem-139`. The records are reviewable PASS decisions with documented limitations, but they are unstaged, uncommitted, inactive, and not selected by the current 253-case policy.

## Case decisions

- `co-sem-097`: both product-image candidates are required. The desk-lamp image describes notebooks and the notebook-set image describes a desk lamp; omitting either reciprocal candidate invalidates the approval.
- `co-sem-112`: both tab candidates are required. Their labels are swapped while the original `aria-controls` panel ownership remains intact, so this is a label-purpose mismatch rather than a broken tab relationship.
- `co-sem-129`: the Spanish pressed state is contradictory only in the complete coordinated context: English changes from true to false, Spanish from false to true, while the document and visible content remain English and no pending-language state exists.
- `co-sem-139`: cue 4 at 13.4-16.8 seconds changes Review to Cart while media and the nine-cue structure remain unchanged. The MODERATE-confidence decision is limited to contradiction with the supervisor-provided transcript; no independent audio transcription or waveform verification is claimed.

Technical validation established exact mutation isolation, state ownership, candidate recovery, and digest-bound evidence. The separately committed model-generated semantic assessments supplied the case-specific semantic judgment. Those non-blinded assessments consulted seeded evidence and do not claim clean-first provenance, human accessibility-expert review, or separate provider confirmation.

All four contracts are initial-state `/products` (`state_0000`, `CO-S001`) contracts. They are graph-free: transition and destination checks are truthfully `NOT_APPLICABLE`, and this checkpoint introduces no graph requirement or destination reference.

The committed predecessor inventory remains 103 Checkout PASS records and 29 approved inactive Checkout cases. This worktree contains a prospective inventory of 107 records and 33 approved inactive cases. Existing records remain byte-identical. `co-sem-092` remains unapproved and inactive because its semantic evidence is insufficient.

## Focused validation

Run:

```text
python -m pytest extension/tests/test_checkout_four_authoritative_approval.py -q
```

The focused checks validate record identities, proposal/contract/assessment bindings, complete candidate ownership, case-specific limitations, graph-free status, predecessor and prospective inventories, policy preservation, and negative mutations. Historical inventory tests exclude only these four prospective records when reproducing their original 103-record snapshot.

Do not activate these cases from this checkpoint. Independent review, an authorized commit, prospective policy validation, and a separately reviewed activation are still required.
