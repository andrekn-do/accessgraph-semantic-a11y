# fp-sem-061 initialized clean reference

This directory preserves the historical v1 evidence and the separately
versioned frozen-source v2 evidence. The current policy selects the authorized
v2 reference set. Actual post-activation validation completed with 119 PASS,
zero FAIL, and two INSUFFICIENT_EVIDENCE outcomes across the accepted 121-case
cohort; `fp-sem-029` and `fp-sem-063` remain insufficient. The v2
activation-result record
`fp-sem-061-frozen-source-reference-activation-results-v2.json`
documents the `fp-sem-061` PASS outcome from post-activation validation and
binds the reviewed evidence, activation commit, and authorization identities.

The normal clean `Show more statements` action appends the October-December
2025 records to January-March 2026. The seeded `loadMode=replace` effect shows
only the older records. No ordinary clean interaction reaches that exact
older-only destination.

The initialized reference uses the clean profile and the app-owned declaration
below. The declaration is resolved before React renders the Statements route;
it does not patch DOM, accessibility, or serialized artifacts.

```json
{"route":"/statements","statements":{"savingsView":"older-only"}}
```

`clean-references-v2/finance-fp-sem-061-natural-six` records the natural clean
six-item state that independently exposes the older records, ordering, labels,
and hrefs. `clean-references-v2/finance-fp-sem-061-initialized-older-only`
records ordinary navigation from Accounts to the initialized Statements route.
Historical `clean-references-v1` and `observed-runs-v1` remain unchanged.

`observed-runs-v2` preserves the later reviewed frozen-source executions used
for prospective v2 verification. Its clean and seeded tree SHA-256 identities
are `3faeb61da0ca21798f06429fcd26de3c2d2ec59e9a1e69cf31d7f6cc2ae7694b`
and `1a659fb723ddc3dbaf0bab2efcb85a6a663aba1967da13b81cd9777e36336fa8`.
They bind frozen Finance source digest
`118051b323e2959aa42f0e5cc1b1f0aa54be74534f2e728b617801f6d2c2fbb2`
through `versioned-observed-runs-v2.json`. Materialize them into a disposable
artifact root with `python -m extension.tools.materialize_observed_evidence
--artifact-root <path>`. The corresponding Batch C Group 5 v2 manifest is
selected by active policy. Historical v1 evidence remains preserved for
provenance and rollback.

Reproduce the two clean references from the repository root:

```powershell
python -m extension.tools.capture_graph_references `
  --recipes extension/artifact_validation/fp-sem-061-initialized-reference-recipes-v2.json `
  --output-root .validation-artifacts/fp-sem-061-initialized-reference-review `
  --reference-id finance-fp-sem-061-natural-six `
  --reference-id finance-fp-sem-061-initialized-older-only
```

The initialized state demonstrates controlled clean React rendering, not natural
reachability. The completed run verifies the active v2 reference for this case;
it does not establish historical source-byte identity or exhaustive
sibling-profile coverage. Missing historical Batch C Group 4/5 copies,
historical Course and Finance v1 source-pin mismatches, incomplete
acquisition-time byte authentication, and the documented observed-run
environment and provenance limitations remain unresolved. The result does not
claim that every implemented benchmark case or historical artifact has been
validated.
