# Checkout Batch 4 four-case graph-reference binding

This checkpoint binds eight independently captured Checkout clean-profile graph
references to the provisional contracts for `co-sem-102`, `co-sem-089`,
`co-sem-104`, and `co-sem-103`. It does not approve or activate any case.

## Bound evidence

Each contract keeps its original observed clean/seeded graph. The additional
destination references are separate clean-profile runs selected by the
contract's clean or seeded destination invariant:

| Case | Clean destination reference | Seeded destination reference |
| --- | --- | --- |
| `co-sem-102` | Shipping information via `support-shipping` | Returns and refunds via `support-returns` |
| `co-sem-089` | Delivery estimate via `delivery-estimate-trigger` | Shipping information dialog via `shipping-information-trigger` |
| `co-sem-104` | Desk lamp increment | Notebook set increment |
| `co-sem-103` | Payment from a valid address | Cart from Products |

The repository archive contains 112 files, 14 per reference. Its SHA-256 tree
is `324adee3993676f0f17aadc0e2e6bb91641f5690e854ad55f622020ce0267f01`.
Every per-reference tree matches the sealed external source package.
`reference-files.sha256` records all 112 repository-relative file digests.

## Production validation

The production validator was run from the repository root with:

```text
python -m extension.tools.validate_artifact_contracts --manifest extension/artifact_validation/checkout-batch4-four-graph-reference-binding-manifest.json --expected-cohort extension/artifact_validation/checkout-batch4-four-graph-reference-binding-cohort.json --artifact-root extension/artifact_validation/review-evidence/checkout-batch4-five-graph-provisional/observed-runs-v1 --graph-reference-root extension/artifact_validation/reference-archives/checkout-batch4-four-graph-reference-binding-v1 --graph-recipes extension/artifact_validation/checkout-batch4-four-graph-reference-recipes.json --graph-requirements extension/artifact_validation/graph-validation-requirements.json --output-dir extension/artifact_validation/review-evidence/checkout-batch4-four-graph-reference-binding/production-validation/reports
```

Native exit code: `0`. All four cases PASS. All eight reference provenance,
source identity, transition, DOM-invariant, and AX-invariant checks PASS. No
case or required graph check is `NOT_APPLICABLE`.

The complete stdout, stderr, execution metadata, and four per-case reports are
under `production-validation/`.

## Provenance and limitations

The sealed source package is
`D:\Thesis\checkpoint-reviews\accessgraph-checkout-batch4-eight-graph-references-00e587d-v1`.
Its package manifest/tree are
`5af22a4b32e5ed2f7e4c44da37517dcb0ed93854dce8d255c0067ed8b716e39a` and
`c75c873142332c80e97cc335203b8a647e4f2b49d7ca21fb7e1d60067d0b7aa2`.
Its payload manifest/tree are
`753e3f47daedbf98237cf5ae721f4d3c2313a82c4d40582dccde8cd154c1a203` and
`cf91b9696f31a2aaf6e81c22e12635deeb77011c7cbf3500f17f4eb94d3e1e31`.

The package's original batch summary remains historically `BLOCKED`: capture
succeeded, but the then-current production validator rejected Windows
`runner_path` spelling and preview-origin ports. The repository copies remain
byte-identical. The current reviewed validator accepts that immutable legacy
path spelling and verifies preview-origin portability, producing the result
above. This checkpoint does not rewrite capture metadata or claim a new browser
acquisition.

The contracts remain provisional, unapproved, and outside the 233-case active
policy. Candidate recovery is not LLM-confirmed semantic detection. No LLM
judgment, browser acquisition, activation, or formal approval occurred here.
Production contract PASS is a technical evidence result, not a semantic
approval decision.
