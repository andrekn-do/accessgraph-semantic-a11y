export const COURSE_BENCHMARK_SEEDS = Object.freeze({
  lesson1CaptionRegionCountThree: "cp-sem-001",
  lesson1CaptionAxisNegationDropped: "cp-sem-002",
  lesson1CaptionDeadlineMonday: "cp-sem-003",
  lesson1CaptionTallestBarSouth: "cp-sem-004",
  lesson2CaptionMedianDefinitionMean: "cp-sem-005",
  lesson2CaptionOutlierConditionDropped: "cp-sem-006",
  playerCaptionsKeptAfterLessonChange: "cp-sem-007",
  quiz1ScoreHeadersAddDueDate: "cp-sem-008",
  scoreWeightHeaderIdsSwapped: "cp-sem-011",
  wednesdayAfternoonSessionHeadersMorning: "cp-sem-012",
  syllabusModule2ControlsModule3Panel: "cp-sem-013",
  sortNewestOrdersByRating: "cp-sem-014",
  languageOptionSpanishNamedPortuguese: "cp-sem-015",
  outlineLesson2NamedLesson4: "cp-sem-016",
  carouselTab2NamedStatistics: "cp-sem-017",
});

export const COURSE_BENCHMARK_SEED_IDS = Object.freeze(
  Object.values(COURSE_BENCHMARK_SEEDS),
);

export function resolveCourseSeedIds(
  requestedSeedIds,
  knownSeedIds = COURSE_BENCHMARK_SEED_IDS,
) {
  validateSeedIdList(knownSeedIds, "Course portal seed catalogue");
  validateSeedIdList(requestedSeedIds, "Course portal profile seed list");

  const knownSeeds = new Set(knownSeedIds);
  for (const seedId of requestedSeedIds) {
    if (!knownSeeds.has(seedId)) {
      throw new Error(`Unknown course portal benchmark seed: ${seedId}`);
    }
  }

  return Object.freeze([...requestedSeedIds]);
}

function validateSeedIdList(seedIds, label) {
  if (!Array.isArray(seedIds)) {
    throw new Error(`${label} must be an array.`);
  }

  const seenSeedIds = new Set();
  for (const seedId of seedIds) {
    if (typeof seedId !== "string" || seedId.length === 0) {
      throw new Error(`${label} contains an invalid seed ID.`);
    }

    if (seenSeedIds.has(seedId)) {
      throw new Error(`${label} contains duplicate seed ID: ${seedId}`);
    }

    seenSeedIds.add(seedId);
  }
}
