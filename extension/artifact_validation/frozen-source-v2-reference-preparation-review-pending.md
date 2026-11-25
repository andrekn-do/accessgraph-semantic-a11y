# Frozen-source v2 reference preparation

Status: review-pending and inactive.

This preparation materializes frozen-source reference evidence for `cp-sem-066`
and `fp-sem-061`. It does not approve either reference set, change accepted-policy
membership, or activate a v2 reference.

## Prepared records

- Course set: `course-cp-sem-066-frozen-5de33b98-v2`
- Finance set: `finance-fp-sem-061-frozen-5de33b98-v2`
- Frozen repository commit: `5de33b9820616884f77c1fe31fc630918e850b24`
- Frozen repository tree: `2ecc5371ed539673dc993315ca8711adf2295407`

The four capture directories were copied byte-for-byte from the independently
verified compatibility packet. Stable internal reference and recipe IDs are
retained under distinct `clean-references-v2` roots. The active policy continues
to select the historical v1 roots.

## Required future sequence

1. Explicitly authorize repository preparation.
2. Materialize inactive, review-pending evidence and technical records.
3. Perform independent implementation review.
4. Prepare an exact development checkpoint package.
5. Independently review the checkpoint patch.
6. Separately authorize exact staging.
7. Perform final independent staged-index review.
8. Separately authorize and create the development checkpoint commit.
9. Verify the committed evidence tree and identities.
10. Independently review and approve the Course and Finance v2 references separately, binding each approval to its exact immutable committed evidence set.
11. Create each case-specific authorization record only after its corresponding technical approval.
12. Prepare and independently review an active-policy migration.
13. Separately authorize active-policy activation.
14. Atomically replace the applicable active reference bindings and validate the resulting policy.

Steps 1 and 2 are the only steps represented by this preparation.
Repository preparation authorization, development checkpoint commit authorization,
reference technical approval, case-specific reference authorization, and active-policy
activation authorization are distinct decisions. None automatically authorizes the
next decision. Historical v1 approval is not inherited by either v2 reference set.

## Activation dependencies

A future activation review must include, at minimum:

- `extension/artifact_validation/current-policy-validation-plan.json`
- `extension/artifact_validation/graph-validation-requirements.json`
- `extension/artifact_validation/implemented-current-policy-status.json`
- `extension/tests/test_artifact_contract_tools.py`
- `extension/tests/test_frozen_source_v2_references.py`
- `extension/tests/course_portal/test_cp_sem_066_clean_initial_state.py`
- `extension/tests/finance_portal/test_fp_sem_061_clean_initial_state.py`
- relevant artifact-validation and case-evidence READMEs
- exact reviewed development checkpoint package and manifests
- new Course and Finance case-specific human authorization records, created separately after technical approval
- new Course and Finance activation-result records and supporting validation evidence

The accepted current-policy cohort must remain distinct from reference-version
migration. The eight pending Course and Finance cases are not activated by this
work.

## Reproducibility limitation

The exact historical NTFS-junction creation command is unavailable. The packet
records the junction targets and confirms that no dependency installation or
upgrade occurred. A canonical forward-looking dependency setup must be
documented and tested before activation-level reproducibility is claimed.

Historical v1 captures, recipes, approvals, source digests, and activation
records remain immutable and continue to be the active references until a
separately reviewed and explicitly authorized migration occurs.
