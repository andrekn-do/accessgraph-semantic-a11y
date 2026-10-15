const BOOKING_STEPS = [
  {
    id: "services",
    label: "Service",
  },
  {
    id: "schedule",
    label: "Schedule",
  },
  {
    id: "details",
    label: "Details",
  },
  {
    id: "review",
    label: "Review",
  },
];

export function StepProgress({ currentStep }) {
  const currentIndex = BOOKING_STEPS.findIndex((step) => step.id === currentStep);

  return (
    <section
      className="step-progress"
      aria-labelledby="booking-progress-heading"
      data-testid="booking-progress"
    >
      <h2 id="booking-progress-heading">Booking progress</h2>
      <ol>
        {BOOKING_STEPS.map((step) => {
          const stepIndex = BOOKING_STEPS.findIndex((item) => item.id === step.id);
          const isCurrent = step.id === currentStep;
          const isComplete = stepIndex < currentIndex;
          const stateLabel = isCurrent
            ? "Current step"
            : isComplete
              ? "Completed"
              : "Not started";

          return (
            <li
              key={step.id}
              className={isCurrent ? "progress-step is-current" : "progress-step"}
              aria-current={isCurrent ? "step" : undefined}
              data-testid={`booking-progress-${step.id}`}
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
