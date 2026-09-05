# AccessGraph Project Context

AccessGraph separates acquisition from semantic judgment.

The crawler discovers SPA states, records transitions, stores raw artifacts, and extracts bounded neutral accessibility evidence. It records observable facts such as text, accessible names, roles, ARIA attributes, relationships, language declarations, tables, focus traversal, visual cues, and transition metadata. It does not decide whether a semantic accessibility violation exists.

Candidate generation is the first taxonomy-aware stage. The standalone repository now exposes the current 17 in-scope supervisor semantic types from `SEMANTIC_VIOLATION_TAXONOMY.json`. Candidates are hypotheses for later review, not findings.

Model judgment consumes saved candidates and artifacts after crawling. Reporting and scoring operate over saved candidates, model judgments, and benchmark metadata without requiring the thesis repository.

The supervisor taxonomy includes `video-captions-inaccurate`; this standalone project excludes it because no caption transcript acquisition, alignment, or judgment path exists here. Old thesis-era slugs such as `ambiguous-heading`, `incorrect-semantic-tag`, `landmark-structural-violation`, `label-name-mismatch`, `missing-lang-tag`, and `video-captions-not-descriptive` are not active candidate types.
