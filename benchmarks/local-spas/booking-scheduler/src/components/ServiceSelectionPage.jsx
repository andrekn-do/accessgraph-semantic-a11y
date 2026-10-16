import { BookingSummary } from "./BookingSummary.jsx";
import { StepProgress } from "./StepProgress.jsx";

export function ServiceSelectionPage({
  services,
  selectedService,
  selectedServiceId,
  selectedDate,
  selectedSlotTime,
  stepStates,
  onNavigate,
  onSelectService,
  onContinue,
}) {
  return (
    <div className="route-layout route-layout-with-aside">
      <section
        className="service-section"
        aria-labelledby="service-selection-heading"
      >
        <StepProgress
          currentStep="services"
          stepStates={stepStates}
          onNavigate={onNavigate}
        />

        <div className="section-heading">
          <h2 id="service-selection-heading">Choose a service</h2>
          <p>Select one deterministic fixture service before scheduling.</p>
        </div>

        <fieldset className="service-fieldset" data-testid="service-radio-group">
          <legend>Available services</legend>
          <ul className="service-list" data-testid="service-list">
            {services.map((service) => {
              const inputId = `service-${service.id}`;
              const isSelected = selectedServiceId === service.id;

              return (
                <li
                  className={isSelected ? "service-card is-selected" : "service-card"}
                  key={service.id}
                  data-testid={`service-option-${service.id}`}
                >
                  <input
                    id={inputId}
                    type="radio"
                    name="service"
                    value={service.id}
                    checked={isSelected}
                    data-testid={`service-radio-${service.id}`}
                    onChange={() => onSelectService(service.id)}
                  />
                  <label htmlFor={inputId}>
                    <span className="service-name">{service.name}</span>
                    <span className="service-duration">{service.duration}</span>
                    <span className="service-description">
                      {service.description}
                    </span>
                  </label>
                </li>
              );
            })}
          </ul>
        </fieldset>

        <button
          type="button"
          className="primary-action"
          disabled={!selectedServiceId}
          data-testid="continue-to-schedule"
          onClick={onContinue}
        >
          Continue to schedule
        </button>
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
