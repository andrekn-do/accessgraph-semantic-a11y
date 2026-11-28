# Task Manager 17-case inactive formal-review checkpoint

This checkpoint prepares 17 independently traceable Task Manager cases for a
later formal contract-review decision. It creates no approval and does not
modify the active 129-case artifact policy.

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

The original run metadata intentionally retains historical absolute paths. No
clean-first acquisition claim is made. Candidate recovery is deterministic
taxonomy-guided scoring and is not LLM-confirmed judgment.

Known inherited limitations remain the Task Manager README mixed-EOL source-pin
portability issue and npm audit findings (2 low, 1 moderate, 5 high). Package
run-tree deduplication remains deferred.
