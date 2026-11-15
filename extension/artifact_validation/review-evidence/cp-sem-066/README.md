# cp-sem-066 initialized clean reference

This directory is a review-pending evidence packet. It does not approve or
activate an artifact-isolation reference.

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

`clean-references-v1/course-cp-sem-066-natural-step2` records an ordinary
successful clean submission and independently establishes the saved status.
`clean-references-v1/course-cp-sem-066-initialized-step1-saved` records actual
navigation from Catalogue to Enroll followed by normal bounded field-entry
actions. `observed-runs-v1` contains fresh ordinary clean and seeded Save
interactions used by `mechanical-comparison.json`.

Reproduce the two clean references from the repository root:

```powershell
python -m extension.tools.capture_graph_references `
  --recipes extension/artifact_validation/cp-sem-066-initialized-reference-recipes.json `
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

The initialized state demonstrates controlled clean React rendering, not
natural reachability. Independent semantic review and explicit human
authorization are required before any production policy can use it.
