import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";

const CART_CONTENT_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.cartPageSpanishContentEnglishRoot]: deepFreeze({
    route: {
      heading: "Carrito",
      summary: "Revisa los articulos del carrito y los controles de cantidad.",
    },
    progress: {
      heading: "Progreso de compra",
      steps: {
        cart: "Carrito",
        address: "Direccion de envio",
        payment: "Pago",
        review: "Revision",
      },
      stateLabels: {
        current: "Paso actual",
        previous: "Paso anterior",
        notStarted: "No iniciado",
      },
    },
    cartSection: {
      heading: "Articulos del carrito",
      description:
        "Revisa los productos seleccionados antes de ingresar los detalles de compra.",
    },
    cartItem: {
      categories: {
        "prod-desk-lamp": "Oficina en casa",
      },
      unitPrice: "Precio unitario",
      maxQuantity: "Maximo {maxQuantity} por articulo.",
      quantityGroupLabel: "Controles de cantidad de {itemName}",
      decreaseLabel: "Disminuir cantidad de {itemName}",
      quantityLabel: "Cantidad de {itemName}",
      increaseLabel: "Aumentar cantidad de {itemName}",
      lineTotal: "Total de linea",
    },
    cartSummary: {
      ariaLabel: "Totales del pedido",
      heading: "Resumen del carrito",
      items: "Articulos",
      subtotal: "Subtotal",
      shipping: "Envio",
      orderTotal: "Total del pedido",
      itemSingular: "articulo",
      itemPlural: "articulos",
    },
    preferences: {
      giftReceipt: "Recibo de regalo",
      giftReceiptNote: "Se incluira un recibo de regalo.",
      saveCart: "Guardar carrito",
      saveCartNote: "Carrito guardado para despues.",
    },
    deliveryEstimate: {
      trigger: "Estimacion de entrega",
      panel:
        "La entrega estandar suele llegar en 3-5 dias habiles despues del envio.",
    },
    shippingInformation: {
      trigger: "Informacion de envio",
      heading: "Informacion de envio",
      body:
        "El envio estandar se calcula durante la compra. Los detalles de entrega se confirman despues de ingresar la direccion de envio.",
      close: "Cerrar",
    },
    actions: {
      continueToAddress: "Continuar a direccion",
    },
    emptyCart: {
      heading: "Tu carrito esta vacio",
      description: "Agrega un producto antes de continuar con la compra.",
      continue: "Explorar productos",
    },
    statusMessages: {
      maxQuantity: "{productName} ya esta en cantidad maxima {maxQuantity}.",
      quantityUpdated: "Cantidad de {productName} actualizada a {quantity}.",
      removed: "{productName} eliminado del carrito.",
    },
  }),
});

export function resolveCartEffects(activeSeeds = []) {
  const effects = {};
  let cartContentOverrides = null;

  for (const seedId of activeSeeds) {
    const contentOverrides = CART_CONTENT_OVERRIDES_BY_SEED[seedId];
    if (contentOverrides) {
      cartContentOverrides = contentOverrides;
    }
  }

  if (cartContentOverrides) {
    effects.cartContentOverrides = cartContentOverrides;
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
