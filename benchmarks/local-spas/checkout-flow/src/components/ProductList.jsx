import { useRef, useState } from "react";
import { PRODUCTS } from "../data/fixtures.js";
import { getProductQuantity } from "../state/cartStore.js";
import {
  CHECKOUT_LOCAL_LANGUAGE_TARGETS,
  getLocalLangOverride,
} from "../benchmark/effects/localLanguageEffects.js";
import { resolveProductsEffects } from "../benchmark/effects/productsEffects.js";
import { ProductCard } from "./ProductCard.jsx";

const PRODUCT_CATEGORY_TABS = [
  {
    id: "desk-accessories",
    label: "Desk accessories",
    description: "Lighting and cable tools for a tidy workspace.",
    productIds: ["prod-desk-lamp", "prod-cable-organizer"],
  },
  {
    id: "office-supplies",
    label: "Office supplies",
    description: "Everyday supplies for notes and planning.",
    productIds: ["prod-notebook-set"],
  },
];

export function ProductList({
  cartItems,
  activeSeeds = [],
  buttonEffects = {},
  localLanguageEffects = {},
  productEffects = null,
  onAdd,
}) {
  const [selectedCategoryId, setSelectedCategoryId] = useState(
    PRODUCT_CATEGORY_TABS[0].id,
  );
  const tabRefs = useRef({});
  const resolvedProductEffects =
    productEffects ?? resolveProductsEffects(activeSeeds);
  const productsContent =
    resolvedProductEffects.productsContentOverrides ?? {};
  const listCopy = productsContent.list ?? {};
  const categoryCopyById = productsContent.categories ?? {};
  const productCopyById = productsContent.products ?? {};
  const productsDescriptionLang = getLocalLangOverride(
    localLanguageEffects,
    CHECKOUT_LOCAL_LANGUAGE_TARGETS.productsDescription,
  );
  const selectedCategoryIndex = PRODUCT_CATEGORY_TABS.findIndex(
    (category) => category.id === selectedCategoryId,
  );

  function activateCategory(categoryId) {
    setSelectedCategoryId(categoryId);
  }

  function focusAndActivateCategory(index) {
    const nextCategory = PRODUCT_CATEGORY_TABS[index];

    activateCategory(nextCategory.id);
    tabRefs.current[nextCategory.id]?.focus();
  }

  function handleTabKeyDown(event) {
    const currentIndex = Math.max(selectedCategoryIndex, 0);

    if (event.key === "ArrowRight") {
      event.preventDefault();
      focusAndActivateCategory((currentIndex + 1) % PRODUCT_CATEGORY_TABS.length);
      return;
    }

    if (event.key === "ArrowLeft") {
      event.preventDefault();
      focusAndActivateCategory(
        (currentIndex - 1 + PRODUCT_CATEGORY_TABS.length) %
          PRODUCT_CATEGORY_TABS.length,
      );
      return;
    }

    if (event.key === "Home") {
      event.preventDefault();
      focusAndActivateCategory(0);
      return;
    }

    if (event.key === "End") {
      event.preventDefault();
      focusAndActivateCategory(PRODUCT_CATEGORY_TABS.length - 1);
    }
  }

  return (
    <section
      className="product-list-section"
      aria-labelledby="product-list-heading"
      data-testid="products-list-region"
    >
      <div className="section-heading">
        <h2 id="product-list-heading">
          {listCopy.heading ?? "Featured products"}
        </h2>
        <p
          id="products-description"
          data-testid="products-description"
          lang={productsDescriptionLang}
        >
          {listCopy.description ?? "Browse featured products for your workspace."}
        </p>
      </div>

      <div
        className="product-category-browser"
        aria-labelledby="product-category-browser-heading"
        data-testid="product-category-browser"
      >
        <h3 id="product-category-browser-heading">
          {listCopy.categoryBrowserHeading ?? "Browse by category"}
        </h3>
        <div
          className="product-category-tablist"
          role="tablist"
          aria-label="Product categories"
          data-testid="product-category-tablist"
        >
          {PRODUCT_CATEGORY_TABS.map((category) => {
            const categoryCopy = categoryCopyById[category.id] ?? {};
            const isSelected = category.id === selectedCategoryId;
            const tabId = `${category.id}-tab`;
            const panelId = `${category.id}-panel`;

            return (
              <button
                key={category.id}
                ref={(node) => {
                  tabRefs.current[category.id] = node;
                }}
                type="button"
                className={
                  isSelected
                    ? "product-category-tab is-selected"
                    : "product-category-tab"
                }
                role="tab"
                id={tabId}
                aria-selected={isSelected ? "true" : "false"}
                aria-controls={panelId}
                tabIndex={isSelected ? 0 : -1}
                data-testid={`product-category-tab-${category.id}`}
                onClick={() => activateCategory(category.id)}
                onKeyDown={handleTabKeyDown}
              >
                {categoryCopy.label ?? category.label}
              </button>
            );
          })}
        </div>

        {PRODUCT_CATEGORY_TABS.map((category) => {
          const categoryCopy = categoryCopyById[category.id] ?? {};
          const isSelected = category.id === selectedCategoryId;
          const categoryProducts = PRODUCTS.filter((product) =>
            category.productIds.includes(product.id),
          );

          return (
            <div
              key={category.id}
              className="product-category-panel"
              role="tabpanel"
              id={`${category.id}-panel`}
              aria-labelledby={`${category.id}-tab`}
              tabIndex={0}
              hidden={!isSelected}
              data-testid={`product-category-panel-${category.id}`}
            >
              <p>{categoryCopy.description ?? category.description}</p>
              <ul>
                {categoryProducts.map((product) => (
                  <li key={product.id}>
                    {productCopyById[product.id]?.name ?? product.name}
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>

      <ul className="product-list" data-testid="product-list">
        {PRODUCTS.map((product) => (
          <ProductCard
            key={product.id}
            product={product}
            quantity={getProductQuantity(cartItems, product.id)}
            buttonEffects={buttonEffects}
            productEffects={resolvedProductEffects}
            onAdd={onAdd}
          />
        ))}
      </ul>
    </section>
  );
}
