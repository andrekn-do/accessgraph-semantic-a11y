# Crawler Improvement Backlog

Potential improvements to the general AccessGraph crawler that come up while
working on controlled benchmark cases.

These are deferred ideas, not planned implementation work. Benchmark-specific
acquisition should stay narrow and deterministic; general crawler changes can
be reconsidered after the benchmark extension is complete.

The crawler should remain semantic-neutral: it discovers UI states and records
evidence, while accessibility judgments happen later in the offline analysis
pipeline.

## Working rule

When benchmark work exposes a possible general crawler improvement:

1. Do not implement it as part of the benchmark case unless the case genuinely
   depends on it.
2. Prefer focused benchmark acquisition for deterministic case exposure.
3. Record the general idea here.
4. Revisit it later if it becomes useful across multiple cases or there is time
   after the benchmark work.

Future audits can report these as `Deferred crawler improvement`.

## Preserve transient interaction-result states

**Observed in:** `co-sem-048`, `co-sem-049`

These cases need to activate `Add Notebook set` and capture the temporary cart
status message that appears afterward. Focused benchmark acquisition can handle
this deterministically, so no general crawler change is needed now.

A possible future improvement is to investigate whether the crawler should
preserve short-lived but meaningful states produced by interactions, for
example:

- live-region or status messages;
- confirmations;
- temporary validation feedback;
- notifications.

This should be based on meaningful UI changes, not on whether the state might
contain a particular accessibility violation.

### Things to investigate

- What makes a transient change significant enough to save?
- How long should it persist before becoming a state?
- Should some transient results be transition evidence rather than graph nodes?
- How should repeated notifications be deduplicated?
- How can this remain deterministic without causing state explosion?

**Status:** Deferred
