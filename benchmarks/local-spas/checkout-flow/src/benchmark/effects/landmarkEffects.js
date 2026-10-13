import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";

export const CHECKOUT_LANDMARK_TARGETS = Object.freeze({
  navigationRoutes: "checkout.navigation.routes",
  productsFeaturedRegion: "checkout.products.featuredRegion",
  footerSite: "checkout.footer.site",
});

const LANDMARK_ACCESSIBLE_NAME_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.navigationRoutesAccessibleNameOrderTotals]:
    Object.freeze({
      [CHECKOUT_LANDMARK_TARGETS.navigationRoutes]: "Order totals",
    }),
  [CHECKOUT_BENCHMARK_SEEDS.productsFeaturedRegionAccessibleNameCheckoutRoutes]:
    Object.freeze({
      [CHECKOUT_LANDMARK_TARGETS.productsFeaturedRegion]: "Checkout routes",
    }),
  [CHECKOUT_BENCHMARK_SEEDS.footerContentinfoAccessibleNameCheckoutRoutes]:
    Object.freeze({
      [CHECKOUT_LANDMARK_TARGETS.footerSite]: "Checkout routes",
    }),
});

export function resolveLandmarkEffects(activeSeeds = []) {
  const landmarkAccessibleNameOverrides = {};

  for (const seedId of activeSeeds) {
    const accessibleNameOverrides =
      LANDMARK_ACCESSIBLE_NAME_OVERRIDES_BY_SEED[seedId];
    if (accessibleNameOverrides) {
      Object.assign(landmarkAccessibleNameOverrides, accessibleNameOverrides);
    }
  }

  if (Object.keys(landmarkAccessibleNameOverrides).length === 0) {
    return Object.freeze({});
  }

  return Object.freeze({
    landmarkAccessibleNameOverrides: Object.freeze(
      landmarkAccessibleNameOverrides,
    ),
  });
}

export function getLandmarkAccessibleNameOverride(landmarkEffects, targetId) {
  const landmarkAccessibleNameOverrides =
    landmarkEffects?.landmarkAccessibleNameOverrides ?? {};
  return landmarkAccessibleNameOverrides[targetId] ?? undefined;
}
