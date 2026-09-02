import { useRef, useState } from "react";
import { resolvePaymentEffects } from "../benchmark/effects/paymentEffects.js";
import { CartSummary } from "./CartSummary.jsx";
import { CheckoutProgress } from "./CheckoutProgress.jsx";

export const PAYMENT_FIELDS = [
  {
    name: "cardholder",
    label: "Cardholder name",
    testId: "payment-cardholder",
    autoComplete: "cc-name",
    type: "text",
  },
  {
    name: "cardNumber",
    label: "Card number",
    testId: "payment-card-number",
    autoComplete: "cc-number",
    inputMode: "numeric",
    type: "text",
  },
  {
    name: "expiry",
    label: "Expiry",
    testId: "payment-expiry",
    autoComplete: "cc-exp",
    inputMode: "numeric",
    type: "text",
  },
  {
    name: "securityCode",
    label: "Security code",
    testId: "payment-security-code",
    autoComplete: "cc-csc",
    inputMode: "numeric",
    type: "text",
  },
];

const INITIAL_PAYMENT_VALUES = PAYMENT_FIELDS.reduce((values, field) => {
  values[field.name] = "";
  return values;
}, {});

const REQUIRED_PAYMENT_STATUS = "Enter the required payment fields.";

export function PaymentPage({
  cartItems,
  activeSeeds = [],
  submittedAddress,
  onReturnToAddress,
  onStatus,
  onValidPayment,
}) {
  const [values, setValues] = useState(INITIAL_PAYMENT_VALUES);
  const [errors, setErrors] = useState({});
  const [hasSubmitted, setHasSubmitted] = useState(false);
  const fieldRefs = useRef({});
  const paymentEffects = resolvePaymentEffects(activeSeeds);
  const paymentFields = paymentEffects.cardNumberBeforeCardholderFocus
    ? [
        PAYMENT_FIELDS[1],
        PAYMENT_FIELDS[0],
        ...PAYMENT_FIELDS.slice(2),
      ]
    : PAYMENT_FIELDS;

  if (!submittedAddress) {
    return (
      <div className="checkout-step-route">
        <CheckoutProgress currentStep="payment" />
        <div className="route-layout route-layout-with-aside">
          <section className="form-section" aria-labelledby="payment-missing-heading">
            <div className="section-heading">
              <h2 id="payment-missing-heading">Shipping address needed</h2>
              <p>Enter a shipping address before adding payment details.</p>
            </div>
            <button
              type="button"
              className="primary-action"
              data-testid="payment-return-to-address"
              onClick={onReturnToAddress}
            >
              Enter shipping address
            </button>
          </section>
          <aside className="route-aside" aria-label="Order totals">
            <CartSummary cartItems={cartItems} />
          </aside>
        </div>
      </div>
    );
  }

  function handleChange(event) {
    const { name, value } = event.target;
    const nextValues = {
      ...values,
      [name]: value,
    };

    setValues(nextValues);

    if (hasSubmitted) {
      const nextErrors = validateRequiredFields(nextValues);
      setErrors(nextErrors);
      onStatus(Object.keys(nextErrors).length ? REQUIRED_PAYMENT_STATUS : "");
    }
  }

  function handleSubmit(event) {
    event.preventDefault();

    const nextErrors = validateRequiredFields(values);
    const firstInvalidField = PAYMENT_FIELDS.find((field) => nextErrors[field.name]);

    setHasSubmitted(true);

    if (firstInvalidField) {
      setErrors(nextErrors);
      onStatus(REQUIRED_PAYMENT_STATUS);
      focusField(firstInvalidField.name);
      return;
    }

    setErrors({});
    onStatus("");
    onValidPayment(getSubmittedPayment(values));
  }

  function focusField(fieldName) {
    window.setTimeout(() => {
      fieldRefs.current[fieldName]?.focus({ preventScroll: false });
    }, 0);
  }

  return (
    <div className="checkout-step-route">
      <CheckoutProgress currentStep="payment" />

      <div className="route-layout route-layout-with-aside">
        <section className="form-section" aria-labelledby="payment-form-heading">
          <div className="section-heading">
            <h2 id="payment-form-heading">Payment method</h2>
            <p>Add card details before reviewing the order.</p>
          </div>

          <form
            className="stacked-form"
            noValidate
            data-testid="payment-form"
            onSubmit={handleSubmit}
          >
            {hasSubmitted && Object.keys(errors).length ? (
              <p className="form-status is-error" aria-live="polite">
                {REQUIRED_PAYMENT_STATUS}
              </p>
            ) : null}

            <fieldset className="payment-fieldset">
              <legend>Card details</legend>
              <div className="field-grid">
                {paymentFields.map((field) => {
                  const fieldId = `payment-${field.name}`;
                  const errorId = `${fieldId}-error`;
                  const hasFieldError = hasSubmitted && Boolean(errors[field.name]);
                  const fieldOrder =
                    paymentEffects.cardNumberBeforeCardholderFocus
                      ? PAYMENT_FIELDS.findIndex((item) => item.name === field.name) + 1
                      : undefined;

                  return (
                    <div
                      className="form-field"
                      key={field.name}
                      style={fieldOrder ? { order: fieldOrder } : undefined}
                    >
                      <label htmlFor={fieldId}>
                        <span>{field.label}</span>
                        <span className="required-marker">Required</span>
                      </label>
                      <input
                        id={fieldId}
                        ref={(node) => {
                          fieldRefs.current[field.name] = node;
                        }}
                        name={field.name}
                        type={field.type}
                        inputMode={field.inputMode}
                        autoComplete={field.autoComplete}
                        value={values[field.name]}
                        required
                        aria-invalid={hasFieldError ? "true" : undefined}
                        aria-describedby={hasFieldError ? errorId : undefined}
                        data-testid={field.testId}
                        onChange={handleChange}
                      />
                      {hasFieldError ? (
                        <p className="field-error" id={errorId}>
                          {errors[field.name]}
                        </p>
                      ) : null}
                    </div>
                  );
                })}
              </div>
            </fieldset>

            <button
              type="submit"
              className="primary-action form-submit"
              data-testid="continue-to-review"
            >
              Continue to review
            </button>
          </form>
        </section>

        <aside className="route-aside" aria-label="Order totals">
          <CartSummary cartItems={cartItems} />
        </aside>
      </div>
    </div>
  );
}

function validateRequiredFields(values) {
  return PAYMENT_FIELDS.reduce((nextErrors, field) => {
    if (!values[field.name].trim()) {
      nextErrors[field.name] = `${field.label} is required.`;
    }

    return nextErrors;
  }, {});
}

function getSubmittedPayment(values) {
  const cardNumber = values.cardNumber.replace(/\D/g, "");
  const cardLastFour = cardNumber.slice(-4);

  return {
    cardholder: values.cardholder.trim(),
    cardLastFour,
    expiry: values.expiry.trim(),
  };
}
