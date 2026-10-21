import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";

export const CHECKOUT_FORM_LABEL_TARGETS = Object.freeze({
  addressCity: "checkout.address.city",
  addressEmail: "checkout.address.email",
  paymentCardNumber: "checkout.payment.cardNumber",
  paymentSecurityCode: "checkout.payment.securityCode",
});

const FORM_LABEL_TEXT_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.addressCityLabelState]: Object.freeze({
    [CHECKOUT_FORM_LABEL_TARGETS.addressCity]: "State",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.addressEmailLabelFullName]: Object.freeze({
    [CHECKOUT_FORM_LABEL_TARGETS.addressEmail]: "Full name",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.paymentCardNumberLabelStreetAddress]: Object.freeze({
    [CHECKOUT_FORM_LABEL_TARGETS.paymentCardNumber]: "Street address",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.paymentCardNumberSecurityCodeLabelSwap]:
    Object.freeze({
      [CHECKOUT_FORM_LABEL_TARGETS.paymentCardNumber]: "Security code",
      [CHECKOUT_FORM_LABEL_TARGETS.paymentSecurityCode]: "Card number",
    }),
});

export function resolveFormLabelEffects(activeSeeds = []) {
  const formLabelTextOverrides = {};

  for (const seedId of activeSeeds) {
    const textOverrides = FORM_LABEL_TEXT_OVERRIDES_BY_SEED[seedId];
    if (textOverrides) {
      Object.assign(formLabelTextOverrides, textOverrides);
    }
  }

  if (Object.keys(formLabelTextOverrides).length === 0) {
    return Object.freeze({});
  }

  return Object.freeze({
    formLabelTextOverrides: Object.freeze(formLabelTextOverrides),
  });
}

export function getFormLabelTextOverride(formLabelEffects, targetId) {
  const formLabelTextOverrides =
    formLabelEffects?.formLabelTextOverrides ?? {};
  return formLabelTextOverrides[targetId] ?? undefined;
}
