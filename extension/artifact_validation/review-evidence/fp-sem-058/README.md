# fp-sem-058 Review-Pending Evidence

This package preserves the clean Finance Profile capture, selected actual
seeded capture artifacts, and a mechanically derived preview for independent
review of `fp-sem-058`. It does not approve or activate the transformation.

## Contents

- `clean-references-v2/fp-sem-058-empty-status/` is a byte-for-byte copy of
  the archived clean capture.
- `seeded-observation/fp-sem-058-seeded/` contains the actual focused seeded
  graph, transition, metadata, DOM, AX, and screenshot artifacts used only
  after the clean-derived expectations were pinned.
- `derived-preview/fp-sem-058-email-status/` is a test-only mechanical preview.
- `package-manifest.json` pins the package, recipe, and evidence digests.
- The review-pending recipe is
  `extension/artifact_validation/transformed-reference-fp-sem-058-requirements-review-pending.json`.
- The case packet is
  `extension/artifact_validation/transformed-reference-fp-sem-058-evidence-review-pending.json`.

## Prerequisites

Run from the repository root with Python 3.12 and the development requirements
installed. No model-provider credentials or external services are used. The
offline checks below do not require the SPAs or Chromium to run.

## Verify the Archived Evidence

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
@'
from pathlib import Path
from extension.tools.transformed_references import tree_sha256
root = Path("extension/artifact_validation/review-evidence/fp-sem-058")
for relative in (
    "clean-references-v2/fp-sem-058-empty-status",
    "seeded-observation/fp-sem-058-seeded",
    "derived-preview/fp-sem-058-email-status",
):
    print(relative, tree_sha256(root / relative))
'@ | python -
```

Expected tree hashes:

- Clean: `20488ffb48207f0115c9515d3701e5e886b53361f6e9c25dd2a802921ca5e24b`
- Seeded observation: `502cdb534e15186bb5b96f14e0c9c8c7f0ec4f32f5858dd907e816020541a034`
- Derived preview: `3c518fbe9d5de59a1c2308412b3ff699583b982d08ef60111da9d7fda54eacb2`

The clean `reference_capture.json` must declare `finance-portal-clean` and
`seeded_mutations_activated=false`.

## Recompute the Proposed Digests

This command reads the review-pending recipe directly. It does not load or
authorize it for production.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
python -c "import json,hashlib; from pathlib import Path; from extension.tools.transformed_references import compute_expected_digests,recipe_sha256; p=Path('extension/artifact_validation'); d=json.loads((p/'transformed-reference-fp-sem-058-requirements-review-pending.json').read_text(encoding='utf-8')); a=d['authorizations'][0]; r=p/'review-evidence/fp-sem-058/clean-references-v2'; print('recipe',recipe_sha256(a)); print('expected',compute_expected_digests(a,r)); raw=json.loads((p/'review-evidence/fp-sem-058/derived-preview/fp-sem-058-email-status/states/state_0001/aria_snapshot.json').read_text(encoding='utf-8'))['raw']; print('raw AX',hashlib.sha256(raw.encode()).hexdigest())"
```

Expected values:

- Recipe: `551934d058ec061f5c1762c0ae63463454fa5b3e9c6b10cca1fed95ec5c4180a`
- DOM: `aaac440ae71c3d66f648b27cbe4bc8ebab72121693b931d1c04be7f50d79d16d`
- Raw AX text: `ca71a05b76cfd303ff905b5fad60f5b7e147282240fa4be31a7973f578de599c`
- Canonical AX artifact: `9d807aec3b5f0489af42146dbfbfc105300554f3fe610953281432289aeb1fa8`
- Reference: `901e539b5b4db21e83e4b0a2e57a397ae64f96cf8831453512c9875998b582bf`

## Rebuild a Disposable Preview

The production loader must reject the source requirements because their status
is `review-pending` and there is no approval record. For mechanical review,
this command creates a temporary `test-only` envelope around the exact pinned
authorization and writes a fresh preview. The envelope grants no production
authorization.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
@'
import json
import tempfile
from pathlib import Path
from extension.tools.transformed_references import (
    build_transformed_reference,
    load_transformation_authorizations,
)

base = Path("extension/artifact_validation")
document = json.loads(
    (base / "transformed-reference-fp-sem-058-requirements-review-pending.json")
    .read_text(encoding="utf-8")
)
document["review_status"] = "test-only"
document["review_marker"] = "DISPOSABLE_FP_SEM_058_MECHANICAL_PREVIEW"
with tempfile.TemporaryDirectory(prefix="fp-sem-058-preview-") as directory:
    wrapper = Path(directory) / "requirements-test-only.json"
    wrapper.write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    authorizations = load_transformation_authorizations(
        wrapper, allow_test_only=True
    )
    print(build_transformed_reference(
        authorizations,
        "proposal-fp-sem-058-email-status",
        base / "review-evidence/fp-sem-058/clean-references-v2",
        Path(".validation-artifacts/fp-sem-058-review-reproduced"),
    ))
'@ | python -
```

Use a fresh output root for every run.

## Compare Derived and Seeded Evidence

The complete AX JSON objects are equal. Browser outerHTML and transformed DOM
bytes are not directly equal because the transformer omits the doctype and
normalizes attribute order. Parse both complete documents and compare every
element, sorted attribute pair, and non-whitespace text node; the resulting
semantic trees and their recorded SHA-256 digests must be equal. No unrelated
semantic DOM or AX difference is accepted.

The seeded graph must contain exactly one transition from `profile` to
`profile-destination`, triggered by `send-code-sms`, on `/profile` and
`FP-S007`.

## Approval Boundary

There is intentionally no approval record. A mechanical preview `PASS` is not
independent authorization. Production policy must continue to report
`fp-sem-058` as `INSUFFICIENT_EVIDENCE` until a separate reviewer approves the
exact requirements digest and a later human authorization is recorded.
