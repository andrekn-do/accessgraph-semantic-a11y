# Crawler Improvement Backlog

This backlog records potential general crawler improvements discovered while extending or auditing the controlled benchmark. Entries are observations and possible future work, not approved implementation tasks.

AccessGraph keeps these concerns separate:

- The general crawler discovers meaningful UI states, records transitions, saves raw artifacts, and extracts neutral evidence.
- Focused benchmark acquisition deterministically exposes controlled benchmark states.
- Offline analysis decides whether saved semantic evidence represents a taxonomy violation.

The crawler must not decide whether something is an accessibility violation, prioritize actions because they may reveal a specific taxonomy issue, generate taxonomy-specific judgments during crawling, call LLM confirmation, or perform semantic violation reasoning in the live crawl loop.

## How To Use This Backlog

When a benchmark audit or implementation reveals something that might improve the general crawler:

1. Do not implement it automatically in the benchmark case.
2. Ask whether it is required for the controlled benchmark case.
3. If benchmark-specific acquisition can solve the immediate case cleanly, use that narrow acquisition path.
4. Record the possible general crawler improvement here.
5. Revisit it after benchmark extension, or earlier only if it becomes a genuine blocker for multiple cases.

General crawler improvements must be justified by generic crawling or state-discovery needs. Use framing such as "capture short-lived but meaningful UI states after interactions" or "improve discovery of meaningful interaction-result states." Do not justify crawler changes as "make the crawler find violation type X" or "prioritize controls likely to expose accessibility violations."

Future benchmark audits should report a `Deferred crawler improvement` when they identify a possible general crawler enhancement. The report should include the observation, why it might generalize, why it is not required for the current case, a possible future direction, and whether it should be added here.

## Deferred Improvements

### Preserve Transient Meaningful Interaction-Result States

**Observed During**

- `semantic-element-purpose-mismatch`
- `co-sem-048`
- `co-sem-049`

**Current Situation**

The `co-sem-048` and `co-sem-049` controlled benchmark cases need focused acquisition to activate `Add Notebook set` on the Products page and capture the resulting cart-update status message while it is visible. The existing general/focused acquisition does not automatically preserve this post-action transient status state for that benchmark need.

This is not recorded as a crawler defect. The current benchmark-specific solution is to use narrow focused benchmark acquisition to perform the known interaction and save the resulting state.

**Possible General Improvement**

Investigate whether the general crawler should more systematically recognize and preserve short-lived but meaningful UI states that appear after user actions. Examples include status or live-region messages, confirmations, transient validation results, temporary notification states, and other meaningful interaction-result states.

The crawler should capture such a state because it represents a meaningful UI result of an interaction, not because its role, name, or content might constitute an accessibility violation. Violation detection remains offline.

**Why Deferred**

Focused benchmark acquisition is preferable now because the benchmark needs deterministic state exposure, does not require redesigning the general crawler, keeps the implementation local and reviewable, and avoids changing crawler behavior during dataset extension.

**Architecture Boundary**

Any future crawler change must remain semantic-neutral. It may improve generic discovery of meaningful interaction-result states, but it must not add taxonomy-specific action prioritization, candidate judgments, or live-loop accessibility reasoning.

**State-Explosion Caution**

Transient-state capture may increase saved state count significantly. Any future implementation would need to consider meaningful-change filtering, debounce or stability windows, state lifetime, deduplication, repeated notifications, timing sensitivity, bounded exploration, and whether the transient state adds useful semantic evidence.

**Questions For Later**

- What counts as a meaningful transient state?
- How long must a state persist to be worth capturing?
- Can live-region or status changes be detected without taxonomy-specific logic?
- How should transient states participate in deduplication?
- How can repeated toast or status messages avoid state explosion?
- Should transient states always become graph nodes or sometimes remain transition/event evidence?
- How can capture remain deterministic enough for offline analysis?

**Status**

Deferred / not investigated.
