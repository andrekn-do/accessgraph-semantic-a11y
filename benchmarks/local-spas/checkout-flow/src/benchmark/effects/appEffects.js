import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";

export const DEFAULT_ROOT_LANG = "en";

const ROOT_LANG_OVERRIDES_BY_ROUTE_AND_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.productsPageRootLangDanish]: Object.freeze({
    products: "da",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.cartPageRootLangDanish]: Object.freeze({
    cart: "da",
  }),
});

export function resolveAppEffects(activeSeeds = []) {
  const rootLangByRoute = {};

  for (const seedId of activeSeeds) {
    const overrides = ROOT_LANG_OVERRIDES_BY_ROUTE_AND_SEED[seedId];
    if (overrides) {
      Object.assign(rootLangByRoute, overrides);
    }
  }

  return Object.freeze({
    rootLang: DEFAULT_ROOT_LANG,
    rootLangByRoute: Object.freeze(rootLangByRoute),
  });
}

export function resolveRootLangForRoute(appEffects, routeId) {
  const rootLangByRoute = appEffects.rootLangByRoute ?? {};
  return rootLangByRoute[routeId] ?? appEffects.rootLang ?? DEFAULT_ROOT_LANG;
}
