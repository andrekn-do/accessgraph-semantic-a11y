# Semantic Candidate Builder

The candidate builder reads completed crawl runs and writes semantic candidate records under `<run>/candidates/`.

Crawler artifacts remain neutral. Candidate records are hypotheses for later model or researcher judgment; they are not accessibility findings.

## Migrated Rule Support

Current reusable rules migrated in Step 3:

- `image-alt-not-descriptive`
- `lang-mismatch`
- `link-text-mismatch`
- `button-label-mismatch`
- `form-label-mismatch`
- `landmark-purpose-mismatch`
- `page-title-not-descriptive`
- `autocomplete-purpose-mismatch`
- `color-only-distinction`
- `illogical-focus-order`

Temporary implementation material:

- `ambiguous-heading`, retained only until Step 4 conversion to `heading-not-descriptive`

Dropped thesis-era rules are not active candidate support in the standalone repository.

## Boundary

The builder may use saved state context, graph context, element evidence, and neutral accessibility context. It must not read private benchmark expected labels, perform model judgment, or mark a candidate as a confirmed violation.

The migrated root taxonomy JSON still contains thesis-era taxonomy content and is not the finalized supervisor taxonomy. Step 4 will replace it with the canonical 17-type scope.
