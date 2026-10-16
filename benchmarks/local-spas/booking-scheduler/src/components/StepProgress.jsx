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

export function StepProgress({ currentStep, stepStates }) {
  return (
    <section
      className="step-progress"
      aria-labelledby="booking-progress-heading"
      data-testid="booking-progress"
    >
      <h2 id="booking-progress-heading">Booking progress</h2>
      <ol>
        {BOOKING_STEPS.map((step) => {
          const isCurrent = step.id === currentStep;
          const stepState = stepStates[step.id];
          const stateLabel = getStateLabel(stepState);

          return (
            <li
              key={step.id}
              className={`progress-step is-${stepState}`}
              aria-current={isCurrent ? "step" : undefined}
              data-state={stepState}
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

function getStateLabel(stepState) {
  if (stepState === "current") {
    return "Current step";
  }

  if (stepState === "completed") {
    return "Completed";
  }

  if (stepState === "available") {
    return "Available";
  }

  return "Not available";
}
