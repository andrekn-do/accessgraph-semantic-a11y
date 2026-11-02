# AccessGraph Benchmark Progress Update

Date: 2 November 2026

## Executive Summary

The controlled benchmark tracker now contains 123 designs: 116 implemented, 2 planned, 3 blocked, and 2 rejected. The recently completed Booking Scheduler batch adds eight isolated, hard positive cases across six taxonomy families. Implemented family representation and candidate-generation capability remain 15/15.

This is post-submission benchmark development. It does not change the submitted thesis evaluation, which remains the frozen 30-case study across Checkout, Booking, and Task Manager. The Booking batch validates controlled mutation, evidence capture, candidate generation, and offline seeded recovery; no LLM confirmation or new model-performance evaluation was run.

## Benchmark Status

| Status | Designs |
| --- | ---: |
| Implemented | 116 |
| Planned | 2 |
| Blocked | 3 |
| Rejected | 2 |
| **Total** | **123** |

The implemented corpus contains 28 easy and 88 hard cases. Evidence is available in the initial state for 42 cases and after interaction for 74 cases. Evidence-state timing is separate from graph dependence: six implemented cases materially require graph context (`co-sem-027`, `co-sem-089`, `co-sem-102`, `co-sem-103`, `co-sem-104`, and `bs-sem-115`).

The Checkout extension remains refrozen at 108 implemented cases. The eight implemented Booking cases are a later, separate extension.

## Completed Booking Scheduler Batch

| Case | Taxonomy | Controlled mismatch | Evidence |
| --- | --- | --- | --- |
| `bs-sem-112` | button-label-mismatch | The 09:00 slot receives a sibling-time accessible name. | Post-interaction, state-local |
| `bs-sem-113` | button-label-mismatch | The slot keeps its correct time but its accessible name identifies the wrong date. | Post-interaction, state-local |
| `bs-sem-114` | link-text-mismatch | The Change service link receives the wrong label. | Post-interaction, state-local |
| `bs-sem-115` | link-text-mismatch | Correct link text, accessible name, and href activate the wrong SPA destination. | Post-interaction, graph-required |
| `bs-sem-116` | form-label-mismatch | The Consultation radio receives an incorrect service-name segment. | Initial, state-local |
| `bs-sem-117` | aria-state-mismatch | A visibly and functionally selected slot exposes `aria-pressed=false`. | Post-interaction, state-local |
| `bs-sem-118` | heading-not-descriptive | The Service summary heading incorrectly says Date and time. | Post-interaction, state-local |
| `bs-sem-119` | error-message-mismatch | Missing Phone receives an unrelated schedule-prerequisite error. | Post-interaction, state-local |

All eight cases use one isolated profile and one intended mutation. They reuse the generic Booking effect system; no case-ID rendering branches were added. No negative-control benchmark cases were added in this batch.

## Research Significance

- `bs-sem-115` demonstrates a genuinely behavior-dependent mismatch. Source-only evidence recovers 0/1, the clean transition recovers 0/1, and only the seeded incorrect transition recovers 1/1.
- `bs-sem-117` combines the exposed ARIA state with independent visible and functional selection evidence, allowing the contradiction to be evaluated without treating ARIA as self-validating.
- `bs-sem-118` distinguishes two identical Date and time headings through local section content; only the heading above service information is misleading.
- `bs-sem-119` preserves required-field validation while changing the associated explanation, exposing a semantic inconsistency between control state and user-facing feedback.

These results concern deterministic recovery in a controlled resource. Candidate recovery is not LLM-confirmed violation detection, seeded recovery is not general recall, and clean non-recovery does not establish system-wide precision. The batch does not establish generalization to arbitrary websites or a universal advantage for graph context.

## Validation Status

At this checkpoint, 63 focused scaffolding, registry, effect-consumption, and runner tests pass; all 10 Booking AccessGraph integration tests pass; the tracker contract passes; 13 applicable Booking baseline tests pass; and the Booking production build succeeds.

The integration coverage demonstrates, for each Booking case, the clean baseline, intended seeded mutation, profile isolation, expected candidate evidence, clean 0/1 recovery, seeded 1/1 recovery, and no unintended recovery match. `bs-sem-115` additionally verifies source-only 0/1 and clean-transition 0/1 before the seeded transition recovers.

Three unrelated assertions are stale rather than Booking implementation failures. One baseline assertion rejects committed `bs-sem-*` profile strings, and two Checkout-only assertions assume that the combined registry contains no Booking variants. These assumptions predate `bs-sem-119`; they should be updated in a separate shared-test maintenance change.

## Architecture Boundaries

The current pipeline remains:

1. SPA state acquisition.
2. State graph construction.
3. Neutral semantic and accessibility evidence extraction.
4. Offline taxonomy-guided candidate generation.
5. Offline LLM confirmation.
6. Reporting.

The crawler and evidence extraction remain semantically neutral. Benchmark-specific focused acquisition is permitted, and generated candidates remain hypotheses rather than confirmed violations.

## Remaining Work

- Planned: `co-sem-096` and `co-sem-105`. Both remain outside the current implementation scope pending a separate decision.
- Blocked: `co-sem-099`, `co-sem-106`, and `co-sem-115`. These require redesign or a supervisor/design decision.
- Rejected: `co-sem-098` and `co-sem-133`. No implementation is planned.
- Evaluation: report results by difficulty tier, report accessible-name variants separately, and run the current-state versus graph-context comparison.
- Controls: add a small clean negative sample before making false-positive claims.
- Optional maintenance: broaden baseline/seed Axe checks if time allows and update the three stale shared-test assertions separately.

Recommended next step: prioritize the planned evaluation and reporting work over further benchmark expansion. Reopen planned or blocked designs only through an explicit design decision, while preserving the submitted-thesis results as a separate historical evaluation.
