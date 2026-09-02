import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";
import { hasActiveSeed } from "../profiles.js";

export function resolvePaymentEffects(activeSeeds = []) {
  const effects = {};

  if (
    hasActiveSeed(
      activeSeeds,
      CHECKOUT_BENCHMARK_SEEDS.paymentCardNumberBeforeCardholderFocus,
    )
  ) {
    effects.cardNumberBeforeCardholderFocus = true;
  }

  return Object.freeze(effects);
}
