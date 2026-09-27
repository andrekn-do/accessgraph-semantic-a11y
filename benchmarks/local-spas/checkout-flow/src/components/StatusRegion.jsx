import {
  CHECKOUT_SEMANTIC_ELEMENT_TARGETS,
  getSemanticRoleOverride,
} from "../benchmark/effects/semanticElementEffects.js";

export function StatusRegion({ message, semanticElementEffects = {} }) {
  const role =
    getSemanticRoleOverride(
      semanticElementEffects,
      CHECKOUT_SEMANTIC_ELEMENT_TARGETS.appStatusRegionCartUpdate,
    ) ?? "status";

  return (
    <div
      className={message ? "status-region" : "status-region is-empty"}
      role={role}
      aria-live="polite"
      data-testid="status-region"
    >
      {message}
    </div>
  );
}
