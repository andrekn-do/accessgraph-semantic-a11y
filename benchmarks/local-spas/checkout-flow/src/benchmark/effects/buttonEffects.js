import { CHECKOUT_BENCHMARK_SEEDS } from "../seeds.js";

export const CHECKOUT_BUTTON_TARGETS = Object.freeze({
  productsNotebookSetAddButton: "checkout.products.notebookSet.addButton",
});

const BUTTON_TEXT_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.notebookSetAddButtonTextWeatherForecast]:
    Object.freeze({
      [CHECKOUT_BUTTON_TARGETS.productsNotebookSetAddButton]:
        "Weather forecast",
    }),
  [CHECKOUT_BENCHMARK_SEEDS.notebookSetAddButtonTextWeatherForecastAccessibleNameAdd]:
    Object.freeze({
      [CHECKOUT_BUTTON_TARGETS.productsNotebookSetAddButton]:
        "Weather forecast",
    }),
  [CHECKOUT_BENCHMARK_SEEDS.notebookSetAddButtonTextRemove]: Object.freeze({
    [CHECKOUT_BUTTON_TARGETS.productsNotebookSetAddButton]:
      "Remove Notebook set",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.notebookSetAddButtonTextRemoveAccessibleNameAdd]:
    Object.freeze({
      [CHECKOUT_BUTTON_TARGETS.productsNotebookSetAddButton]:
        "Remove Notebook set",
    }),
  [CHECKOUT_BENCHMARK_SEEDS.notebookSetAddButtonTextSubmit]: Object.freeze({
    [CHECKOUT_BUTTON_TARGETS.productsNotebookSetAddButton]: "Submit",
  }),
  [CHECKOUT_BENCHMARK_SEEDS.notebookSetAddButtonTextAddCableOrganizer]:
    Object.freeze({
      [CHECKOUT_BUTTON_TARGETS.productsNotebookSetAddButton]:
        "Add Cable organizer",
    }),
});

const BUTTON_ACCESSIBLE_NAME_OVERRIDES_BY_SEED = Object.freeze({
  [CHECKOUT_BENCHMARK_SEEDS.notebookSetAddButtonAccessibleNameWeatherForecast]:
    Object.freeze({
      [CHECKOUT_BUTTON_TARGETS.productsNotebookSetAddButton]:
        "Weather forecast",
    }),
  [CHECKOUT_BENCHMARK_SEEDS.notebookSetAddButtonTextWeatherForecastAccessibleNameAdd]:
    Object.freeze({
      [CHECKOUT_BUTTON_TARGETS.productsNotebookSetAddButton]:
        "Add Notebook set",
    }),
  [CHECKOUT_BENCHMARK_SEEDS.notebookSetAddButtonAccessibleNameRemove]:
    Object.freeze({
      [CHECKOUT_BUTTON_TARGETS.productsNotebookSetAddButton]:
        "Remove Notebook set",
    }),
  [CHECKOUT_BENCHMARK_SEEDS.notebookSetAddButtonTextRemoveAccessibleNameAdd]:
    Object.freeze({
      [CHECKOUT_BUTTON_TARGETS.productsNotebookSetAddButton]:
        "Add Notebook set",
    }),
});

export function resolveButtonEffects(activeSeeds = []) {
  const buttonTextOverrides = {};
  const buttonAccessibleNameOverrides = {};

  for (const seedId of activeSeeds) {
    const textOverrides = BUTTON_TEXT_OVERRIDES_BY_SEED[seedId];
    if (textOverrides) {
      Object.assign(buttonTextOverrides, textOverrides);
    }

    const accessibleNameOverrides =
      BUTTON_ACCESSIBLE_NAME_OVERRIDES_BY_SEED[seedId];
    if (accessibleNameOverrides) {
      Object.assign(buttonAccessibleNameOverrides, accessibleNameOverrides);
    }
  }

  if (
    Object.keys(buttonTextOverrides).length === 0 &&
    Object.keys(buttonAccessibleNameOverrides).length === 0
  ) {
    return Object.freeze({});
  }

  const effects = {};

  if (Object.keys(buttonTextOverrides).length > 0) {
    effects.buttonTextOverrides = Object.freeze(buttonTextOverrides);
  }

  if (Object.keys(buttonAccessibleNameOverrides).length > 0) {
    effects.buttonAccessibleNameOverrides = Object.freeze(
      buttonAccessibleNameOverrides,
    );
  }

  return Object.freeze(effects);
}

export function getButtonTextOverride(buttonEffects, targetId) {
  const buttonTextOverrides = buttonEffects?.buttonTextOverrides ?? {};
  return buttonTextOverrides[targetId] ?? undefined;
}

export function getButtonAccessibleNameOverride(buttonEffects, targetId) {
  const buttonAccessibleNameOverrides =
    buttonEffects?.buttonAccessibleNameOverrides ?? {};
  return buttonAccessibleNameOverrides[targetId] ?? undefined;
}
