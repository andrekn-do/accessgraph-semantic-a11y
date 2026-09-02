import { CartSummary } from "./CartSummary.jsx";
import { CheckoutProgress } from "./CheckoutProgress.jsx";
import { resolveReviewEffects } from "../benchmark/effects/reviewEffects.js";
import { formatCurrency, getCartLineItems } from "../state/cartStore.js";

export function ReviewPage({
  cartItems,
  activeSeeds = [],
  submittedAddress,
  submittedPayment,
  onReturnToAddress,
  onReturnToPayment,
}) {
  const lineItems = getCartLineItems(cartItems);
  const reviewEffects = resolveReviewEffects(activeSeeds);

  if (!submittedAddress) {
    return (
      <div className="checkout-step-route">
        <CheckoutProgress currentStep="review" />
        <div className="route-layout route-layout-with-aside">
          <section className="review-section" aria-labelledby="review-address-missing-heading">
            <div className="section-heading">
              <h2 id="review-address-missing-heading">Shipping address needed</h2>
              <p>Enter a shipping address before reviewing your order.</p>
            </div>
            <button
              type="button"
              className="primary-action"
              data-testid="review-return-to-address"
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

  if (!submittedPayment) {
    return (
      <div className="checkout-step-route">
        <CheckoutProgress currentStep="review" />
        <div className="route-layout route-layout-with-aside">
          <section className="review-section" aria-labelledby="review-payment-missing-heading">
            <div className="section-heading">
              <h2 id="review-payment-missing-heading">Payment method needed</h2>
              <p>Add payment details before reviewing your order.</p>
            </div>
            <button
              type="button"
              className="primary-action"
              data-testid="review-return-to-payment"
              onClick={onReturnToPayment}
            >
              Enter payment method
            </button>
          </section>
          <aside className="route-aside" aria-label="Order totals">
            <CartSummary cartItems={cartItems} />
          </aside>
        </div>
      </div>
    );
  }

  const ReviewContent = reviewEffects.reviewContentElement ?? "div";

  return (
    <ReviewContent
      className="checkout-step-route"
      aria-label={reviewEffects.reviewContentLabel}
      data-testid="checkout-review-content"
    >
      <CheckoutProgress currentStep="review" />

      <div className="route-layout route-layout-with-aside">
        <div className="review-main">
          <section
            className="review-section"
            aria-labelledby="review-shipping-heading"
            data-testid="review-shipping-summary"
          >
            <div className="section-heading">
              <h2 id="review-shipping-heading">Shipping address</h2>
              <p>Review the submitted shipping details.</p>
            </div>

            <address className="summary-lines">
              <span data-testid="review-shipping-full-name">
                {submittedAddress.fullName}
              </span>
              <span data-testid="review-shipping-email">{submittedAddress.email}</span>
              <span data-testid="review-shipping-street">
                {submittedAddress.streetAddress}
              </span>
              <span>
                <span data-testid="review-shipping-city">{submittedAddress.city}</span>
                {", "}
                <span data-testid="review-shipping-state">{submittedAddress.state}</span>
                {" "}
                <span data-testid="review-shipping-postal-code">
                  {submittedAddress.postalCode}
                </span>
              </span>
            </address>
          </section>

          <section
            className="review-section"
            aria-labelledby="review-payment-heading"
            data-testid="review-payment-summary"
          >
            <div className="section-heading">
              <h2 id="review-payment-heading">Payment method</h2>
              <p>Card information is shown as a short review summary.</p>
            </div>
            <dl className="summary-dl">
              <div>
                <dt>Cardholder</dt>
                <dd data-testid="review-payment-cardholder">
                  {submittedPayment.cardholder}
                </dd>
              </div>
              <div>
                <dt>Card</dt>
                <dd data-testid="review-payment-card">
                  Card ending in {submittedPayment.cardLastFour}
                </dd>
              </div>
              <div>
                <dt>Expiry</dt>
                <dd data-testid="review-payment-expiry">{submittedPayment.expiry}</dd>
              </div>
            </dl>
          </section>

          <section
            className="review-section"
            aria-labelledby="review-order-heading"
            data-testid="review-order-summary"
          >
            <div className="section-heading">
              <h2 id="review-order-heading">Order items</h2>
              <p>Confirm the products included in this checkout.</p>
            </div>

            <ul className="review-order-list">
              {lineItems.map((item) => (
                <li
                  className="review-order-item"
                  data-testid={`review-order-item-${item.id}`}
                  key={item.id}
                >
                  {item.imageSrc ? (
                    <img
                      className="review-product-image"
                      src={item.imageSrc}
                      alt={item.imageAlt}
                      width="64"
                      height="64"
                      data-testid={`review-product-image-${item.id}`}
                    />
                  ) : null}
                  <div>
                    <h3>{item.name}</h3>
                    <p>
                      Quantity {item.quantity} -{" "}
                      {formatCurrency(item.lineTotalCents)}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        </div>

        <aside className="route-aside" aria-label="Order totals">
          <CartSummary cartItems={cartItems} />
          <button
            type="button"
            className="primary-action checkout-action"
            data-testid="review-place-order"
          >
            Place order
          </button>
        </aside>
      </div>
    </ReviewContent>
  );
}
