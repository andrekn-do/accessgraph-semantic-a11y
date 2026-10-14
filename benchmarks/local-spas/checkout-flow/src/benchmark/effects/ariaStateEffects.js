import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";

export const CHECKOUT_ARIA_STATE_TARGETS = Object.freeze({
  navigationProducts: "checkout.navigation.products",
  navigationCart: "checkout.navigation.cart",
  productsDeskAccessoriesCategoryTab:
    "checkout.products.categoryTabs.deskAccessories",
  productsOfficeSuppliesCategoryTab:
    "checkout.products.categoryTabs.officeSupplies",
  cartDeliveryEstimate: "checkout.cart.deliveryEstimate",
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

const ARIA_SELECTED_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.productsDeskAccessoriesTabSelectedFalse]: Object.freeze({
    [CHECKOUT_ARIA_STATE_TARGETS.productsDeskAccessoriesCategoryTab]: false,
  }),
  [CHECKOUT_BENCHMARK_SEEDS.productsTabSelectionStaleAfterOffice]: Object.freeze({
    [CHECKOUT_ARIA_STATE_TARGETS.productsDeskAccessoriesCategoryTab]: true,
    [CHECKOUT_ARIA_STATE_TARGETS.productsOfficeSuppliesCategoryTab]: false,
  }),
});

const ARIA_EXPANDED_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.cartDeliveryEstimateExpandedDeclaredCollapsed]:
    Object.freeze({
      [CHECKOUT_ARIA_STATE_TARGETS.cartDeliveryEstimate]: false,
    }),
  [CHECKOUT_BENCHMARK_SEEDS.cartDeliveryEstimateCollapsedDeclaredExpanded]:
    Object.freeze({
      [CHECKOUT_ARIA_STATE_TARGETS.cartDeliveryEstimate]: true,
    }),
});

export function resolveAriaStateEffects(activeSeeds = []) {
  const ariaCurrentOverrides = {};
  const ariaSelectedOverrides = {};
  const ariaExpandedOverrides = {};

  for (const seedId of activeSeeds) {
    const currentOverrides = ARIA_CURRENT_OVERRIDES_BY_SEED[seedId];
    if (currentOverrides) {
      for (const [targetId, routeOverrides] of Object.entries(currentOverrides)) {
        ariaCurrentOverrides[targetId] = Object.freeze({
          ...(ariaCurrentOverrides[targetId] ?? {}),
          ...routeOverrides,
        });
      }
    }

    const selectedOverrides = ARIA_SELECTED_OVERRIDES_BY_SEED[seedId];
    if (selectedOverrides) {
      for (const [targetId, declaredSelected] of Object.entries(
        selectedOverrides,
      )) {
        ariaSelectedOverrides[targetId] = declaredSelected;
      }
    }

    const expandedOverrides = ARIA_EXPANDED_OVERRIDES_BY_SEED[seedId];
    if (expandedOverrides) {
      for (const [targetId, declaredExpanded] of Object.entries(
        expandedOverrides,
      )) {
        ariaExpandedOverrides[targetId] = declaredExpanded;
      }
    }
  }

  const resolvedEffects = {};

  if (Object.keys(ariaCurrentOverrides).length > 0) {
    resolvedEffects.ariaCurrentOverrides = Object.freeze(ariaCurrentOverrides);
  }

  if (Object.keys(ariaSelectedOverrides).length > 0) {
    resolvedEffects.ariaSelectedOverrides = Object.freeze(ariaSelectedOverrides);
  }

  if (Object.keys(ariaExpandedOverrides).length > 0) {
    resolvedEffects.ariaExpandedOverrides = Object.freeze(ariaExpandedOverrides);
  }

  return Object.freeze(resolvedEffects);
}

export function getAriaCurrentOverride(ariaStateEffects, targetId, routeId) {
  const routeOverrides =
    ariaStateEffects?.ariaCurrentOverrides?.[targetId] ?? {};

  if (Object.hasOwn(routeOverrides, routeId)) {
    return routeOverrides[routeId];
  }

  return undefined;
}

export function getAriaSelectedOverride(ariaStateEffects, targetId) {
  const selectedOverrides = ariaStateEffects?.ariaSelectedOverrides ?? {};

  if (Object.hasOwn(selectedOverrides, targetId)) {
    return selectedOverrides[targetId];
  }

  return undefined;
}

export function getAriaExpandedOverride(ariaStateEffects, targetId) {
  const expandedOverrides = ariaStateEffects?.ariaExpandedOverrides ?? {};

  if (Object.hasOwn(expandedOverrides, targetId)) {
    return expandedOverrides[targetId];
  }

  return undefined;
}
