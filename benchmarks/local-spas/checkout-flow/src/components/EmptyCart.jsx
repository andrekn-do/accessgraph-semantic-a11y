export function EmptyCart({ onContinueShopping }) {
  return (
    <section className="empty-cart" aria-labelledby="empty-cart-heading">
      <div>
        <h2 id="empty-cart-heading">Your cart is empty</h2>
        <p>Add a product before continuing through checkout.</p>
        <button
          type="button"
          className="primary-action"
          data-testid="empty-cart-continue"
          onClick={onContinueShopping}
        >
          Browse products
        </button>
      </div>
    </section>
  );
}
