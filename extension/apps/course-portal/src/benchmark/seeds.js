export const COURSE_BENCHMARK_SEEDS = Object.freeze({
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
