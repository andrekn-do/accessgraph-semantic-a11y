import { useRef, useState } from "react";
import { BookingSummary } from "./BookingSummary.jsx";
import { StepProgress } from "./StepProgress.jsx";

const CUSTOMER_FIELDS = [
  {
    name: "fullName",
    label: "Full name",
    testId: "details-full-name",
    type: "text",
    autoComplete: "name",
    required: true,
  },
  {
    name: "email",
    label: "Email",
    testId: "details-email",
    type: "email",
    autoComplete: "email",
    required: true,
  },
  {
    name: "phone",
    label: "Phone",
    testId: "details-phone",
    type: "tel",
    autoComplete: "tel",
    required: true,
  },
  {
    name: "notes",
    label: "Notes",
    testId: "details-notes",
    required: false,
  },
  {
    name: "accessibilityNeeds",
    label: "Accessibility needs",
    testId: "details-accessibility-needs",
    placeholder: "Accessibility needs, preparation notes, or special requests",
    description:
      "Share accessibility needs, preparation notes, or special requests for this appointment.",
    required: false,
  },
];

const INITIAL_DETAILS_VALUES = CUSTOMER_FIELDS.reduce((values, field) => {
  values[field.name] = "";
  return values;
}, {});

const REQUIRED_FIELD_STATUS = "Enter the required booking details.";

export function DetailsPage({
  selectedService,
  selectedDate,
  selectedSlotTime,
  onStatus,
  onValidDetails,
}) {
  const [values, setValues] = useState(INITIAL_DETAILS_VALUES);
  const [errors, setErrors] = useState({});
  const [hasSubmitted, setHasSubmitted] = useState(false);
  const fieldRefs = useRef({});

  function handleChange(event) {
    const { name, value } = event.target;
    const nextValues = {
      ...values,
      [name]: value,
    };

    setValues(nextValues);

    if (hasSubmitted) {
      const nextErrors = validateRequiredDetails(nextValues);
      setErrors(nextErrors);
      onStatus(hasErrors(nextErrors) ? REQUIRED_FIELD_STATUS : "");
    }
  }

  function handleSubmit(event) {
    event.preventDefault();

    const nextErrors = validateRequiredDetails(values);
    const firstInvalidField = getFirstInvalidField(nextErrors);

    setHasSubmitted(true);

    if (firstInvalidField) {
      setErrors(nextErrors);
      onStatus(REQUIRED_FIELD_STATUS);
      focusField(firstInvalidField.name);
      return;
    }

    setErrors({});
    onStatus("");
    onValidDetails(getSubmittedDetails(values));
  }

  function focusField(fieldName) {
    window.setTimeout(() => {
      fieldRefs.current[fieldName]?.focus({ preventScroll: false });
    }, 0);
  }

  return (
    <div className="route-layout route-layout-with-aside">
      <section className="details-section" aria-labelledby="details-form-heading">
        <StepProgress currentStep="details" />

        <div className="section-heading">
          <h2 id="details-form-heading">Customer details</h2>
          <p>Enter local fixture customer details for this benchmark booking.</p>
        </div>

        <form
          className="details-form"
          noValidate
          data-testid="details-form"
          onSubmit={handleSubmit}
        >
          {hasSubmitted && hasErrors(errors) ? (
            <p
              className="form-status is-error"
              aria-live="polite"
              data-testid="details-validation-status"
            >
              {REQUIRED_FIELD_STATUS}
            </p>
          ) : null}

          <div className="details-field-grid">
            {CUSTOMER_FIELDS.map((field) => {
              const fieldId = `details-${field.name}`;
              const errorId = `${fieldId}-error`;
              const hasFieldError = hasSubmitted && Boolean(errors[field.name]);

              return (
                <div className="form-field" key={field.name}>
                  <label htmlFor={fieldId}>
                    <span>{field.label}</span>
                    {field.required ? (
                      <span className="required-marker">Required</span>
                    ) : (
                      <span className="optional-marker">Optional</span>
                    )}
                  </label>

                  {isTextareaField(field) ? (
                    <textarea
                      id={fieldId}
                      ref={(node) => {
                        fieldRefs.current[field.name] = node;
                      }}
                      name={field.name}
                      rows="4"
                      value={values[field.name]}
                      placeholder={field.placeholder}
                      aria-describedby={
                        field.description ? `${fieldId}-hint` : undefined
                      }
                      data-testid={field.testId}
                      onChange={handleChange}
                    />
                  ) : (
                    <input
                      id={fieldId}
                      ref={(node) => {
                        fieldRefs.current[field.name] = node;
                      }}
                      name={field.name}
                      type={field.type}
                      autoComplete={field.autoComplete}
                      value={values[field.name]}
                      required={field.required}
                      aria-invalid={hasFieldError ? "true" : undefined}
                      aria-describedby={hasFieldError ? errorId : undefined}
                      data-testid={field.testId}
                      onChange={handleChange}
                    />
                  )}

                  {field.description ? (
                    <p className="field-hint" id={`${fieldId}-hint`}>
                      {field.description}
                    </p>
                  ) : null}

                  {hasFieldError ? (
                    <p
                      className="field-error"
                      id={errorId}
                      data-testid={`${field.testId}-error`}
                    >
                      {errors[field.name]}
                    </p>
                  ) : null}
                </div>
              );
            })}
          </div>

          <button
            type="submit"
            className="primary-action details-submit"
            data-testid="details-submit"
          >
            Continue to review
          </button>
        </form>
      </section>

      <aside className="route-aside" aria-label="Current booking summary">
        <BookingSummary
          selectedService={selectedService}
          selectedDate={selectedDate}
          selectedSlotTime={selectedSlotTime}
        />
      </aside>
    </div>
  );
}

function validateRequiredDetails(values) {
  return CUSTOMER_FIELDS.reduce((nextErrors, field) => {
    if (field.required && !values[field.name].trim()) {
      nextErrors[field.name] = `${field.label} is required.`;
    }

    return nextErrors;
  }, {});
}

function isTextareaField(field) {
  return field.name === "notes" || field.name === "accessibilityNeeds";
}

function getFirstInvalidField(errors) {
  return CUSTOMER_FIELDS.find((field) => errors[field.name]);
}

function getSubmittedDetails(values) {
  return CUSTOMER_FIELDS.reduce((submittedDetails, field) => {
    submittedDetails[field.name] = values[field.name].trim();
    return submittedDetails;
  }, {});
}

function hasErrors(errors) {
  return Object.keys(errors).length > 0;
}
