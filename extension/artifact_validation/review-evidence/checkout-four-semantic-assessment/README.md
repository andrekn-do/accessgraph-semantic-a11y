# Checkout four-case semantic assessment

This checkpoint records a consolidated, model-generated semantic evidence review of four technically validated but unapproved Checkout cases: `co-sem-097`, `co-sem-112`, `co-sem-129`, and `co-sem-139`. It creates no authoritative `artifact-contract-review-v1` record, changes no contract or evidence, and selects no case for the active policy.

## Method

Each `checkout-semantic-assessment-v1` record separates technical completeness from semantic evidence sufficiency and judgment. The review compares retained clean and seeded behavior, applies the authoritative taxonomy, evaluates the strongest reasonable non-violation interpretation, and records confidence and approval readiness. Candidate recovery and technical isolation are treated as supporting bindings, not semantic confirmation.

The judgment vocabulary is:

- `EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION`
- `EVIDENCE_DOES_NOT_SUPPORT_ASSIGNED_VIOLATION`
- `INSUFFICIENT_EVIDENCE`
- `TAXONOMY_MISMATCH`

Approval recommendations reuse the established Checkout vocabulary. A recommendation is not an approval.

## Decision matrix

| Case | Taxonomy | Technical status | Semantic evidence sufficiency | Semantic judgment | Confidence | Approval readiness |
|---|---|---|---|---|---|---|
| `co-sem-097` | `image-alt-not-descriptive` | PASS | `SUFFICIENT` | `EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION` | HIGH | `APPROVABLE_WITH_DOCUMENTED_LIMITATIONS` |
| `co-sem-112` | `widget-label-purpose-mismatch` | PASS | `SUFFICIENT` | `EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION` | HIGH | `APPROVABLE_WITH_DOCUMENTED_LIMITATIONS` |
| `co-sem-129` | `aria-state-mismatch` | PASS | `SUFFICIENT` | `EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION` | HIGH | `APPROVABLE_WITH_DOCUMENTED_LIMITATIONS` |
| `co-sem-139` | `video-captions-inaccurate` | PASS | `SUFFICIENT` | `EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION` | MODERATE | `APPROVABLE_WITH_DOCUMENTED_LIMITATIONS` |

## Semantic basis

- `co-sem-097`: the retained product images and card context identify a desk lamp and a notebook set. Each seeded non-empty alternative affirmatively names the other product, so both candidates independently provide misleading image information. Nearby correct headings do not make a contradictory alternative reasonable.
- `co-sem-112`: the reciprocal tab labels name the opposite stable panel. The unchanged `aria-controls` relationships and panel content show this is a purpose-label mismatch, not a relationship mutation. The application's own separate categories rule out harmless broad-category overlap.
- `co-sem-129`: the clean behavior and retained implementation use `aria-pressed` for the currently active locale. The seeded state announces Spanish as pressed while the document language, English content, and visible selection remain English. There is no separate pending-selection state.
- `co-sem-139`: the seeded cue says Payment proceeds to Cart while the supervisor-provided exact narration transcript says Review. Under the established benchmark-reference convention, that contradiction supports the assigned violation. Confidence is moderate because no independent ASR, transcription, or audio verification establishes the waveform independently of the supplied transcript.

## Evidence and limits

The case records bind the authoritative tracker and taxonomy, frozen Checkout source, technical contracts, retained DOM/AX/context/screenshot artifacts, candidate summaries, and clean/seeded run trees. Evidence is referenced in place and not duplicated.

The `co-sem-139` conclusion is deliberately narrow: it establishes disagreement with the supplied benchmark narration reference, not independently verified spoken audio. The supervisor supplied no timestamps; cue timing was manually aligned and is not the semantic claim assessed here.

Seeded evidence was consulted, so no blinded or clean-first claim is made. Historical absolute paths remain truthful but potentially non-portable provenance. This is a Codex model-generated review, not independent human accessibility-expert confirmation or separate LLM-provider confirmation.

All four cases are recommended as `APPROVABLE_WITH_DOCUMENTED_LIMITATIONS` only after this checkpoint receives narrow independent semantic review and is committed. No authoritative approval or activation is implied. `co-sem-092` remains unresolved, unapproved, and inactive outside this checkpoint.
