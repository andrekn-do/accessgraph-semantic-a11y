export const DEFAULT_PRODUCTS_LANGUAGE = "en";
export const PRODUCTS_LANGUAGE_OPTIONS = Object.freeze([
  Object.freeze({ code: "en", label: "English", rootLang: "en" }),
  Object.freeze({ code: "es", label: "Spanish", rootLang: "es" }),
]);

export const PRODUCTS_COPY_BY_LANGUAGE = deepFreeze({
  en: {
    route: {
      heading: "Products",
      summary: "Browse featured products and update the cart summary.",
    },
    list: {
      heading: "Featured products",
      description: "Browse featured products for your workspace.",
      categoryBrowserHeading: "Browse by category",
    },
    categories: {
      "desk-accessories": {
        label: "Desk accessories",
        description: "Lighting and cable tools for a tidy workspace.",
      },
      "office-supplies": {
        label: "Office supplies",
        description: "Everyday supplies for notes and planning.",
      },
    },
    products: {
      "prod-desk-lamp": {
        category: "Home office",
        name: "Desk lamp",
      },
      "prod-notebook-set": {
        category: "Stationery",
        name: "Notebook set",
      },
      "prod-cable-organizer": {
        category: "Accessories",
        name: "Cable organizer",
      },
    },
    productCard: {
      addButtonLabel: "Add {productName}",
      maxButtonLabel: "{productName} at maximum",
      notInCart: "Not in cart",
      inCartPrefix: "In cart",
      itemSingular: "item",
      itemPlural: "items",
    },
    cartSummary: {
      ariaLabel: "Current cart",
      heading: "Cart summary",
      items: "Items",
      subtotal: "Subtotal",
      shipping: "Shipping",
      orderTotal: "Order total",
      itemSingular: "item",
      itemPlural: "items",
    },
    statusMessages: {
      addedToCart: "{productName} added to cart.",
      quantityUpdated: "{productName} quantity updated to {quantity}.",
      maxQuantity: "{productName} is already at maximum quantity {maxQuantity}.",
    },
  },
  es: {
    route: {
      heading: "Productos",
      summary: "Explora productos destacados y actualiza el resumen del carrito.",
    },
    list: {
      heading: "Productos destacados",
      description: "Explora productos destacados para tu espacio de trabajo.",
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
  },
});

export function getProductsCopyForLanguage(language) {
  return (
    PRODUCTS_COPY_BY_LANGUAGE[language] ??
    PRODUCTS_COPY_BY_LANGUAGE[DEFAULT_PRODUCTS_LANGUAGE]
  );
}

export function getProductsRootLang(language) {
  return (
    PRODUCTS_LANGUAGE_OPTIONS.find((option) => option.code === language)
      ?.rootLang ?? "en"
  );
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
