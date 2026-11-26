# fp-sem-044 versioned observed evidence

`observed-runs-v2` preserves the authenticated clean and seeded runs used by
the independently reviewed correction of the amount-field autocomplete
contract. Their complete tree SHA-256 identities are:

- clean: `cd83fffb04dd4d0e3fc1b342ec09fba135a9e4e80b924b42bc08d24ed01f36ac`
- seeded: `33b05c782b9ed28c267d41f87c8b890df1ac1a4588b617296c9d494448c30d01`

The committed `fp-sem-044-contract-revision-activation-results.json` record
authenticates these trees and the corrected contract. The reported repository
baseline included uncommitted development work, so current file hashes are not
represented as proof of a historically clean source commit. Review inputs and
that limitation remain preserved in this directory.

`versioned-observed-runs-v2.json` maps the source-controlled trees to
`versioned-observed-runs/v2/fp-sem-044/{clean,seeded}` under an explicitly
configured disposable artifact root. Materialize all mapped evidence with:

```powershell
python -m extension.tools.materialize_observed_evidence `
  --artifact-root <disposable-artifact-root>
```

`pilot-manifest-v2.json` selects these versioned paths only for prospective
verification. It is not registered by active policy, does not replace the
historical pilot manifest, and does not itself record a new activation.
