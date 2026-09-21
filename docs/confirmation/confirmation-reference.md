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
