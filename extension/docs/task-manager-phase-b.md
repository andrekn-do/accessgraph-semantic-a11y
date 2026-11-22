# Task Manager Phase B Benchmark Integration

Phase B migrated compatible historical Task Manager cases into independent,
single-seed development benchmark profiles. Phase C subsequently added Task
Manager to the Benchmark SPA Explorer and introduced the source-grounded
`tm-sem-112` roadmap substitution described below.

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

## Phase C Additions

`tm-sem-112` adds a source-grounded `error-message-mismatch` profile without
introducing new UI.

- Subject: `taskManager.createDialog.titleError`
- Effect: `textContent = "Enter a valid email address."`
- Canonical evidence: `TM-S4` at `/tasks`
- Clean: the empty invalid `Task title` field is associated with
  `Enter a task title.`
- Seeded: the field, invalid state, associations, focus, and dialog remain
  unchanged; only the associated text becomes `Enter a valid email address.`
- Graph context: not required; the exact empty field, association, Create task
  heading, route, and canonical state establish the contradiction locally

This case substitutes for planned Booking design `bs-sem-146` in the active
300-case roadmap. The Booking row remains `planned` as historical design
provenance but is excluded from the active addition count, so the substitution
does not count as two roadmap additions.

`tm-sem-014` adds a source-grounded `landmark-purpose-mismatch` profile by
reusing the historical filter-navigation mutation.

- Subject: `taskManager.filters.navigation`
- Effect: `accessibleName = "Completed tasks"`
- Canonical evidence: `TM-S1` at `/tasks/active`
- Clean: the navigation is named `Task filters`, contains All, Active, and
  Completed, and marks Active as current
- Seeded: the links, destinations, current state, role, and behavior remain
  unchanged; only the navigation name becomes `Completed tasks`
- Graph context: not required; the exact three scoped links and current Active
  evidence establish the contradiction in the captured state

This case substitutes for planned Course design `cp-sem-030` in the active
300-case roadmap. The Course row remains `planned` as historical design
provenance but is excluded from the active addition count, so the substitution
does not count as two roadmap additions.

`tm-sem-113` adds a source-grounded `widget-label-purpose-mismatch` profile on
the existing native completion checkbox.

- Subject: `taskManager.tasks.outlineSlidesCompletionCheckbox`
- Effect: `accessibleName = "Delete Prepare slide outline"`
- Canonical evidence: `TM-S0` at `/tasks`
- Clean: the unchecked checkbox is named `Mark Prepare slide outline complete`
  and marks the task complete
- Seeded: checkbox type, unchecked state, task identity, completion behavior,
  and the genuine Delete button remain unchanged; only the aria-label becomes
  `Delete Prepare slide outline`
- Graph context: not required; exact test identity, native checkbox semantics,
  All tasks context, route, and canonical state establish the local target

This case substitutes for planned Finance design `fp-sem-009` in the active
300-case roadmap. The Finance row remains `planned` as historical design
provenance but is excluded from the active addition count.

`tm-sem-005` migrates the historical `ambiguous-heading` scenario into the
supported production `heading-not-descriptive` family without changing its
source-grounded mutation.

- Subject: `taskManager.completed.emptyHeading`
- Effect: `textContent = "No active tasks"`
- Canonical evidence: `TM-S13` at `/tasks/completed`
- Clean: after deleting the only completed task, the H3 reads
  `No completed tasks`
- Seeded: the current Completed filter, empty list, description, route, and
  behavior remain unchanged; only the H3 reads `No active tasks`
- Graph context: not required; the exact heading identity and level, Completed
  section, zero completed-task count, empty-state description, route, and
  canonical state establish the contradiction locally

The original `tm-sem-005-completed-empty-heading-active-tasks` seed remains the
historical provenance alias. The development profile resolves it through the
generic subject/effect model, and the migration counts as one active 300-case
roadmap addition.

`tm-sem-104` migrates the historical Edit-dialog heading scenario into the
supported production `heading-not-descriptive` family.

- Subject: `taskManager.editDialog.heading`
- Effect: `textContent = "Create task"`
- Canonical evidence: `TM-S7` at `/tasks`
- Clean: activating Edit for `Review consent wording` opens an H2 headed
  `Edit Review consent wording` above the selected-task description and
  populated read-only fields
- Seeded: the description, task values, fields, labels, Cancel and disabled
  Save controls, route, and behavior remain unchanged; only the H2 reads
  `Create task`
- Graph context: not required; the task-specific heading ID, unchanged
  description, scoped form evidence, current All filter, route, and canonical
  state distinguish the Edit dialog from the genuine empty Create dialog

The historical `tm-sem-104-edit-dialog-heading-create-task` seed remains a
provenance alias resolved through the generic effect model. This is active
roadmap proposal B. The separate future Edit-field label proposal remains
unimplemented.

`tm-sem-110` adds the source-grounded wrong-current-page proposal from the
active 300-case roadmap to the supported production `aria-state-mismatch`
family.

- Subject: `taskManager.filters.currentPageIndicator`
- Effect: `ariaCurrentFilterId = "completed"`
- Canonical evidence: `TM-S1` at `/tasks/active`
- Clean: Active has `aria-current="page"`; Completed is not current
- Seeded: Completed has `aria-current="page"`; Active is not current
- Invariants: the Active route, heading, task records, link destinations,
  navigation behavior, and route-driven visible Active styling
- Graph context: not required; structured current-item and peer-link evidence,
  Active-page content, route, and canonical state establish the contradiction

`tm-sem-111` adds the source-grounded inspection-field proposal to the
supported production `form-label-mismatch` family.

- Subject: `taskManager.editDialog.titleFieldLabel`
- Effect: `labelText = "New task title"`
- Canonical evidence: `TM-S7` at `/tasks`
- Clean: the populated read-only existing-task field is labelled `Task title`
- Seeded: only its label and derived accessible name become `New task title`
- Invariants: selected task, field value, read-only state, Edit heading and
  description, Cancel, disabled Save, route, and behavior
- Graph context: not required; exact control identity, native label
  association, read-only filled state, selected-task form context, route, and
  canonical state establish the contradiction

`tm-sem-004` migrates historical seed
`tm-sem-004-all-created-title-stale-completed` as development profile
`task-manager-tm-sem-004` in the supported `page-title-not-descriptive` family.

- Subject: `taskManager.createSuccessPage`
- Effect: `documentTitle = "Completed tasks | Task Manager Benchmark"`
- Canonical evidence: `TM-S6` at `/tasks` after creating `Draft benchmark note`
- Clean: the All tasks create-success view has title
  `All tasks | Task Manager Benchmark`
- Seeded: only the document title identifies the Completed tasks view
- Invariants: route, All tasks heading, created task, counts, status,
  navigation, visible content, behavior, screenshot, and AX snapshot
- Graph context: not required; route, visible All tasks and created-task
  evidence, canonical state, and exact title establish the contradiction

`tm-sem-006` migrates historical seed
`tm-sem-006-completed-empty-title-stale-delete-archive-notes` as development
profile `task-manager-tm-sem-006` in the supported
`page-title-not-descriptive` family.

- Subject: `taskManager.completed.emptyPage`
- Effect: `documentTitle = "Delete Archive crawl notes | Task Manager Benchmark"`
- Canonical evidence: `TM-S13` at `/tasks/completed` after confirming deletion
  of `Archive crawl notes`
- Clean: the settled completed-empty view has title
  `Completed tasks | Task Manager Benchmark`
- Seeded: only the document title retains the earlier delete-workflow purpose
- Invariants: deletion, route, Completed and empty-state headings, empty-state
  description, counts, status, navigation, focus, behavior, screenshot, and AX
- Graph context: not required; route, exact headings, completed-section
  landmark and empty-state text, canonical state, and title establish the
  contradiction. Browser checks separately prove the dialog is closed and the
  Completed filter remains current.

`tm-sem-015` migrates historical seed
`tm-sem-015-delete-dialog-confirm-label-save-changes` as development profile
`task-manager-tm-sem-015` in the supported `button-label-mismatch` family.

- Subject: `taskManager.deleteDialog.confirmButton`
- Effect: `labelText = "Save changes"`
- Canonical evidence: `TM-S11` at `/tasks/completed`, with the confirmation
  transition captured to completed-empty `TM-S13`
- Clean: the task-specific confirmation control is visibly and accessibly named
  `Delete`
- Seeded: visible text and the derived accessible name both say `Save changes`
  while activation still deletes `Archive crawl notes`
- Invariants: dialog heading and description, task identity, button type and
  handler, Cancel, route, current navigation, styling, and deletion result
- Graph context: required; production evidence enforces the exact button and
  Delete-dialog heading plus the matched outgoing transition and completed-empty
  result. Browser checks independently verify Cancel and live behavior.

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

The Task Manager registry contains seventeen implemented variants. For
`tm-sem-101`, the button-label matcher requires `/tasks`, `TM-S4`, the Create
task dialog, the exact Save submit-control identity, visible `Save` text, and
computed accessible name `Delete task`. For `tm-sem-015`, it requires
`/tasks/completed`, `TM-S11`, the exact confirmation-control identity, visible
and computed `Save changes`, the task-specific Delete heading, and the matched
transition to the completed-empty result.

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

The `tm-sem-112` contract compares clean and seeded `TM-S4` states after the
same empty-title submission. It permits only:

- error text: `Enter a task title.` to `Enter a valid email address.` on
  `create-task-dialog-title-error`
- the corresponding AX paragraph replacement

The matcher additionally requires the exact empty invalid Task title input,
its structured description relationship, and `Create task` heading context.

The `tm-sem-014` contract compares clean and seeded `TM-S1` states after the
same Active-filter navigation. It permits only:

- `aria-label`: `Task filters` to `Completed tasks` on `filter-nav`
- AX navigation name: `Task filters` to `Completed tasks`

The matcher additionally requires the native navigation identity, aria-label
naming source, all three scoped filter links, the current Active link, route,
and canonical state. The genuine Completed link and `tm-sem-109` Active-task
region remain distinct targets.

The `tm-sem-113` contract compares clean and seeded initial `TM-S0` states. It
permits only:

- `aria-label`: `Mark Prepare slide outline complete` to
  `Delete Prepare slide outline` on `task-complete-task-outline-slides`
- the corresponding AX checkbox-name replacement

The matcher additionally requires the exact native checkbox identity, input
type, effective role, unchecked state, aria-label naming source, All tasks
context, route, and canonical state. Browser verification separately proves the
control still completes the task and the genuine Delete button remains intact.

The `tm-sem-005` contract compares clean and seeded `TM-S13` destinations
reached through the same deletion transition. It permits only:

- H3 text: `No completed tasks` to `No active tasks` on
  `empty-state-heading`
- the corresponding AX heading-name replacement

The matcher additionally requires the exact H3 identity and level, Completed
section and empty-state content, route, and canonical state. A genuine empty
Active view is a required rejected counterfactual.

The `tm-sem-104` contract compares clean and seeded `TM-S7` Edit-dialog states.
It permits only:

- H2 text: `Edit Review consent wording` to `Create task` on
  `edit-task-dialog-title`
- the directly derived AX dialog and heading name replacements

The matcher additionally requires the exact task-specific H2 identity and
level, selected-task description, scoped title and Priority controls, Cancel
and Save actions, current All navigation, route, and canonical state. The
genuine Create dialog is a required rejected counterfactual.

The `tm-sem-110` contract compares clean and seeded `TM-S1` Active-filter
states. It permits only the mutually exclusive `aria-current="page"` transfer
from `filter-active` to `filter-completed`. The route-derived Active class,
link destinations, heading, tasks, navigation behavior, and screenshot remain
unchanged. The current Playwright ARIA snapshot serialization does not include
`aria-current`; structured DOM and neutral aria-state evidence retain the
current-page declaration for independent review.

The `tm-sem-111` contract compares clean and seeded `TM-S7` Edit-dialog states.
It permits only the title label text change from `Task title` to
`New task title` and the directly derived textbox accessible-name replacement.
The existing-task value, read-only state, dialog description, controls, task
count, and behavior remain invariants. Production evidence enforces a filled
read-only field and selected-task context; browser checks separately enforce
the literal value and disabled Save state because those facts are not present
in the form-label candidate payload.

The `tm-sem-004` contract compares clean and seeded `TM-S6` create-success
states reached through the same task-creation transition. It permits only the
document title text to change from `All tasks | Task Manager Benchmark` to
`Completed tasks | Task Manager Benchmark`. Production evidence requires the
exact route, canonical state, Task Manager heading, All tasks heading, created
task, and Create task action. A genuine Completed view and incomplete or
contradictory page context are required rejected counterfactuals.

The `tm-sem-006` contract compares clean and seeded `TM-S13` completed-empty
states reached through the same Archive crawl notes deletion transition. It
permits only the document title text to change from
`Completed tasks | Task Manager Benchmark` to
`Delete Archive crawl notes | Task Manager Benchmark`. Production evidence
requires the exact route, canonical state, Task Manager, Completed tasks, and
No completed tasks headings, completed-section landmark, and empty-state text.
The legitimate Delete dialog, a non-empty Completed view, and incomplete or
contradictory page context are required rejected counterfactuals.

The `tm-sem-114` contract compares clean and seeded `TM-S6` create-success
states reached through the same task-creation transition. It permits only:

- `role`: absent to `search` on the existing `task-view-all` section
- AX landmark role: `region` to `search` while preserving the name `All tasks`

ARIA in HTML permits `role="search"` on a `section`, so this active design
tests contextual landmark purpose rather than static element-role validity.
It replaces the rejected historical concept that put `role="search"` on the
summary `dl`; that frozen `tm-sem-105-summary-role-search` seed and the original
nine-seed evaluation profile remain byte-identical. Production evidence
requires the exact section identity, explicit role, heading-derived name,
scoped All-tasks content, Create task action, current All navigation, route,
and canonical state. Source and browser checks separately establish that the
section has no genuine search functionality because the matcher does not
implement an absence predicate.

The `tm-sem-015` contract compares clean and seeded `TM-S11` Delete-dialog
source states captured through the same transition to `TM-S13`. It permits only
the confirmation button text to change from `Delete` to `Save changes` and the
directly derived AX name replacement. The active profile deliberately omits an
`aria-label`, so visible text and computed name remain consistent. Production
matching requires the exact button identity, task-specific Delete heading,
route, canonical state, matched confirmation trigger, and completed-empty
result. Browser checks separately verify Cancel, dialog closure, and actual task
deletion. The historical dedicated profile keeps its original explicit
`aria-label` behavior and the frozen evaluation profile remains unchanged.

Each Task Manager contract has its own manifest and cohort. The established
Course/Finance current-policy cohort remains 121 cases.

## Migration Boundary

The combined development tracker now contains 327 designs and 298 implemented
cases. The reviewed Phase C adapter exposes all seventeen Task Manager development
profiles in the five-application Explorer catalogue.

The twelve taxonomy-compatible historical Task Manager migrations remain intact.
`tm-sem-112`, `tm-sem-113`, `tm-sem-110`, `tm-sem-111`, and `tm-sem-114` are additional
development cases, while
`tm-sem-014`, `tm-sem-005`, `tm-sem-104`, `tm-sem-004`, `tm-sem-006`, and
`tm-sem-015` reuse
historical seeds through the generic effect model. Other historical cases
remain outside this migration boundary.
