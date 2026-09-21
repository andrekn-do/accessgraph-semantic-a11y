import { useEffect, useMemo, useRef, useState } from "react";
import { INITIAL_CART_ITEMS, MAX_QUANTITY } from "./data/fixtures.js";
import { AddressPage } from "./components/AddressPage.jsx";
import { AppNav } from "./components/AppNav.jsx";
import { CartPage } from "./components/CartPage.jsx";
import { PaymentPage } from "./components/PaymentPage.jsx";
import { ProductsPage } from "./components/ProductsPage.jsx";
import { ReviewPage } from "./components/ReviewPage.jsx";
import { StatusRegion } from "./components/StatusRegion.jsx";
import {
  resolveAppEffects,
  resolveRootLangForRoute,
} from "./benchmark/effects/appEffects.js";
import { getActiveSeeds } from "./benchmark/profiles.js";
import {
  addProduct,
  decrementProduct,
  getCartLineItems,
  getProductById,
  getProductQuantity,
  incrementProduct,
} from "./state/cartStore.js";
import { CHECKOUT_ROUTES, getRouteId, normalizeRoute } from "./utils/routes.js";

function getCurrentPath() {
  return normalizeRoute(window.location.pathname);
}

export default function App() {
  const [cartItems, setCartItems] = useState(INITIAL_CART_ITEMS);
  const [currentPath, setCurrentPath] = useState(getCurrentPath);
  const [statusMessage, setStatusMessage] = useState("");
  const [pendingFocusTarget, setPendingFocusTarget] = useState(null);
  const [submittedAddress, setSubmittedAddress] = useState(null);
  const [submittedPayment, setSubmittedPayment] = useState(null);
  const routeHeadingRef = useRef(null);
  const hasMountedRef = useRef(false);

  const routeId = getRouteId(currentPath);
  const pageTitle = getPageTitle(routeId);
  const lineItems = useMemo(() => getCartLineItems(cartItems), [cartItems]);
  const activeSeeds = useMemo(() => getActiveSeeds(), []);
  const appEffects = useMemo(() => resolveAppEffects(activeSeeds), [activeSeeds]);
  const rootLang = resolveRootLangForRoute(appEffects, routeId);

  useEffect(() => {
    if (window.location.pathname !== currentPath) {
      window.history.replaceState({}, "", currentPath);
    }
  }, []);

  useEffect(() => {
    function handlePopState() {
      setStatusMessage("");
      setCurrentPath(getCurrentPath());
    }

    window.addEventListener("popstate", handlePopState);

    return () => {
      window.removeEventListener("popstate", handlePopState);
    };
  }, []);

  useEffect(() => {
    document.title = `${pageTitle} | Brightlane Checkout`;
    document.documentElement.lang = rootLang;

    if (!hasMountedRef.current) {
      hasMountedRef.current = true;
      return;
    }

    window.setTimeout(() => {
      routeHeadingRef.current?.focus({ preventScroll: true });
    }, 0);
  }, [pageTitle, rootLang]);

  useEffect(() => {
    if (!pendingFocusTarget) {
      return;
    }

    const selector = getFocusTargetSelector(pendingFocusTarget);
    const focusTarget = selector ? document.querySelector(selector) : null;

    if (focusTarget instanceof HTMLElement) {
      focusTarget.focus({ preventScroll: true });
      setPendingFocusTarget(null);
    }
  }, [pendingFocusTarget, lineItems]);

  function handleNavigate(path) {
    const nextPath = normalizeRoute(path);
    window.history.pushState({}, "", nextPath);
    setStatusMessage("");
    setCurrentPath(nextPath);
  }

  function handleAddProduct(productId) {
    const product = getProductById(productId);
    const currentQuantity = getProductQuantity(cartItems, productId);

    if (!product) {
      return;
    }

    if (currentQuantity >= MAX_QUANTITY) {
      setStatusMessage(`${product.name} is already at maximum quantity ${MAX_QUANTITY}.`);
      return;
    }

    setCartItems((currentItems) => addProduct(currentItems, productId));
    setStatusMessage(
      currentQuantity === 0
        ? `${product.name} added to cart.`
        : `${product.name} quantity updated to ${currentQuantity + 1}.`,
    );
  }

  function handleIncrementProduct(productId) {
    const product = getProductById(productId);
    const currentQuantity = getProductQuantity(cartItems, productId);

    if (!product) {
      return;
    }

    if (currentQuantity >= MAX_QUANTITY) {
      setStatusMessage(`${product.name} is already at maximum quantity ${MAX_QUANTITY}.`);
      return;
    }

    setCartItems((currentItems) => incrementProduct(currentItems, productId));
    setStatusMessage(`${product.name} quantity updated to ${currentQuantity + 1}.`);
  }

  function handleDecrementProduct(productId) {
    const product = getProductById(productId);
    const currentQuantity = getProductQuantity(cartItems, productId);

    if (!product || currentQuantity === 0) {
      return;
    }

    if (currentQuantity === 1) {
      setPendingFocusTarget(getPostRemovalFocusTarget(lineItems, productId));
      setCartItems((currentItems) => decrementProduct(currentItems, productId));
      setStatusMessage(`${product.name} removed from cart.`);
      return;
    }

    setCartItems((currentItems) => decrementProduct(currentItems, productId));
    setStatusMessage(`${product.name} quantity updated to ${currentQuantity - 1}.`);
  }

  function handleContinueShopping() {
    handleNavigate(CHECKOUT_ROUTES.products);
  }

  function handleContinueToAddress() {
    handleNavigate(CHECKOUT_ROUTES.address);
  }

  function handleAddressSubmit(address) {
    setSubmittedAddress(address);
    setSubmittedPayment(null);
    handleNavigate(CHECKOUT_ROUTES.payment);
  }

  function handlePaymentSubmit(payment) {
    setSubmittedPayment(payment);
    handleNavigate(CHECKOUT_ROUTES.review);
  }

  return (
    <div
      className="app-shell"
      data-testid="checkout-benchmark-app"
    >
      <header className="app-header">
        <div>
          <p className="eyebrow">Brightlane Shop</p>
          <p className="app-name">Checkout Flow</p>
        </div>
        <AppNav currentPath={currentPath} onNavigate={handleNavigate} />
      </header>

      <main className="main-content" data-testid={`route-${routeId}`}>
        <div className="route-heading">
          <h1 ref={routeHeadingRef} tabIndex="-1">
            {pageTitle}
          </h1>
          <p>{getRouteSummary(routeId)}</p>
        </div>

        {routeId === "cart" ? (
          <CartPage
            cartItems={cartItems}
            onIncrement={handleIncrementProduct}
            onDecrement={handleDecrementProduct}
            onContinueShopping={handleContinueShopping}
            onContinueToAddress={handleContinueToAddress}
          />
        ) : routeId === "address" ? (
          <AddressPage
            cartItems={cartItems}
            activeSeeds={activeSeeds}
            onStatus={setStatusMessage}
            onValidAddress={handleAddressSubmit}
          />
        ) : routeId === "payment" ? (
          <PaymentPage
            cartItems={cartItems}
            activeSeeds={activeSeeds}
            submittedAddress={submittedAddress}
            onReturnToAddress={handleContinueToAddress}
            onStatus={setStatusMessage}
            onValidPayment={handlePaymentSubmit}
          />
        ) : routeId === "review" ? (
          <ReviewPage
            cartItems={cartItems}
            activeSeeds={activeSeeds}
            submittedAddress={submittedAddress}
            submittedPayment={submittedPayment}
            onReturnToAddress={handleContinueToAddress}
            onReturnToPayment={() => handleNavigate(CHECKOUT_ROUTES.payment)}
          />
        ) : (
          <ProductsPage
            cartItems={cartItems}
            activeSeeds={activeSeeds}
            onAdd={handleAddProduct}
          />
        )}
      </main>

      <StatusRegion message={statusMessage} />

      <footer className="app-footer">
        <div>
          <p className="footer-brand">AccessGraph Shop</p>
          <p>Demo checkout experience</p>
        </div>
        <p>&copy; 2026 AccessGraph Shop</p>
      </footer>
    </div>
  );
}

function getPageTitle(routeId) {
  if (routeId === "review") {
    return "Review";
  }

  if (routeId === "payment") {
    return "Payment";
  }

  if (routeId === "address") {
    return "Shipping address";
  }

  if (routeId === "cart") {
    return "Cart";
  }

  return "Products";
}

function getRouteSummary(routeId) {
  if (routeId === "review") {
    return "Review shipping, payment, and order totals.";
  }

  if (routeId === "payment") {
    return "Enter card details for the current checkout.";
  }

  if (routeId === "address") {
    return "Enter shipping details for the current cart.";
  }

  if (routeId === "cart") {
    return "Review cart items and quantity controls.";
  }

  return "Browse featured products and update the cart summary.";
}

function getPostRemovalFocusTarget(lineItems, removedProductId) {
  const removedIndex = lineItems.findIndex((item) => item.id === removedProductId);
  const remainingItems = lineItems.filter((item) => item.id !== removedProductId);

  if (remainingItems.length === 0) {
    return { type: "empty-cart-continue" };
  }

  const nextIndex =
    removedIndex < 0 ? 0 : Math.min(removedIndex, remainingItems.length - 1);

  return {
    type: "cart-decrement",
    productId: remainingItems[nextIndex].id,
  };
}

function getFocusTargetSelector(target) {
  if (target.type === "empty-cart-continue") {
    return '[data-testid="empty-cart-continue"]';
  }

  if (target.type === "cart-decrement") {
    return `[data-testid="cart-decrement-${target.productId}"]`;
  }

  return null;
}
