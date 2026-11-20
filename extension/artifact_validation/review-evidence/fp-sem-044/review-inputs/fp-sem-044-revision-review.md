# fp-sem-044 artifact-contract revision proposal

Status: **pending independent review**. This package is technically validated,
but it is not approved and is not selected by the production policy.

## Scope

- Historical reviewed contract (unchanged):
  `extension/artifact_validation/contracts/pilot-reviewed/fp-sem-044.json`
- Proposed contract: `.validation-artifacts/drafts/fp-sem-044-revision.json`
- Fresh browser evidence:
  `.validation-artifacts/fp-sem-044-revision-pytest/test_fp_sem_044_only_seeded_am0/`
- One-case manifest and cohort:
  `.validation-artifacts/drafts/fp-sem-044-revision-manifest.json` and
  `.validation-artifacts/drafts/fp-sem-044-revision-cohort.json`
- Technical report:
  `.validation-artifacts/drafts/fp-sem-044-revision-reports-v2/fp-sem-044.json`
- Complete digest and source record:
  `.validation-artifacts/drafts/fp-sem-044-revision-provenance.json`
- Machine-readable old-versus-proposed comparison:
  `.validation-artifacts/drafts/fp-sem-044-revision-comparison.json`

## Proposed change

The case ID, application, profile, subject, target, route, canonical state, and
taxonomy family are unchanged. Only the seeded effect and expected DOM value
change from `transaction-currency` to `cc-exp-year`. The clean value remains
`transaction-amount`. No AX replacement is expected.

The current runtime keeps `input#amount` as `type="number"`, keeps its Amount
label and numeric behavior, and keeps the separate Currency selector at
`autocomplete="transaction-currency"`. The semantic claim remains qualified:
the seed supplies payment-card expiration-year metadata for a transfer amount;
the evidence does not by itself establish an unconditional WCAG 1.3.5 failure.

## Reproduce

From the repository root with locked Finance dependencies and Playwright
Chromium available:

```powershell
$env:ACCESSGRAPH_EXTENSION_TESTS = '1'
python -m pytest extension/tests/finance_portal/test_fp_sem_044.py extension/tests/finance_portal/test_fp_sem_045.py extension/tests/finance_portal/test_fp_sem_046.py --basetemp .validation-artifacts/fp-sem-044-revision-pytest -q -ra

python -m extension.tools.artifact_contracts draft --application finance-portal --case-id fp-sem-044 --clean-run .validation-artifacts/fp-sem-044-revision-pytest/test_fp_sem_044_only_seeded_am0/clean --json .validation-artifacts/drafts/fp-sem-044-revision.generated.json

python -m extension.tools.validate_artifact_contracts --manifest .validation-artifacts/drafts/fp-sem-044-revision-manifest.json --expected-cohort .validation-artifacts/drafts/fp-sem-044-revision-cohort.json --artifact-root .validation-artifacts --output-dir .validation-artifacts/drafts/fp-sem-044-revision-reports-reproduced
```

The generated contract's semantic fields must match the proposal. The proposal
also adds review-boundary metadata: `review-pending`, no independent approval,
and the exact historical contract digest.

## Independent review required

1. Verify all digests in `fp-sem-044-revision-provenance.json`.
2. Compare the historical and proposed contracts; only the two seeded-value
   assertions plus explicit draft-review provenance should differ.
3. Inspect clean and seeded `dom.html` and `aria_snapshot.json`; require the
   single Amount autocomplete change and byte-identical AX snapshots.
4. Confirm clean recovery 0/1, seeded recovery 1/1, and passing adjacent
   `fp-sem-045` / `fp-sem-046` profiles from the focused test output.
5. Record a new independent decision and revision chain before placing a copy
   in a reviewed directory or changing `pilot-manifest.json`. Historical files
   must remain unchanged.

No reviewer identity, approval time, or approval verdict is asserted here.
