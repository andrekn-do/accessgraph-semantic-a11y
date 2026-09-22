export function EmptyCart({ copy = {}, onContinueShopping }) {
  return (
    <section className="empty-cart" aria-labelledby="empty-cart-heading">
      <div>
        <h2 id="empty-cart-heading">
          {copy.heading ?? "Your cart is empty"}
        </h2>
        <p>
          {copy.description ??
            "Add a product before continuing through checkout."}
        </p>
        <button
          type="button"
          className="primary-action"
          data-testid="empty-cart-continue"
          onClick={onContinueShopping}
        >
          {copy.continue ?? "Browse products"}
        </button>
      </div>
    </section>
  );
}
