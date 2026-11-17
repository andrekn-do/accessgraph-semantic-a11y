import { EmptyState } from "./EmptyState.jsx";
import { TaskItem } from "./TaskItem.jsx";

export function TaskList({
  filterId,
  tasks,
  emptyStateTitleOverride,
  emptyStateDescriptionOverride,
  emptyStateIllustrationAlt,
  emptyStateIllustrationSrc,
  activeSemanticSeeds = [],
  outlineSlidesPriorityIconAlt,
  canToggleCompletion,
  onOpenEdit,
  onOpenDelete,
  onToggleCompletion,
}) {
  if (tasks.length === 0) {
    return (
      <EmptyState
        filterId={filterId}
        titleOverride={emptyStateTitleOverride}
        descriptionOverride={emptyStateDescriptionOverride}
        illustrationAlt={emptyStateIllustrationAlt}
        illustrationSrc={emptyStateIllustrationSrc}
      />
    );
  }

  return (
    <ul className="task-list" data-testid="task-list">
      {tasks.map((task) => (
        <TaskItem
          key={task.id}
          task={task}
          activeSemanticSeeds={activeSemanticSeeds}
          outlineSlidesPriorityIconAlt={outlineSlidesPriorityIconAlt}
          canToggleCompletion={canToggleCompletion}
          onOpenEdit={onOpenEdit}
          onOpenDelete={onOpenDelete}
          onToggleCompletion={onToggleCompletion}
        />
      ))}
    </ul>
  );
}
