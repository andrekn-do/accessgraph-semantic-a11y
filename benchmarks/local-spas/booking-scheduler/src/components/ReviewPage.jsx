import { formatFixtureDate } from "../state/bookingStore.js";
import { BookingSummary } from "./BookingSummary.jsx";
import { StepProgress } from "./StepProgress.jsx";

export function ReviewPage({
  selectedService,
  selectedDate,
  selectedSlotTime,
  submittedCustomerDetails,
}) {
  const hasNotes = Boolean(submittedCustomerDetails.notes);

  return (
    <div className="route-layout route-layout-with-aside">
      <section className="review-section" aria-labelledby="review-heading">
        <StepProgress currentStep="review" />

        <div className="section-heading">
          <h2 id="review-heading">Review appointment details</h2>
          <p data-testid="review-only-note">
            Review only. No appointment has been confirmed yet.
          </p>
        </div>

        <div className="review-summary-grid" data-testid="review-summary">
          <section
            className="review-summary-panel"
            aria-labelledby="review-service-heading"
            data-testid="review-service-summary"
          >
            <h3 id="review-service-heading">Service</h3>
            <dl>
              <div>
                <dt>Name</dt>
                <dd data-testid="review-service-name">{selectedService.name}</dd>
              </div>
              <div>
                <dt>Duration</dt>
                <dd data-testid="review-service-duration">
                  {selectedService.duration}
                </dd>
              </div>
            </dl>
          </section>

          <section
            className="review-summary-panel"
            aria-labelledby="review-schedule-heading"
            data-testid="review-schedule-summary"
          >
            <h3 id="review-schedule-heading">Date and time</h3>
            <dl>
              <div>
                <dt>Date</dt>
                <dd data-testid="review-date">
                  <time dateTime={selectedDate}>{formatFixtureDate(selectedDate)}</time>
                </dd>
              </div>
              <div>
                <dt>Time</dt>
                <dd data-testid="review-slot">{selectedSlotTime}</dd>
              </div>
            </dl>
          </section>

          <section
            className="review-summary-panel"
            aria-labelledby="review-customer-heading"
            data-testid="review-customer-summary"
          >
            <h3 id="review-customer-heading">Customer details</h3>
            <dl>
              <div>
                <dt>Full name</dt>
                <dd data-testid="review-customer-full-name">
                  {submittedCustomerDetails.fullName}
                </dd>
              </div>
              <div>
                <dt>Email</dt>
                <dd data-testid="review-customer-email">
                  {submittedCustomerDetails.email}
                </dd>
              </div>
              <div>
                <dt>Phone</dt>
                <dd data-testid="review-customer-phone">
                  {submittedCustomerDetails.phone}
                </dd>
              </div>
              {hasNotes ? (
                <div>
                  <dt>Notes</dt>
                  <dd data-testid="review-customer-notes">
                    {submittedCustomerDetails.notes}
                  </dd>
                </div>
              ) : null}
            </dl>
          </section>
        </div>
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
