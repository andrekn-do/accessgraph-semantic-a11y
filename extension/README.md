# AccessGraph dataset extension

This package adds two fictional benchmark applications and 144 controlled case
designs to the AccessGraph development corpus. Its integration is still pending:
the validation worktree retains an uncommitted merge and the package must not be
described as merged until that Git operation is explicitly completed.

| Application | Design IDs | Implemented | Planned | Folder |
| --- | --- | ---: | ---: | --- |
| Course Portal (Halden Academy) | `cp-sem-001` through `cp-sem-076` | 68 | 8 | `apps/course-portal/` |
| Finance Portal (Fennick Bank) | `fp-sem-001` through `fp-sem-068` | 53 | 15 | `apps/finance-portal/` |
| **Extension** | **144 unique designs** | **121** | **23** | |

The extension combines with 150 implemented base cases for 271 implemented
development cases. The submitted thesis evaluation remains a separate frozen
30-case study and is not recalculated from this expanded corpus.

## Layout

| Path | Content |
| --- | --- |
| `benchmarks/case-tracker-extension.csv` | Authoritative 14-column extension tracker. |
| `apps/<app>/` | Vite and React SPAs using subjects, seeds, profiles, and generic effects. |
| `registry/<app>/` | Production benchmark registries and family variants. |
| `scripts/<app>/` | Focused acquisition runners and process-tree cleanup. |
| `tests/` | Browser, recovery, registry, isolation, provenance, and integration tests. |
| `artifact_validation/` | Reviewed contracts, manifests, approvals, recipes, and permanent references. |
| `docs/semantic-quality-review.md` | Provenance-aware record of the 25-case semantic sample. |
| `tools/` | Case inspection, graph references, artifact isolation, and aggregate validation. |

Video narration references are stored under `benchmarks/reference/ext-*/`
because the shared media-reference loader reads that repository-level folder.

## Install

From the repository root:

```powershell
npm.cmd ci --prefix extension\apps\course-portal
npm.cmd ci --prefix extension\apps\finance-portal
npm.cmd ci --prefix extension\tools
python -m playwright install chromium
```

The lockfiles are authoritative. Course Portal currently reports five high,
one moderate, and two low npm advisories, mostly in Vite and transitive local
build tooling. Finance Portal and extension tools reported none. Both SPA
servers bind to `127.0.0.1`; localhost binding reduces exposure but does not
eliminate dependency risk. Dependency upgrades are a separate reproducibility
decision and were not made during integration validation.

## Run and inspect

```powershell
npm.cmd run dev --prefix extension\apps\course-portal
npm.cmd run dev --prefix extension\apps\finance-portal
python -m extension.tools.open_case cp-sem-018
python -m extension.tools.open_case fp-sem-027 --clean
```

Clean profiles contain no benchmark seeds. Every implemented variant has an
independent single-seed profile; components consume generic effects with clean
fallbacks rather than branching on case IDs.

## Reproduce validation

Use fresh short basetemp directories on Windows:

```powershell
$env:ACCESSGRAPH_EXTENSION_TESTS = "1"
python -m pytest extension/tests --basetemp C:\t\agr-ext-full-20261115 -q -ra
python -m pytest tests --basetemp C:\t\agr-original-full-20261115 -q -ra
python -m extension.tools.current_policy_validation `
  --output-root .validation-artifacts\current-policy-reproduction
```

The verified complete reruns produced 495/495 extension tests and 942/942
original tests, with zero failures and zero skips. An earlier extension run used
a long worktree-local basetemp and encountered 24 Windows path-length failures;
the complete short-path rerun collected and passed all 495 tests.

Current artifact isolation assesses all 121 implemented extension cases: 119
PASS, zero FAIL, and two `INSUFFICIENT_EVIDENCE` (`fp-sem-029` and
`fp-sem-063`). This is separate from deterministic clean `0/1` and seeded `1/1`
candidate recovery, and neither result is an LLM detection-accuracy claim.

See [artifact-validation documentation](artifact_validation/README.md) for the
evidence contract and [semantic review](docs/semantic-quality-review.md) for the
risk-selected sample.
