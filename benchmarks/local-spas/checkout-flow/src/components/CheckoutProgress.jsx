const CHECKOUT_STEPS = [
  {
    id: "cart",
    label: "Cart",
  },
  {
    id: "address",
    label: "Shipping address",
  },
  {
    id: "payment",
    label: "Payment",
  },
  {
    id: "review",
    label: "Review",
  },
];

export function CheckoutProgress({ currentStep, copy = {} }) {
  const currentIndex = CHECKOUT_STEPS.findIndex((step) => step.id === currentStep);
  const stepCopy = copy.steps ?? {};
  const stateLabels = copy.stateLabels ?? {};

  return (
    <section
      className="checkout-progress"
      aria-labelledby="checkout-progress-heading"
      data-testid="checkout-progress"
    >
      <h2 id="checkout-progress-heading">
        {copy.heading ?? "Checkout progress"}
      </h2>
      <ol>
        {CHECKOUT_STEPS.map((step, index) => {
          const isCurrent = step.id === currentStep;
          const stateLabel = isCurrent
            ? stateLabels.current ?? "Current step"
            : index < currentIndex
              ? stateLabels.previous ?? "Previous step"
              : stateLabels.notStarted ?? "Not started";

          return (
            <li
              key={step.id}
              className={isCurrent ? "progress-step is-current" : "progress-step"}
              aria-current={isCurrent ? "step" : undefined}
              data-testid={`checkout-progress-${step.id}`}
            >
              <span className="progress-label">
                {stepCopy[step.id] ?? step.label}
              </span>
              <span className="progress-state">{stateLabel}</span>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
