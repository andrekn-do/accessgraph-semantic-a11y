# Three-Case Archived Clean Evidence

This untracked review package preserves the exact historical clean-reference
trees pinned by the pending transformed-reference proposals for `cp-sem-014`,
`cp-sem-067`, and `fp-sem-059`. It does not approve or activate any
transformation.

## Layout

- `package-manifest.json` records provenance, hashes, sizes, and fresh-run
  comparison results.
- `clean-references-v2/` contains byte-for-byte copies of the three archived
  source trees.
- The authoritative capture recipes remain in
  `extension/artifact_validation/transformed-reference-proposals-four-cases-clean-recipes.json`.
- The sign-off packet remains in
  `extension/artifact_validation/transformed-reference-three-case-authorization-review.json`.

## Verify Archive Integrity

Run from the repository root:

```powershell
$env:PYTHONPATH = "."
@'
from pathlib import Path
from extension.tools.transformed_references import tree_sha256
root = Path("extension/artifact_validation/review-evidence/transformed-reference-three-case/clean-references-v2")
for name in (
    "cp-sem-014-highest-rated",
    "cp-sem-067-all-collapsed",
    "fp-sem-059-groceries-applied",
):
    print(name, tree_sha256(root / name))
print("package clean root", tree_sha256(root))
'@ | python -
```

Expected case-tree hashes:

- `cp-sem-014-highest-rated`: `f83628fc58c7992b62da06dcd293d1089dbad081a4d17fa7e877f624b8655a6f`
- `cp-sem-067-all-collapsed`: `63a23de42a271e19e5644d9730351d58e4a831d6cc60afb655fc69e706489c03`
- `fp-sem-059-groceries-applied`: `7449b196c516ed295761f08a8acf3cb8dfa25b027bdc35c4f5effcca2f962ea1`
- Combined `clean-references-v2` root: `96e63026076a584ad4cabcd437c30d197227e9924e0e2b4394eb33c0bc6a7435`

## Reproduce Semantic Evidence

Install the locked application dependencies and the Python development
requirements documented by the sign-off packet, then run:

```powershell
python -m extension.tools.capture_graph_references --recipes extension/artifact_validation/transformed-reference-proposals-four-cases-clean-recipes.json --output-root .validation-artifacts/transformed-proposals/clean-references-v2-reproduced --reference-id proposal-cp-sem-014-highest-rated --reference-id proposal-cp-sem-067-all-collapsed --reference-id proposal-fp-sem-059-groceries-applied
```

For each case, compare `reference_capture.json` and both states' `dom.html` and
`aria_snapshot.json` files with the packaged tree. All five files must be
byte-identical. Whole-tree hashes are expected to differ because loopback
ports, run metadata, accessibility-context artifacts, and screenshots contain
run-specific values.

## Verify Proposed Transformations

The following command recomputes the recipe and derived evidence digests from
the packaged archive without granting authorization:

```powershell
python -c "import json; from pathlib import Path; from extension.tools.transformed_references import compute_expected_digests,recipe_sha256; p=Path('extension/artifact_validation'); req=json.loads((p/'transformed-reference-three-case-requirements.json').read_text(encoding='utf-8')); root=p/'review-evidence/transformed-reference-three-case/clean-references-v2'; [(print(a['case_id'], recipe_sha256(a), compute_expected_digests(a, root))) for a in req['authorizations']]"
```

The production builder must continue to reject the packaged approval while its
status is `pending-independent-review`. Materialization commands are documented
in the sign-off packet and are conditional on a later, separately recorded
independent authorization.
