import { PRODUCTS } from "../data/fixtures.js";
import { getProductQuantity } from "../state/cartStore.js";
import { resolveProductsEffects } from "../benchmark/effects/productsEffects.js";
import { ProductCard } from "./ProductCard.jsx";

export function ProductList({ cartItems, activeSeeds = [], onAdd }) {
  const productEffects = resolveProductsEffects(activeSeeds);

  return (
    <section
      className="product-list-section"
      aria-labelledby="product-list-heading"
      data-testid="products-list-region"
    >
      <div className="section-heading">
        <h2 id="product-list-heading">Featured products</h2>
        <p>Browse featured products for your workspace.</p>
      </div>
      <ul className="product-list" data-testid="product-list">
        {PRODUCTS.map((product) => (
          <ProductCard
            key={product.id}
            product={product}
            quantity={getProductQuantity(cartItems, product.id)}
            productEffects={productEffects}
            onAdd={onAdd}
          />
        ))}
      </ul>
    </section>
  );
}
