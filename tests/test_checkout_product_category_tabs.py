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


async def _with_checkout_page(callback):
  playwright = pytest.importorskip("playwright.async_api")
  port = _find_free_port()
  server = _start_vite_dev(port=port)
  manager = None
  browser = None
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
    page = await browser.new_page(viewport=VIEWPORT)
    await page.goto(base_url, wait_until="domcontentloaded")
    return await callback(page)
  finally:
    if browser is not None:
      await browser.close()
    if manager is not None:
      await manager.stop()
    _stop_process(server)


async def _assert_tab_state(page, *, selected_tab_id: str, inactive_tab_id: str) -> None:
  selected_tab = page.locator(f"#{selected_tab_id}")
  inactive_tab = page.locator(f"#{inactive_tab_id}")

  assert await selected_tab.get_attribute("aria-selected") == "true"
  assert await inactive_tab.get_attribute("aria-selected") == "false"
  assert await selected_tab.get_attribute("tabindex") == "0"
  assert await inactive_tab.get_attribute("tabindex") == "-1"
  selected_classes = (await selected_tab.get_attribute("class")) or ""
  inactive_classes = (await inactive_tab.get_attribute("class")) or ""
  assert "is-selected" in selected_classes.split()
  assert "is-selected" not in inactive_classes.split()


async def _assert_active_element(page, expected_id: str) -> None:
  await page.wait_for_function(
    "expectedId => document.activeElement && document.activeElement.id === expectedId",
    arg=expected_id,
  )


def test_checkout_product_category_tabs_are_accessible_and_preserve_products():
  async def run(page):
    footer = page.locator(
      '[data-testid="checkout-benchmark-app"] > footer.app-footer'
    )
    tablist = page.get_by_role("tablist", name="Product categories")
    desk_tab = page.get_by_role("tab", name="Desk accessories")
    office_tab = page.get_by_role("tab", name="Office supplies")
    desk_panel = page.locator("#desk-accessories-panel")
    office_panel = page.locator("#office-supplies-panel")

    assert await footer.count() == 1
    assert "AccessGraph Shop" in ((await footer.text_content()) or "")
    assert await tablist.is_visible()
    assert await desk_tab.is_visible()
    assert await office_tab.is_visible()

    assert await desk_tab.get_attribute("aria-controls") == "desk-accessories-panel"
    assert await office_tab.get_attribute("aria-controls") == "office-supplies-panel"
    assert await desk_panel.get_attribute("role") == "tabpanel"
    assert await office_panel.get_attribute("role") == "tabpanel"
    assert await desk_panel.get_attribute("aria-labelledby") == "desk-accessories-tab"
    assert await office_panel.get_attribute("aria-labelledby") == "office-supplies-tab"

    await _assert_tab_state(
      page,
      selected_tab_id="desk-accessories-tab",
      inactive_tab_id="office-supplies-tab",
    )
    assert await desk_panel.is_visible()
    assert not await office_panel.is_visible()
    assert "Desk lamp" in ((await desk_panel.text_content()) or "")
    assert "Cable organizer" in ((await desk_panel.text_content()) or "")

    for product_id in (
      "prod-desk-lamp",
      "prod-notebook-set",
      "prod-cable-organizer",
    ):
      assert await page.locator(f'[data-testid="product-{product_id}"]').is_visible()

    notebook_add = page.locator('[data-testid="product-add-prod-notebook-set"]')
    assert await notebook_add.is_visible()
    assert ((await notebook_add.text_content()) or "").strip() == "Add Notebook set"
    assert await page.locator('[data-testid^="product-add-prod-"]').count() == 3

    await office_tab.click()
    await _assert_tab_state(
      page,
      selected_tab_id="office-supplies-tab",
      inactive_tab_id="desk-accessories-tab",
    )
    assert await office_panel.is_visible()
    assert not await desk_panel.is_visible()
    assert "Notebook set" in ((await office_panel.text_content()) or "")

    await desk_tab.click()
    await _assert_tab_state(
      page,
      selected_tab_id="desk-accessories-tab",
      inactive_tab_id="office-supplies-tab",
    )
    assert await desk_panel.is_visible()
    assert "Desk lamp" in ((await desk_panel.text_content()) or "")
    assert "Cable organizer" in ((await desk_panel.text_content()) or "")

    await desk_tab.focus()
    await page.keyboard.press("ArrowRight")
    await _assert_active_element(page, "office-supplies-tab")
    await _assert_tab_state(
      page,
      selected_tab_id="office-supplies-tab",
      inactive_tab_id="desk-accessories-tab",
    )

    await page.keyboard.press("ArrowLeft")
    await _assert_active_element(page, "desk-accessories-tab")
    await _assert_tab_state(
      page,
      selected_tab_id="desk-accessories-tab",
      inactive_tab_id="office-supplies-tab",
    )

    await page.keyboard.press("End")
    await _assert_active_element(page, "office-supplies-tab")
    await _assert_tab_state(
      page,
      selected_tab_id="office-supplies-tab",
      inactive_tab_id="desk-accessories-tab",
    )

    await page.keyboard.press("Home")
    await _assert_active_element(page, "desk-accessories-tab")
    await _assert_tab_state(
      page,
      selected_tab_id="desk-accessories-tab",
      inactive_tab_id="office-supplies-tab",
    )

    await notebook_add.click()
    cart_count = (
      (await page.locator('[data-testid="cart-summary-count"]').text_content())
      or ""
    ).strip()
    assert cart_count == "2 items"
    assert "Notebook set added to cart." in (
      (await page.locator('[data-testid="status-region"]').text_content()) or ""
    )

  asyncio.run(_with_checkout_page(run))


def test_checkout_shipping_information_dialog_is_modal_and_accessible():
  async def run(page):
    await page.get_by_role("link", name="Cart").click()

    assert await page.locator("h1", has_text="Cart").is_visible()
    assert await page.locator('[data-testid="cart-list"]').is_visible()
    assert (
      (await page.locator('[data-testid="cart-quantity-prod-desk-lamp"]').text_content())
      or ""
    ).strip() == "1"
    assert (
      (await page.locator('[data-testid="cart-summary-count"]').text_content())
      or ""
    ).strip() == "1 item"
    assert (
      (await page.locator('[data-testid="cart-summary-shipping"]').text_content())
      or ""
    ).strip() == "$5.00"

    gift_receipt_switch = page.get_by_role("switch", name="Gift receipt")
    gift_receipt_note = page.locator('[data-testid="gift-receipt-note"]')
    save_cart_button = page.get_by_role("button", name="Save cart")
    save_cart_note = page.locator('[data-testid="save-cart-note"]')

    assert await gift_receipt_switch.is_visible()
    assert await gift_receipt_switch.get_attribute("aria-checked") == "false"
    assert "is-on" not in (
      (await gift_receipt_switch.get_attribute("class")) or ""
    ).split()
    assert await gift_receipt_note.count() == 0

    await gift_receipt_switch.click()
    assert await gift_receipt_switch.get_attribute("aria-checked") == "true"
    assert "is-on" in (
      (await gift_receipt_switch.get_attribute("class")) or ""
    ).split()
    assert "A gift receipt will be included." in (
      (await gift_receipt_note.text_content()) or ""
    )

    await gift_receipt_switch.click()
    assert await gift_receipt_switch.get_attribute("aria-checked") == "false"
    assert "is-on" not in (
      (await gift_receipt_switch.get_attribute("class")) or ""
    ).split()
    assert await gift_receipt_note.count() == 0

    assert await save_cart_button.is_visible()
    assert await save_cart_button.get_attribute("aria-pressed") == "false"
    assert "is-saved" not in (
      (await save_cart_button.get_attribute("class")) or ""
    ).split()
    assert await save_cart_note.count() == 0

    await save_cart_button.click()
    assert await save_cart_button.get_attribute("aria-pressed") == "true"
    assert "is-saved" in (
      (await save_cart_button.get_attribute("class")) or ""
    ).split()
    assert "Cart saved for later." in (
      (await save_cart_note.text_content()) or ""
    )

    await save_cart_button.click()
    assert await save_cart_button.get_attribute("aria-pressed") == "false"
    assert "is-saved" not in (
      (await save_cart_button.get_attribute("class")) or ""
    ).split()
    assert await save_cart_note.count() == 0

    delivery_button = page.get_by_role("button", name="Delivery estimate")
    delivery_panel = page.locator('[data-testid="delivery-estimate-panel"]')
    assert await delivery_button.is_visible()
    assert await delivery_button.get_attribute("aria-expanded") == "false"
    assert await delivery_button.get_attribute("aria-controls") == "delivery-estimate-panel"
    assert await delivery_panel.count() == 1
    assert await delivery_panel.get_attribute("hidden") == ""
    assert not await delivery_panel.is_visible()

    await delivery_button.click()
    assert await delivery_button.get_attribute("aria-expanded") == "true"
    assert await delivery_panel.get_attribute("hidden") is None
    assert await delivery_panel.is_visible()
    assert (
      "Standard delivery usually arrives in 3-5 business days after dispatch."
      in ((await delivery_panel.text_content()) or "")
    )

    await delivery_button.click()
    assert await delivery_button.get_attribute("aria-expanded") == "false"
    assert await delivery_panel.count() == 1
    assert await delivery_panel.get_attribute("hidden") == ""
    assert not await delivery_panel.is_visible()

    trigger = page.get_by_role("button", name="Shipping information")
    continue_button = page.locator('[data-testid="continue-to-address"]')
    assert await trigger.is_visible()
    assert await continue_button.is_visible()
    assert await page.locator('[data-testid="shipping-information-dialog"]').count() == 0

    await trigger.click()

    dialog_by_testid = page.locator('[data-testid="shipping-information-dialog"]')
    dialog = page.get_by_role("dialog", name="Shipping information")
    close_button = page.get_by_role("button", name="Close")
    assert await dialog.is_visible()
    assert await dialog_by_testid.get_attribute("role") == "dialog"
    assert await dialog_by_testid.get_attribute("aria-modal") == "true"
    assert (
      await dialog_by_testid.get_attribute("aria-labelledby")
    ) == "shipping-information-title"
    assert (
      (await page.locator("#shipping-information-title").text_content()) or ""
    ).strip() == "Shipping information"
    assert "Standard shipping is calculated during checkout." in (
      (await dialog.text_content()) or ""
    )

    await page.wait_for_function(
      "() => document.activeElement?.dataset?.testid === 'shipping-information-close'",
    )
    await page.keyboard.press("Tab")
    await page.wait_for_function(
      "() => document.activeElement?.dataset?.testid === 'shipping-information-close'",
    )
    await page.keyboard.press("Shift+Tab")
    await page.wait_for_function(
      "() => document.activeElement?.dataset?.testid === 'shipping-information-close'",
    )

    await close_button.click()
    assert await page.locator('[data-testid="shipping-information-dialog"]').count() == 0
    await page.wait_for_function(
      "() => document.activeElement?.dataset?.testid === 'shipping-information-trigger'",
    )

    await trigger.click()
    assert await dialog.is_visible()
    await page.keyboard.press("Escape")
    assert await page.locator('[data-testid="shipping-information-dialog"]').count() == 0
    await page.wait_for_function(
      "() => document.activeElement?.dataset?.testid === 'shipping-information-trigger'",
    )

    assert await page.locator("h1", has_text="Cart").is_visible()
    assert await page.locator('[data-testid="cart-list"]').is_visible()
    assert await continue_button.is_visible()
    assert (
      (await page.locator('[data-testid="cart-summary-total"]').text_content())
      or ""
    ).strip() == "$37.00"

  asyncio.run(_with_checkout_page(run))
