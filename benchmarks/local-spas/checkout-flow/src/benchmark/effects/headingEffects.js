import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";

export const CHECKOUT_HEADING_TARGETS = Object.freeze({
  productsPageHeading: "checkout.products.pageHeading",
  cartPageHeading: "checkout.cart.pageHeading",
  productsFeaturedProductsHeading:
    "checkout.products.featuredProductsHeading",
});

const HEADING_TEXT_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.productsPageHeadingInformation]: Object.freeze({
    [CHECKOUT_HEADING_TARGETS.productsPageHeading]: "Information",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.productsPageHeadingPaymentDetails]: Object.freeze({
    [CHECKOUT_HEADING_TARGETS.productsPageHeading]: "Payment details",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.productsPageHeadingFishingTechniques]: Object.freeze({
    [CHECKOUT_HEADING_TARGETS.productsPageHeading]: "Fishing techniques",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.productsFeaturedHeadingDetails]: Object.freeze({
    [CHECKOUT_HEADING_TARGETS.productsFeaturedProductsHeading]: "Details",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.productsFeaturedHeadingOrderSummary]: Object.freeze({
    [CHECKOUT_HEADING_TARGETS.productsFeaturedProductsHeading]: "Order summary",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.productsFeaturedHeadingWeatherForecast]: Object.freeze({
    [CHECKOUT_HEADING_TARGETS.productsFeaturedProductsHeading]: "Weather forecast",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.productsFeaturedHeadingDeskLamps]: Object.freeze({
    [CHECKOUT_HEADING_TARGETS.productsFeaturedProductsHeading]: "Desk lamps",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.cartPageHeadingProducts]: Object.freeze({
    [CHECKOUT_HEADING_TARGETS.cartPageHeading]: "Products",
  }),
});

export function resolveHeadingEffects(activeSeeds = []) {
  const headingTextOverrides = {};

  for (const seedId of activeSeeds) {
    const textOverrides = HEADING_TEXT_OVERRIDES_BY_SEED[seedId];
    if (textOverrides) {
      Object.assign(headingTextOverrides, textOverrides);
    }
  }

  if (Object.keys(headingTextOverrides).length === 0) {
    return Object.freeze({});
  }

  return Object.freeze({
    headingTextOverrides: Object.freeze(headingTextOverrides),
  });
}

export function getHeadingTextOverride(headingEffects, targetId) {
  const headingTextOverrides = headingEffects?.headingTextOverrides ?? {};
  return headingTextOverrides[targetId] ?? undefined;
}
