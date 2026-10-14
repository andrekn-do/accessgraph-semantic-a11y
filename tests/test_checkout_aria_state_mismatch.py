from __future__ import annotations

import asyncio

from tests.test_checkout_product_category_tabs import _with_checkout_page


BASELINE_PROFILES = (
  None,
  "checkout-clean-v1",
  "checkout-unknown-profile",
  "checkout-co-sem-090",
)


async def _assert_desk_tab_actual_state(
  page,
  *,
  expected_desk_aria_selected: str,
) -> None:
  desk_tab = page.locator('[data-testid="product-category-tab-desk-accessories"]')
  office_tab = page.locator('[data-testid="product-category-tab-office-supplies"]')
  desk_panel = page.locator("#desk-accessories-panel")
  office_panel = page.locator("#office-supplies-panel")

  assert await page.locator("h1", has_text="Products").is_visible()
  assert await page.get_by_role("tablist", name="Product categories").is_visible()
  assert await desk_tab.get_attribute("role") == "tab"
  assert await office_tab.get_attribute("role") == "tab"
  assert await desk_tab.get_attribute("id") == "desk-accessories-tab"
  assert await office_tab.get_attribute("id") == "office-supplies-tab"
  assert await desk_tab.get_attribute("aria-controls") == "desk-accessories-panel"
  assert await office_tab.get_attribute("aria-controls") == "office-supplies-panel"
  assert ((await desk_tab.text_content()) or "").strip() == "Desk accessories"
  assert ((await office_tab.text_content()) or "").strip() == "Office supplies"

  assert await desk_tab.get_attribute("aria-selected") == expected_desk_aria_selected
  assert await office_tab.get_attribute("aria-selected") == "false"
  assert await desk_tab.get_attribute("tabindex") == "0"
  assert await office_tab.get_attribute("tabindex") == "-1"

  desk_classes = ((await desk_tab.get_attribute("class")) or "").split()
  office_classes = ((await office_tab.get_attribute("class")) or "").split()
  assert "is-selected" in desk_classes
  assert "is-selected" not in office_classes

  assert await desk_panel.get_attribute("role") == "tabpanel"
  assert await desk_panel.get_attribute("aria-labelledby") == "desk-accessories-tab"
  assert await office_panel.get_attribute("role") == "tabpanel"
  assert await office_panel.get_attribute("aria-labelledby") == "office-supplies-tab"
  assert await desk_panel.is_visible()
  assert not await office_panel.is_visible()
  assert "Desk lamp" in ((await desk_panel.text_content()) or "")
  assert "Cable organizer" in ((await desk_panel.text_content()) or "")
  assert "Notebook set" in ((await office_panel.text_content()) or "")


async def _assert_tab_switching_still_uses_application_state(
  page,
  *,
  office_selected_aria: tuple[str, str] = ("false", "true"),
  desk_reselected_aria: tuple[str, str] = ("true", "false"),
) -> None:
  desk_tab = page.locator('[data-testid="product-category-tab-desk-accessories"]')
  office_tab = page.locator('[data-testid="product-category-tab-office-supplies"]')
  desk_panel = page.locator("#desk-accessories-panel")
  office_panel = page.locator("#office-supplies-panel")

  await office_tab.click()
  assert await office_tab.get_attribute("tabindex") == "0"
  assert await desk_tab.get_attribute("tabindex") == "-1"
  assert "is-selected" in (((await office_tab.get_attribute("class")) or "").split())
  assert "is-selected" not in (((await desk_tab.get_attribute("class")) or "").split())
  assert await office_panel.is_visible()
  assert not await desk_panel.is_visible()
  assert await desk_tab.get_attribute("aria-selected") == office_selected_aria[0]
  assert await office_tab.get_attribute("aria-selected") == office_selected_aria[1]

  await desk_tab.click()
  assert await desk_tab.get_attribute("tabindex") == "0"
  assert await office_tab.get_attribute("tabindex") == "-1"
  assert "is-selected" in (((await desk_tab.get_attribute("class")) or "").split())
  assert "is-selected" not in (((await office_tab.get_attribute("class")) or "").split())
  assert await desk_panel.is_visible()
  assert not await office_panel.is_visible()
  assert await desk_tab.get_attribute("aria-selected") == desk_reselected_aria[0]
  assert await office_tab.get_attribute("aria-selected") == desk_reselected_aria[1]


def test_checkout_category_tabs_keep_baseline_aria_state_for_unrelated_profiles():
  async def run(page):
    await _assert_desk_tab_actual_state(
      page,
      expected_desk_aria_selected="true",
    )
    await _assert_tab_switching_still_uses_application_state(page)

  for profile in BASELINE_PROFILES:
    asyncio.run(_with_checkout_page(run, profile=profile))


def test_checkout_co_sem_066_marks_active_desk_tab_declared_unselected_only():
  async def run(page):
    await _assert_desk_tab_actual_state(
      page,
      expected_desk_aria_selected="false",
    )
    await _assert_tab_switching_still_uses_application_state(
      page,
      office_selected_aria=("false", "true"),
      desk_reselected_aria=("false", "false"),
    )

  asyncio.run(_with_checkout_page(run, profile="checkout-co-sem-066"))


def test_checkout_co_sem_067_keeps_stale_declared_selection_after_office_activation():
  async def run(page):
    await _assert_desk_tab_actual_state(
      page,
      expected_desk_aria_selected="true",
    )
    await _assert_tab_switching_still_uses_application_state(
      page,
      office_selected_aria=("true", "false"),
      desk_reselected_aria=("true", "false"),
    )

  asyncio.run(_with_checkout_page(run, profile="checkout-co-sem-067"))
