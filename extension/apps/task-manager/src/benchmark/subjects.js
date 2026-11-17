function subject(id, testId, description, validationTarget = testId) {
  if (Array.isArray(validationTarget)) {
    return Object.freeze({
      id,
      testId,
      description,
      validationTargetTestIds: Object.freeze([...validationTarget]),
    });
  }
  return Object.freeze({ id, testId, description, validationTargetTestId: validationTarget });
}

function documentSubject(id, description) {
  return Object.freeze({
    id,
    testId: "task-manager-app",
    description,
    validationTargetDomPath: "document>html[0]",
  });
}

export const TASK_MANAGER_SUBJECTS = Object.freeze({
  document: documentSubject(
    "taskManager.document",
    "Task Manager document root.",
  ),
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
  tasks: Object.freeze({
    activePanel: subject(
      "taskManager.tasks.activePanel",
      "task-view-active",
      "Named region containing the Active tasks view.",
    ),
    outlineSlidesPriorityIcon: subject(
      "taskManager.tasks.outlineSlidesPriorityIcon",
      "task-priority-icon-task-outline-slides",
      "Priority illustration beside the Prepare slide outline task.",
      [
        "task-priority-icon-task-outline-slides",
        "task-task-outline-slides",
      ],
    ),
  }),
  completed: Object.freeze({
    emptyIllustration: subject(
      "taskManager.completed.emptyIllustration",
      "empty-state-illustration",
      "Illustration in the completed-tasks empty state.",
    ),
  }),
});

export const TASK_MANAGER_SUBJECT_LIST = Object.freeze([
  TASK_MANAGER_SUBJECTS.document,
  TASK_MANAGER_SUBJECTS.createDialog.saveButton,
  TASK_MANAGER_SUBJECTS.filters.activeLink,
  TASK_MANAGER_SUBJECTS.tasks.activePanel,
  TASK_MANAGER_SUBJECTS.tasks.outlineSlidesPriorityIcon,
  TASK_MANAGER_SUBJECTS.completed.emptyIllustration,
]);

export const TASK_MANAGER_SUBJECT_BY_ID = Object.freeze(
  Object.fromEntries(TASK_MANAGER_SUBJECT_LIST.map((item) => [item.id, item])),
);
