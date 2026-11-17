import {
  TASK_MANAGER_BENCHMARK_SEEDS,
  TASK_MANAGER_BENCHMARK_SEED_IDS,
  resolveTaskManagerSeedIds,
} from "./seeds.js";

export const TASK_MANAGER_CLEAN_PROFILE = null;
export const TASK_MANAGER_TM_SEM_101_PROFILE = "task-manager-tm-sem-101";
export const TASK_MANAGER_TM_SEM_102_PROFILE = "task-manager-tm-sem-102";
export const TASK_MANAGER_TM_SEM_010_PROFILE = "task-manager-tm-sem-010";
export const TASK_MANAGER_TM_SEM_107_PROFILE = "task-manager-tm-sem-107";
export const TASK_MANAGER_TM_SEM_109_PROFILE = "task-manager-tm-sem-109";
export const TASK_MANAGER_TM_SEM_103_PROFILE = "task-manager-tm-sem-103";

export const TASK_MANAGER_PROFILES = Object.freeze({
  [TASK_MANAGER_TM_SEM_101_PROFILE]: Object.freeze([
    TASK_MANAGER_BENCHMARK_SEEDS.createDialogSaveNameDelete,
  ]),
  [TASK_MANAGER_TM_SEM_102_PROFILE]: Object.freeze([
    TASK_MANAGER_BENCHMARK_SEEDS.activeFilterNameCompleted,
  ]),
  [TASK_MANAGER_TM_SEM_010_PROFILE]: Object.freeze([
    TASK_MANAGER_BENCHMARK_SEEDS.completedEmptyIllustrationAltActive,
  ]),
  [TASK_MANAGER_TM_SEM_107_PROFILE]: Object.freeze([
    TASK_MANAGER_BENCHMARK_SEEDS.allRouteDocumentLangFr,
  ]),
  [TASK_MANAGER_TM_SEM_109_PROFILE]: Object.freeze([
    TASK_MANAGER_BENCHMARK_SEEDS.activePanelNameCompleted,
  ]),
  [TASK_MANAGER_TM_SEM_103_PROFILE]: Object.freeze([
    TASK_MANAGER_BENCHMARK_SEEDS.outlineSlidesPriorityIconAltShoppingCart,
  ]),
});

export function isTaskManagerDevelopmentProfile(profileId) {
  return (
    profileId === TASK_MANAGER_CLEAN_PROFILE ||
    (typeof profileId === "string" &&
      Object.prototype.hasOwnProperty.call(TASK_MANAGER_PROFILES, profileId))
  );
}

export function resolveTaskManagerProfile(
  profileId,
  profiles = TASK_MANAGER_PROFILES,
  knownSeedIds = TASK_MANAGER_BENCHMARK_SEED_IDS,
) {
  if (profileId === TASK_MANAGER_CLEAN_PROFILE) {
    return Object.freeze([]);
  }
  if (
    typeof profileId !== "string" ||
    !Object.prototype.hasOwnProperty.call(profiles, profileId)
  ) {
    throw new Error(`Unknown Task Manager benchmark profile: ${String(profileId)}`);
  }
  return resolveTaskManagerSeedIds(profiles[profileId], knownSeedIds);
}
