# Artifact-isolation validation

This package validates that a seeded benchmark changes only the DOM,
accessibility evidence, and graph destinations approved by a reviewed contract.
It is independent of candidate recovery and semantic-violation scoring.

Generated captures and reports stay under the ignored `.validation-artifacts/`
directory. The validator, schemas, reviewed contracts, manifests, approvals,
recipes, inventory, and digest-pinned permanent reference archives belong here.

## Current release status

All 286 active Course, Finance, Task Manager, Booking Scheduler, and Checkout
cases are selected through 174 manifests in
`current-policy-validation-plan.json`. Independently reviewed post-activation
production validation of commit
`54fe5f594a000b2bfa9af17e54efe9eb16ce2f2f` produced 284 PASS, zero FAIL, and
two `INSUFFICIENT_EVIDENCE` outcomes: `fp-sem-029` and `fp-sem-063`. All 33
newly activated Checkout cases passed and every prior classification remained
unchanged. The CLI executed 285 cases and emitted 286 reports because
`fp-sem-029` retains its source-controlled preclassification. The completed
result is recorded in `checkout-33-artifact-policy-activation-results.json`
(SHA-256
`e8e8cbdc6c518952ee863be6ad8eb405625ce8e664a9427fb9da760857dd0a61`).
The 253-case result remains an immutable historical
checkpoint, as do the 233-case, 206-case, 179-case, 146-case, 129-case, 125-case,
and 122-case records. Fourteen benchmark cases remain outside the active policy,
and unapproved `co-sem-092` remains excluded. Artifact isolation is separate
from deterministic candidate recovery and semantic judgment; none of these
results claims LLM-confirmed semantic-violation detection.

### Historical Checkout Batch 3 milestone

The immutable 233-case Checkout Batch 3 production milestone remains bound by
`checkout-batch3-27-artifact-policy-activation-results.json`.

- Execution: 232 executed cases plus the authorized `fp-sem-029` preclassification.
- Added outcomes: All 27 newly selected Checkout Batch 3 cases passed.
- Results SHA-256: `292751842ab31c133fe3919c3469bd90e658ed218a8a175acc307448c9ccb770`.

Four cases use reviewed and human-authorized transformed clean references:
`cp-sem-014`, `cp-sem-067`, `fp-sem-058`, and `fp-sem-059`. Two cases use
reviewed and human-authorized initialized clean destination references:
`cp-sem-066` and `fp-sem-061`. All six pass the current production policy.
Initialized references prove destination-state equivalence only; they do not
claim that a mutation-free workflow naturally performs the seeded transition.

`fp-sem-044` uses the independently reviewed corrected contract in
`contracts/pilot-revision-reviewed/fp-sem-044.json`. The original
`contracts/pilot-reviewed/fp-sem-044.json` and historical pilot result remain
unchanged; `fp-sem-044-contract-revision.json` preserves both review stages and
their digests.

## Commands

Validate one reviewed contract:

```powershell
python -m extension.tools.artifact_isolation `
  --clean-run .validation-artifacts\pytest\<case>\clean `
  --seeded-run .validation-artifacts\pytest\<case>\seeded `
  --contract extension\artifact_validation\contracts\approved\cp-sem-018.json
```

Validate a reviewed manifest without machine-specific absolute paths:

```powershell
python -m extension.tools.validate_artifact_contracts `
  --manifest extension\artifact_validation\approved-manifest.json `
  --expected-cohort extension\artifact_validation\cohorts\approved.json `
  --artifact-root .validation-artifacts
```

The reviewed scaling pilot uses the same entry point with
`pilot-manifest.json`, `cohorts\pilot-reviewed.json`, and the packaged graph
recipes. Its disposable per-case reports belong under
`.validation-artifacts`, for example `--output-dir
.validation-artifacts\pilot-reports`.

The expected cohort is deliberately supplied separately from the run manifest.
For generic tracker-driven extension validation, use the authoritative tracker
directly; the runner selects all 179 implemented rows for its supported Booking,
Course, Finance, and Task Manager applications and rejects unsupported
applications or contradictory case-ID prefixes. This scope is separate from
the active current-policy cohort:

```powershell
python -m extension.tools.validate_artifact_contracts `
  --manifest .validation-artifacts\full-manifest.json `
  --expected-cohort extension\benchmarks\case-tracker-extension.csv `
  --artifact-root .validation-artifacts
```

Inventory uncontracted implemented cases:

```powershell
python -m extension.tools.artifact_contracts inventory `
  --json extension\artifact_validation\remaining-case-inventory.json
```

Draft a direct state-local contract from authoritative metadata and a clean
capture only:

```powershell
python -m extension.tools.artifact_contracts draft `
  --application course-portal --case-id cp-sem-019 `
  --clean-run .validation-artifacts\pytest\test_cp_sem_019_clean_and_seed0\clean `
  --json .validation-artifacts\drafts\cp-sem-019.json
```

Drafts are never approvals. Review DOM paths and values, author any required AX
replacement, and inspect graph transitions independently before moving a
contract into `contracts/approved`, `contracts/pilot-reviewed`, or a reviewed
batch directory such as `contracts/batch-a-reviewed`,
`contracts/batch-b-reviewed`, or `contracts/batch-c-group-1-reviewed`.
Reviewed Group 4 contracts use `contracts/batch-c-group-4-reviewed`; evidence-
limited Group 4 contracts remain in `contracts/batch-c-group-4-review-pending`.
The reviewed Group 5 contract uses `contracts/batch-c-group-5-reviewed`; its
four evidence-limited peers remain in `contracts/batch-c-group-5-review-pending`.

## Remaining inventory

`remaining-case-inventory.json` contains zero uncontracted cases. Six contracts
remain physically in review-pending directories as preserved review history;
five now execute through separately authorized exceptional-reference evidence.
Only `fp-sem-063` remains insufficient among those six. `fp-sem-029`, whose
reviewed contract is in Group 1, is the other current-policy insufficiency.
Historical snapshots preserve the earlier inventories after Batch A, Batch B,
and each Batch C group. The original 111-case classification remains covered by
the package inventory tests and generated inventory metadata.

The initial reviewed pilot contains 15 cases (8 Course, 7 Finance), including
two graph cases and two compound two-subject mutations. `pilot-results.json`
records the independent validator outcome. Pilot review does not remove cases
from the 111-case inventory until those contracts receive final approval.

Batch A promoted 34 independently reviewed generic contracts without changing
their clean-first contract bytes. `batch-a-review.json` records the review
verdict and contract digests, while `batch-a-draft-provenance.json` preserves
the original authoring and revision history. Across the approved, pilot, and
Batch A cohorts, 59 unique contracts are complete. The exact 62-case remainder
is recorded in `remaining-after-batch-a.json`: 39 complex state-local cases and
23 graph-dependent cases.

Batch B promoted the remaining 39 state-local contracts after independent
review without changing their contract bytes. `batch-b-review.json` records
the PASS verdict and reviewed digests, while `batch-b-draft-provenance.json`
preserves all clean-first copies and the 30-revision chain. Across the approved,
pilot, Batch A, and Batch B cohorts, 98 unique contracts are complete. The exact
23-case graph-dependent remainder is recorded in
`remaining-after-batch-b.json`.

Batch C Group 1 promoted four independently reviewed graph-dependent contracts
without changing their bytes. `batch-c-group-1-review.json` records the PASS
verdict and reviewed digests, while `batch-c-group-1-draft-provenance.json`
preserves the clean-first authoring record and planning-exposure disclosure.
Across the cohorts through Group 3, 111 unique contracts were reviewed. The
exact ten-case graph-dependent remainder before Group 4 authoring is recorded
in `remaining-after-batch-c-group-3.json`. Group 2 was reviewed under the corrected
destination-isolation policy; two graph contracts retain their historical approvals but still require an
independently reproducible exact destination under the current policy. The
machine-readable current-policy summary is
`reviewed-current-policy-status.json`. After partial Group 4 promotion the
reviewed inventory contains 114 contracts: 112 PASS, zero FAIL, and two
`INSUFFICIENT_EVIDENCE` (`cp-sem-014` and `fp-sem-029`).

Batch C Group 3 promotes four independently reviewed Finance navigation contracts
in `contracts/batch-c-group-3-reviewed`. `batch-c-group-3-review.json` records the
PASS verdict and reviewed digests. Eight independently captured clean references
establish exact destination isolation for all four cases. The clean
`fp-sem-057` reference fulfills its source-controlled partner fixture locally
at the exact declared HTTPS origin; provenance records the fixture digest and
the validator enforces full absolute URL identity. The exact ten-case remainder
before Group 4 authoring is recorded in `remaining-after-batch-c-group-3.json`.

Batch C Group 4 retains an authoritative five-case inventory and historical
results in `batch-c-group-4-results.json`. Three independently approved ICR
contracts (`cp-sem-068`, `cp-sem-071`, and `cp-sem-072`) are in
`contracts/batch-c-group-4-reviewed`; six clean references establish exact
destination isolation. Two PTI contracts (`cp-sem-066` and `cp-sem-067`) remain
in `contracts/batch-c-group-4-review-pending` with `INSUFFICIENT_EVIDENCE`
because their effect-specific success states cannot be reproduced through a
clean workflow. `batch-c-group-4-review.json` records the partial promotion and
the original `PASS_WITH_EXCEPTIONS` verdict. The complete active 286-case
current-policy reconciliation is in `implemented-current-policy-status.json`.

Batch C Group 5 retains its authoritative five-case inventory and historical
results in `batch-c-group-5-results.json`. The independently approved
`fp-sem-062` contract is in `contracts/batch-c-group-5-reviewed`; exact
clean-profile Rename and Close dialog references establish complete destination
isolation. Four contracts remain physically in
`contracts/batch-c-group-5-review-pending`; `fp-sem-061` now passes using its
separately human-approved initialized clean reference, while `fp-sem-063`
remains insufficient. `batch-c-group-5-review.json` preserves the historical
partial-promotion result. All 286 active cases remain contracted: 280
in reviewed directories and six in review-pending directories retained for
provenance. Verified prospective and post-activation validation each produce
284 PASS, zero FAIL, and two insufficient results. Four graph contracts use
transformed-reference
evidence; `cp-sem-066` and `fp-sem-061` use initialized-reference evidence,
and `tm-sem-015` and `bs-sem-125` use their approved paired-transition graph-v2
contracts. The 33 added Checkout contracts are already authoritative PASS
records; selection does not alter those reviews or their semantic limitations.

## Complete current-policy validation

`current-policy-validation-plan.json` declares the 174 active cohort manifests
and the digest-pinned natural reference catalog. The command below derives the
exact 286-case cohort from those manifests, verifies every selected case is
implemented in the authoritative tracker, rejects duplicate or historical
active contracts, copies every required reference into a fresh bundle, merges
its reviewed recipes, and executes the frozen validator once:

```powershell
$Repository = 'D:\Thesis\accessgraph-semantic-a11y'
$Output = 'D:\ag-policy\current-policy-286-<activation-date>-01'
Set-Location -LiteralPath $Repository
$env:PYTHONPATH = $Repository
python -m extension.tools.current_policy_validation `
  --plan extension\artifact_validation\current-policy-validation-plan.json `
  --artifact-root .validation-artifacts `
  --output-root $Output
if ($LASTEXITCODE -ne 0) { throw "Current-policy validation failed." }
```

The output directory must not already exist. It contains the generated exact
manifest, copied references, merged recipes, one report per case, and
`results.json`. The CLI derives the expected cohort from the selected plan and
returns success only when every selected case has exactly one recognized result
and no case fails. The independently reviewed prospective 286-case run is
retained outside the repository in
`accessgraph-checkout-33-prospective-286-dc6217c`; its package manifest is
`8f931863e01cad2322e5ef23f80f710e05bfde712f34a4417d4e3213fc9b7a5a`,
package tree is `4b4132dd764f6cd9b5879408f96e049158e5aceec2e316630d37f9de5ccc2ee5`,
and results SHA-256 is
`ced1ee00da6ff6fde69f6ccc771e94e3b3ebd1f1d6482ab16e6ff38e87ef9b24`.
It reports 284 PASS, zero FAIL, and two insufficient outcomes. All 33 new
Checkout cases pass and all 253 predecessor classifications are unchanged. The
independently reviewed post-activation package is retained in
`accessgraph-checkout-33-postactivation-286-54fe5f5`; its package manifest is
`014482e2731b0b506c252a5d3d8636937bd874b59cb67ed79882cc3b17e144c9`,
package tree is `da5198108e407a6a5cf3866920dc5b4673860b2170c86dd3ce2baee1198595ea`,
and results SHA-256 is
`9fdedda5659764ad40fd6caac958e0f06fa82a1a62c5566dfbcbb7031ced3999`.
Its normalized result identity is
`fd97ab4e5481ef7343435780b2fefc40fc9255e2b6a6af94ffca158d51fe3cb9`.
All 286 classifications and normalized results agree with the prospective run;
the 520 raw differences are output-root path substitutions, so the raw result
files are not byte-identical. The prospective
package records two helper-only preflight stops without their exact failed
commands or raw output; both stopped before materialization and remain a
non-blocking historical auditability limitation rather than reconstructed
evidence.

The historical 253-case post-activation run is retained in
`accessgraph-checkout-batch4-20-253-post-activation-v1`; its package manifest is
`a481c6f9733602bc3a11136474fc7e8ca44035cd9d4fce6de1827ed18b8b0bbe`,
package tree is `cac4e84517cb1f3434417beedce04df92c958eedb92dffd3f8eab3960b88aab8`,
and results SHA-256 is
`f46e201fd9a1fd84be8c72a98d47f90a98dd1467ad9c78def6ae3e1580baa136`.
The historical 253-case prospective and post-activation runs both report 251
PASS, zero FAIL, and two insufficient outcomes. Their classifications and
normalized reports are identical; 252 raw reports differ only in run-specific
corpus and output paths. The post-activation CLI executed 252 cases plus the
authorized `fp-sem-029` preclassification.
All 20 approved Checkout Batch 4 additions passed. Its initial exit-2
attempt was rejected before validation because the output directory already
existed; the successful second attempt changed only the output path. The
recorded LF/CRLF correction changed inventory serialization only, not corpus
content. The completed 286-case post-activation run is bound by
`checkout-33-artifact-policy-activation-results.json`. Re-running the command
creates a separate result and does not rewrite the 286-case prospective or
post-activation package, either 253-case package, or any historical result
record. External packages are
not bundled with the repository: complete payload verification requires the
retained archives, and their absolute Windows paths are audit provenance rather
than portable dependencies.
Every implemented case must produce an explicit
`PASS`, `FAIL`, or `INSUFFICIENT_EVIDENCE` result. The active selection uses the
independently reviewed metadata-only
`contracts/transformed-reference-reviewed/cp-sem-014.json` revision. The
original `contracts/pilot-reviewed/cp-sem-014.json` remains unchanged as
historical evidence and is not active.

On hosts that prohibit PowerShell scripts, the external package verifier can
be run with a process-scoped invocation:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File <package>\verify-package.ps1 -PackageRoot <package>
```

This workaround affects only package verification, not the production
validation command or its recorded output. The result record retains the
remaining historical source-pin gaps, Course npm findings, external README
placeholders, and Windows long-path verifier limitation.

## Permanent reference archives

Six natural-reference bundles required by the active policy are versioned under
`reference-archives/` instead of the disposable validation directory. They
contain 588 evidence files totaling 30,361,671 bytes.
`reference-archives/inventory.json` records every relative path, size, source
bundle, policy association, and SHA-256; that inventory file has SHA-256
`6808ee3a6e841c0169bc1493beda918daaceed3261f248a5b1dd4d4dc625a703`.

`current-policy-validation-plan.json` resolves these archives through
repository-relative paths. Full-tree hashes cover relative paths and exact file
bytes. Embedded historical `run_dir` values, timestamps, ports, browser
metadata, and URLs are deliberately preserved because rewriting them would
invalidate reviewed evidence. Validation does not use an embedded absolute
`run_dir` to locate an archive.

Fresh acquisitions may differ in environmental metadata and therefore are not
expected to reproduce the whole archived-tree digest. They independently test
semantic reproducibility; the packaged archives preserve the exact evidence
that was reviewed and authorized. Missing, substituted, or byte-modified
packaged references are rejected before contract execution.

## Graph policy

A source-controlled requirements inventory in
`graph-validation-requirements.json` independently classifies all 27
implemented extension graph cases. The validator cross-checks that inventory
against the tracker's implemented `graph-context: required` rows and the
remaining-case inventory before reading a batch contract. Fourteen cases use
paired recorded transition invariants, ten require independent clean
references, and three remain `review_required`. No implemented case is
uncontracted. A review-required case
cannot pass until its strategy is explicitly approved in that external file.
Contracts and batch manifests cannot remove or downgrade these requirements.

A graph-dependent contract must identify source and observed destination
states, the triggering element, routes and canonical state IDs, and whether the
destinations are equivalent. Different destinations require independent
clean-reference DOM facts and exact AX fragments for each destination. Do not
derive destination invariants from seeded output. Missing transitions,
ambiguous destinations, or missing clean-reference evidence are insufficient.
Cases whose external strategy is `independent_clean_reference` require the
matching contract declaration and one exact manifest recipe. Omitting the
contract declaration, recipe, transition, or destination invariants is an
integrity error before any contract executes. The contract and manifest cannot
opt out of reviewed graph evidence.

The two pilot references are reproducible from
`graph-reference-recipes.json`. This command uses only the declared clean
profiles and writes generated evidence under a configurable disposable root:

```powershell
python -m extension.tools.capture_graph_references `
  --output-root .validation-artifacts\clean-references-reproduced `
  --reference-id course-highest-rated `
  --reference-id finance-page-2
```

Revalidate the pilot against those fresh references:

```powershell
python -m extension.tools.validate_artifact_contracts `
  --manifest extension\artifact_validation\pilot-manifest.json `
  --expected-cohort extension\artifact_validation\cohorts\pilot-reviewed.json `
  --artifact-root .validation-artifacts `
  --graph-reference-root .validation-artifacts\clean-references-reproduced
```

Recipe loading rejects seeded profiles, unsafe output paths, unknown targets,
and mismatched contract identity. Validation requires the generated provenance
record and cross-checks its recipe, case, app, clean profile, source,
destination, trigger, and mutation flag against the captured graph and state
metadata. Acquisition fails on unexpected source or destination routes,
canonical states, H1s, triggers, scoped DOM facts, or approved AX invariants.
Existing output directories are never overwritten.

Recipe setup actions use a bounded Playwright vocabulary: `click`, `fill`,
`select_option`, and `check`. Every selector must resolve uniquely; value and
checked-state actions verify their result, and any action may declare a scoped
post-action `expect` check. Unknown actions and arbitrary script evaluation are
rejected.

The two unresolved cases retain their exact source and transition evidence but
lack independently reproducible complete destination evidence. `fp-sem-029`
needs an independent product specification or mutation-free clean state for
the cancelled-card and replacement-order result. `fp-sem-063` needs the same
kind of evidence for the Marketing-enabled result. Neither gap is merely a
missing transformation approval. Source-only isolation and partial destination
invariants are never complete graph validation; any future exception strategy
requires a separate design review.

## Transformed clean references

The package includes infrastructure for a separately reviewed
`transformed_clean_reference` strategy. It is active for `cp-sem-014`,
`cp-sem-067`, `fp-sem-058`, and `fp-sem-059`. Authoritative graph requirements
pin the exact approval record and recipe set, while the current-policy workflow
materializes the four derived references from source-controlled archived clean
evidence. All four execute with those references. `cp-sem-014` uses the
independently reviewed metadata-only contract revision; the original reviewed
contract is preserved as historical evidence. The historical three-case
activation was 116 PASS / 5 `INSUFFICIENT_EVIDENCE`; activating `fp-sem-058`
produces 117 PASS / 4 `INSUFFICIENT_EVIDENCE`.

The active machine authorization is
`transformed-reference-four-case-approval.json`, with exact recipes in
`transformed-reference-four-case-requirements.json`. The user's explicit
November 13, 2026 `fp-sem-058` decision is recorded separately in
`transformed-reference-fp-sem-058-human-approval.json`; it makes no claim of a
cryptographic signature, authenticated reviewer identity, precise approval
time, or conversation identifier. The independently reviewed evidence packet
and review-pending requirements remain unchanged.

The earlier three decisions and their machine authorization remain preserved
byte-for-byte in `transformed-reference-three-case-human-approval.json` and
`transformed-reference-three-case-approval.json`. The preceding pending
approval bytes remain preserved as
`transformed-reference-three-case-approval-pending.json`, and the earlier
technical sign-off packet remains unchanged at
`transformed-reference-three-case-authorization-review.json`. In particular,
`cp-sem-014` uses
`contracts/transformed-reference-reviewed/cp-sem-014.json`. The original
`contracts/pilot-reviewed/cp-sem-014.json` remains byte-for-byte preserved as
historical evidence, and the revision record preserves both review stages.

The historical three-case aggregate remains recorded in
`transformed-reference-three-case-activation-results.json`. The fresh
`fp-sem-058` production activation is recorded in
`transformed-reference-fp-sem-058-activation-results.json`, including the
117 PASS / 4 insufficient aggregate and all four active transformed-reference
results.

## Versioned observed runs

The source-controlled `observed-runs-v2` trees for `cp-sem-066`, `fp-sem-061`,
and `fp-sem-044` preserve six independently reviewed clean and seeded runs.
`versioned-observed-runs-v2.json` pins every source path, disposable
artifact-root destination, file count, byte count, and complete tree digest.
The first four runs bind the reviewed frozen-source capture package; the
`fp-sem-044` pair binds its committed corrected-contract activation record.

Materialize these runs only into a new disposable artifact root:

```powershell
New-Item -ItemType Directory .validation-artifacts\prospective-v2 | Out-Null
python -m extension.tools.materialize_observed_evidence `
  --artifact-root .validation-artifacts\prospective-v2
```

The materializer verifies source and destination identities, rejects absolute
or escaping paths and reparse-point traversal, never replaces mismatching
evidence, and treats an identical destination as an idempotent success. The
active `pilot-manifest-v2.json`, `batch-c-group-4-manifest-v2.json`, and
`batch-c-group-5-manifest-v2.json` select those disposable paths through
`current-policy-validation-plan.json`. Historical manifests and observed runs
remain unchanged and available for rollback.

These trees support the active v2 policy selection without altering reference
identity for the active 286-case cohort. Their selection is distinct from the
completed post-activation result. The mapping records the capture-package limitations, including the
unarchived inline capture driver, reconstructed pytest command, junctioned
dependencies, incomplete historical environment, and the dirty historical
baseline associated with the authenticated `fp-sem-044` run.

## Initialized clean reference

The frozen-source v2 policy selects the exact clean-profile references
under `review-evidence/fp-sem-061/clean-references-v2` and
`review-evidence/cp-sem-066/clean-references-v2`. Their scoped technical
approvals and case-specific human authorizations are committed and digest-pinned
by `current-policy-validation-plan.json` and
`graph-validation-requirements.json`. The Finance initializer retains the
Accounts-to-Statements navigation as its actual trace, and the Course
initializer retains the Catalogue-to-Enroll navigation as its actual trace.
Both are used only for destination-state comparison; neither substitutes for
the observed seeded transition.

The v1 roots, recipes, approvals, and activation records remain immutable
historical evidence. Actual post-activation validation against the committed
feature-branch v2 policy completed with 119 PASS, zero FAIL, and two
INSUFFICIENT_EVIDENCE outcomes across the accepted 121-case cohort. The
insufficient-evidence cases remain `fp-sem-029` and `fp-sem-063`.

The activation-result records
`cp-sem-066-frozen-source-reference-activation-results-v2.json` and
`fp-sem-061-frozen-source-reference-activation-results-v2.json`
document the actual post-activation validation and bind the exact activation
commit and tree, v2 authorizations, technical approvals, recipes, reference
and observed-run trees, case reports, full result map, and external
validation-package identities. They are part of the activation-results
checkpoint, which records validation complete with documented limitations.

This result does not resolve missing historical Batch C Group 4/5 copies,
historical v1 source-pin mismatches, incomplete acquisition-time byte
authentication, observed-run environment and provenance limitations, or
incomplete sibling-profile coverage. It does not claim that every implemented
benchmark case or historical artifact has been validated.

The packet also records the exact clean-reference recipe, source root,
subdirectories, locked dependency setup, clean capture command, provenance
check, digest-recomputation command, and conditional post-signoff
materialization commands. The clean capture command is independently runnable
from a fresh validation worktree and verifies that each recipe uses a clean
profile with `seeded_mutations_activated: false`.

The self-contained independent-review package is under
`review-evidence/transformed-reference-three-case/`. Its
`clean-references-v2/` directory contains byte-for-byte copies of only the
three pinned historical source trees, with combined tree SHA-256
`96e63026076a584ad4cabcd437c30d197227e9924e0e2b4394eb33c0bc6a7435`.
`package-manifest.json` records case hashes, sizes, provenance, fresh-run
comparisons, and the sensitive-data review. Packaging does not approve or
activate any transformation.

Whole-tree source digests authenticate the packaged historical captures but
are not reproducible-build digests. Fresh captures preserve the deterministic
DOM, AX, and capture-provenance files while run-specific ports, metadata,
accessibility-context files, and screenshots change. The exact historical
trees therefore establish archive integrity, while a fresh browser run
separately establishes semantic reproducibility. The production builder still
rejects the preserved historical pending approval; it accepts the finalized
approval record and rechecks every pinned digest. The sign-off packet's
materialization commands were conditional when that historical packet was
reviewed and are now exercised through the active current-policy workflow. The
packet's `documentation_revision` and
`archive_packaging_revision` fields preserve both preceding packet digests and
the documentation-only reasons for each change. Approval and requirements
digests inside that historical packet remain unchanged. The packaged-evidence
sign-off packet has SHA-256
`e95262fde8ce70748d78720090b7d366dbb960d50d06d242d4df194b7758833e`.
That digest is historical technical evidence; the later human-decision record
is distinct from it.

A transformed reference starts from an independently captured clean-reference
run and a requirements document conforming to
`transformed-reference-requirements.schema.json`. Recipe `review_status` and
markers are descriptive only. Production loading also requires a separately
reviewed record conforming to `transformed-reference-approval.schema.json`.
That record pins the exact requirements-document digest, case, application,
contract side, source-reference identity and tree digest, and per-recipe digest.
Authoritative graph requirements additionally pin the approval record ID and
file digest. Contracts and manifests cannot self-authorize a transformation.

Selecting the reviewed approval record remains a procedural trust decision: an
independent reviewer creates and freezes it, and the validation operator passes
that reviewed file explicitly. Neither the recipe builder nor expected-digest
calculation creates or updates approval records. A recipe author writing another
file that merely says `approved` is rejected.

Every semantic consequence contains one exact DOM operation and either reviewed
AX operations explicitly associated with that DOM target or an independently
reviewed declaration that AX is unchanged. Only four operations are supported:

- replace one exact, uniquely identified DOM text node;
- insert text into one exact, uniquely identified empty destination element;
- replace one exact AX line;
- insert one exact AX line within a unique, explicitly declared line context.

There is no script evaluation, regular-expression replacement, attribute
mutation, raw HTML insertion, or subtree exemption. The builder emits complete
derived DOM and AX artifacts plus provenance marking the result as derived.
Validation recomputes the result from the pinned natural source and feeds the
materialized state to the unchanged exact destination comparator.

After an authorization has received independent approval, materialize it under
a disposable output root:

```powershell
python -m extension.tools.build_transformed_references `
  --requirements path\to\approved-transformed-requirements.json `
  --approval path\to\independent-review-approval.json `
  --source-root .validation-artifacts\clean-references `
  --output-root .validation-artifacts\transformed-references `
  --transformation-id reviewed-transformation-id
```

Batch validation additionally requires the authoritative graph requirement to
select `transformed_clean_reference`, identify each transformed contract side,
pin the approval record, and pass the requirements, reviewed approval,
natural-source, and transformed-output roots. The
disposable `cp-sem-014` and `fp-sem-058` fixtures in
`test_transformed_references.py` exercise replacement and insertion without
changing either benchmark contract, review status, or packaged requirement.

## Authoring estimate

No implemented case remains uncontracted. Keep any future exception-remediation
cohort small so each destination construction remains independently auditable.
