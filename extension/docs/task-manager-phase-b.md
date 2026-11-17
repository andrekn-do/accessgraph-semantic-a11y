# Task Manager Phase B Benchmark Integration

Phase B migrates compatible historical Task Manager cases into independent,
single-seed development benchmark profiles. It does not add Task Manager to the
Benchmark SPA Explorer; that remains a separate Phase C concern.

## Migrated Cases

`tm-sem-101` migrates historical seed
`tm-sem-101-create-dialog-save-name-delete` as development profile
`task-manager-tm-sem-101`.

- Taxonomy: `button-label-mismatch`
- Subject: `taskManager.createDialog.saveButton`
- Effect: `accessibleName = "Delete task"`
- Canonical evidence: `TM-S4` at `/tasks`
- Clean: visible text and accessible name are `Save`
- Seeded: visible text remains `Save`; accessible name is `Delete task`
- Behavior: submitting valid details still creates a task
- Graph context: not required; the dialog, submit-control identity, and
  canonical source state establish the contradiction locally

The required-title error is part of the approved `TM-S4` setup. It is captured
as workflow context but is not the sole registry discriminator.

`tm-sem-102` migrates historical seed
`tm-sem-102-active-filter-name-completed` as development profile
`task-manager-tm-sem-102`.

- Taxonomy: `link-text-mismatch`
- Subject: `taskManager.filters.activeLink`
- Effect: `accessibleName = "Completed tasks"`
- Canonical evidence: `TM-S10-PRE` at `/tasks/active`
- Clean: visible text and accessible name are `Active`
- Seeded: visible text remains `Active`; accessible name is `Completed tasks`
- Behavior: the link still points to and opens `/tasks/active`
- Graph context: not required; the current filter identity, Active-view heading,
  and unchanged link destination establish the contradiction locally

`tm-sem-010` migrates historical seed
`tm-sem-010-completed-empty-illustration-alt-calendar` as development profile
`task-manager-tm-sem-010`.

- Taxonomy: `image-alt-not-descriptive`
- Subject: `taskManager.completed.emptyIllustration`
- Effect: `alt = "No active tasks illustration"`
- Canonical evidence: `TM-S13` at `/tasks/completed`
- Clean: the illustration alt is `Completed tasks illustration`
- Seeded: the same image source has alt `No active tasks illustration`
- Behavior: deleting `Archive crawl notes` still reaches the completed-empty state
- Graph context: not required; the Completed tasks heading, empty-state copy,
  unchanged image source, route, and canonical state establish the contradiction
  locally

The historical identifier ends in `alt-calendar`, but its executable behavior
has always produced `No active tasks illustration`. The migration preserves that
observed behavior instead of inferring a calendar alternative from the legacy ID.

`tm-sem-107` migrates historical seed
`tm-sem-107-all-route-document-lang-fr` as development profile
`task-manager-tm-sem-107`.

- Taxonomy: `lang-mismatch`
- Subject: `taskManager.document`
- Effect: `lang = "fr"`
- Canonical evidence: `TM-S6` at `/tasks`, reached by creating a task
- Clean: the English Task Manager document declares `lang="en"`
- Seeded: the same English content and workflow declare `lang="fr"`
- Behavior: creating `Draft benchmark note` remains unchanged
- Graph context: not required; the saved destination state contains the root
  declaration, English page evidence, title, route, and canonical identity

`tm-sem-109` migrates historical seed
`tm-sem-109-active-panel-name-completed-tasks` as development profile
`task-manager-tm-sem-109`.

- Taxonomy: `landmark-purpose-mismatch`
- Subject: `taskManager.tasks.activePanel`
- Effect: `accessibleName = "Completed tasks"`
- Canonical evidence: `TM-S10-PRE` at `/tasks/active`
- Clean: the section is named `Active tasks` by its visible heading
- Seeded: the same section is named `Completed tasks` while the heading and
  active-task contents remain unchanged
- Behavior: activating the Active filter still reaches the same route and task view
- Graph context: not required; the route, canonical state, visible heading,
  active-task count, and task contents establish the contradiction locally

`tm-sem-103` migrates historical seed
`tm-sem-103-task-priority-icon-alt-shopping-cart` as development profile
`task-manager-tm-sem-103`.

- Taxonomy: `image-alt-not-descriptive`
- Subject: `taskManager.tasks.outlineSlidesPriorityIcon`
- Effect: `alt = "Shopping cart illustration"`
- Canonical evidence: `TM-S6` at `/tasks`, reached by creating a task
- Clean: the High-priority `Prepare slide outline` task has no priority image
- Seeded: the original plus-in-circle SVG is inserted only beside that task and
  exposes the accessible name `Shopping cart illustration`
- Behavior: the task, priority, controls, and creation of `Draft benchmark note`
  remain unchanged
- Graph context: not required; the saved state associates the image with the
  exact task heading and `Priority: High` metadata

The plus-in-circle drawing communicates priority in this task-card position;
describing it as a shopping cart is unrelated to both the asset and its context.
The structural insertion is part of the authoritative historical mutation.

## Compatibility And Isolation

The current benchmark modules define subjects, effects, seeds, and profiles.
Literal JavaScript `null` activates no seed, while each development profile
activates exactly its corresponding benchmark seed. The historical
`task-manager-evaluation-v1` profile still publishes its original nine seed
IDs; the benchmark seed selector maps the historical alias to the same generic
effect without adding case-ID branches to runtime components.

The runner accepts only the clean profile and the explicit development profiles.
It locks the selected value before application initialization and verifies the
exact active seed list. The historical profile is exercised only through the
separate compatibility path.

## Registry And Artifact Evidence

The Task Manager registry contains one implemented button-label variant. Its
matcher requires the Task Manager application/profile, `/tasks`, `TM-S4`, the
Create task dialog, the exact Save submit-control identity, visible `Save` text,
and computed accessible name `Delete task`.

The link-text variant requires `/tasks/active`, `TM-S10-PRE`, the exact current
Active filter link, visible `Active` text, computed accessible name
`Completed tasks`, the unchanged `/tasks/active` destination, and filter
navigation context.

The first review-pending artifact contract compares independently acquired
clean and seeded `TM-S4` states. It permits only:

- `aria-label`: absent to `Delete task` on `create-task-dialog-save`
- AX name: `Save` to `Delete task` while preserving visible `Save`

The second contract compares clean and seeded `TM-S10-PRE` states. It permits
only:

- `aria-label`: absent to `Completed tasks` on `filter-active`
- AX name: `Active` to `Completed tasks` while preserving visible `Active`

The `tm-sem-010` contract compares the clean and seeded `TM-S13` destinations
reached by the same deletion transition. It permits only:

- `alt`: `Completed tasks illustration` to `No active tasks illustration` on
  `empty-state-illustration`
- AX image name: `Completed tasks illustration` to
  `No active tasks illustration`

The `tm-sem-107` contract compares clean and seeded `TM-S6` destinations reached
through the same create-task transition. It permits only the document-root
`lang` attribute to change from `en` to `fr`; the AX snapshot is unchanged.

The `tm-sem-109` contract compares clean and seeded `TM-S10-PRE` states reached
by activating the Active filter. It permits only:

- `aria-labelledby`: `task-view-heading` to absent on `task-view-active`
- `aria-label`: absent to `Completed tasks` on `task-view-active`
- AX region name: `Active tasks` to `Completed tasks`

The `tm-sem-103` contract compares clean and seeded `TM-S6` destinations reached
through the same create-task transition. It permits only:

- insertion of the exact historical `task-priority-icon-task-outline-slides`
  image, including its SVG source, dimensions, and alternative text
- the two deterministic sibling-position changes caused by that insertion
- the corresponding AX image addition inside the unchanged High-priority
  `Prepare slide outline` paragraph

Existing plural validation-target metadata scopes the image and its task-card
parent. No artifact-validator rule was added or relaxed.

Each Task Manager contract has its own manifest and cohort. The established
Course/Finance current-policy cohort remains 121 cases.

## Migration Boundary

The combined development tracker now contains 316 designs and 277 implemented
cases. Until Phase C adds a reviewed Task Manager launch adapter, the Explorer
continues to expose its existing four-application catalogue and must not present
Task Manager as launchable.

This completes the six taxonomy-compatible historical Task Manager migrations.
The remaining historical cases stay outside this migration because their
taxonomies are not part of the controlled development benchmark.
