import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";
import { hasActiveSeed } from "../profiles.js";

export function resolveProductsEffects(activeSeeds = []) {
  const effects = {};

  if (
    hasActiveSeed(
      activeSeeds,
      CHECKOUT_BENCHMARK_SEEDS.deskLampAddButtonNameRemove,
    )
  ) {
    effects.deskLampAddButtonAccessibleName = "Remove Desk lamp";
  }

  return Object.freeze(effects);
}
