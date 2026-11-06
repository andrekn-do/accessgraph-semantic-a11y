import {
  COURSE_BENCHMARK_SEEDS,
  COURSE_BENCHMARK_SEED_IDS,
  resolveCourseSeedIds,
} from "./seeds.js";

export const COURSE_PROFILE_GLOBAL = "__ACCESSGRAPH_COURSE_PORTAL_PROFILE__";
export const COURSE_CLEAN_PROFILE = "course-portal-clean";

const S = COURSE_BENCHMARK_SEEDS;

export const COURSE_PROFILES = Object.freeze({
  [COURSE_CLEAN_PROFILE]: Object.freeze([]),
  "course-portal-cp-sem-001": Object.freeze([S.lesson1CaptionRegionCountThree]),
  "course-portal-cp-sem-002": Object.freeze([S.lesson1CaptionAxisNegationDropped]),
  "course-portal-cp-sem-003": Object.freeze([S.lesson1CaptionDeadlineMonday]),
  "course-portal-cp-sem-004": Object.freeze([S.lesson1CaptionTallestBarSouth]),
  "course-portal-cp-sem-005": Object.freeze([S.lesson2CaptionMedianDefinitionMean]),
  "course-portal-cp-sem-006": Object.freeze([S.lesson2CaptionOutlierConditionDropped]),
  "course-portal-cp-sem-007": Object.freeze([S.playerCaptionsKeptAfterLessonChange]),
  "course-portal-cp-sem-008": Object.freeze([S.quiz1ScoreHeadersAddDueDate]),
  "course-portal-cp-sem-011": Object.freeze([S.scoreWeightHeaderIdsSwapped]),
  "course-portal-cp-sem-012": Object.freeze([S.wednesdayAfternoonSessionHeadersMorning]),
  "course-portal-cp-sem-013": Object.freeze([S.syllabusModule2ControlsModule3Panel]),
  "course-portal-cp-sem-014": Object.freeze([S.sortNewestOrdersByRating]),
  "course-portal-cp-sem-015": Object.freeze([S.languageOptionSpanishNamedPortuguese]),
  "course-portal-cp-sem-016": Object.freeze([S.outlineLesson2NamedLesson4]),
  "course-portal-cp-sem-017": Object.freeze([S.carouselTab2NamedStatistics]),
  "course-portal-cp-sem-018": Object.freeze([S.studyHoursChartAltTrendReversed]),
  "course-portal-cp-sem-019": Object.freeze([S.instructorPortraitAltDanielWeber]),
  "course-portal-cp-sem-020": Object.freeze([S.statisticsBannerAltDataAnalysis]),
  "course-portal-cp-sem-021": Object.freeze([S.processDiagramAltReversed]),
  "course-portal-cp-sem-022": Object.freeze([S.helpScreenshotAltGradebook]),
  "course-portal-cp-sem-023": Object.freeze([S.statisticsPageTitleDataAnalysis]),
  "course-portal-cp-sem-024": Object.freeze([S.lesson2PageKeepsPreviousTitle]),
  "course-portal-cp-sem-025": Object.freeze([S.springTermTitleAutumn]),
  "course-portal-cp-sem-026": Object.freeze([S.helpPageTitleNotFound]),
  "course-portal-cp-sem-027": Object.freeze([S.courseSearchLandmarkNewsletter]),
  "course-portal-cp-sem-028": Object.freeze([S.enrollFormLandmarkPayment]),
  "course-portal-cp-sem-029": Object.freeze([S.videoRegionNamedCourseReviews]),
  "course-portal-cp-sem-031": Object.freeze([S.exampleSentenceLangPortuguese]),
  "course-portal-cp-sem-032": Object.freeze([S.vocabLibraryLanguagesSwapped]),
  "course-portal-cp-sem-033": Object.freeze([S.lessonTranscriptLangSpanish]),
  "course-portal-cp-sem-034": Object.freeze([S.skipLinkTargetsFooter]),
  "course-portal-cp-sem-035": Object.freeze([S.emailSupportLinkPhoneScheme]),
  "course-portal-cp-sem-036": Object.freeze([S.tocAssessmentTargetsSchedule]),
  "course-portal-cp-sem-037": Object.freeze([S.muteButtonNamedFullscreen]),
  "course-portal-cp-sem-038": Object.freeze([S.carouselArrowNamesSwapped]),
  "course-portal-cp-sem-039": Object.freeze([S.leaveDialogCancelLeavesCourse]),
});

export function resolveCourseProfile(
  profileId = getConfiguredCourseProfileId(),
  profiles = COURSE_PROFILES,
  knownSeedIds = COURSE_BENCHMARK_SEED_IDS,
) {
  if (profileId === null || profileId === undefined || profileId === "") {
    return Object.freeze([]);
  }

  if (
    typeof profileId !== "string" ||
    !Object.prototype.hasOwnProperty.call(profiles, profileId)
  ) {
    throw new Error(`Unknown course portal benchmark profile: ${String(profileId)}`);
  }

  return resolveCourseSeedIds(profiles[profileId], knownSeedIds);
}

export function getConfiguredCourseProfileId() {
  if (
    typeof window === "undefined" ||
    typeof window[COURSE_PROFILE_GLOBAL] !== "string"
  ) {
    return "";
  }

  return window[COURSE_PROFILE_GLOBAL];
}
