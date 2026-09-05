# Semantic Candidate Builder

The candidate builder reads completed crawl runs and writes semantic candidate records under `<run>/candidates/`.

Crawler artifacts remain neutral. Candidate records are hypotheses for later model or researcher judgment; they are not accessibility findings.

## Current Rule Support

The builder supports the current 17 in-scope semantic candidate types from `SEMANTIC_VIOLATION_TAXONOMY.json`:

- `image-alt-not-descriptive`
- `lang-mismatch`
- `language-of-parts-mismatch`
- `link-text-mismatch`
- `button-label-mismatch`
- `form-label-mismatch`
- `widget-label-purpose-mismatch`
- `heading-not-descriptive`
- `semantic-element-purpose-mismatch`
- `landmark-purpose-mismatch`
- `page-title-not-descriptive`
- `autocomplete-purpose-mismatch`
- `aria-state-mismatch`
- `table-header-association-mismatch`
- `error-message-mismatch`
- `color-only-distinction`
- `illogical-focus-order`

`video-captions-inaccurate` is excluded from this repository. Removed thesis-era slugs, including `ambiguous-heading`, are rejected rather than treated as aliases.

## Evidence Shape

Candidate rules use only saved state artifacts and neutral accessibility context. The evidence extractor records bounded facts for images, links, buttons, forms, form controls, headings, landmarks, tables, language samples, visual cues, focusables, focus traversal, referenced elements, and relationships.

Rules that need interaction meaning can use saved graph context. Links, buttons, widgets, page titles, headings, color-only distinctions, and focus-order candidates may include transition or destination-state context when the run already contains it.

## Boundary

The builder must not read private benchmark expected labels, perform model judgment, or mark a candidate as a confirmed violation. Missing syntactic requirements are intentionally outside the semantic candidate set unless a separate semantic mismatch is grounded by saved evidence.
