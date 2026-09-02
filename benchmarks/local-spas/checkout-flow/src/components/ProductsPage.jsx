import { CartSummary } from "./CartSummary.jsx";
import { ProductList } from "./ProductList.jsx";

export function ProductsPage({ cartItems, activeSeeds = [], onAdd }) {
  return (
    <div className="route-layout route-layout-with-aside">
      <ProductList
        cartItems={cartItems}
        activeSeeds={activeSeeds}
        onAdd={onAdd}
      />
      <aside className="route-aside" aria-label="Current cart">
        <CartSummary cartItems={cartItems} variant="compact" />
      </aside>
    </div>
  );
}
