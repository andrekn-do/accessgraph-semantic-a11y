import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";

export const CHECKOUT_WIDGET_TARGETS = Object.freeze({
  productsDeskAccessoriesCategoryTab:
    "checkout.products.categoryTabs.deskAccessories",
});

const WIDGET_TEXT_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.deskAccessoriesTabTextFishingSupplies]:
    Object.freeze({
      [CHECKOUT_WIDGET_TARGETS.productsDeskAccessoriesCategoryTab]:
        "Fishing supplies",
    }),
  [CHECKOUT_BENCHMARK_SEEDS.deskAccessoriesTabTextStationery]:
    Object.freeze({
      [CHECKOUT_WIDGET_TARGETS.productsDeskAccessoriesCategoryTab]: "Stationery",
    }),
  [CHECKOUT_BENCHMARK_SEEDS
    .deskAccessoriesTabTextFishingSuppliesAccessibleNameDeskAccessories]:
    Object.freeze({
      [CHECKOUT_WIDGET_TARGETS.productsDeskAccessoriesCategoryTab]:
        "Fishing supplies",
    }),
});

const WIDGET_ACCESSIBLE_NAME_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.deskAccessoriesTabAccessibleNameFishingSupplies]:
    Object.freeze({
      [CHECKOUT_WIDGET_TARGETS.productsDeskAccessoriesCategoryTab]:
        "Fishing supplies",
    }),
  [CHECKOUT_BENCHMARK_SEEDS
    .deskAccessoriesTabTextFishingSuppliesAccessibleNameDeskAccessories]:
    Object.freeze({
      [CHECKOUT_WIDGET_TARGETS.productsDeskAccessoriesCategoryTab]:
        "Desk accessories",
    }),
});

export function resolveWidgetEffects(activeSeeds = []) {
  const widgetAccessibleNameOverrides = {};
  const widgetTextOverrides = {};

  for (const seedId of activeSeeds) {
    const accessibleNameOverrides =
      WIDGET_ACCESSIBLE_NAME_OVERRIDES_BY_SEED[seedId];
    if (accessibleNameOverrides) {
      Object.assign(widgetAccessibleNameOverrides, accessibleNameOverrides);
    }

    const textOverrides = WIDGET_TEXT_OVERRIDES_BY_SEED[seedId];
    if (textOverrides) {
      Object.assign(widgetTextOverrides, textOverrides);
    }
  }

  if (
    Object.keys(widgetAccessibleNameOverrides).length === 0 &&
    Object.keys(widgetTextOverrides).length === 0
  ) {
    return Object.freeze({});
  }

  const effects = {};

  if (Object.keys(widgetAccessibleNameOverrides).length > 0) {
    effects.widgetAccessibleNameOverrides = Object.freeze(
      widgetAccessibleNameOverrides,
    );
  }

  if (Object.keys(widgetTextOverrides).length > 0) {
    effects.widgetTextOverrides = Object.freeze(widgetTextOverrides);
  }

  return Object.freeze(effects);
}

export function getWidgetAccessibleNameOverride(widgetEffects, targetId) {
  const widgetAccessibleNameOverrides =
    widgetEffects?.widgetAccessibleNameOverrides ?? {};
  return widgetAccessibleNameOverrides[targetId] ?? undefined;
}

export function getWidgetTextOverride(widgetEffects, targetId) {
  const widgetTextOverrides = widgetEffects?.widgetTextOverrides ?? {};
  return widgetTextOverrides[targetId] ?? undefined;
}
