import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";
import { hasActiveSeed } from "../profiles.js";

const PRODUCT_IMAGE_ALT_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.deskLampImageAltDog]: Object.freeze({
    "prod-desk-lamp": "A dog",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.deskLampImageAltFloorLamp]: Object.freeze({
    "prod-desk-lamp": "Floor lamp",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.deskLampImageAltUserProfileAvatar]: Object.freeze({
    "prod-desk-lamp": "User profile avatar",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.deskLampImageAltPurpleDeskLamp]: Object.freeze({
    "prod-desk-lamp": "Purple desk lamp",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.deskLampImageAltTwoDeskLamps]: Object.freeze({
    "prod-desk-lamp": "Two desk lamps",
  }),
});

const PRODUCT_CONTENT_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.productsPageSpanishContentEnglishRoot]: deepFreeze({
    route: {
      heading: "Productos",
      summary:
        "Explora productos destacados y actualiza el resumen del carrito.",
    },
    list: {
      heading: "Productos destacados",
      description:
        "Explora productos destacados para tu espacio de trabajo.",
      categoryBrowserHeading: "Explora por categoria",
    },
    categories: {
      "desk-accessories": {
        label: "Accesorios de escritorio",
        description:
          "Iluminacion y herramientas para cables para un espacio de trabajo ordenado.",
      },
      "office-supplies": {
        label: "Material de oficina",
        description: "Suministros diarios para notas y planificacion.",
      },
    },
    products: {
      "prod-desk-lamp": {
        category: "Oficina en casa",
        name: "Lampara de escritorio",
      },
      "prod-notebook-set": {
        category: "Papeleria",
        name: "Juego de cuadernos",
      },
      "prod-cable-organizer": {
        category: "Accesorios",
        name: "Organizador de cables",
      },
    },
    productCard: {
      addButtonLabel: "Agregar {productName}",
      maxButtonLabel: "{productName} en cantidad maxima",
      notInCart: "No esta en el carrito",
      inCartPrefix: "En el carrito",
      itemSingular: "articulo",
      itemPlural: "articulos",
    },
    cartSummary: {
      ariaLabel: "Carrito actual",
      heading: "Resumen del carrito",
      items: "Articulos",
      subtotal: "Subtotal",
      shipping: "Envio",
      orderTotal: "Total del pedido",
      itemSingular: "articulo",
      itemPlural: "articulos",
    },
    statusMessages: {
      addedToCart: "{productName} agregado al carrito.",
      quantityUpdated: "Cantidad de {productName} actualizada a {quantity}.",
      maxQuantity: "{productName} ya esta en la cantidad maxima {maxQuantity}.",
    },
  }),
});

export function resolveProductsEffects(activeSeeds = []) {
  const effects = {};
  const imageAltOverrides = {};
  let productsContentOverrides = null;

  if (
    hasActiveSeed(
      activeSeeds,
      CHECKOUT_BENCHMARK_SEEDS.deskLampAddButtonNameRemove,
    )
  ) {
    effects.deskLampAddButtonAccessibleName = "Remove Desk lamp";
  }

  for (const seedId of activeSeeds) {
    const overrides = PRODUCT_IMAGE_ALT_OVERRIDES_BY_SEED[seedId];
    if (overrides) {
      Object.assign(imageAltOverrides, overrides);
    }

    const contentOverrides = PRODUCT_CONTENT_OVERRIDES_BY_SEED[seedId];
    if (contentOverrides) {
      productsContentOverrides = contentOverrides;
    }
  }

  if (Object.keys(imageAltOverrides).length > 0) {
    effects.imageAltOverrides = Object.freeze(imageAltOverrides);
  }
  if (productsContentOverrides) {
    effects.productsContentOverrides = productsContentOverrides;
  }

  return Object.freeze(effects);
}

function deepFreeze(value) {
  if (!value || typeof value !== "object") {
    return value;
  }

  for (const child of Object.values(value)) {
    deepFreeze(child);
  }

  return Object.freeze(value);
}
