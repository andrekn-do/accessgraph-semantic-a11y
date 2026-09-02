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

export function CheckoutProgress({ currentStep }) {
  const currentIndex = CHECKOUT_STEPS.findIndex((step) => step.id === currentStep);

  return (
    <section
      className="checkout-progress"
      aria-labelledby="checkout-progress-heading"
      data-testid="checkout-progress"
    >
      <h2 id="checkout-progress-heading">Checkout progress</h2>
      <ol>
        {CHECKOUT_STEPS.map((step, index) => {
          const isCurrent = step.id === currentStep;
          const stateLabel = isCurrent
            ? "Current step"
            : index < currentIndex
              ? "Previous step"
              : "Not started";

          return (
            <li
              key={step.id}
              className={isCurrent ? "progress-step is-current" : "progress-step"}
              aria-current={isCurrent ? "step" : undefined}
              data-testid={`checkout-progress-${step.id}`}
            >
              <span className="progress-label">{step.label}</span>
              <span className="progress-state">{stateLabel}</span>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
