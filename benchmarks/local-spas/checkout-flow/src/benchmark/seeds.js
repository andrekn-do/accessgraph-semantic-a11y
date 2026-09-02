export const CHECKOUT_BENCHMARK_SEEDS = Object.freeze({
  streetAutocompleteEmail: "co-sem-001",
  deskLampAddButtonNameRemove: "co-sem-002",
  addressPostalCodeColorOnlyValidation: "co-sem-004",
  paymentCardNumberBeforeCardholderFocus: "co-sem-005",
});

export const CHECKOUT_BENCHMARK_SEED_IDS = Object.freeze(
  Object.values(CHECKOUT_BENCHMARK_SEEDS),
);

export function isCheckoutBenchmarkSeed(seedId) {
  return CHECKOUT_BENCHMARK_SEED_IDS.includes(seedId);
}
