export const CHECKOUT_SUPPORT_ORIGIN_GLOBAL =
  "__ACCESSGRAPH_CHECKOUT_SUPPORT_ORIGIN__";

export const RETURNS_SUPPORT_LABEL = "Returns and refunds";
export const RETURNS_SUPPORT_PATH = "/returns-and-refunds.html";

const DEFAULT_SUPPORT_ORIGIN = "http://127.0.0.1:8771";

export function getReturnsSupportHref() {
  const configuredOrigin =
    typeof window !== "undefined" &&
    typeof window[CHECKOUT_SUPPORT_ORIGIN_GLOBAL] === "string"
      ? window[CHECKOUT_SUPPORT_ORIGIN_GLOBAL]
      : DEFAULT_SUPPORT_ORIGIN;

  try {
    return new URL(RETURNS_SUPPORT_PATH, configuredOrigin).href;
  } catch {
    return new URL(RETURNS_SUPPORT_PATH, DEFAULT_SUPPORT_ORIGIN).href;
  }
}
