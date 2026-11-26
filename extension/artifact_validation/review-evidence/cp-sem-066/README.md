# cp-sem-066 initialized clean reference

This directory preserves the historical v1 evidence and the separately
versioned frozen-source v2 evidence. The current policy selects the authorized
v2 reference set. Actual post-activation validation completed with 119 PASS,
zero FAIL, and two INSUFFICIENT_EVIDENCE outcomes across the accepted 121-case
cohort; `fp-sem-029` and `fp-sem-063` remain insufficient. The v2
activation-result record
`cp-sem-066-frozen-source-reference-activation-results-v2.json`
documents the `cp-sem-066` PASS outcome from post-activation validation and
binds the reviewed evidence, activation commit, and authorization identities.

The ordinary clean `Save and continue` action saves the entered details and
advances to Step 2. The seeded `advances=false` effect saves the same details
but leaves the application on Step 1. No ordinary clean interaction reaches
that exact saved Step 1 destination.

The initialized reference uses the clean profile and the app-owned declaration
below. The declaration is resolved before React renders Enroll; it initializes
only the existing saved-status state and does not inject form values, patch DOM
or AX output, or select the enrollment step.

```json
{"route":"/enroll","enroll":{"detailsSaved":true}}
```

`clean-references-v2/course-cp-sem-066-natural-step2` records an ordinary
successful clean submission and independently establishes the saved status.
`clean-references-v2/course-cp-sem-066-initialized-step1-saved` records actual
navigation from Catalogue to Enroll followed by normal bounded field-entry
actions. Historical `clean-references-v1` and `observed-runs-v1` remain
unchanged.

`observed-runs-v2` preserves the later reviewed frozen-source executions used
for prospective v2 verification. Its clean and seeded tree SHA-256 identities
are `be961314ae71e046c1e91551ae88cabd48b60444f480d39317661293dd9d25d7`
and `c11989a0e7dbca1f206e86238d90098fbe84a2a9abac32ed99b9af9f9dc6b7fd`.
They bind frozen Course source digest
`cef10c92ffc3a28c1166c1ee7afb2b767ed9fcb2a68a50c3268b0515a3a59559`
through `versioned-observed-runs-v2.json`. Materialize them into a disposable
artifact root with `python -m extension.tools.materialize_observed_evidence
--artifact-root <path>`. The corresponding Batch C Group 4 v2 manifest is
selected by active policy. Historical v1 evidence remains preserved for
provenance and rollback.

Reproduce the two clean references from the repository root:

```powershell
python -m extension.tools.capture_graph_references `
  --recipes extension/artifact_validation/cp-sem-066-initialized-reference-recipes-v2.json `
  --output-root .validation-artifacts/cp-sem-066-initialized-reference-review `
  --reference-id course-cp-sem-066-natural-step2 `
  --reference-id course-cp-sem-066-initialized-step1-saved
```

Reproduce the complete browser comparison and adversarial checks:

```powershell
python -m pytest `
  extension/tests/course_portal/test_cp_sem_066_clean_initial_state.py `
  -q -ra -p no:cacheprovider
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
