import {
  BOOKING_BENCHMARK_SEED_IDS,
  resolveBookingSeedIds,
} from "./seeds.js";

export const BOOKING_PROFILE_GLOBAL = "__ACCESSGRAPH_BOOKING_PROFILE__";
export const BOOKING_CLEAN_PROFILE = "booking-clean";

export const BOOKING_PROFILES = Object.freeze({
  [BOOKING_CLEAN_PROFILE]: Object.freeze([]),
});

export function resolveBookingProfile(
  profileId = getConfiguredBookingProfileId(),
  profiles = BOOKING_PROFILES,
  knownSeedIds = BOOKING_BENCHMARK_SEED_IDS,
) {
  if (profileId === null || profileId === undefined || profileId === "") {
    return Object.freeze([]);
  }

  if (
    typeof profileId !== "string" ||
    !Object.prototype.hasOwnProperty.call(profiles, profileId)
  ) {
    throw new Error(`Unknown Booking benchmark profile: ${String(profileId)}`);
  }

  return resolveBookingSeedIds(profiles[profileId], knownSeedIds);
}

export function getConfiguredBookingProfileId() {
  if (
    typeof window === "undefined" ||
    typeof window[BOOKING_PROFILE_GLOBAL] !== "string"
  ) {
    return "";
  }

  return window[BOOKING_PROFILE_GLOBAL];
}
