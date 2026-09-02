import { MAX_QUANTITY } from "../data/fixtures.js";
import { formatCurrency } from "../state/cartStore.js";

export function CartItem({ item, onIncrement, onDecrement }) {
  return (
    <li
      className="cart-item"
      data-testid={`cart-item-${item.id}`}
      aria-labelledby={`cart-item-title-${item.id}`}
    >
      <div className="cart-item-copy">
        <p className="product-category">{item.category}</p>
        <h2 id={`cart-item-title-${item.id}`}>{item.name}</h2>
        <p>
          Unit price:{" "}
          <span data-testid={`cart-item-price-${item.id}`}>
            {formatCurrency(item.priceCents)}
          </span>
        </p>
        <p className="quantity-note">Maximum {MAX_QUANTITY} per item.</p>
      </div>

      <div
        className="quantity-controls"
        role="group"
        aria-label={`${item.name} quantity controls`}
      >
        <button
          type="button"
          className="quantity-button"
          aria-label={`Decrease ${item.name} quantity`}
          data-testid={`cart-decrement-${item.id}`}
          onClick={() => onDecrement(item.id)}
        >
          -
        </button>
        <output
          className="quantity-output"
          data-testid={`cart-quantity-${item.id}`}
          aria-label={`${item.name} quantity`}
        >
          {item.quantity}
        </output>
        <button
          type="button"
          className="quantity-button"
          aria-label={`Increase ${item.name} quantity`}
          data-testid={`cart-increment-${item.id}`}
          onClick={() => onIncrement(item.id)}
        >
          +
        </button>
      </div>

      <p className="line-total">
        Line total{" "}
        <strong data-testid={`cart-line-total-${item.id}`}>
          {formatCurrency(item.lineTotalCents)}
        </strong>
      </p>
    </li>
  );
}
