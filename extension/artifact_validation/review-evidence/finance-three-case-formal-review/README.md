# Finance three-case formal contract reviews

Formal artifact-contract review is complete for `fp-sem-033`, `fp-sem-065`, and
`fp-sem-024`. Each authoritative record has verdict `PASS` and source-review
verdict `PASS_WITH_DOCUMENTED_LIMITATIONS`:

- `extension/artifact_validation/finance-fp-sem-033-review.json`
- `extension/artifact_validation/finance-fp-sem-065-review.json`
- `extension/artifact_validation/finance-fp-sem-024-review.json`

These approvals apply only to the exact contract and evidence identities bound
by each record. They do not activate any case or change the active 122-case
policy. The immutable contract copies and formal-review proposals retain their
historical `review-pending` and `pending-formal-decision` fields; the separate
authoritative records contain the completed decisions.

## Evidence binding

All retained files come byte-for-byte from external package
`accessgraph-finance-three-case-evidence-3675eb06-v2`, captured at commit
`3675eb06b91545adb61f8e885367c38881e7717b` and tree
`c8941796839e688d00e77deb6fa075283a02acef`. The batch tree is
`5359076018e384271f12f4496ae52eb6104a89a99209ad4fa5c6c9ccb2e9aaaa`.
Each case mapping records its package manifest, package tree, artifact inventory,
raw-run identities, frozen Finance source digest, and exact runtime destination.

Only the eight-file clean and seeded raw subsets are retained here. The complete
counterfactual inputs, scorer outputs, corrected replay scripts, successful
focused-test logs, and additional negative controls remain in the external
digest-bound package; they are not duplicated in the repository.

## Materialization

Use the existing safe materializer with one case mapping and a new disposable
artifact root. For example:

```powershell
$Root = 'D:\ag-review\fp-sem-033'
New-Item -ItemType Directory -Path $Root | Out-Null
python -m extension.tools.materialize_observed_evidence `
  --mapping extension\artifact_validation\fp-sem-033-observed-runs-v1.json `
  --artifact-root $Root
```

The inactive mappings reject absolute, traversing, duplicate, and overlapping
destinations; verify existing trees before reuse; and refuse to replace a
mismatching destination.

## Case boundaries and limitations

- `fp-sem-033`: `/transactions`, initial state. The captured `run_dir` keeps its
  original pre-relocation path. One normalized state and empty transitions are
  acceptable because the contract transition is null and graph context is not
  required.
- `fp-sem-065`: `/transactions`, after searching coffee and then rent. The exact
  action path is retained in state metadata. The normalized final state has an
  empty transition list under the same state-local contract boundary.
- `fp-sem-024`: `/profile`, initial state. No ARIA snapshot replacement is
  required; the language declaration is represented in DOM and accessibility
  context. Picker behavior is browser-verified rather than scorer-enforced, and
  single-word samples share the bounded language-sample cap.

The three one-case cohorts, manifests, observed-run mappings, and proposals
remain inactive and are not selected by `current-policy-validation-plan.json`.
Policy activation requires a separate reviewed and authorized checkpoint.
