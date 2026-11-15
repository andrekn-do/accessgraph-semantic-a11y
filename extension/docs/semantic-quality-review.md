# Risk-based semantic quality review

## Purpose and provenance

This document preserves the reported outcome of the completed risk-based
semantic review of the Course Portal and Finance Portal extension. It is not a
new review and does not convert deterministic recovery or artifact isolation
into a semantic-validity judgment.

The release-reconciliation record supplied on 15 November 2026 identifies the
25 selected cases and reports 25 `SEMANTICALLY_VALID`, zero
`NEEDS_CLARIFICATION`, zero `INSUFFICIENT_SEMANTIC_EVIDENCE`, and zero
`SEMANTICALLY_INVALID`. The original review brief is available outside the
repository, but the reviewer's complete per-case notes, confidence ratings,
identity, and a separately timestamped final report were not preserved in the
worktree. The concise rationales below therefore come from the authoritative
[case tracker](../benchmarks/case-tracker-extension.csv), component behavior,
and focused tests. They contextualize the recorded outcomes; they are not
presented as reconstructed reviewer quotations or a second independent study.

## Selection

The sample intentionally emphasized semantic risk rather than statistical
representativeness. It included all eight cases that then required exceptional
or insufficient graph evidence, plus cases involving graph destinations,
context-dependent labels, state changes, language declarations, table
associations, and media. It contains 14 Course Portal and 11 Finance Portal
cases.

The represented taxonomy counts are: seven `button-label-mismatch`, five
`widget-label-purpose-mismatch`, three `link-text-mismatch`, three
`language-of-parts-mismatch`, two `table-header-association-mismatch`, two
`lang-mismatch`, and one each of `aria-state-mismatch`,
`image-alt-not-descriptive`, and `video-captions-inaccurate`.

## Recorded cases

Every focused test path below exercises the production app and deterministic
recovery pipeline. Artifact status comes from the fresh 121-case
[current-policy result](../artifact_validation/implemented-current-policy-status.json).

| Case | Taxonomy | Tracker-grounded semantic contradiction | Recorded judgment | Artifact isolation |
| --- | --- | --- | --- | --- |
| [`cp-sem-007`](../tests/course_portal/test_cp_sem_007.py) | video-captions-inaccurate | Lesson 2 video retains Lesson 1 captions about a different topic. | SEMANTICALLY_VALID | PASS |
| [`cp-sem-012`](../tests/course_portal/test_cp_sem_012.py) | table-header-association-mismatch | A 14:00 afternoon cell declares the 09:00 morning column. | SEMANTICALLY_VALID | PASS |
| [`cp-sem-013`](../tests/course_portal/test_cp_sem_013.py) | widget-label-purpose-mismatch | The Module 2 header reveals Module 3 content. | SEMANTICALLY_VALID | PASS |
| [`cp-sem-014`](../tests/course_portal/test_cp_sem_014.py) | widget-label-purpose-mismatch | **Newest first** produces rating order instead of date order. | SEMANTICALLY_VALID | PASS |
| [`cp-sem-020`](../tests/course_portal/test_cp_sem_020.py) | image-alt-not-descriptive | Alt text names Data Analysis while the banner visibly names Statistics. | SEMANTICALLY_VALID | PASS |
| [`cp-sem-033`](../tests/course_portal/test_cp_sem_033.py) | language-of-parts-mismatch | A revealed English transcript is declared Spanish. | SEMANTICALLY_VALID | PASS |
| [`cp-sem-039`](../tests/course_portal/test_cp_sem_039.py) | button-label-mismatch | **Cancel** removes the enrollment instead of preserving it. | SEMANTICALLY_VALID | PASS |
| [`cp-sem-045`](../tests/course_portal/test_cp_sem_045.py) | lang-mismatch | An English page is declared Spanish because its course title is Spanish. | SEMANTICALLY_VALID | PASS |
| [`cp-sem-052`](../tests/course_portal/test_cp_sem_052.py) | aria-state-mismatch | A visually mixed 2-of-4 selector reports fully checked. | SEMANTICALLY_VALID | PASS |
| [`cp-sem-060`](../tests/course_portal/test_cp_sem_060.py) | language-of-parts-mismatch | An English quotation inside a Spanish page is declared Spanish. | SEMANTICALLY_VALID | PASS |
| [`cp-sem-063`](../tests/course_portal/test_cp_sem_063.py) | link-text-mismatch | **Jump to fees** leaves the course page for Help. | SEMANTICALLY_VALID | PASS |
| [`cp-sem-066`](../tests/course_portal/test_cp_sem_066.py) | button-label-mismatch | **Save and continue** saves but does not continue to step 2. | SEMANTICALLY_VALID | PASS |
| [`cp-sem-067`](../tests/course_portal/test_cp_sem_067.py) | button-label-mismatch | **Expand all** closes every syllabus module. | SEMANTICALLY_VALID | PASS |
| [`cp-sem-072`](../tests/course_portal/test_cp_sem_072.py) | widget-label-purpose-mismatch | **Copy link** reports that the link was emailed. | SEMANTICALLY_VALID | PASS |
| [`fp-sem-007`](../tests/finance_portal/test_fp_sem_007.py) | table-header-association-mismatch | Sorted amounts retain row headers from the previous order. | SEMANTICALLY_VALID | PASS |
| [`fp-sem-012`](../tests/finance_portal/test_fp_sem_012.py) | widget-label-purpose-mismatch | Selecting Yearly continues to show the monthly chart. | SEMANTICALLY_VALID | PASS |
| [`fp-sem-023`](../tests/finance_portal/test_fp_sem_023.py) | language-of-parts-mismatch | Arabic text is declared Persian despite the shared script. | SEMANTICALLY_VALID | PASS |
| [`fp-sem-027`](../tests/finance_portal/test_fp_sem_027.py) | link-text-mismatch | Breadcrumb **Accounts** opens Statements. | SEMANTICALLY_VALID | PASS |
| [`fp-sem-029`](../tests/finance_portal/test_fp_sem_029.py) | button-label-mismatch | **Freeze card** irreversibly cancels it and orders a replacement. | SEMANTICALLY_VALID | INSUFFICIENT_EVIDENCE |
| [`fp-sem-035`](../tests/finance_portal/test_fp_sem_035.py) | lang-mismatch | Saving English leaves English content but declares German. | SEMANTICALLY_VALID | PASS |
| [`fp-sem-057`](../tests/finance_portal/test_fp_sem_057.py) | link-text-mismatch | An external-partner link opens the bank's internal Accounts page. | SEMANTICALLY_VALID | PASS |
| [`fp-sem-058`](../tests/finance_portal/test_fp_sem_058.py) | button-label-mismatch | **Send code by SMS** reports delivery by email. | SEMANTICALLY_VALID | PASS |
| [`fp-sem-059`](../tests/finance_portal/test_fp_sem_059.py) | button-label-mismatch | **Reset filters** leaves the category filter active. | SEMANTICALLY_VALID | PASS |
| [`fp-sem-061`](../tests/finance_portal/test_fp_sem_061.py) | button-label-mismatch | **Show more statements** replaces the current list rather than appending. | SEMANTICALLY_VALID | PASS |
| [`fp-sem-063`](../tests/finance_portal/test_fp_sem_063.py) | widget-label-purpose-mismatch | **Paperless statements** enables Marketing instead. | SEMANTICALLY_VALID | INSUFFICIENT_EVIDENCE |

## Interpretation

The sampled classifications are internally consistent: labels that promise an
action but produce a different result are button or widget purpose mismatches;
links are judged against their actual destination; language cases compare the
declared language with the content; and table cases compare declared header
relationships with visible row and column meaning.

`fp-sem-061` retains the most interpretive uncertainty. Some interfaces use
**Show more** to replace a page of results, but this benchmark's approved clean
contract explicitly appends older statements to the three already shown. The
seeded result shows only the older statements, so within that product contract
the label materially overpromises. The original reviewer's confidence value is
not available.

Semantic validity and artifact isolation answer different questions. The
reviewed sample asks whether the seeded behavior meaningfully contradicts the
communicated purpose. Artifact isolation asks whether all observed changes are
bounded by independently justified evidence. A case can be semantically valid
while destination isolation remains incomplete.

## Evidence limitations

`fp-sem-029` has deterministic clean `0/1` and seeded `1/1` recovery and an
observable freeze-versus-cancel contradiction. Complete isolation remains
insufficient because no independent clean product specification establishes the
exact cancelled-card and replacement-order destination. Future support would
require a product-authored specification or independently reachable clean state
covering those exact facts, not a retrospective description derived from the
seeded output.

`fp-sem-063` likewise has deterministic recovery and an observable
paperless-versus-marketing contradiction. Complete isolation remains
insufficient because no independent product specification or mutation-free
reachable state establishes the exact Marketing-enabled destination. A future
submission should supply that independent state and its expected DOM/AX facts.

## Limits of this record

- The 25 cases were risk-selected, not randomly sampled, and do not establish a
  semantic-validity rate for all 121 extension cases.
- The report preserves a supplied aggregate judgment; the original per-case
  reviewer narrative and confidence ratings are unavailable.
- Deterministic recovery is not LLM detection accuracy.
- Artifact PASS does not by itself prove that a case is semantically valid.
- The two insufficient artifact results are documented limitations, not
  confirmed benchmark defects.

Reproduction commands, exceptional-reference provenance, and the permanent
archive inventory are documented in the
[artifact-isolation guide](../artifact_validation/README.md).
