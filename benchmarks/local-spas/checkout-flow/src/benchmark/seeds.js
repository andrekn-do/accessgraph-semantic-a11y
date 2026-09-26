export const CHECKOUT_BENCHMARK_SEEDS = Object.freeze({
  streetAutocompleteEmail: "co-sem-001",
  deskLampAddButtonNameRemove: "co-sem-002",
  addressPostalCodeColorOnlyValidation: "co-sem-004",
  paymentCardNumberBeforeCardholderFocus: "co-sem-005",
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
  cartNavLinkTextWeatherForecastAccessibleNameCart: "co-sem-022",
  cartNavLinkTextShippingAddress: "co-sem-023",
  cartNavLinkAccessibleNameShippingAddress: "co-sem-024",
  cartNavLinkTextShippingAddressAccessibleNameCart: "co-sem-025",
  cartNavLinkTextClickHere: "co-sem-026",
  supportReturnsLinkTextShippingInformation: "co-sem-027",
  notebookSetAddButtonTextWeatherForecast: "co-sem-028",
  notebookSetAddButtonAccessibleNameWeatherForecast: "co-sem-029",
  notebookSetAddButtonTextWeatherForecastAccessibleNameAdd: "co-sem-030",
  notebookSetAddButtonTextRemove: "co-sem-031",
  notebookSetAddButtonAccessibleNameRemove: "co-sem-032",
  notebookSetAddButtonTextRemoveAccessibleNameAdd: "co-sem-033",
  notebookSetAddButtonTextSubmit: "co-sem-034",
  notebookSetAddButtonTextAddCableOrganizer: "co-sem-035",
  deskAccessoriesTabTextFishingSupplies: "co-sem-036",
  deskAccessoriesTabTextStationery: "co-sem-037",
  deskAccessoriesTabAccessibleNameFishingSupplies: "co-sem-038",
  deskAccessoriesTabTextFishingSuppliesAccessibleNameDeskAccessories:
    "co-sem-039",
  productsPageHeadingInformation: "co-sem-040",
  productsPageHeadingPaymentDetails: "co-sem-041",
  productsPageHeadingFishingTechniques: "co-sem-042",
  productsFeaturedHeadingDetails: "co-sem-043",
  productsFeaturedHeadingOrderSummary: "co-sem-044",
});

export const CHECKOUT_BENCHMARK_SEED_IDS = Object.freeze(
  Object.values(CHECKOUT_BENCHMARK_SEEDS),
);

export function isCheckoutBenchmarkSeed(seedId) {
  return CHECKOUT_BENCHMARK_SEED_IDS.includes(seedId);
}
