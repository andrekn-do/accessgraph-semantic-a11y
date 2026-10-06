export const CHECKOUT_BENCHMARK_SEEDS = Object.freeze({
  streetAutocompleteEmail: "co-sem-001",
  deskLampAddButtonNameRemove: "co-sem-002",
  deskLampImageAltDog: "co-sem-006",
  deskLampImageAltFloorLamp: "co-sem-007",
  deskLampImageAltUserProfileAvatar: "co-sem-008",
  deskLampImageAltPurpleDeskLamp: "co-sem-009",
  deskLampImageAltTwoDeskLamps: "co-sem-010",
  productsPageRootLangDanish: "co-sem-011",
  productsPageSpanishContentEnglishRoot: "co-sem-012",
  cartPageRootLangDanish: "co-sem-013",
  cartPageSpanishContentEnglishRoot: "co-sem-014",
  productsLanguageSwitchSpanishRootStale: "co-sem-015",
  productsDescriptionLangFrench: "co-sem-016",
  productsCartSummaryLangGerman: "co-sem-017",
  cartDescriptionLangFrench: "co-sem-018",
  productsDescriptionSpanishLocalLangStaleEnglish: "co-sem-019",
  cartNavLinkTextWeatherForecast: "co-sem-020",
  cartNavLinkAccessibleNameWeatherForecast: "co-sem-021",
  cartNavLinkTextShippingAddress: "co-sem-023",
  cartNavLinkAccessibleNameShippingAddress: "co-sem-024",
  supportReturnsLinkTextShippingInformation: "co-sem-027",
  notebookSetAddButtonTextWeatherForecast: "co-sem-028",
  notebookSetAddButtonAccessibleNameWeatherForecast: "co-sem-029",
  notebookSetAddButtonTextRemove: "co-sem-031",
  notebookSetAddButtonAccessibleNameRemove: "co-sem-032",
  notebookSetAddButtonTextAddCableOrganizer: "co-sem-035",
  deskAccessoriesTabTextFishingSupplies: "co-sem-036",
  deskAccessoriesTabTextStationery: "co-sem-037",
  deskAccessoriesTabAccessibleNameFishingSupplies: "co-sem-038",
  productsPageHeadingPaymentDetails: "co-sem-041",
  productsPageHeadingFishingTechniques: "co-sem-042",
  productsFeaturedHeadingOrderSummary: "co-sem-044",
  productsFeaturedHeadingWeatherForecast: "co-sem-045",
  cartPageHeadingProducts: "co-sem-047",
  navigationRoutesAccessibleNameOrderTotals: "co-sem-052",
  paymentCardNumberSecurityCodeLabelSwap: "co-sem-086",
  addressEmailLabelFullName: "co-sem-087",
  paymentCardNumberLabelStreetAddress: "co-sem-088",
  cartDeliveryEstimateOpensShippingInformation: "co-sem-089",
});

export const CHECKOUT_BENCHMARK_SEED_IDS = Object.freeze(
  Object.values(CHECKOUT_BENCHMARK_SEEDS),
);

export function isCheckoutBenchmarkSeed(seedId) {
  return CHECKOUT_BENCHMARK_SEED_IDS.includes(seedId);
}
