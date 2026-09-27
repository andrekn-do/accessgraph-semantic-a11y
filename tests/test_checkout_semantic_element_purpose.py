from __future__ import annotations

import asyncio
import socket
import subprocess
import time
from contextlib import closing
from pathlib import Path
from urllib.request import urlopen

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
CHECKOUT_DIR = REPO_ROOT / "benchmarks" / "local-spas" / "checkout-flow"
VIEWPORT = {"width": 1280, "height": 720}
CHECKOUT_PROFILE_GLOBAL = "__ACCESSGRAPH_CHECKOUT_PROFILE__"
STATUS_REGION_SELECTOR = '[data-testid="status-region"]'
STATUS_TEXT = "Notebook set added to cart."
SHIPPING_DIALOG_SELECTOR = '[data-testid="shipping-information-dialog"]'
SHIPPING_DIALOG_TRIGGER_TEST_ID = "shipping-information-trigger"
SHIPPING_DIALOG_CLOSE_TEST_ID = "shipping-information-close"
SHIPPING_DIALOG_TITLE_ID = "shipping-information-title"
SHIPPING_DIALOG_TITLE = "Shipping information"
SHIPPING_DIALOG_BODY = (
  "Standard shipping is calculated during checkout. Delivery details are "
  "confirmed after you enter the shipping address."
)
BASELINE_PROFILES = (
  None,
  "checkout-clean-v1",
  "checkout-unknown-profile",
  "checkout-co-sem-006",
)
SEMANTIC_ROLE_CASES = {
  "checkout-co-sem-048": "search",
  "checkout-co-sem-049": "article",
}
SHIPPING_DIALOG_BASELINE_PROFILES = {
  None: "status",
  "checkout-clean-v1": "status",
  "checkout-unknown-profile": "status",
  "checkout-co-sem-006": "status",
  "checkout-co-sem-048": "search",
  "checkout-co-sem-049": "article",
}
SHIPPING_DIALOG_ROLE_CASES = {
  "checkout-co-sem-050": {
    "role": "article",
    "aria_modal": None,
    "status_role": "status",
  },
  "checkout-co-sem-051": {
    "role": "status",
    "aria_modal": None,
    "status_role": "status",
  },
}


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


def _start_vite_dev(*, port: int) -> subprocess.Popen[str]:
  vite_bin = CHECKOUT_DIR / "node_modules" / "vite" / "bin" / "vite.js"
  if not vite_bin.exists():
    pytest.skip(f"Vite executable is unavailable: {vite_bin}")
  return subprocess.Popen(
    [
      "node",
      str(vite_bin),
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


async def _with_checkout_page(callback, *, profile: str | None = None):
  playwright = pytest.importorskip("playwright.async_api")
  port = _find_free_port()
  server = _start_vite_dev(port=port)
  manager = None
  browser = None
  context = None
  try:
    base_url = f"http://127.0.0.1:{port}/"
    _wait_for_url(base_url, timeout_seconds=20)
    try:
      manager = await playwright.async_playwright().start()
    except Exception as exc:
      pytest.skip(f"Playwright could not start in this environment: {exc}")
    try:
      browser = await manager.chromium.launch(headless=True)
    except Exception as exc:
      pytest.skip(f"Playwright Chromium is unavailable: {exc}")
    context = await browser.new_context(viewport=VIEWPORT)
    if profile is not None:
      await context.add_init_script(
        f"window[{CHECKOUT_PROFILE_GLOBAL!r}] = {profile!r};"
      )
    page = await context.new_page()
    await page.goto(base_url, wait_until="domcontentloaded")
    return await callback(page)
  finally:
    if context is not None:
      await context.close()
    if browser is not None:
      await browser.close()
    if manager is not None:
      await manager.stop()
    _stop_process(server)


async def _assert_status_region_after_notebook_add(
  page,
  *,
  expected_role: str,
) -> None:
  status_region = page.locator(STATUS_REGION_SELECTOR)
  notebook_button = page.get_by_role("button", name="Add Notebook set")

  assert await page.locator('[data-testid="route-products"]').is_visible()
  assert await page.locator("h1", has_text="Products").is_visible()
  assert await page.title() == "Products | Brightlane Checkout"
  assert await notebook_button.is_visible()
  assert await status_region.evaluate("node => node.tagName.toLowerCase()") == "div"
  assert await status_region.get_attribute("role") == expected_role
  assert await status_region.get_attribute("aria-live") == "polite"
  assert await status_region.get_attribute("aria-label") is None
  assert await status_region.get_attribute("aria-labelledby") is None
  assert ((await status_region.text_content()) or "").strip() == ""

  await notebook_button.click()
  await page.wait_for_function(
    """({ selector, expected }) => {
      const region = document.querySelector(selector);
      return region && region.textContent.trim() === expected;
    }""",
    arg={"selector": STATUS_REGION_SELECTOR, "expected": STATUS_TEXT},
  )

  assert await status_region.evaluate("node => node.tagName.toLowerCase()") == "div"
  assert await status_region.get_attribute("role") == expected_role
  assert await status_region.get_attribute("aria-live") == "polite"
  assert await status_region.get_attribute("aria-atomic") is None
  assert await status_region.get_attribute("aria-label") is None
  assert await status_region.get_attribute("aria-labelledby") is None
  assert ((await status_region.text_content()) or "").strip() == STATUS_TEXT
  assert await page.get_by_role("button", name="Add Notebook set").is_visible()
  assert (
    (
      await page.locator(
        '[data-testid="product-quantity-prod-notebook-set"]'
      ).text_content()
    )
    or ""
  ).strip() == "In cart: 1 item"
  assert (
    (await page.locator('[data-testid="cart-summary-count"]').text_content()) or ""
  ).strip() == "2 items"
  assert (
    await status_region.locator(
      'button, input, select, textarea, a[href], [role="searchbox"]'
    ).count()
  ) == 0
  assert await page.locator('[data-testid="route-products"]').is_visible()
  assert await page.locator("h1", has_text="Products").is_visible()
  assert await page.title() == "Products | Brightlane Checkout"


async def _active_test_id(page) -> str | None:
  return await page.evaluate(
    """() => {
      const active = document.activeElement;
      return active ? active.getAttribute("data-testid") : null;
    }"""
  )


async def _wait_for_active_test_id(page, test_id: str) -> None:
  await page.wait_for_function(
    """expectedTestId =>
      document.activeElement?.getAttribute("data-testid") === expectedTestId
    """,
    arg=test_id,
  )


async def _open_shipping_dialog(page, *, expected_status_role: str):
  await page.get_by_role("link", name="Cart").click()
  await page.wait_for_url("**/cart")

  trigger = page.get_by_role("button", name=SHIPPING_DIALOG_TITLE)
  dialog = page.locator(SHIPPING_DIALOG_SELECTOR)

  assert await page.locator('[data-testid="route-cart"]').is_visible()
  assert await page.locator("h1", has_text="Cart").is_visible()
  assert await page.title() == "Cart | Brightlane Checkout"
  assert await trigger.is_visible()
  assert (
    await page.locator(STATUS_REGION_SELECTOR).get_attribute("role")
    == expected_status_role
  )

  await trigger.click()
  await dialog.wait_for(state="visible")
  await _wait_for_active_test_id(page, SHIPPING_DIALOG_CLOSE_TEST_ID)

  return dialog, trigger


async def _assert_shipping_dialog_state(
  page,
  *,
  expected_role: str,
  expected_aria_modal: str | None,
  expected_status_role: str,
) -> None:
  dialog, trigger = await _open_shipping_dialog(
    page,
    expected_status_role=expected_status_role,
  )

  assert await dialog.evaluate("node => node.tagName.toLowerCase()") == "div"
  assert await dialog.get_attribute("role") == expected_role
  assert await dialog.get_attribute("aria-modal") == expected_aria_modal
  assert await dialog.get_attribute("aria-labelledby") == SHIPPING_DIALOG_TITLE_ID
  assert await dialog.get_attribute("aria-live") is None
  assert await dialog.get_attribute("aria-atomic") is None
  assert await page.get_by_role(expected_role, name=SHIPPING_DIALOG_TITLE).is_visible()
  assert await page.locator(f"#{SHIPPING_DIALOG_TITLE_ID}").inner_text() == (
    SHIPPING_DIALOG_TITLE
  )
  assert SHIPPING_DIALOG_BODY in ((await dialog.text_content()) or "")
  assert await page.get_by_role("button", name="Close").is_visible()
  assert await _active_test_id(page) == SHIPPING_DIALOG_CLOSE_TEST_ID
  assert (
    await page.locator(STATUS_REGION_SELECTOR).get_attribute("role")
    == expected_status_role
  )
  assert await page.locator('[data-testid="route-cart"]').is_visible()
  assert await page.locator("h1", has_text="Cart").is_visible()
  assert await page.title() == "Cart | Brightlane Checkout"

  await page.keyboard.press("Tab")
  assert await _active_test_id(page) == SHIPPING_DIALOG_CLOSE_TEST_ID
  await page.keyboard.press("Shift+Tab")
  assert await _active_test_id(page) == SHIPPING_DIALOG_CLOSE_TEST_ID

  await page.keyboard.press("Escape")
  await dialog.wait_for(state="detached")
  await _wait_for_active_test_id(page, SHIPPING_DIALOG_TRIGGER_TEST_ID)
  assert await _active_test_id(page) == SHIPPING_DIALOG_TRIGGER_TEST_ID
  assert await trigger.is_visible()

  await trigger.click()
  await dialog.wait_for(state="visible")
  assert await _active_test_id(page) == SHIPPING_DIALOG_CLOSE_TEST_ID
  await page.get_by_role("button", name="Close").click()
  await dialog.wait_for(state="detached")
  await _wait_for_active_test_id(page, SHIPPING_DIALOG_TRIGGER_TEST_ID)
  assert await _active_test_id(page) == SHIPPING_DIALOG_TRIGGER_TEST_ID


@pytest.mark.parametrize("profile", BASELINE_PROFILES)
def test_checkout_status_region_keeps_baseline_semantics_for_unrelated_profiles(
  profile,
):
  asyncio.run(
    _with_checkout_page(
      lambda page: _assert_status_region_after_notebook_add(
        page,
        expected_role="status",
      ),
      profile=profile,
    )
  )


@pytest.mark.parametrize(
  "profile, expected_status_role",
  SHIPPING_DIALOG_BASELINE_PROFILES.items(),
)
def test_checkout_shipping_dialog_keeps_baseline_semantics_for_unrelated_profiles(
  profile,
  expected_status_role,
):
  asyncio.run(
    _with_checkout_page(
      lambda page: _assert_shipping_dialog_state(
        page,
        expected_role="dialog",
        expected_aria_modal="true",
        expected_status_role=expected_status_role,
      ),
      profile=profile,
    )
  )


@pytest.mark.parametrize("profile, expected", SHIPPING_DIALOG_ROLE_CASES.items())
def test_checkout_shipping_dialog_role_cases_update_dialog_role_only(
  profile,
  expected,
):
  asyncio.run(
    _with_checkout_page(
      lambda page: _assert_shipping_dialog_state(
        page,
        expected_role=expected["role"],
        expected_aria_modal=expected["aria_modal"],
        expected_status_role=expected["status_role"],
      ),
      profile=profile,
    )
  )


@pytest.mark.parametrize("profile, expected_role", SEMANTIC_ROLE_CASES.items())
def test_checkout_semantic_element_role_cases_update_status_region_role_only(
  profile,
  expected_role,
):
  asyncio.run(
    _with_checkout_page(
      lambda page: _assert_status_region_after_notebook_add(
        page,
        expected_role=expected_role,
      ),
      profile=profile,
    )
  )
