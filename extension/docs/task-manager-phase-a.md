# Task Manager Phase A Import

Task Manager is imported as the fifth development SPA, but its historical
seeded cases are not yet part of the current controlled benchmark catalogue.

## Provenance

- Source repository: `D:/Thesis/master-thesis-andre-khoi-nguyen-do`
- Source branch: `feature/expanded-benchmark-production-setup`
- Source revision: `fe901cc26586563bbd33ccbb2a7891144cb14675`
- Source subtree: `8b343c6e6efd0c7088372784598061ef840225f8`
- Source path: `benchmarks/local-spas/task-manager`
- Imported path: `extension/apps/task-manager`

At the Phase A import commit, the 20 imported source files were byte-identical
to that subtree. Their SHA-256 inventory remains recorded in
`extension/apps/task-manager/import-provenance.json` as the historical source
identity. Phase B subsequently adapts `TaskDialog.jsx` and
`semanticVariants.js`; see `extension/docs/task-manager-phase-b.md`. The
provenance record itself is unchanged.

## Install And Run

```powershell
npm.cmd ci --prefix extension/apps/task-manager
npm.cmd run build --prefix extension/apps/task-manager
npm.cmd run dev --prefix extension/apps/task-manager
```

The app uses only deterministic in-memory fixtures. It has no backend,
credentials, database, or external-service dependency.

## Clean Launch Contract

The historical app reads `window.__ACCESSGRAPH_SEMANTIC_PROFILE__` before
rendering. Nine historical profile strings remain accepted by the imported
runtime, including `task-manager-evaluation-v1`, which activates all nine final
thesis mutations.

Phase A acquisition accepts no historical profile. The runner defines clean as
the literal JavaScript value `null`, installs and locks that value before the
application initializes, and rejects every non-null value. The unchanged
resolver maps `null` to an empty active-seed list. This avoids treating an
arbitrary unknown string as a clean profile.

## Routes And Supported States

| Runner state | Historical identity | Route | Setup |
| --- | --- | --- | --- |
| `all` | `TM-S0` | `/tasks` | Reset to All tasks. |
| `active` | `TM-S1` | `/tasks/active` | Activate the Active filter. |
| `completed` | `TM-S2` | `/tasks/completed` | Activate the Completed filter. |
| `create-dialog` | `TM-S3` | `/tasks` | Activate Create task. |
| `create-validation` | `TM-S4` | `/tasks` | Submit an empty create form. |
| `create-success` | `TM-S6` | `/tasks` | Enter the canonical title and save. |
| `edit-dialog` | `TM-S7` | `/tasks` | Edit Review consent wording. |
| `completion-all` | `TM-S9` | `/tasks` | Complete Prepare slide outline. |
| `active-before-completion` | `TM-S10-PRE` | `/tasks/active` | Open Active tasks before completion. |
| `active-after-completion` | `TM-S10` | `/tasks/active` | Complete Prepare slide outline. |
| `delete-dialog` | `TM-S11` | `/tasks/completed` | Delete Archive crawl notes. |
| `completed-empty` | `TM-S13` | `/tasks/completed` | Confirm that deletion. |
| `cancel-return` | `TM-S14` | `/tasks` | Open and cancel Create task. |
| `edit-dialog-evaluation` | `TM-S15` | `/tasks` | Reproduce the historical edit-dialog evaluation capture. |

URLs do not identify these states by themselves. The runner selects an explicit
state setup and validates the resulting route and UI condition.

`TM-S15` is the historical runner's evaluation-specific capture of the edit
dialog for **Review consent wording**. Its title field is read-only, its Save
button is disabled, and focus starts in the title field. It intentionally
coexists with documented workflow state `TM-S7`; no frozen state ID is renamed.

`TM-S5` create-pending, `TM-S8` edit-save, and `TM-S12` delete-pending remain
deferred because the imported application does not implement those workflows.

## Neutral Capture

Capture a single clean state:

```powershell
python -m extension.scripts.task_manager.capture_clean `
  --state create-validation `
  --output .validation-artifacts/task-manager/create-validation
```

Capture an actual source/action/destination transition:

```powershell
python -m extension.scripts.task_manager.capture_clean `
  --state create-validation `
  --destination-state create-success `
  --output .validation-artifacts/task-manager/create-transition
```

The output uses the neutral focused-run format: DOM, ARIA snapshot,
accessibility context, screenshot, state metadata, graph, transitions, and run
metadata. `task_manager_phase_a.json` adds source and clean-launch provenance.
No candidate generation or semantic judgment is performed.

## Benchmark Boundary

Phase A did not add Task Manager tracker rows, registry variants, Explorer
entries, independent seed profiles, or artifact-isolation contracts. The
historical `incorrect-semantic-tag` and `missing-lang-tag` types are retired,
and `illogical-focus-order` is outside the current development benchmark scope.
Their treatment requires a separate Phase B design review; this import does not
relabel them.
