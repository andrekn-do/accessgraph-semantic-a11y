import { useEffect, useRef, useState } from "react";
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
  const [isShippingDialogOpen, setIsShippingDialogOpen] = useState(false);
  const [isDeliveryEstimateOpen, setIsDeliveryEstimateOpen] = useState(false);
  const [isGiftReceiptEnabled, setIsGiftReceiptEnabled] = useState(false);
  const [isCartSaved, setIsCartSaved] = useState(false);
  const dialogRef = useRef(null);
  const shippingInfoTriggerRef = useRef(null);
  const closeButtonRef = useRef(null);

  useEffect(() => {
    if (!isShippingDialogOpen) {
      return;
    }

    closeButtonRef.current?.focus({ preventScroll: true });
  }, [isShippingDialogOpen]);

  function openShippingDialog() {
    setIsShippingDialogOpen(true);
  }

  function closeShippingDialog() {
    setIsShippingDialogOpen(false);
    window.setTimeout(() => {
      shippingInfoTriggerRef.current?.focus({ preventScroll: true });
    }, 0);
  }

  function toggleDeliveryEstimate() {
    setIsDeliveryEstimateOpen((currentState) => !currentState);
  }

  function toggleGiftReceipt() {
    setIsGiftReceiptEnabled((currentState) => !currentState);
  }

  function toggleCartSaved() {
    setIsCartSaved((currentState) => !currentState);
  }

  function handleDialogKeyDown(event) {
    if (event.key === "Escape") {
      event.preventDefault();
      closeShippingDialog();
      return;
    }

    if (event.key !== "Tab") {
      return;
    }

    const focusableElements = getFocusableDialogElements(dialogRef.current);

    if (focusableElements.length === 0) {
      event.preventDefault();
      dialogRef.current?.focus({ preventScroll: true });
      return;
    }

    const firstFocusable = focusableElements[0];
    const lastFocusable = focusableElements[focusableElements.length - 1];

    if (event.shiftKey && document.activeElement === firstFocusable) {
      event.preventDefault();
      lastFocusable.focus();
      return;
    }

    if (!event.shiftKey && document.activeElement === lastFocusable) {
      event.preventDefault();
      firstFocusable.focus();
    }
  }

  if (lineItems.length === 0) {
    return <EmptyCart onContinueShopping={onContinueShopping} />;
  }

  const deliveryEstimateState = {
    ["aria-" + "expand" + "ed"]: isDeliveryEstimateOpen ? "true" : "false",
  };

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
          <div className="cart-preferences" data-testid="cart-preferences">
            <div className="cart-preference">
              <button
                type="button"
                className={
                  isGiftReceiptEnabled
                    ? "cart-switch is-on"
                    : "cart-switch"
                }
                role="switch"
                aria-checked={isGiftReceiptEnabled ? "true" : "false"}
                data-testid="gift-receipt-switch"
                onClick={toggleGiftReceipt}
              >
                <span className="cart-switch-track" aria-hidden="true">
                  <span className="cart-switch-thumb" />
                </span>
                <span>Gift receipt</span>
              </button>
              {isGiftReceiptEnabled ? (
                <p className="cart-preference-note" data-testid="gift-receipt-note">
                  A gift receipt will be included.
                </p>
              ) : null}
            </div>

            <div className="cart-preference">
              <button
                type="button"
                className={
                  isCartSaved
                    ? "secondary-action checkout-action cart-save-toggle is-saved"
                    : "secondary-action checkout-action cart-save-toggle"
                }
                aria-pressed={isCartSaved ? "true" : "false"}
                data-testid="save-cart-toggle"
                onClick={toggleCartSaved}
              >
                Save cart
              </button>
              {isCartSaved ? (
                <p className="cart-preference-note" data-testid="save-cart-note">
                  Cart saved for later.
                </p>
              ) : null}
            </div>
          </div>
          <button
            type="button"
            className="secondary-action checkout-action"
            aria-controls="delivery-estimate-panel"
            data-testid="delivery-estimate-trigger"
            onClick={toggleDeliveryEstimate}
            {...deliveryEstimateState}
          >
            Delivery estimate
          </button>
          <div
            className="delivery-estimate-panel"
            id="delivery-estimate-panel"
            data-testid="delivery-estimate-panel"
            hidden={!isDeliveryEstimateOpen}
          >
            <p>
              Standard delivery usually arrives in 3-5 business days after
              dispatch.
            </p>
          </div>
          <button
            ref={shippingInfoTriggerRef}
            type="button"
            className="secondary-action checkout-action"
            data-testid="shipping-information-trigger"
            onClick={openShippingDialog}
          >
            Shipping information
          </button>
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

      {isShippingDialogOpen ? (
        <div className="modal-backdrop">
          <div
            ref={dialogRef}
            className="shipping-information-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="shipping-information-title"
            tabIndex="-1"
            data-testid="shipping-information-dialog"
            onKeyDown={handleDialogKeyDown}
          >
            <h2 id="shipping-information-title">Shipping information</h2>
            <p>
              Standard shipping is calculated during checkout. Delivery details
              are confirmed after you enter the shipping address.
            </p>
            <div className="dialog-actions">
              <button
                ref={closeButtonRef}
                type="button"
                className="primary-action"
                data-testid="shipping-information-close"
                onClick={closeShippingDialog}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}

function getFocusableDialogElements(dialog) {
  if (!dialog) {
    return [];
  }

  return Array.from(
    dialog.querySelectorAll(
      [
        "button:not([disabled])",
        "a[href]",
        "input:not([disabled]):not([type='hidden'])",
        "textarea:not([disabled])",
        "select:not([disabled])",
        "[tabindex]:not([tabindex='-1'])",
      ].join(","),
    ),
  ).filter((element) => element.offsetParent !== null);
}
