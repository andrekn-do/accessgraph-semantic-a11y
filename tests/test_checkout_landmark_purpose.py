from __future__ import annotations

import asyncio
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
  sys.path.insert(0, str(TESTS_DIR))

from test_checkout_product_category_tabs import _with_checkout_page


NAVIGATION_LANDMARK_CASES = {
  None: {
    "nav_name": "Checkout routes",
    "cart_visible_text": "Cart",
    "cart_accessible_name": "Cart",
    "cart_aria_label": None,
  },
  "checkout-clean-v1": {
    "nav_name": "Checkout routes",
    "cart_visible_text": "Cart",
    "cart_accessible_name": "Cart",
    "cart_aria_label": None,
  },
  "checkout-unknown-profile": {
    "nav_name": "Checkout routes",
    "cart_visible_text": "Cart",
    "cart_accessible_name": "Cart",
    "cart_aria_label": None,
  },
  "checkout-co-sem-006": {
    "nav_name": "Checkout routes",
    "cart_visible_text": "Cart",
    "cart_accessible_name": "Cart",
    "cart_aria_label": None,
  },
  "checkout-co-sem-020": {
    "nav_name": "Checkout routes",
    "cart_visible_text": "Weather forecast",
    "cart_accessible_name": "Weather forecast",
    "cart_aria_label": None,
  },
  "checkout-co-sem-052": {
    "nav_name": "Order totals",
    "cart_visible_text": "Cart",
    "cart_accessible_name": "Cart",
    "cart_aria_label": None,
  },
}


def test_checkout_navigation_landmark_case_updates_nav_name_only():
  async def assert_navigation_state(page, *, expected: dict[str, str | None]) -> None:
    nav = page.locator("nav.app-nav")
    products_link = page.locator('[data-testid="nav-products"]')
    cart_link = page.locator('[data-testid="nav-cart"]')
    footer = page.locator("footer.app-footer")

    assert await page.locator("h1", has_text="Products").is_visible()
    assert await page.locator(
      '[data-testid="product-add-prod-notebook-set"]',
    ).is_visible()
    assert await nav.evaluate("node => node.tagName.toLowerCase()") == "nav"
    assert await nav.get_attribute("role") is None
    assert await nav.get_attribute("aria-label") == expected["nav_name"]
    assert await page.get_by_role(
      "navigation",
      name=expected["nav_name"],
    ).is_visible()

    assert ((await products_link.text_content()) or "").strip() == "Products"
    assert await products_link.get_attribute("href") == "/products"
    assert await products_link.get_attribute("aria-current") == "page"
    assert await products_link.get_attribute("aria-label") is None
    assert await nav.get_by_role("link", name="Products").is_visible()

    assert ((await cart_link.text_content()) or "").strip() == expected[
      "cart_visible_text"
    ]
    assert await cart_link.get_attribute("href") == "/cart"
    assert await cart_link.get_attribute("aria-current") is None
    assert await cart_link.get_attribute("aria-label") == expected["cart_aria_label"]
    assert await nav.get_by_role(
      "link",
      name=expected["cart_accessible_name"],
    ).is_visible()

    assert await page.locator("main").get_attribute("aria-label") is None
    assert await footer.get_attribute("aria-label") is None
    assert "AccessGraph Shop" in ((await footer.text_content()) or "")

    await cart_link.click()
    await page.wait_for_url("**/cart")

    assert await page.title() == "Cart | Brightlane Checkout"
    assert await page.locator("h1", has_text="Cart").is_visible()
    assert await page.locator('[data-testid="cart-list"]').is_visible()
    assert await nav.get_attribute("aria-label") == expected["nav_name"]
    assert await page.locator('[data-testid="nav-products"]').get_attribute(
      "aria-current",
    ) is None
    assert await page.locator('[data-testid="nav-cart"]').get_attribute(
      "aria-current",
    ) == "page"
    assert (
      ((await page.locator('[data-testid="nav-cart"]').text_content()) or "")
      .strip()
    ) == expected["cart_visible_text"]

  for profile, expected in NAVIGATION_LANDMARK_CASES.items():
    asyncio.run(
      _with_checkout_page(
        lambda page, expected=expected: assert_navigation_state(
          page,
          expected=expected,
        ),
        profile=profile,
      )
    )
