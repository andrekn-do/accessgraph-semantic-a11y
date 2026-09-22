import { CartSummary } from "./CartSummary.jsx";
import { ProductList } from "./ProductList.jsx";

export function ProductsPage({
  cartItems,
  activeSeeds = [],
  localLanguageEffects = {},
  productEffects = {},
  onAdd,
}) {
  const productsContent = productEffects.productsContentOverrides ?? {};
  const cartSummaryCopy = productsContent.cartSummary ?? {};

  return (
    <div className="route-layout route-layout-with-aside">
      <ProductList
        cartItems={cartItems}
        activeSeeds={activeSeeds}
        localLanguageEffects={localLanguageEffects}
        productEffects={productEffects}
        onAdd={onAdd}
      />
      <aside
        className="route-aside"
        aria-label={cartSummaryCopy.ariaLabel ?? "Current cart"}
      >
        <CartSummary
          cartItems={cartItems}
          variant="compact"
          copy={cartSummaryCopy}
        />
      </aside>
    </div>
  );
}
