import { MAX_QUANTITY } from "../data/fixtures.js";
import { formatCurrency } from "../state/cartStore.js";

export function ProductCard({
  product,
  quantity,
  productEffects = {},
  onAdd,
}) {
  const isAtMax = quantity >= MAX_QUANTITY;
  const productsContent = productEffects.productsContentOverrides ?? {};
  const productCopy = productsContent.products?.[product.id] ?? {};
  const productCardCopy = productsContent.productCard ?? {};
  const productName = productCopy.name ?? product.name;
  const productCategory = productCopy.category ?? product.category;
  const addButtonAccessibleName =
    product.id === "prod-desk-lamp"
      ? productEffects.deskLampAddButtonAccessibleName
      : undefined;
  const imageAlt =
    productEffects.imageAltOverrides?.[product.id] ?? product.imageAlt;
  const addButtonText = isAtMax
    ? formatProductText(
        productCardCopy.maxButtonLabel ?? "{productName} at maximum",
        { productName },
      )
    : formatProductText(
        productCardCopy.addButtonLabel ?? "Add {productName}",
        { productName },
      );
  const quantityStatus =
    quantity === 0
      ? productCardCopy.notInCart ?? "Not in cart"
      : `${productCardCopy.inCartPrefix ?? "In cart"}: ${quantity} ${
          quantity === 1
            ? productCardCopy.itemSingular ?? "item"
            : productCardCopy.itemPlural ?? "items"
        }`;

  return (
    <li
      className="product-card"
      data-testid={`product-${product.id}`}
      aria-labelledby={`product-title-${product.id}`}
    >
      {product.imageSrc ? (
        <img
          className="product-image"
          src={product.imageSrc}
          alt={imageAlt}
          width="72"
          height="72"
          data-testid={`product-image-${product.id}`}
        />
      ) : null}
      <div className="product-copy">
        <p className="product-category">{productCategory}</p>
        <h2 id={`product-title-${product.id}`}>{productName}</h2>
        <p className="product-price">{formatCurrency(product.priceCents)}</p>
        <p className="product-cart-state" data-testid={`product-quantity-${product.id}`}>
          {quantityStatus}
        </p>
      </div>
      <button
        type="button"
        className="secondary-action"
        aria-label={addButtonAccessibleName}
        data-testid={`product-add-${product.id}`}
        onClick={() => onAdd(product.id)}
      >
        {addButtonText}
      </button>
    </li>
  );
}

function formatProductText(template, values) {
  return template.replace(/\{([a-zA-Z]+)\}/g, (_match, key) =>
    String(values[key] ?? ""),
  );
}
