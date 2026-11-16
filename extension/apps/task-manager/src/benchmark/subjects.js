function subject(id, testId, description, validationTarget = testId) {
  return Object.freeze({ id, testId, description, validationTargetTestId: validationTarget });
}

export const TASK_MANAGER_SUBJECTS = Object.freeze({
  createDialog: Object.freeze({
    saveButton: subject(
      "taskManager.createDialog.saveButton",
      "create-task-dialog-save",
      "Submit button in the Create task dialog.",
    ),
  }),
  filters: Object.freeze({
    activeLink: subject(
      "taskManager.filters.activeLink",
      "filter-active",
      "Navigation link for the Active tasks view.",
    ),
  }),
});

export const TASK_MANAGER_SUBJECT_LIST = Object.freeze([
  TASK_MANAGER_SUBJECTS.createDialog.saveButton,
  TASK_MANAGER_SUBJECTS.filters.activeLink,
]);

export const TASK_MANAGER_SUBJECT_BY_ID = Object.freeze(
  Object.fromEntries(TASK_MANAGER_SUBJECT_LIST.map((item) => [item.id, item])),
);
