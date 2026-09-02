# Model Judgment Reference

The `accessgraph.py judge` command runs an explicit post-crawl model-judgment stage over saved semantic candidates. Crawling and candidate generation do not call model providers.

Supported providers are registered in `src/analysis/confirmation/providers/`. The `fake` provider is the default test provider. Real provider use requires explicit model/provider configuration and available credentials or local service configuration.

Prompt templates live under `src/analysis/confirmation/prompts/`. In this migration they cover the migrated reusable candidate rules plus temporary `ambiguous-heading` implementation material. The prompt guidance will be updated again when Step 4 installs the canonical 17-type semantic taxonomy.

Context modes:

- `isolated_state`: candidate and current-state evidence only
- `graph_context`: includes graph and transition context when available
- `adaptive_context`: chooses isolated or graph context by candidate type and available evidence
- `minimal_html_screenshot`: guided HTML/screenshot baseline for vision providers

Adaptive graph-preferring types are `page-title-not-descriptive`, `ambiguous-heading`, and `illogical-focus-order`. `color-only-distinction` also resolves to graph context when a matched before/after state comparison is present.

Saved judgments are written under `<run>/confirmations/<judgment_run_id>/`. Reports and scorers read those saved files later.
