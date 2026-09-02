import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";
import { hasActiveSeed } from "../profiles.js";

export function resolveAddressEffects(activeSeeds = []) {
  const effects = {};

  if (
    hasActiveSeed(
      activeSeeds,
      CHECKOUT_BENCHMARK_SEEDS.streetAutocompleteEmail,
    )
  ) {
    effects.streetAutocomplete = "email";
  }

  if (
    hasActiveSeed(
      activeSeeds,
      CHECKOUT_BENCHMARK_SEEDS.addressPostalCodeColorOnlyValidation,
    )
  ) {
    effects.suppressPostalCodeValidationText = true;
  }

  return Object.freeze(effects);
}
