import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";

export const CHECKOUT_SEMANTIC_ELEMENT_TARGETS = Object.freeze({
  appStatusRegionCartUpdate: "checkout.app.statusRegion.cartUpdate",
  cartShippingInformationDialog: "checkout.cart.shippingInformationDialog",
});

const SEMANTIC_ROLE_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.statusRegionRoleSearch]: Object.freeze({
    [CHECKOUT_SEMANTIC_ELEMENT_TARGETS.appStatusRegionCartUpdate]: "search",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.statusRegionRoleArticle]: Object.freeze({
    [CHECKOUT_SEMANTIC_ELEMENT_TARGETS.appStatusRegionCartUpdate]: "article",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.shippingInformationDialogRoleArticle]: Object.freeze({
    [CHECKOUT_SEMANTIC_ELEMENT_TARGETS.cartShippingInformationDialog]: "article",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.shippingInformationDialogRoleStatus]: Object.freeze({
    [CHECKOUT_SEMANTIC_ELEMENT_TARGETS.cartShippingInformationDialog]: "status",
  }),
});

export function resolveSemanticElementEffects(activeSeeds = []) {
  const semanticRoleOverrides = {};

  for (const seedId of activeSeeds) {
    const roleOverrides = SEMANTIC_ROLE_OVERRIDES_BY_SEED[seedId];
    if (roleOverrides) {
      Object.assign(semanticRoleOverrides, roleOverrides);
    }
  }

  if (Object.keys(semanticRoleOverrides).length === 0) {
    return Object.freeze({});
  }

  return Object.freeze({
    semanticRoleOverrides: Object.freeze(semanticRoleOverrides),
  });
}

export function getSemanticRoleOverride(semanticElementEffects, targetId) {
  const semanticRoleOverrides =
    semanticElementEffects?.semanticRoleOverrides ?? {};
  return semanticRoleOverrides[targetId] ?? undefined;
}
