import {
  CHECKOUT_LOCAL_LANGUAGE_TARGETS,
  getLocalLangOverride,
} from "../benchmark/effects/localLanguageEffects.js";
import {
  RETURNS_SUPPORT_LABEL,
  getReturnsSupportHref,
} from "../supportLinks.js";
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
  const cartSummaryLang = getLocalLangOverride(
    localLanguageEffects,
    CHECKOUT_LOCAL_LANGUAGE_TARGETS.productsCartSummary,
  );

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
          localLang={cartSummaryLang}
        />
        <section className="support-links" aria-labelledby="support-links-heading">
          <h2 id="support-links-heading">Support</h2>
          <p>Need help after checkout?</p>
          <a
            className="support-link"
            data-testid="support-returns"
            href={getReturnsSupportHref()}
          >
            {RETURNS_SUPPORT_LABEL}
          </a>
        </section>
      </aside>
    </div>
  );
}
