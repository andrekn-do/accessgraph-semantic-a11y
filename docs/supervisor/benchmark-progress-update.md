# AccessGraph Benchmark Progress Update

Date: 4 November 2026

This document is a historical checkpoint. Its 135-case figures describe the
repository on that date and are not the current post-extension inventory. See
the root README for current totals.

## Executive Summary

At this historical checkpoint, the post-thesis development tracker contained
166 controlled benchmark designs: 135 implemented, 26 planned, 3 blocked, and
2 rejected. Checkout was refrozen at 108 implemented cases, while Booking
Scheduler contributed 27 implemented cases and 24 planned designs.

This development corpus is separate from the submitted thesis evaluation, which remains the frozen 30-case study across Checkout, Booking, and Task Manager. The current repository does not contain a runnable Task Manager SPA. Deterministic candidate recovery has been verified for implemented cases; it is not an LLM detection result, and no new model-performance claim follows from these counts.

## Current Benchmark Status

| Scope | Implemented | Planned | Blocked | Rejected | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Checkout | 108 | 2 | 3 | 2 | 115 |
| Booking Scheduler | 27 | 24 | 0 | 0 | 51 |
| **Development corpus** | **135** | **26** | **3** | **2** | **166** |

The implemented corpus contains 28 easy and 107 hard cases. Evidence appears in the initial state for 46 cases and after interaction for 89 cases. Evidence timing is separate from graph dependence: six implemented cases materially require graph context (`co-sem-027`, `co-sem-089`, `co-sem-102`, `co-sem-103`, `co-sem-104`, and `bs-sem-115`).

The accepted-dataset manifest currently contains no accepted batches. Tracker status, deterministic implementation, and researcher acceptance remain distinct.

## Booking Scheduler Progress

The first Booking checkpoint on 2 November 2026 comprised eight implemented cases, `bs-sem-112` through `bs-sem-119`, across six taxonomy families. The table below preserves that historical milestone; it is not the current Booking total.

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

Subsequent work brought Booking to 27 implemented cases: `bs-sem-128`-`130` (form labels), `bs-sem-135` (ARIA state), `bs-sem-138`-`140` (error messages), `bs-sem-151`-`154` (autocomplete purpose), `bs-sem-155`-`158` (language of parts), and `bs-sem-159`-`162` (document language). Each case remains independently profiled and uses generic effect consumption.

## Research Significance

- `bs-sem-115` demonstrates a genuinely behavior-dependent mismatch. Source-only evidence recovers 0/1, the clean transition recovers 0/1, and only the seeded incorrect transition recovers 1/1.
- `bs-sem-117` combines the exposed ARIA state with independent visible and functional selection evidence, allowing the contradiction to be evaluated without treating ARIA as self-validating.
- `bs-sem-118` distinguishes two identical Date and time headings through local section content; only the heading above service information is misleading.
- `bs-sem-119` preserves required-field validation while changing the associated explanation, exposing a semantic inconsistency between control state and user-facing feedback.

These results concern deterministic recovery in a controlled resource. Candidate recovery is not LLM-confirmed violation detection, seeded recovery is not general recall, and clean non-recovery does not establish system-wide precision. The batch does not establish generalization to arbitrary websites or a universal advantage for graph context.

## Validation Status

The latest pre-push infrastructure review reported 18 combined Booking and Checkout SPA-process tests passing, 25 Benchmark Explorer tests passing, 48 registry-loader tests passing, and 845 tests collected without an error.

The earlier stale Booking baseline guard has been repaired and independently reviewed. The duplicate SPA-process module-name collision and obsolete Explorer catalogue expectation have also been repaired in separate commits. These checks are repository-health evidence, not a new benchmark or model evaluation.

The Explorer catalogue represents all 166 tracker rows. Its launcher supports all 135 implemented cases: 108 Checkout cases and 27 Booking Scheduler cases. Booking deep states are prepared through the normal workflow at each case's registry-declared route. Two historical pilot configurations, `co-sem-001` and `co-sem-002`, remain executable configuration fixtures outside the tracker catalogue.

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

- Checkout planned: `co-sem-096` and `co-sem-105`.
- Checkout blocked: `co-sem-099`, `co-sem-106`, and `co-sem-115`.
- Checkout rejected: `co-sem-098` and `co-sem-133`.
- Booking planned: `bs-sem-120`-`bs-sem-127`, `bs-sem-131`-`bs-sem-134`, `bs-sem-136`-`bs-sem-137`, and `bs-sem-141`-`bs-sem-150`.
- Evaluation: report results by difficulty tier, report accessible-name variants separately, and run the current-state versus graph-context comparison.
- Controls: add a small clean negative sample before making false-positive claims.
- Reproducibility: retain complete provider, model, prompt, context-mode, and judgment artifacts for any future model-backed evaluation.

Recommended next step: review the 24 planned Booking designs before implementing further cases, then prioritize the planned evaluation and reporting work. Preserve the submitted-thesis results as a separate historical checkpoint.
