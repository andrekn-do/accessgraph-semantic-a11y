# Dataset extension

This branch adds two new benchmark apps and their cases. It only adds files: no file that exists on `main` is changed, so your Checkout and Booking apps, tracker, registry, pipeline and tests are exactly as you left them. Merging it adds the new parts of the dataset and nothing else.

## Quick merge (about 30 minutes, mostly waiting for tests)

You do not need to review the cases one by one: the researcher approved every design, and every case is already checked automatically (detected when planted, not detected when clean, only the planted element changes, HTML/ARIA validity unchanged under axe-core).

1. Confirm the branch only adds files (every line starts with `A`):

   ```bash
   git diff --name-status main...dataset-extension
   ```

2. Install the new apps' dependencies and run the new tests once:

   ```bash
   (cd extension/apps/course-portal && npm ci)
   (cd extension/apps/finance-portal && npm ci)
   (cd extension/tools && npm ci)
   ACCESSGRAPH_EXTENSION_TESTS=1 python -m pytest extension/tests   # expect 249 passed, about 20 minutes
   ```

3. If they pass, merge `dataset-extension` into `main`.

Everything below is reference material. Nothing in it requires action.

## What is in it

| | Course portal | Finance portal | Total |
| --- | ---: | ---: | ---: |
| Designs (approved by the researcher) | 76 | 68 | 144 |
| Implemented | 68 | 53 | **121** |
| Left `planned` (pipeline cannot support them yet, axe flags them, or design error) | 8 | 15 | 23 |

The designs came in three rounds: 100 original designs; 14 replacement designs (`cp-sem-055` to `060`, `fp-sem-047` to `054`, notes "replacement design") for originals the pipeline cannot evaluate; and 30 graph-dependent designs (`cp-sem-061` to `076`, `fp-sem-055` to `068`, notes "graph top-up"), of which 21 are implemented.

Implemented cases: 18 easy and 103 hard; 66 visible on load and 55 after interaction; 27 need graph context (`cp-sem-014`, `cp-sem-039`, `cp-sem-061` to `072`, `fp-sem-027` to `030`, `fp-sem-055` to `063`). With your 6, the corpus has 33 graph-dependent cases.

With your 135 implemented cases, the development corpus becomes 256 implemented cases in four apps, and every type now has at least 11 cases in at least two apps:

| Type | Yours | New | Total |
| --- | ---: | ---: | ---: |
| aria-state-mismatch | 15 | 6 | 21 |
| autocomplete-purpose-mismatch | 14 | 4 | 18 |
| button-label-mismatch | 10 | 14 | 24 |
| error-message-mismatch | 13 | 5 | 18 |
| form-label-mismatch | 12 | 5 | 17 |
| heading-not-descriptive | 10 | 7 | 17 |
| image-alt-not-descriptive | 7 | 9 | 16 |
| landmark-purpose-mismatch | 8 | 7 | 15 |
| lang-mismatch | 10 | 3 | 13 |
| language-of-parts-mismatch | 9 | 6 | 15 |
| link-text-mismatch | 10 | 14 | 24 |
| page-title-not-descriptive | 6 | 8 | 14 |
| table-header-association-mismatch | 4 | 9 | 13 |
| video-captions-inaccurate | 1 | 10 | 11 |
| widget-label-purpose-mismatch | 6 | 14 | 20 |

None of the new cases is `accepted`; acceptance stays with the researcher review, as in your process.

## Setup

```bash
(cd extension/apps/course-portal && npm ci)
(cd extension/apps/finance-portal && npm ci)
(cd extension/tools && npm ci)          # pinned axe-core 4.10.2 for check_case.py
ACCESSGRAPH_EXTENSION_TESTS=1 python -m pytest extension/tests
```

`extension/conftest.py` hides the extension tests from your normal `python -m pytest` run, so your own suite collects exactly what it did before. Each test module rebuilds its app's `dist/`, so do not run two extension test sessions at the same time.

## Looking at a single case (optional)

1. Read its row in `extension/benchmarks/case-tracker-extension.csv` (same 14 columns as yours).
2. Open it in a browser: `python -m extension.tools.open_case cp-sem-018` (add `--clean` for the clean baseline). Your Explorer and `inspect_case.py` were not changed, so they do not list these apps.
3. Read its test, e.g. `extension/tests/course_portal/test_cp_sem_018.py`. Every case test checks seed/profile/effect registration, the exact clean and seeded values, the route/state, your seeded scorer (clean `0/1`, seeded `1/1`, no extra matches) and one negative counterfactual.
4. Every case test also runs `extension/tools/check_case.py` on the saved clean and seeded snapshots of the target state: all DOM differences must lie inside the planted target, and axe-core must report identical violations on both sides (so the fault is semantic, not syntax). For graph cases it checks that the source state is identical and the difference only appears in the resulting state.

Architecture, IDs and registry schema follow your Booking Scheduler and your implementing guide: subjects, one seed per case, one single-seed profile, generic effects with clean fallback, no case-ID branches in components, no seed or profile names in the DOM.

## Design notes (no action needed)

1. **Finance-portal clean-app details added partly so evidence exists.** All are ordinary accessible patterns and the researcher accepted them as normal functionality; flag any you disagree with: the spending View switch is a custom segmented radio group (`fp-sem-012`); the review step shows "Total to pay" next to the Pay button (`fp-sem-031`); the amount stepper announces each change in a status message (`fp-sem-030`); the amount field has native `min`/`max` (`fp-sem-038`).
2. **`cp-sem-013`** (Module 2 accordion header opens the Module 3 panel): after activation, Module 3's own header also reports `aria-expanded=true`, which is true because its panel is open. The single-fault check therefore scopes both modules after activation.
3. **Commit granularity.** Finance-portal cases are one commit each (videos 001 to 003 share one). Course-portal cases 001 to 054 were committed per type batch (each case still has its own test file); the replacement cases 055 to 060 are one commit each, after one commit with their clean-app additions.
4. **Replacement cases, worth a look:**
   - `cp-sem-057` (listbox keeps English selected after choosing German): the captured state reopens the listbox after choosing German, because the extractor records options only while the list is open; the variant needs both the stale `aria-selected` on English and the button showing German.
   - `cp-sem-055`, `cp-sem-057`, `fp-sem-047`: the selected styling comes from CSS classes rather than `[aria-selected]`/`[aria-checked]` selectors, so the visual state stays correct while the planted ARIA state is stale.
   - `fp-sem-048`: a focused state `transactions-page-2` (FP-S010) was added, because page 1 and page 2 differ only in the URL query; the link's `aria-current` is matched in the `visual_cues` evidence bucket, the only place it is recorded.
   - `fp-sem-052`: Change password now validates on submit (native `minlength=12` and a number pattern, associated error, `aria-invalid`); the hint reads "Use at least 12 characters, including a number."
5. **New files outside `extension/`:** three narration references in `benchmarks/reference/ext-*/`, because `src/analysis/candidates/media_references.py` only reads that folder. They match only the new video paths and do not affect the Brightlane video.
6. **Videos** are narrated with Piper TTS (voice `en_US-ljspeech-high`, trained on the public-domain LJ Speech dataset), so the script is the exact transcript and the files can be redistributed. Regenerate with `extension/tools/make_media.py`.
7. **Graph cases (`cp-sem-061` to `072`, `fp-sem-055` to `063`), worth a look:**
   - Each variant only matches the observed result after the action (destination route and heading, destination elements, or a status message), and each test also proves that a source-only run recovers `0/1` and that the source state is identical in clean and seeded runs.
   - `cp-sem-067`, `cp-sem-068`, `cp-sem-072`: the decisive evidence is the result's status message (for example "All syllabus modules collapsed."), because the matcher can require an element's presence but not its absence.
   - Clean-app additions for this batch: course portal: Visual Design course page, Module 1 quiz page and Start quiz button, Fees section with Jump to fees, Share menu, catalogue category filter links, Expand all, Add to calendar buttons below the Live sessions table, enrollment split into "Your details" (Save and continue) and "Course choice" (Enroll); finance portal: Send code by SMS and Paperless statements switch on Profile, Regular payments with Repeat this transfer, Reset filters, a transaction details page (focused state FP-S011), More actions menu with Rename/Close account dialogs, Show more statements, an insurance-partner link on Help (stubbed locally in tests, no network), focused state FP-X001.
   - Two earlier finance-portal cases were adjusted (our own files only, design fields unchanged): pending items renamed to Coffee Corner and Bakery Lane, and the `fp-sem-020` variant and test updated because the Account sections navigation gained a Statements link.

## Cases left planned (reason in the tracker `notes`)

| Case | Reason |
| --- | --- |
| cp-sem-009 | Cross-table `headers` reference is unresolved by the extractor; also an axe `td-headers-attr` syntax fault. |
| cp-sem-010 | Table candidates keep only the first 16 data cells, so the footer row never reaches the scorer. |
| cp-sem-030 | Seeded name duplicates the real Breadcrumb nav; axe `landmark-unique` fires only when seeded. |
| cp-sem-053 | aria-state rule does not consider `aria-disabled`. |
| fp-sem-006 | colgroup spans are not in the table evidence. |
| fp-sem-009 | A native range input has no widget role/state, so no widget candidate. |
| fp-sem-024 | Language samples need at least 2 words; "Deutsch" is one word. |
| fp-sem-033 | Seeded heading names its region and duplicates another region name; axe `landmark-unique`. |
| fp-sem-036 | Fieldset legends are not captured as the radio group's label. |
| fp-sem-039 | Error-message evidence only covers `aria-describedby`, not error-summary links. |
| fp-sem-040 to 043 | aria-state rule only evaluates aria-current, expanded, selected, checked and pressed (not aria-sort, aria-valuenow, aria-invalid, aria-busy). |
| cp-sem-073 to 076, fp-sem-065 to 068 | Graph designs for headings and page titles: the incoming action and previous state are only in the candidate's `graph_context`, which the seeded scorer does not evaluate, so no variant can require the transition. |
| fp-sem-064 | Design error: its dates (8 Feb to 9 Mar 2026) contradict the app's fixtures (1 to 31 Mar 2026). |

Your pipeline was not modified to make any case pass. These rows are ready to implement if you extend the pipeline later.

## Pipeline observations (not changed)

- Table candidates keep at most 12 headers and 16 data cells; `headers` ids are resolved within one table only.
- The aria-state rule covers five attributes (see above).
- `primary.error_message` is the first `aria-describedby` text, which is a hint when a field has both a hint and an error; cases 049 to 051 match on `error_message_context_v1.associated_error_messages` instead.
- Compact button evidence has no `aria_pressed`; input values and a native radio's checked state are not recorded.
- On macOS, `tests/test_booking_effect_consumption.py` writes its Vite cache to `${process.env.TEMP}`, which is undefined outside Windows, creating `benchmarks/local-spas/booking-scheduler/undefined/`.
- `git diff --check` reports the tracker's CRLF line endings as trailing whitespace; the CSV keeps your CRLF, UTF-8 without BOM, and column order.

## Test results on this branch

Run on macOS, Python 3.10.16, on 7 November 2026:

- Extension tests: `ACCESSGRAPH_EXTENSION_TESTS=1 python -m pytest extension/tests` → **249 passed** (139 course portal, 110 finance portal).
- Your full suite (`python -m pytest`) on `main` before any extension work: 853 passed, 5 failed, 1 skipped (859 tests).
- Your full suite on this branch (after all 121 cases): the same 859 tests with an identical outcome for every test, including the same 5 failures, which already fail on `main` on macOS: `test_co_sem_139_profile_preserves_video_and_track_metadata`, `test_open_booking_spa_preserves_body_error_when_cleanup_fails`, `test_readiness_timeout_remains_primary_when_shutdown_also_fails`, `test_runner_preserves_setup_error_when_context_cleanup_fails`, `test_uncertain_graph_policy_marks_adaptive_isolated_types_eligible`.
