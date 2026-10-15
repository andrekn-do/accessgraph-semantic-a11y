import { AVAILABILITY, SERVICES } from "../data/fixtures.js";

export function getServiceById(serviceId) {
  return SERVICES.find((service) => service.id === serviceId) ?? null;
}

export function getAvailabilityForDate(date) {
  return AVAILABILITY[date] ?? [];
}

export function isSupportedFixtureDate(date) {
  return Boolean(AVAILABILITY[date]);
}

export function getSlotByTime(date, time) {
  return getAvailabilityForDate(date).find((slot) => slot.time === time) ?? null;
}

export function isAvailableSlot(date, time) {
  return Boolean(getSlotByTime(date, time)?.available);
}

export function formatFixtureDate(date) {
  if (!date) {
    return "No date selected";
  }

  if (date === "2026-06-16") {
    return "June 16, 2026";
  }

  if (date === "2026-06-18") {
    return "June 18, 2026";
  }

  return date;
}

export function formatSlotForTestId(time) {
  return time.replace(":", "");
}
