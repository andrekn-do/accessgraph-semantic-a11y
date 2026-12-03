# Checkout Batch 4 six-case semantic assessment

This checkpoint records a consolidated, model-generated evidence review of the six technically complete but unapproved Checkout Batch 4 cases. Independent review found that the original `co-sem-092` assessment overstated its semantic certainty; this corrected checkpoint records five supported judgments and one unresolved judgment. It is an assessment checkpoint only. It creates no authoritative `artifact-contract-review-v1` record, changes no contract or evidence, and selects no case for the active policy.

## Convention

Earlier Checkout Batch 3 and Batch 4 semantic assessments existed as read-only task-context reports. Their later approval-preparation indexes record the decision, semantic justification, evidence bindings, limitations, and `APPROVABLE_WITH_DOCUMENTED_LIMITATIONS` recommendation, but the repository had no standalone case-assessment schema. The six `checkout-semantic-assessment-v1` records serialize those same fields without competing with the authoritative approval format.

The assessment vocabulary is:

- `EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION`
- `EVIDENCE_DOES_NOT_SUPPORT_ASSIGNED_VIOLATION`
- `INSUFFICIENT_EVIDENCE`
- `TAXONOMY_MISMATCH`

Approval recommendations reuse the established Checkout vocabulary. A recommendation is not an approval.

## Decision matrix

| Case | Taxonomy | Technical status | Semantic judgment | Evidence sufficiency | Confidence | Approval recommendation |
|---|---|---|---|---|---|---|
| `co-sem-092` | `heading-not-descriptive` | PASS | `INSUFFICIENT_EVIDENCE` | `INSUFFICIENT` | LOW | `NEEDS_ADDITIONAL_EVIDENCE` |
| `co-sem-027` | `link-text-mismatch` | PASS | `EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION` | `SUFFICIENT` | HIGH | `APPROVABLE_WITH_DOCUMENTED_LIMITATIONS` |
| `co-sem-102` | `link-text-mismatch` | PASS | `EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION` | `SUFFICIENT` | HIGH | `APPROVABLE_WITH_DOCUMENTED_LIMITATIONS` |
| `co-sem-089` | `button-label-mismatch` | PASS | `EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION` | `SUFFICIENT` | MODERATE | `APPROVABLE_WITH_DOCUMENTED_LIMITATIONS` |
| `co-sem-104` | `button-label-mismatch` | PASS | `EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION` | `SUFFICIENT` | HIGH | `APPROVABLE_WITH_DOCUMENTED_LIMITATIONS` |
| `co-sem-103` | `button-label-mismatch` | PASS | `EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION` | `SUFFICIENT` | HIGH | `APPROVABLE_WITH_DOCUMENTED_LIMITATIONS` |

## Semantic basis

- `co-sem-092`: the retained evidence proves that `Cart items` labels an empty-cart region, and `Your cart is empty` communicates that immediate state more clearly. It does not, however, rule out the reasonable interpretation that `Cart items` names the section's general topic while the explanation communicates its current empty status. The raw evidence is complete, but the semantic violation remains unresolved.
- `co-sem-027`: a link named `Shipping information` activates the retained Returns target, whose route, title, h1, and body concern returns and refunds.
- `co-sem-102`: the locally coherent `Shipping information` link follows its opaque resource target to the observed Returns page; the actual destination and independent references, not the source href alone, establish the mismatch.
- `co-sem-089`: `Delivery estimate` opens the distinct Shipping information dialog. The dialog is delivery-related, but provides no estimate and duplicates a separate adjacent control, so this judgment has moderate confidence.
- `co-sem-104`: the Desk lamp increment control changes Notebook set instead. Quantities, line totals, order total, and status text agree that the action targeted the wrong object rather than merely displaying a bad calculation.
- `co-sem-103`: after the focused runner enters valid address data, `Continue to payment` reaches Cart without an intervening explanation. The clean equivalent reaches Payment.

## Readiness

Five cases are ready for subsequent approval preparation after this checkpoint passes independent delta review and is committed: `co-sem-027`, `co-sem-089`, `co-sem-102`, `co-sem-103`, and `co-sem-104`. `co-sem-092` requires additional independent semantic adjudication of the heading-descriptiveness criterion. Additional screenshots of the same state are not expected to resolve that normative ambiguity; an accessibility-expert review or separately authorized benchmark-design review may be needed.

## Evidence and limits

The records bind the authoritative tracker and taxonomy files, frozen Checkout source tree, provisional contracts, retained DOM/AX/context/screenshot artifacts, candidate identities, graph transitions, production reports, and independent destination references where required. Complete evidence is referenced in place and is not duplicated here. For `co-sem-092`, insufficiency concerns the normative semantic conclusion rather than missing DOM, AX, screenshot, or technical-validation evidence.

Seeded evidence was consulted during technical preparation and semantic review, so no blinded or clean-first claim is made. Candidate recovery, isolation, and production validation are technical evidence, not semantic confirmation. Historical absolute package paths remain truthful but potentially non-portable provenance. Earlier reference-acquisition CLI attempts exited 2; the retained references later passed production validation. Observed graph actions and independent reference actions remain separately identified.

This is a Codex model-generated evidence review. It is not independent human accessibility-expert confirmation, does not claim separate LLM-provider confirmation, and does not authorize formal approval or activation. `co-sem-089` should retain its documented moderate-confidence qualification because the wrong result remains broadly delivery-related. None of the six cases is authoritatively approved or active through this checkpoint.
