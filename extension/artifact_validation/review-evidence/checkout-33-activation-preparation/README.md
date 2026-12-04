# Checkout 33-case activation preparation

This checkpoint prepares selection of exactly 33 already approved Checkout
cases. It changes policy membership from 253 cases across 141 manifests to 286
cases across 174 manifests. The first 141 manifest entries and all 253 existing
case configurations remain unchanged; the 33 one-case reviewed-proposal
manifests are appended in the order validated by the sealed prospective plan.

The tracked policy is byte-identical to the independently reviewed prospective
policy in
`D:\Thesis\checkpoint-reviews\accessgraph-checkout-33-prospective-286-dc6217c`.
That run reported 284 PASS, zero FAIL, and two `INSUFFICIENT_EVIDENCE` outcomes
(`fp-sem-029` and `fp-sem-063`). It executed 285 cases and retained the authorized
`fp-sem-029` preclassification as the 286th report. These are prospective
results. A separate production post-activation run and tracked result record are
required after an independently reviewed activation commit.

Selection does not alter any of the 107 authoritative Checkout reviews,
contracts, evidence mappings, reference recipes, or graph requirements.
`co-sem-092` remains unapproved and excluded. The reciprocal two-candidate
bindings for `co-sem-097` and `co-sem-112`, the coordinated English/Spanish
state contradiction for `co-sem-129`, and the supervisor-transcript limitation
for MODERATE-confidence `co-sem-139` remain part of their immutable approvals.

The authoritative Checkout approval inventory is reproducible from the raw
review files. Include top-level `extension/artifact_validation` JSON records
whose schema is `artifact-contract-review-v1`, which review exactly one
`co-sem-*` case, and whose verdicts are `PASS` and
`PASS_WITH_DOCUMENTED_LIMITATIONS`. Sort filenames by case-sensitive ordinal
order. For each file, emit
`filename<TAB>lowercase_raw_file_sha256<LF>` using UTF-8 without a BOM and LF
line endings, including exactly one final LF. SHA-256 of the complete 107-line
inventory is
`5aabe9e9ecd58218f620e284dc99348f56ac57a99d23a3f3643507a335e99456`.
The previously recorded `b9733d6c...df5d` value could not be reproduced from
the retained preparation code, sealed approval inventory, or established
repository convention and is retained in the index only as a superseded audit
note. No authoritative review file changed.

The historical 253-case result and the earlier 233-, 206-, 179-, 146-, 129-,
125-, and 122-case milestones remain frozen. The current moving status files
describe a prepared 286-case selection using the prospective result basis; they
do not claim post-activation validation.

Focused verification:

```powershell
python -m pytest -q `
  extension/tests/test_checkout_33_activation_preparation.py `
  extension/tests/test_checkout_batch4_20_activation.py `
  extension/tests/test_checkout_current_policy_compatibility.py
```

The completed affected offline run reported 1,256 passed and two explicitly
deselected inherited missing-copy checks. Those checks require untracked
historical `.validation-artifacts` copies of `cp-sem-066.json` and
`fp-sem-058.json`; their absence predates and is unrelated to this activation
diff. The two initialized-reference moving-policy assertions passed separately,
for 1,258 unique passing checks and zero executed failures across the recorded
runs. A final naming-only graph-v2 delta rerun also passed 20 tests already
included in the affected suite.

After independent review identified three bounded verification defects, the
historical Batch 3 README binding, approval-inventory digest, and baseline-case
configuration mutation probe were corrected without changing the policy or any
approval. The two directly affected modules pass 169 tests. The bounded
activation, Batch 3 history, Batch 4 history, and current-policy compatibility
subset passes 231 tests. Three disposable Batch 3 README mutations and one
disposable baseline case-configuration mutation are rejected for their intended
invariants; changing one approval digest also changes the canonical inventory
digest while retaining 107 unique case owners.

The sealed package records two stopped helper-only preflight attempts, but does
not retain their exact failed commands or raw stdout/stderr. Both stopped before
materialization. This historical auditability limitation is disclosed and must
not be reconstructed or represented as retained evidence. Reproduction also
depends on the separately retained external corpus and historical absolute
Windows paths.

Independent review of the complete worktree diff is required before a
separately authorized commit. No approval is created by this checkpoint, and no
case is active in committed HEAD until that commit occurs.
