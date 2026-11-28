# Four-case inactive formal-review checkpoint

This checkpoint prepares inactive, digest-bound formal-review inputs for
`fp-sem-036`, `fp-sem-039`, `cp-sem-077`, and `cp-sem-010`. It records no
affirmative formal decision and does not change the active 125-case policy.

## Evidence binding

All retained files come byte-for-byte from external package
`accessgraph-four-case-evidence-5f8d3838-v1`, captured at commit
`5f8d38383ebe70c89159a45d14808ba3a5bc53a5` and tree
`2c10cffdfc64fdd014218962f68b7d7c6b5e70a4`. The batch tree is
`ef5bd6d2b0ba792dd4aab107d8a825331a121b8dcadcb284eb8fdaefcf2a5590`.
Each case mapping records its package identities, complete-run and retained-run
identities, frozen source digest, interaction path, and runtime destination.

Only the eight-file clean and seeded raw subsets are retained here. Each subset
contains `graph.json`, `run_metadata.json`, `transitions.json`, and five
`state_0000` artifacts. Counterfactual inputs, scorer outputs, replay scripts,
focused-test logs, and additional controls remain in the external package.

## Materialization

Use the existing safe materializer with one mapping and a new disposable root:

```powershell
$Root = 'D:\ag-review\fp-sem-036'
New-Item -ItemType Directory -Path $Root | Out-Null
python -m extension.tools.materialize_observed_evidence `
  --mapping extension\artifact_validation\fp-sem-036-observed-runs-v1.json `
  --artifact-root $Root
```

The mappings reject unsafe, duplicate, and overlapping destinations, verify
existing trees before reuse, and refuse to replace mismatching evidence.

## Case boundaries

- `fp-sem-036`: the native transfer-speed fieldset and both radios are retained.
  Bounded group evidence duplication remains; a selective relationship-cap
  regression remains deferred.
- `fp-sem-039`: metadata preserves the recipient-error interaction. Fragment
  resolution is document-wide and destination identity is retained in DOM.
- `cp-sem-077`: the retained candidate binds the birth-year control,
  `cc-exp-year`, and the complete native Date of birth fieldset.
- `cp-sem-010`: all four incorrect Total-row header associations remain one
  coordinated candidate. Screenshots and ARIA snapshots are intentionally
  byte-identical because the mutation is DOM-only.

## Shared limitations

Clean and seeded profiles share one immutable checkout but use isolated browser
contexts. Historical acquisition paths remain unchanged. Existing Course npm
audit findings remain unresolved. Long Windows paths may require a safe short
drive mapping. Candidate recovery is not LLM confirmation, and no LLM judgment
was performed.

The four contract copies remain review-pending. Their cohorts, manifests,
observed-run mappings, and proposals are inactive and are not selected by
`current-policy-validation-plan.json`.
