# Semantic Candidate Builder

The candidate builder reads completed crawl runs and writes semantic candidate records under `<run>/candidates/`.

Crawler artifacts remain neutral. Candidate records are hypotheses for later model or researcher judgment; they are not accessibility findings.

## Scope

The builder currently supports 14 of the semantic candidate types defined by `SEMANTIC_VIOLATION_TAXONOMY.json`. `video-captions-inaccurate` remains taxonomy-defined but is not actively supported because the pipeline does not acquire or judge caption/audio evidence. See `docs/taxonomy/current-semantic-taxonomy.md` for the canonical type list and scope.

## Inputs And Outputs

The input is a completed run directory containing saved graph, transition, state, screenshot, DOM, metadata, and accessibility-context artifacts. The output is a set of candidate records and supporting candidate output files under `<run>/candidates/`.

## Evidence Shape

Candidate rules use only saved state artifacts and neutral accessibility context. Evidence packages can include bounded facts for images, links, buttons, forms, form controls, headings, landmarks, tables, language samples, visual cues, focusables, focus traversal, referenced elements, and relationships.

Rules that need interaction meaning can use saved graph context. Candidate records may include transition or destination-state context when the run already contains it.

## Boundary

The builder must not read private benchmark expected labels, perform model judgment, or mark a candidate as a confirmed violation. Missing syntactic requirements are intentionally outside the semantic candidate set unless a separate semantic mismatch is grounded by saved evidence.
