import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";

export const CHECKOUT_ARIA_STATE_TARGETS = Object.freeze({
  navigationProducts: "checkout.navigation.products",
  navigationCart: "checkout.navigation.cart",
});

const ARIA_CURRENT_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.productsNavCurrentOnCart]: Object.freeze({
    [CHECKOUT_ARIA_STATE_TARGETS.navigationProducts]: Object.freeze({
      cart: "page",
    }),
    [CHECKOUT_ARIA_STATE_TARGETS.navigationCart]: Object.freeze({
      cart: null,
    }),
  }),
});

export function resolveAriaStateEffects(activeSeeds = []) {
  const ariaCurrentOverrides = {};

  for (const seedId of activeSeeds) {
    const overrides = ARIA_CURRENT_OVERRIDES_BY_SEED[seedId];
    if (!overrides) {
      continue;
    }

    for (const [targetId, routeOverrides] of Object.entries(overrides)) {
      ariaCurrentOverrides[targetId] = Object.freeze({
        ...(ariaCurrentOverrides[targetId] ?? {}),
        ...routeOverrides,
      });
    }
  }

  if (Object.keys(ariaCurrentOverrides).length === 0) {
    return Object.freeze({});
  }

  return Object.freeze({
    ariaCurrentOverrides: Object.freeze(ariaCurrentOverrides),
  });
}

export function getAriaCurrentOverride(ariaStateEffects, targetId, routeId) {
  const routeOverrides =
    ariaStateEffects?.ariaCurrentOverrides?.[targetId] ?? {};

  if (Object.hasOwn(routeOverrides, routeId)) {
    return routeOverrides[routeId];
  }

  return undefined;
}
