# Task Manager 17-case formal contract approvals

The 17 independently traceable Task Manager artifact contracts now have
authoritative `PASS` review records with documented limitations. Formal contract
approval is complete, but policy activation is not: every observed-run mapping
remains inactive and none of these cases is selected by the active 129-case
artifact policy.

The committed checkpoint index remains the immutable inventory of the preceding
inactive preparation. Its pending proposals retain their historical status and
are bound by the new authoritative review records rather than rewritten.

The retained repository evidence contains raw clean/seeded state sequences,
graph and transition records, run metadata, and acquisition provenance. The
complete counterfactual runs, scorer outputs, replay logs, and disposable
workspaces remain in the immutable external package:

`D:\Thesis\checkpoint-reviews\accessgraph-task-manager-17-batch-pilot-b9e3e207-v4`

Materialize one case into an existing short external directory:

```powershell
$Root = 'D:\ag-review\tm-sem-004'
New-Item -ItemType Directory -Path $Root | Out-Null
python extension/tools/materialize_observed_evidence.py `
  --mapping extension/artifact_validation/tm-sem-004-observed-runs-v1.json `
  --artifact-root $Root
```

The original run metadata intentionally retains historical absolute paths.
Seeded evidence was consulted during implementation and review, so no clean-first
acquisition claim is made. Candidate recovery is deterministic taxonomy-guided
scoring and is not LLM-confirmed judgment. Full counterfactual and replay data
remain in the immutable external package.

Known inherited limitations remain the Task Manager README mixed-EOL source-pin
portability issue and npm audit findings (2 low, 1 moderate, 5 high). Package
run-tree deduplication remains deferred.
