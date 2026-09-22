from __future__ import annotations

import argparse
import asyncio
import json
import os
import socket
import subprocess
import sys
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

from playwright.async_api import Page, async_playwright

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
  sys.path.insert(0, str(REPO_ROOT))

from src.crawler.state.focused_run import (
  FocusedRunRecorder,
  FocusedStateSpec,
  capture_focused_transition_trigger,
)

CHECKOUT_DIR = (
  REPO_ROOT / "benchmarks" / "local-spas" / "checkout-flow"
)
DEFAULT_RUNS_ROOT = REPO_ROOT / "runs" / "benchmark" / "checkout_flow"
CLEAN_PROFILE = "checkout-clean-v1"
HARD_PILOT_PROFILE = "checkout-hard-pilot-001"
LANGUAGE_SWITCH_PROFILES = frozenset({
  "checkout-co-sem-015",
  "checkout-co-sem-019",
})
LANGUAGE_SWITCH_SPANISH_ROOT_LANG_BY_PROFILE = {
  "checkout-co-sem-015": "en",
  "checkout-co-sem-019": "es",
}
CHECKOUT_PROFILE_GLOBAL = "__ACCESSGRAPH_CHECKOUT_PROFILE__"
VIEWPORT = {"width": 1280, "height": 720}

VALID_ADDRESS_VALUES = {
  "address-full-name": "Jordan Lee",
  "address-email": "jordan.lee@example.test",
  "address-street": "42 Market Street",
  "address-city": "Portland",
  "address-state": "OR",
  "address-postal-code": "97205",
}

VALID_PAYMENT_VALUES = {
  "payment-cardholder": "Jordan Lee",
  "payment-card-number": "4242424242424242",
  "payment-expiry": "12/30",
  "payment-security-code": "123",
}


def _is_clean_profile(profile: str | None) -> bool:
  return profile in (None, "", CLEAN_PROFILE)


def _is_hard_pilot_profile(profile: str | None) -> bool:
  return profile == HARD_PILOT_PROFILE


def _is_language_switch_profile(profile: str | None) -> bool:
  return profile in LANGUAGE_SWITCH_PROFILES


def _npm_executable() -> str:
  return "npm.cmd" if os.name == "nt" else "npm"


def _run_command(
  cmd: list[str],
  *,
  cwd: Path,
  timeout_seconds: int,
) -> subprocess.CompletedProcess[str]:
  return subprocess.run(
    cmd,
    cwd=cwd,
    text=True,
    capture_output=True,
    timeout=timeout_seconds,
    check=False,
  )


def _build_app() -> None:
  result = _run_command(
    [_npm_executable(), "run", "build"],
    cwd=CHECKOUT_DIR,
    timeout_seconds=120,
  )
  if result.returncode != 0:
    raise RuntimeError(
      "Checkout benchmark build failed.\n"
      f"STDOUT:\n{result.stdout}\n\nSTDERR:\n{result.stderr}"
    )


def _find_free_port() -> int:
  with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as sock:
    sock.bind(("127.0.0.1", 0))
    return int(sock.getsockname()[1])


def _wait_for_url(url: str, *, timeout_seconds: int) -> None:
  deadline = time.perf_counter() + timeout_seconds
  last_error: Exception | None = None
  while time.perf_counter() < deadline:
    try:
      with urlopen(url, timeout=1) as response:
        if response.status == 200:
          return
    except Exception as error:
      last_error = error
      time.sleep(0.25)
  raise RuntimeError(f"Timed out waiting for {url}: {last_error}")


def _start_vite_preview(*, port: int) -> subprocess.Popen[str]:
  vite_bin = CHECKOUT_DIR / "node_modules" / "vite" / "bin" / "vite.js"
  if not vite_bin.exists():
    raise FileNotFoundError(
      f"Vite executable not found at {vite_bin}. "
      f"Run npm install in {CHECKOUT_DIR} first."
    )
  return subprocess.Popen(
    [
      "node",
      str(vite_bin),
      "preview",
      "--host",
      "127.0.0.1",
      "--port",
      str(port),
    ],
    cwd=CHECKOUT_DIR,
    text=True,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
  )


def _stop_process(process: subprocess.Popen[str]) -> None:
  if process.poll() is not None:
    return
  process.terminate()
  try:
    process.wait(timeout=5)
  except subprocess.TimeoutExpired:
    process.kill()


async def _assert_visible(page: Page, selector: str, message: str) -> None:
  if not await page.locator(selector).is_visible():
    raise AssertionError(message)


async def _assert_text(page: Page, selector: str, expected: str, message: str) -> None:
  actual = ((await page.locator(selector).text_content()) or "").strip()
  if actual != expected:
    raise AssertionError(f"{message}: expected {expected!r}, got {actual!r}")


async def _assert_text_contains(
  page: Page,
  selector: str,
  expected: str,
  message: str,
) -> None:
  actual = ((await page.locator(selector).text_content()) or "").strip()
  if expected not in actual:
    raise AssertionError(f"{message}: expected text to include {expected!r}, got {actual!r}")


async def _assert_attribute(
  page: Page,
  selector: str,
  name: str,
  expected: str | None,
  message: str,
) -> None:
  actual = await page.locator(selector).get_attribute(name)
  if actual != expected:
    raise AssertionError(f"{message}: expected {expected!r}, got {actual!r}")


async def _assert_label(page: Page, *, test_id: str, expected: str) -> None:
  actual = await page.evaluate(
    """({ testId }) => {
      const input = document.querySelector(`[data-testid="${testId}"]`);
      if (!input || !input.id) {
        return "";
      }
      const label = document.querySelector(`label[for="${input.id}"]`);
      return label ? label.textContent.trim() : "";
    }""",
    {"testId": test_id},
  )
  if expected not in actual:
    raise AssertionError(f"Label for {test_id} should include {expected!r}, got {actual!r}")


async def _assert_role_visible(page: Page, role: str, name: str, message: str) -> None:
  if not await page.get_by_role(role, name=name).is_visible():
    raise AssertionError(message)


async def _active_test_id(page: Page) -> str | None:
  return await page.evaluate(
    """() => {
      const active = document.activeElement;
      return active ? active.getAttribute("data-testid") : null;
    }"""
  )


async def _capture_state(
  page: Page,
  recorder: FocusedRunRecorder,
  *,
  benchmark_state_id: str,
  focused_state_name: str,
  action_path: list[str],
  key_validated_selectors: list[str],
  parent_focused_state_name: str | None = None,
  transition_text: str | None = None,
  transition_trigger: dict[str, object] | None = None,
) -> None:
  await recorder.capture_page_state(
    page,
    FocusedStateSpec(
      benchmark_state_id=benchmark_state_id,
      focused_state_name=focused_state_name,
      action_path=action_path,
      key_validated_selectors=key_validated_selectors,
      active_test_id=await _active_test_id(page),
      parent_focused_state_name=parent_focused_state_name,
      transition_text=transition_text,
      transition_trigger=transition_trigger or {},
    ),
  )


async def _capture_click_trigger(page: Page, selector: str) -> dict[str, object]:
  return await capture_focused_transition_trigger(
    page.locator(selector),
    action_type="click",
    selector=selector,
  )


async def _assert_products_workflow_ready(page: Page) -> None:
  await _assert_visible(page, '[data-testid="route-products"]', "Products route should be loaded")
  await _assert_visible(page, '[data-testid="product-list"]', "Product list should be visible")
  await _assert_visible(
    page,
    '[data-testid="product-add-prod-desk-lamp"]',
    "Desk lamp add button should be available for acquisition",
  )


async def _assert_products_clean_baseline(page: Page) -> None:
  await _assert_text(page, "h1", "Products", "Products route should have a clear h1")
  await _assert_attribute(
    page,
    '[data-testid="product-image-prod-desk-lamp"]',
    "alt",
    "Desk lamp with adjustable brass shade",
    "Desk lamp image alt should describe the baseline product image",
  )
  await _assert_role_visible(
    page,
    "button",
    "Add Desk lamp",
    "Desk lamp add button should expose the visible action name",
  )


async def _assert_products_language_state(
  page: Page,
  *,
  expected_root_lang: str,
  expected_heading: str,
  expected_markers: list[str],
  selected_language_test_id: str,
) -> None:
  actual_lang = await page.evaluate("document.documentElement.lang")
  if actual_lang != expected_root_lang:
    raise AssertionError(
      f"Products root language should be {expected_root_lang!r}, got {actual_lang!r}"
    )
  await _assert_text(
    page,
    "h1",
    expected_heading,
    "Products language state should expose the expected h1",
  )
  route_text = ((await page.locator('[data-testid="route-products"]').text_content()) or "")
  for marker in expected_markers:
    if marker not in route_text:
      raise AssertionError(
        f"Products language state should include {marker!r}; got {route_text!r}"
      )
  await _assert_attribute(
    page,
    f'[data-testid="{selected_language_test_id}"]',
    "aria-pressed",
    "true",
    "Selected Products language control should expose pressed state",
  )


async def _assert_cart_workflow_ready(page: Page) -> None:
  await _assert_visible(page, '[data-testid="route-cart"]', "Cart route should be loaded")
  await _assert_visible(page, '[data-testid="cart-list"]', "Cart list should be visible")
  await _assert_visible(
    page,
    '[data-testid="continue-to-address"]',
    "Continue-to-address control should be available for acquisition",
  )


async def _assert_cart_clean_baseline(page: Page) -> None:
  await _assert_text(page, "h1", "Cart", "Cart route should have a clear h1")
  await _assert_attribute(
    page,
    '[data-testid="cart-totals-region"]',
    "aria-label",
    "Order totals",
    "Cart totals region should have a baseline landmark name",
  )
  await _assert_text(
    page,
    '[data-testid="cart-quantity-prod-desk-lamp"]',
    "1",
    "Initial desk lamp quantity should be deterministic",
  )
  await _assert_text(
    page,
    '[data-testid="cart-summary-total"]',
    "$37.00",
    "Cart total should include deterministic shipping",
  )


async def _assert_address_workflow_ready(page: Page) -> None:
  await _assert_visible(page, '[data-testid="route-address"]', "Address route should be loaded")
  await _assert_visible(page, '[data-testid="address-form"]', "Address form should be visible")
  for test_id in (
    "address-full-name",
    "address-email",
    "address-street",
    "address-city",
    "address-state",
    "address-postal-code",
    "continue-to-payment",
  ):
    await _assert_visible(
      page,
      f'[data-testid="{test_id}"]',
      f"{test_id} should be available for acquisition",
    )


async def _assert_address_clean_baseline(page: Page) -> None:
  await _assert_text(
    page,
    "h1",
    "Shipping address",
    "Address route should have a clear h1",
  )
  await _assert_label(page, test_id="address-full-name", expected="Full name")
  await _assert_label(page, test_id="address-email", expected="Email")
  await _assert_label(page, test_id="address-street", expected="Street address")
  await _assert_label(page, test_id="address-postal-code", expected="ZIP code")
  await _assert_attribute(
    page,
    '[data-testid="address-street"]',
    "autocomplete",
    "street-address",
    "Street field autocomplete should match its purpose",
  )
  await _assert_attribute(
    page,
    '[data-testid="address-postal-code"]',
    "autocomplete",
    "postal-code",
    "Postal-code field autocomplete should match its purpose",
  )


async def _assert_address_postal_code_validation_state(page: Page) -> None:
  await _assert_visible(
    page,
    '[data-testid="address-form"]',
    "Address form should remain visible after invalid postal-code submission",
  )
  await _assert_visible(
    page,
    '[data-testid="address-zip-color-cue"]',
    "Address ZIP validation state should expose a visible ZIP cue",
  )


async def _assert_payment_workflow_ready(page: Page) -> None:
  await _assert_visible(page, '[data-testid="route-payment"]', "Payment route should be loaded")
  await _assert_visible(page, '[data-testid="payment-form"]', "Payment form should be visible")
  for test_id in (
    "payment-cardholder",
    "payment-card-number",
    "payment-expiry",
    "payment-security-code",
    "continue-to-review",
  ):
    await _assert_visible(
      page,
      f'[data-testid="{test_id}"]',
      f"{test_id} should be available for acquisition",
    )


async def _assert_payment_clean_baseline(page: Page) -> None:
  await _assert_text(page, "h1", "Payment", "Payment route should have a clear h1")
  await _assert_role_visible(
    page,
    "group",
    "Card details",
    "Payment fields should be grouped under a card details legend",
  )
  await _assert_label(page, test_id="payment-cardholder", expected="Cardholder name")
  await _assert_label(page, test_id="payment-card-number", expected="Card number")
  await _assert_label(page, test_id="payment-expiry", expected="Expiry")
  await _assert_label(page, test_id="payment-security-code", expected="Security code")
  await _assert_attribute(
    page,
    '[data-testid="payment-cardholder"]',
    "autocomplete",
    "cc-name",
    "Cardholder autocomplete should match its purpose",
  )
  await _assert_attribute(
    page,
    '[data-testid="payment-card-number"]',
    "autocomplete",
    "cc-number",
    "Card number autocomplete should match its purpose",
  )
  await _assert_attribute(
    page,
    '[data-testid="payment-expiry"]',
    "autocomplete",
    "cc-exp",
    "Expiry autocomplete should match its purpose",
  )
  await _assert_attribute(
    page,
    '[data-testid="payment-security-code"]',
    "autocomplete",
    "cc-csc",
    "Security code autocomplete should match its purpose",
  )
  await _assert_role_visible(
    page,
    "button",
    "Continue to review",
    "Payment submit button should expose its visible action name",
  )


async def _assert_review_workflow_ready(page: Page) -> None:
  await _assert_visible(page, '[data-testid="route-review"]', "Review route should be loaded")
  await _assert_visible(
    page,
    '[data-testid="review-shipping-summary"]',
    "Review should contain submitted shipping summary",
  )
  await _assert_visible(
    page,
    '[data-testid="review-payment-summary"]',
    "Review should contain submitted payment summary",
  )
  await _assert_visible(
    page,
    '[data-testid="review-order-summary"]',
    "Review should contain submitted order summary",
  )
  await _assert_visible(
    page,
    '[data-testid="review-place-order"]',
    "Place-order control should be available for acquisition",
  )


async def _assert_review_clean_baseline(page: Page) -> None:
  await _assert_text(page, "h1", "Review", "Review route should have a clear h1")
  await _assert_text_contains(
    page,
    '[data-testid="review-payment-card"]',
    "4242",
    "Review payment summary should expose a masked card ending",
  )
  await _assert_attribute(
    page,
    '[data-testid="review-product-image-prod-desk-lamp"]',
    "alt",
    "Desk lamp with adjustable brass shade",
    "Review product image alt should stay descriptive",
  )
  await _assert_role_visible(
    page,
    "button",
    "Place order",
    "Review route should expose the final order action by name",
  )


async def _fill_values(page: Page, values: dict[str, str]) -> None:
  for test_id, value in values.items():
    await page.locator(f'[data-testid="{test_id}"]').fill(value)


async def _run_capture(
  *,
  base_url: str,
  run_dir: Path,
  profile: str | None,
) -> dict[str, object]:
  async with async_playwright() as playwright:
    browser = await playwright.chromium.launch()
    context = await browser.new_context(viewport=VIEWPORT)
    should_assert_clean_baseline = _is_clean_profile(profile)
    if profile:
      await context.add_init_script(
        f"window[{json.dumps(CHECKOUT_PROFILE_GLOBAL)}] = {json.dumps(profile)};"
      )
    page = await context.new_page()

    recorder = FocusedRunRecorder(
      run_dir=run_dir,
      app_name="checkout-flow",
      benchmark_name="controlled-local-spas-checkout-flow",
      source_script=str(Path(__file__).relative_to(REPO_ROOT)),
    )

    await page.goto(f"{base_url}/products", wait_until="networkidle")
    await _assert_products_workflow_ready(page)
    if should_assert_clean_baseline:
      await _assert_products_clean_baseline(page)
    await _capture_state(
      page,
      recorder,
      benchmark_state_id="CO-S001",
      focused_state_name="products",
      action_path=["Products"],
      key_validated_selectors=[
        '[data-testid="product-list"]',
        '[data-testid="product-image-prod-desk-lamp"]',
        '[data-testid="product-add-prod-desk-lamp"]',
      ],
    )

    cart_parent_state = "products"
    cart_action_path = ["Products", "Cart"]
    if _is_language_switch_profile(profile):
      expected_spanish_root_lang = LANGUAGE_SWITCH_SPANISH_ROOT_LANG_BY_PROFILE[
        profile
      ]
      await _assert_products_language_state(
        page,
        expected_root_lang="en",
        expected_heading="Products",
        expected_markers=[
          "Browse featured products and update the cart summary.",
          "Desk accessories",
          "Add Desk lamp",
        ],
        selected_language_test_id="products-language-en",
      )
      choose_spanish_trigger = await _capture_click_trigger(
        page,
        '[data-testid="products-language-es"]',
      )
      await page.locator('[data-testid="products-language-es"]').click()
      await _assert_products_language_state(
        page,
        expected_root_lang=expected_spanish_root_lang,
        expected_heading="Productos",
        expected_markers=[
          "Explora productos destacados y actualiza el resumen del carrito.",
          "Accesorios de escritorio",
          "Agregar Lampara de escritorio",
        ],
        selected_language_test_id="products-language-es",
      )
      await _capture_state(
        page,
        recorder,
        benchmark_state_id="CO-S007",
        focused_state_name="products_spanish",
        action_path=["Products", "Spanish language"],
        key_validated_selectors=[
          '[data-testid="products-language-switcher"]',
          '[data-testid="products-language-es"]',
          '[data-testid="product-list"]',
        ],
        parent_focused_state_name="products",
        transition_text="Choose Spanish products language",
        transition_trigger=choose_spanish_trigger,
      )
      cart_parent_state = "products_spanish"
      cart_action_path = ["Products", "Spanish language", "Cart"]

    open_cart_trigger = await _capture_click_trigger(page, '[data-testid="nav-cart"]')
    await page.locator('[data-testid="nav-cart"]').click()
    await page.wait_for_url("**/cart")
    await _assert_cart_workflow_ready(page)
    if should_assert_clean_baseline:
      await _assert_cart_clean_baseline(page)
    await _capture_state(
      page,
      recorder,
      benchmark_state_id="CO-S002",
      focused_state_name="cart",
      action_path=cart_action_path,
      key_validated_selectors=[
        '[data-testid="cart-list"]',
        '[data-testid="cart-totals-region"]',
        '[data-testid="continue-to-address"]',
      ],
      parent_focused_state_name=cart_parent_state,
      transition_text="Open cart",
      transition_trigger=open_cart_trigger,
    )

    continue_to_address_trigger = await _capture_click_trigger(
      page,
      '[data-testid="continue-to-address"]',
    )
    await page.locator('[data-testid="continue-to-address"]').click()
    await page.wait_for_url("**/checkout/address")
    await _assert_address_workflow_ready(page)
    if should_assert_clean_baseline:
      await _assert_address_clean_baseline(page)
    await _capture_state(
      page,
      recorder,
      benchmark_state_id="CO-S003",
      focused_state_name="address",
      action_path=["Products", "Cart", "Address"],
      key_validated_selectors=[
        '[data-testid="address-form"]',
        '[data-testid="address-street"]',
        '[data-testid="continue-to-payment"]',
      ],
      parent_focused_state_name="cart",
      transition_text="Continue to address",
      transition_trigger=continue_to_address_trigger,
    )

    if _is_hard_pilot_profile(profile):
      invalid_address_values = {
        **VALID_ADDRESS_VALUES,
        "address-postal-code": "",
      }
      await _fill_values(page, invalid_address_values)
      address_validation_trigger = await _capture_click_trigger(
        page,
        '[data-testid="continue-to-payment"]',
      )
      await page.locator('[data-testid="continue-to-payment"]').click()
      await page.locator('[data-testid="address-zip-color-cue"]').wait_for()
      await _assert_address_postal_code_validation_state(page)
      await _capture_state(
        page,
        recorder,
        benchmark_state_id="CO-S006",
        focused_state_name="address_postal_code_validation",
        action_path=["Products", "Cart", "Address", "Address ZIP validation"],
        key_validated_selectors=[
          '[data-testid="address-form"]',
          '[data-testid="address-postal-code"]',
          '[data-testid="address-zip-color-cue"]',
          '[data-testid="continue-to-payment"]',
        ],
        parent_focused_state_name="address",
        transition_text="Submit address with missing ZIP code",
        transition_trigger=address_validation_trigger,
      )
      await page.locator('[data-testid="address-postal-code"]').fill(
        VALID_ADDRESS_VALUES["address-postal-code"]
      )
    else:
      await _fill_values(page, VALID_ADDRESS_VALUES)

    continue_to_payment_trigger = await _capture_click_trigger(
      page,
      '[data-testid="continue-to-payment"]',
    )
    await page.locator('[data-testid="continue-to-payment"]').click()
    await page.wait_for_url("**/checkout/payment")
    await _assert_payment_workflow_ready(page)
    if should_assert_clean_baseline:
      await _assert_payment_clean_baseline(page)
    await _capture_state(
      page,
      recorder,
      benchmark_state_id="CO-S004",
      focused_state_name="payment",
      action_path=["Products", "Cart", "Address", "Payment"],
      key_validated_selectors=[
        '[data-testid="payment-form"]',
        '[data-testid="payment-card-number"]',
        '[data-testid="continue-to-review"]',
      ],
      parent_focused_state_name="address",
      transition_text="Submit shipping address",
      transition_trigger=continue_to_payment_trigger,
    )

    await _fill_values(page, VALID_PAYMENT_VALUES)
    continue_to_review_trigger = await _capture_click_trigger(
      page,
      '[data-testid="continue-to-review"]',
    )
    await page.locator('[data-testid="continue-to-review"]').click()
    await page.wait_for_url("**/checkout/review")
    await _assert_review_workflow_ready(page)
    if should_assert_clean_baseline:
      await _assert_review_clean_baseline(page)
    await _capture_state(
      page,
      recorder,
      benchmark_state_id="CO-S005",
      focused_state_name="review",
      action_path=["Products", "Cart", "Address", "Payment", "Review"],
      key_validated_selectors=[
        '[data-testid="review-shipping-summary"]',
        '[data-testid="review-payment-summary"]',
        '[data-testid="review-order-summary"]',
      ],
      parent_focused_state_name="payment",
      transition_text="Submit payment details",
      transition_trigger=continue_to_review_trigger,
    )

    await browser.close()
    return recorder.write_run_artifacts()


def _profile_slug(profile: str | None) -> str:
  if not profile:
    return "no_profile"
  return "".join(character if character.isalnum() else "_" for character in profile).strip("_")


def _default_run_dir(profile: str | None) -> Path:
  timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  return DEFAULT_RUNS_ROOT / _profile_slug(profile) / f"run_{timestamp}"


def _parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser(
    description="Capture the clean Checkout benchmark baseline workflow."
  )
  parser.add_argument(
    "--profile",
    default=None,
    help=(
      "Checkout benchmark profile to inject. Omit for no profile. "
      f"The explicit clean profile is {CLEAN_PROFILE!r}."
    ),
  )
  parser.add_argument(
    "--run-dir",
    type=Path,
    default=None,
    help="Directory for the normalized focused run artifacts.",
  )
  parser.add_argument(
    "--skip-build",
    action="store_true",
    help="Use the existing dist output instead of running npm run build first.",
  )
  return parser.parse_args()


def main() -> int:
  args = _parse_args()
  run_dir = args.run_dir or _default_run_dir(args.profile)

  if not args.skip_build:
    _build_app()

  port = _find_free_port()
  preview = _start_vite_preview(port=port)
  base_url = f"http://127.0.0.1:{port}"

  try:
    _wait_for_url(f"{base_url}/products", timeout_seconds=20)
    manifest = asyncio.run(
      _run_capture(
        base_url=base_url,
        run_dir=run_dir,
        profile=args.profile,
      )
    )
  finally:
    _stop_process(preview)

  print(json.dumps(manifest, ensure_ascii=False, indent=2))
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
