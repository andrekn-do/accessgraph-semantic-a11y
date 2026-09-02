import { useRef, useState } from "react";
import { resolveAddressEffects } from "../benchmark/effects/addressEffects.js";
import { CartSummary } from "./CartSummary.jsx";
import { CheckoutProgress } from "./CheckoutProgress.jsx";

export const ADDRESS_FIELDS = [
  {
    name: "fullName",
    label: "Full name",
    testId: "address-full-name",
    autoComplete: "name",
    type: "text",
  },
  {
    name: "email",
    label: "Email",
    testId: "address-email",
    autoComplete: "email",
    type: "email",
  },
  {
    name: "streetAddress",
    label: "Street address",
    testId: "address-street",
    autoComplete: "street-address",
    type: "text",
  },
  {
    name: "city",
    label: "City",
    testId: "address-city",
    autoComplete: "address-level2",
    type: "text",
  },
  {
    name: "state",
    label: "State",
    testId: "address-state",
    autoComplete: "address-level1",
    type: "text",
  },
  {
    name: "postalCode",
    label: "ZIP code",
    testId: "address-postal-code",
    autoComplete: "postal-code",
    inputMode: "numeric",
    type: "text",
  },
];

const INITIAL_ADDRESS_VALUES = ADDRESS_FIELDS.reduce((values, field) => {
  values[field.name] = "";
  return values;
}, {});

const REQUIRED_FIELD_STATUS = "Enter the required shipping address fields.";

export function AddressPage({
  cartItems,
  activeSeeds = [],
  onStatus,
  onValidAddress,
}) {
  const [values, setValues] = useState(INITIAL_ADDRESS_VALUES);
  const [errors, setErrors] = useState({});
  const [hasSubmitted, setHasSubmitted] = useState(false);
  const fieldRefs = useRef({});
  const addressEffects = resolveAddressEffects(activeSeeds);
  const hasErrors = hasSubmitted && Object.keys(errors).length > 0;
  const showFormStatus =
    hasErrors && !shouldSuppressValidationStatus(errors, addressEffects);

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
      syncValidationStatus(nextErrors);
    }
  }

  function handleSubmit(event) {
    event.preventDefault();

    const nextErrors = validateRequiredFields(values);
    const firstInvalidField = ADDRESS_FIELDS.find((field) => nextErrors[field.name]);

    setHasSubmitted(true);

    if (firstInvalidField) {
      setErrors(nextErrors);
      syncValidationStatus(nextErrors);
      focusField(firstInvalidField.name);
      return;
    }

    setErrors({});
    onStatus("");
    onValidAddress(getSubmittedAddress(values));
  }

  function focusField(fieldName) {
    window.setTimeout(() => {
      fieldRefs.current[fieldName]?.focus({ preventScroll: false });
    }, 0);
  }

  function syncValidationStatus(nextErrors) {
    onStatus(
      Object.keys(nextErrors).length &&
        !shouldSuppressValidationStatus(nextErrors, addressEffects)
        ? REQUIRED_FIELD_STATUS
        : "",
    );
  }

  return (
    <div className="checkout-step-route">
      <CheckoutProgress currentStep="address" />

      <div className="route-layout route-layout-with-aside">
        <section className="form-section" aria-labelledby="address-form-heading">
          <div className="section-heading">
            <h2 id="address-form-heading">Shipping details</h2>
            <p>Enter the shipping address for this order.</p>
          </div>

          <form
            className="stacked-form"
            noValidate
            data-testid="address-form"
            onSubmit={handleSubmit}
          >
            {showFormStatus ? (
              <p className="form-status is-error" aria-live="polite">
                {REQUIRED_FIELD_STATUS}
              </p>
            ) : null}

            <div className="field-grid">
              {ADDRESS_FIELDS.map((field) => {
                const fieldId = `address-${field.name}`;
                const errorId = `${fieldId}-error`;
                const hasFieldError = hasSubmitted && Boolean(errors[field.name]);
                const showColorOnlyCue =
                  field.name === "postalCode" &&
                  hasFieldError &&
                  addressEffects.suppressPostalCodeValidationText;
                const showFieldErrorText = hasFieldError && !showColorOnlyCue;

                return (
                  <div className="form-field" key={field.name}>
                    <label htmlFor={fieldId}>
                      <span
                        className={
                          showColorOnlyCue
                            ? "zip-color-cue is-error-label"
                            : undefined
                        }
                        data-testid={
                          showColorOnlyCue ? "address-zip-color-cue" : undefined
                        }
                      >
                        {field.label}
                      </span>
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
                      autoComplete={
                        field.name === "streetAddress"
                          ? addressEffects.streetAutocomplete ?? field.autoComplete
                          : field.autoComplete
                      }
                      value={values[field.name]}
                      required
                      aria-invalid={showFieldErrorText ? "true" : undefined}
                      aria-describedby={showFieldErrorText ? errorId : undefined}
                      className={showColorOnlyCue ? "is-color-only-invalid" : undefined}
                      data-testid={field.testId}
                      onChange={handleChange}
                    />
                    {showFieldErrorText ? (
                      <p className="field-error" id={errorId}>
                        {errors[field.name]}
                      </p>
                    ) : null}
                  </div>
                );
              })}
            </div>

            <button
              type="submit"
              className="primary-action form-submit"
              data-testid="continue-to-payment"
            >
              Continue to payment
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

function shouldSuppressValidationStatus(errors, addressEffects) {
  const errorFieldNames = Object.keys(errors);
  return (
    addressEffects.suppressPostalCodeValidationText &&
    errorFieldNames.length === 1 &&
    Boolean(errors.postalCode)
  );
}

function validateRequiredFields(values) {
  return ADDRESS_FIELDS.reduce((nextErrors, field) => {
    if (!values[field.name].trim()) {
      nextErrors[field.name] = `${field.label} is required.`;
    }

    return nextErrors;
  }, {});
}

function getSubmittedAddress(values) {
  return ADDRESS_FIELDS.reduce((submittedAddress, field) => {
    submittedAddress[field.name] = values[field.name].trim();
    return submittedAddress;
  }, {});
}
