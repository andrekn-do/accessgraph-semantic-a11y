import { getCartLineItems } from "../state/cartStore.js";
import { CartItem } from "./CartItem.jsx";
import { CartSummary } from "./CartSummary.jsx";
import { CheckoutProgress } from "./CheckoutProgress.jsx";
import { EmptyCart } from "./EmptyCart.jsx";

export function CartPage({
  cartItems,
  onIncrement,
  onDecrement,
  onContinueShopping,
  onContinueToAddress,
}) {
  const lineItems = getCartLineItems(cartItems);

  if (lineItems.length === 0) {
    return <EmptyCart onContinueShopping={onContinueShopping} />;
  }

  return (
    <div className="checkout-step-route">
      <CheckoutProgress currentStep="cart" />

      <div className="route-layout route-layout-with-aside">
        <section className="cart-section" aria-labelledby="cart-items-heading">
          <div className="section-heading">
            <h2 id="cart-items-heading">Cart items</h2>
            <p>Review selected products before entering checkout details.</p>
          </div>
          <ul className="cart-list" data-testid="cart-list">
            {lineItems.map((item) => (
              <CartItem
                key={item.id}
                item={item}
                onIncrement={onIncrement}
                onDecrement={onDecrement}
              />
            ))}
          </ul>
        </section>
        <aside
          className="route-aside"
          aria-label="Order totals"
          data-testid="cart-totals-region"
        >
          <CartSummary cartItems={cartItems} />
          <button
            type="button"
            className="primary-action checkout-action"
            data-testid="continue-to-address"
            onClick={onContinueToAddress}
          >
            Continue to address
          </button>
        </aside>
      </div>
    </div>
  );
}
