# Model Judgment Reference

The `accessgraph.py judge` command runs an explicit post-crawl model-judgment stage over saved semantic candidates. Crawling and candidate generation do not call model providers.

Supported providers are registered in `src/analysis/confirmation/providers/`. The `fake` provider is the default test provider. Real provider use requires explicit model/provider configuration and available credentials or local service configuration.

Prompt templates live under `src/analysis/confirmation/prompts/`. They cover exactly the current 17 in-scope semantic candidate types and treat `video-captions-inaccurate` as out of scope for this project.

Context modes:

- `isolated_state`: candidate and current-state evidence only
- `graph_context`: includes graph and transition context when available
- `adaptive_context`: chooses isolated or graph context by candidate type and available evidence
- `minimal_html_screenshot`: guided HTML/screenshot baseline for vision providers

Adaptive graph-preferring types are `page-title-not-descriptive`, `heading-not-descriptive`, `widget-label-purpose-mismatch`, and `illogical-focus-order`. `color-only-distinction` also resolves to graph context when a matched before/after state comparison is present.

Saved judgments are written under `<run>/confirmations/<judgment_run_id>/`. Reports and scorers read those saved files later.

## Diagnostic Notes

### Image-alt judgment smoke

The five implemented image-alt cases (`co-sem-006`-`co-sem-010`) passed acquisition, candidate recovery, vision delivery, and result parsing. With `gpt-5.4-mini`, only `co-sem-006` was judged as a violation; the other four were false negatives. Inspection showed no seed or evidence problem. The current prompt is less explicit than the taxonomy about false subtype, purpose, color, and quantity claims, and the model often accepted a broadly correct object label despite those factual errors. Treat this as a prompt/model-calibration issue, not a reason to change the benchmark cases.

### Language judgment smoke

A vision smoke over `co-sem-011`-`co-sem-019` showed strong model sensitivity. With the same saved candidates and confirmation setup, `gpt-5.4-mini` judged 3/9 cases as violations, while `gpt-5.4` judged all 9/9 as violations. Deterministic recovery, target states, language evidence, screenshots, and parsing were sound, including the distinction between stale page language in `co-sem-015` and stale local language in `co-sem-019`. No benchmark seed changes are indicated by these results.

### Link-text judgment smoke

A GPT-5.4 vision smoke over `co-sem-020`-`co-sem-027` judged all eight implemented link-text mismatch cases as violations. Deterministic candidate recovery, source and destination evidence, state screenshots, and parsing were sound. The smoke covered unrelated and related wrong labels, accessible-name-only mismatches, visible-text mismatches with correct accessible names, generic `Click here` text, and the controlled cross-origin destination case. For `co-sem-027`, saved destination-state evidence for `Returns and refunds` was available directly in the isolated candidate context, so no graph-context escalation or candidate-time network fetch was required. No benchmark seed or evidence changes are indicated by these results.

### Button-label judgment smoke

A GPT-5.4 vision smoke over `co-sem-028`-`co-sem-035` judged all eight implemented button-label mismatch cases as violations. Deterministic candidate recovery, Notebook-set target evidence, visible/accessibility-name relationships, state screenshots, and parsing were sound. The smoke covered unrelated labels, opposite-action labels, accessible-name-only mismatches, wrong-visible/correct-accessible cases, generic `Submit`, and the wrong-object `Add Cable organizer` case. No benchmark seed or evidence changes are indicated by these results.

### Widget-label judgment smoke

A GPT-5.4 vision smoke over `co-sem-036`-`co-sem-039` judged all four implemented widget-label purpose mismatch cases as violations. Deterministic candidate recovery, tab label/name evidence, controlled tabpanel evidence, state screenshots, and parsing were sound. The smoke covered unrelated labels, a related-but-wrong category label, an accessible-name-only mismatch, and a wrong-visible/correct-accessible mismatch. Adaptive confirmation graph-preferred this taxonomy, but graph context was empty for all four cases, so the judgments resolved to isolated state context; the benchmark cases themselves remain state-local. No benchmark seed or evidence changes are indicated by these results.

### Heading judgment smoke

A GPT-5.4 vision smoke over `co-sem-040`-`co-sem-047` judged seven of the eight implemented heading-descriptiveness cases as violations. The only `no_violation` judgment was `co-sem-046`, where `Desk lamps` partially matched the section because it contained a Desk lamp but was too narrow for the full section, which also contained Notebook set and Cable organizer. The supplied candidate evidence included that whole-section context, so the miss is consistent with model behavior rather than a seed, recovery, or evidence defect. Adaptive confirmation resolved `co-sem-040`-`co-sem-046` to isolated state context because graph context was empty; `co-sem-047` used the available Products-to-Cart graph context and was judged a violation. Deterministic recovery remained 8/8 and screenshots, evidence, and parsing were sound. No benchmark seed or evidence changes are indicated by these results.

### Semantic-element-purpose judgment smoke

A GPT-5.4 vision smoke over `co-sem-048`-`co-sem-051` judged all four implemented semantic-element-purpose mismatch cases as violations. Deterministic recovery remained 4/4, all responses parsed successfully without provider failures or retries, and adaptive confirmation resolved all four to isolated-state context. The saved evidence and screenshots were sufficient in this smoke for the model to distinguish the transient cart-update status cases exposed as `search` or `article`, and the Shipping information modal cases exposed as `article` or `status`. The dialog cases were still recognized as modal-purpose mismatches with the purity-preserving omission of `aria-modal`. No benchmark seed, evidence, candidate, prompt, or context-policy changes are indicated by these results.
