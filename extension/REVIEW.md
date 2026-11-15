# Dataset extension integration review

This document records the validated pre-integration state of the Course Portal
and Finance Portal extension. Integration is not complete: the validation
worktree still has a pending `MERGE_HEAD`, and staging and merge completion
require separate explicit authorization.

## Scope

| | Course Portal | Finance Portal | Total |
| --- | ---: | ---: | ---: |
| Designs | 76 | 68 | 144 |
| Implemented | 68 | 53 | 121 |
| Planned | 8 | 15 | 23 |

Combined with the base tracker, the prospective development corpus contains
310 designs: 271 implemented, 34 planned, 3 blocked, and 2 rejected. The two
legacy Checkout pilot variants remain outside those tracker counts.

The original supplied branch was add-only relative to its historical merge
base. Validation subsequently produced reviewed corrections in the extension
apps, registries, runners, tests, and three shared pipeline modules. Therefore
the final integration must be reviewed as the complete staged, unstaged, and
packaged tree, not as the original add-only branch diff.

## Architecture

Each implemented case has one seed, an independent single-seed profile, a
taxonomy registry variant, and explicit subject/effect metadata. Runtime
components consume generic effects with clean fallbacks. Shared acquisition,
candidate, scoring, graph-reference, transformed-reference, and
initialized-reference behavior is not keyed to individual case IDs.

Course canonical states and Finance canonical states are resolved through
shared app-specific state identity. Windows SPA cleanup terminates only process
trees started by the tests. The development servers bind to `127.0.0.1`.

## Validated results

The complete successful Windows reruns were:

```powershell
$env:ACCESSGRAPH_EXTENSION_TESTS = "1"
python -m pytest extension/tests --basetemp C:\t\agr-ext-full-20261115 -q -ra
python -m pytest tests --basetemp C:\t\agr-original-full-20261115 -q -ra
```

- Extension: 495 passed, zero failed, zero skipped.
- Original repository: 942 passed, zero failed, zero skipped.
- Artifact isolation: 119 PASS, zero FAIL, two `INSUFFICIENT_EVIDENCE`.
- Risk-selected semantic sample: 25 `SEMANTICALLY_VALID`, with no other
  outcome, recorded with provenance limitations in
  `docs/semantic-quality-review.md`.

An initial full extension run placed pytest output below the long worktree path
and failed 24 tests because Windows could not create deeper files. A focused
diagnosis passed, and the subsequent complete short-basetemp run passed all 495
collected tests without exclusions or skips.

## Artifact evidence

Every implemented extension case has exactly one active artifact-isolation
contract. Active contracts are selected only by the nine manifests declared in
`artifact_validation/current-policy-validation-plan.json`; historical revisions
cannot become active merely by existing on disk.

Four cases use independently reviewed and human-authorized transformed clean
references: `cp-sem-014`, `cp-sem-067`, `fp-sem-058`, and `fp-sem-059`. Two use
initialized clean destination references: `cp-sem-066` and `fp-sem-061`.
Initialized references establish destination-state equivalence only; they do
not claim that the clean workflow naturally performs the seeded transition.
All six currently pass production artifact validation.

Six digest-pinned natural-reference bundles are stored permanently under
`artifact_validation/reference-archives/`. Their inventory contains 588 files
and 30,361,671 bytes and has SHA-256
`6808ee3a6e841c0169bc1493beda918daaceed3261f248a5b1dd4d4dc625a703`.
Transient captures and reports remain ignored under `.validation-artifacts/`.

## Documented limitations

`fp-sem-029` is a semantically supported mismatch: **Freeze card** cancels the
card and orders a replacement. Its exact cancelled destination lacks an
independent product-state specification, so complete artifact isolation remains
`INSUFFICIENT_EVIDENCE`.

`fp-sem-063` is also semantically supported: **Paperless statements** enables
Marketing instead. Its exact marketing-enabled destination lacks independent
product-state evidence, so complete artifact isolation remains
`INSUFFICIENT_EVIDENCE`.

Neither limitation is a confirmed benchmark defect, and neither is counted as
an artifact-isolation PASS.

Course Portal's npm audit currently reports five high, one moderate, and two
low advisories, primarily in Vite and transitive development/build packages.
The controlled environment is localhost-bound, but remediation should be
evaluated separately rather than dismissed or applied without regression
review.

## Integration boundary

Before completing the pending merge, explicitly stage the reviewed corrections,
artifact-validation package, permanent reference archives, tests, and release
documentation. Keep `.validation-artifacts/`, dependency directories, and
other generated outputs excluded. Review the final staged tree, preserve the
existing merge parentage, and complete integration only after explicit user
authorization.
