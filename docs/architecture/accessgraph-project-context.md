# AccessGraph Project Context

AccessGraph separates acquisition from semantic judgment.

The crawler discovers SPA states, records transitions, stores raw artifacts, and extracts bounded neutral accessibility evidence. It does not decide whether a semantic accessibility violation exists.

Candidate generation is the first taxonomy-aware stage. In this Step 3 migration, the standalone repository keeps only the reusable migrated candidate rules and one temporary `ambiguous-heading` implementation pending Step 4 conversion to `heading-not-descriptive`.

Model judgment consumes saved candidates and artifacts after crawling. Reporting and scoring operate over saved candidates, model judgments, and benchmark metadata without requiring the thesis repository.

The root `SEMANTIC_VIOLATION_TAXONOMY.json` file is migrated only because existing code expects the canonical location. Its current contents are thesis-era material and will be replaced deliberately during the coordinated 17-type taxonomy update.
