import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";
import { hasActiveSeed } from "../profiles.js";
import { getProductsCopyForLanguage } from "../../content/productsCopy.js";

const PRODUCT_IMAGE_ALT_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.deskLampImageAltDog]: Object.freeze({
    "prod-desk-lamp": "A dog",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.deskLampImageAltFloorLamp]: Object.freeze({
    "prod-desk-lamp": "Floor lamp",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.deskLampImageAltUserProfileAvatar]: Object.freeze({
    "prod-desk-lamp": "User profile avatar",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.deskLampImageAltPurpleDeskLamp]: Object.freeze({
    "prod-desk-lamp": "Purple desk lamp",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.deskLampImageAltTwoDeskLamps]: Object.freeze({
    "prod-desk-lamp": "Two desk lamps",
  }),
});

const PRODUCT_CONTENT_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.productsPageSpanishContentEnglishRoot]:
    getProductsCopyForLanguage("es"),
});

export function resolveProductsEffects(activeSeeds = []) {
  const effects = {};
  const imageAltOverrides = {};
  let productsContentOverrides = null;

  if (
    hasActiveSeed(
      activeSeeds,
      CHECKOUT_BENCHMARK_SEEDS.deskLampAddButtonNameRemove,
    )
  ) {
    effects.deskLampAddButtonAccessibleName = "Remove Desk lamp";
  }

  for (const seedId of activeSeeds) {
    const overrides = PRODUCT_IMAGE_ALT_OVERRIDES_BY_SEED[seedId];
    if (overrides) {
      Object.assign(imageAltOverrides, overrides);
    }

    const contentOverrides = PRODUCT_CONTENT_OVERRIDES_BY_SEED[seedId];
    if (contentOverrides) {
      productsContentOverrides = contentOverrides;
    }
  }

  if (Object.keys(imageAltOverrides).length > 0) {
    effects.imageAltOverrides = Object.freeze(imageAltOverrides);
  }
  if (productsContentOverrides) {
    effects.productsContentOverrides = productsContentOverrides;
  }

  return Object.freeze(effects);
}
