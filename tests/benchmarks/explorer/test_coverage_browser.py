from __future__ import annotations

import json
import threading

import pytest

from scripts.benchmarks.explorer import server
from scripts.benchmarks.explorer.coverage import load_coverage_payload


@pytest.fixture(scope="module")
def coverage_explorer_url():
  httpd = server.create_server("127.0.0.1", 0)
  thread = threading.Thread(target=httpd.serve_forever, daemon=True)
  thread.start()
  try:
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
  finally:
    httpd.shutdown()
    httpd.server_close()
    thread.join(timeout=5)


def test_dashboard_renders_and_matrix_filters_existing_case_list(
  coverage_explorer_url,
):
  playwright = pytest.importorskip("playwright.sync_api")
  with playwright.sync_playwright() as manager:
    browser = manager.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    try:
      page.goto(
        f"{coverage_explorer_url}/?view=coverage",
        wait_until="networkidle",
      )

      assert page.locator("#coverage-view").is_visible()
      assert page.locator("#show-cases").get_attribute("aria-pressed") == "false"
      assert page.locator("#show-coverage").get_attribute("aria-pressed") == "true"
      assert "[pressed]" in page.locator("#show-coverage").aria_snapshot()
      assert page.locator("#coverage-metrics .metric").count() == 8
      assert "328" in page.locator("#coverage-metrics .metric").first.text_content()
      assert page.locator("#taxonomy-table-body tr").count() == 15
      assert page.get_by_role(
        "button",
        name=(
          "0 implemented video-captions-inaccurate cases in Task Manager"
        ),
      ).is_disabled()
      rates = [
        float(value)
        for value in page.locator(".bar-track").evaluate_all(
          "elements => elements.map(element => element.getAttribute('aria-valuenow'))"
        )
      ]
      assert rates == pytest.approx([
        108 / 115 * 100,
        50 / 51 * 100,
        100,
        69 / 76 * 100,
        56 / 69 * 100,
      ])
      assert rates[1] > 90
      assert page.locator(".bar-value").all_text_contents() == [
        "108 / 115 (93.91%)",
        "50 / 51 (98.04%)",
        "17 / 17 (100%)",
        "69 / 76 (90.79%)",
        "56 / 69 (81.16%)",
      ]
      assert page.evaluate("implementationRate(0, 0)") == 0
      assert page.evaluate("implementationRate(200, 100)") == 100

      page.get_by_role(
        "button",
        name=(
          "3 implemented landmark-purpose-mismatch cases in Task Manager"
        ),
      ).click()

      assert page.locator("#cases-view").is_visible()
      assert page.locator("#filter-type").input_value() == (
        "landmark-purpose-mismatch"
      )
      assert page.locator("#filter-app").input_value() == "task-manager"
      assert page.locator("#case-count").text_content().startswith("3 cases")
      assert page.locator("#case-list .case-row").count() == 3

      page.locator("#show-coverage").click()
      page.get_by_role("radio", name="Accepted policy").check()
      page.get_by_role(
        "button",
        name="6 accepted link-text-mismatch cases in Finance Portal",
      ).click()

      assert page.locator("#filter-policy").input_value() == "accepted"
      assert page.locator("#case-count").text_content().startswith("6 cases")
      assert page.locator("#case-list .case-row").count() == 6
      assert page.locator("#show-cases").get_attribute("aria-pressed") == "true"

      page.locator("#filter-policy").select_option("")
      page.locator("#filter-type").select_option("")
      page.locator("#filter-app").select_option("")
      page.locator("#filter-status").select_option("blocked")
      page.locator("#case-list .case-row", has_text="co-sem-099").click()
      page.wait_for_function(
        "document.querySelector('#case-detail-title').textContent === 'co-sem-099'"
      )
      assert page.locator("#case-detail-title").text_content() == "co-sem-099"
      assert "Recorded reason" in page.locator("#detail-fields").text_content()
      assert "Replace the empty-alt design" in page.locator(
        "#detail-fields"
      ).text_content()
      assert page.evaluate(
        "document.body.scrollWidth <= document.documentElement.clientWidth"
      )

      page.set_viewport_size({"width": 390, "height": 844})
      page.goto(
        f"{coverage_explorer_url}/?view=coverage",
        wait_until="networkidle",
      )
      assert page.evaluate(
        "document.body.scrollWidth <= document.documentElement.clientWidth"
      )
    finally:
      browser.close()


def test_dashboard_displays_specific_coverage_validation_error(
  coverage_explorer_url,
):
  playwright = pytest.importorskip("playwright.sync_api")
  with playwright.sync_playwright() as manager:
    browser = manager.chromium.launch(headless=True)
    page = browser.new_page()
    page.route(
      "**/api/coverage",
      lambda route: route.fulfill(
        status=500,
        content_type="application/json",
        body=(
          '{"error":{"code":"coverage_data_invalid","message":'
          '"Coverage data invalid: Case co-sem-900 has invalid status '
          "'complete'.\"}}"
        ),
      ),
    )
    try:
      page.goto(
        f"{coverage_explorer_url}/?view=coverage",
        wait_until="networkidle",
      )
      assert page.locator("#coverage-status").text_content() == (
        "Coverage unavailable: Coverage data invalid: "
        "Case co-sem-900 has invalid status 'complete'."
      )
      assert page.locator("#coverage-metrics .metric").count() == 0
    finally:
      browser.close()


def test_failed_refresh_clears_stale_coverage_and_later_success_restores_it(
  coverage_explorer_url,
):
  payload = load_coverage_payload()
  response_state = {"valid": True}

  def fulfill_coverage(route):
    if response_state["valid"]:
      route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"coverage": payload}),
      )
      return
    route.fulfill(
      status=500,
      content_type="application/json",
      body=(
        '{"error":{"code":"coverage_data_invalid","message":'
        '"Coverage data invalid: Case co-sem-900 has invalid status '
        "'complete'.\"}}"
      ),
    )

  playwright = pytest.importorskip("playwright.sync_api")
  with playwright.sync_playwright() as manager:
    browser = manager.chromium.launch(headless=True)
    page = browser.new_page()
    page.route("**/api/coverage", fulfill_coverage)
    try:
      page.goto(
        f"{coverage_explorer_url}/?view=coverage",
        wait_until="networkidle",
      )
      assert page.locator("#coverage-metrics .metric").count() == 8
      assert page.locator("#application-bars .application-bar-row").count() == 5
      assert page.locator("#taxonomy-table-body tr").count() == 15
      assert page.locator("#coverage-matrix .coverage-heatmap").count() == 1
      assert page.locator("#interaction-metrics .metric").count() == 3

      page.locator(".heat-cell:not(:disabled)").first.click()
      assert page.locator("#cases-view").is_visible()
      assert page.evaluate("state.cellCaseIds instanceof Set")
      page.locator("#show-coverage").click()

      response_state["valid"] = False
      page.locator("#refresh-coverage").click()
      page.wait_for_function(
        "document.querySelector('#coverage-status').textContent.startsWith("
        "'Coverage unavailable:')"
      )

      assert page.locator("#coverage-metrics .metric").count() == 0
      assert page.locator("#application-bars .application-bar-row").count() == 0
      assert page.locator("#application-table-body tr").count() == 0
      assert page.locator("#taxonomy-table-body tr").count() == 0
      assert page.locator("#coverage-matrix").text_content() == ""
      assert page.locator("#interaction-metrics .metric").count() == 0
      assert page.locator("#coverage-sources li").count() == 0
      assert page.evaluate("state.coverage === null")
      assert page.evaluate("state.cellCaseIds === null")

      response_state["valid"] = True
      page.locator("#refresh-coverage").click()
      page.wait_for_function(
        "document.querySelector('#coverage-status').textContent.startsWith("
        "'Coverage reconciled')"
      )

      assert page.locator("#coverage-metrics .metric").count() == 8
      assert page.locator("#application-bars .application-bar-row").count() == 5
      assert page.locator("#taxonomy-table-body tr").count() == 15
      assert page.locator("#coverage-matrix .coverage-heatmap").count() == 1
      assert page.locator("#interaction-metrics .metric").count() == 3
    finally:
      browser.close()


def test_application_with_zero_designs_has_an_explicit_empty_bar(
  coverage_explorer_url,
):
  payload = load_coverage_payload()
  task_manager = next(
    item for item in payload["applications"] if item["app"] == "task-manager"
  )
  task_manager.update({
    "designs": 0,
    "implemented": 0,
    "planned": 0,
    "blocked": 0,
    "rejected": 0,
    "accepted_current_policy": 0,
  })
  finance = next(
    item for item in payload["applications"] if item["app"] == "finance-portal"
  )
  finance["implemented"] = 0

  playwright = pytest.importorskip("playwright.sync_api")
  with playwright.sync_playwright() as manager:
    browser = manager.chromium.launch(headless=True)
    page = browser.new_page()
    page.route(
      "**/api/coverage",
      lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"coverage": payload}),
      ),
    )
    try:
      page.goto(
        f"{coverage_explorer_url}/?view=coverage",
        wait_until="networkidle",
      )
      row = page.locator(".application-bar-row", has_text="Task Manager")
      assert row.locator(".bar-value").text_content() == "No designs"
      assert row.locator(".bar-fill").get_attribute("style") == "width: 0%;"
      assert row.locator(".bar-fill").evaluate("element => element.offsetWidth") == 0
      assert row.locator(".bar-track").get_attribute("aria-label") == (
        "Task Manager: no designs"
      )
      finance_row = page.locator(
        ".application-bar-row",
        has_text="Finance Portal",
      )
      assert finance_row.locator(".bar-value").text_content() == (
        "0 / 69 (0%)"
      )
      assert finance_row.locator(".bar-fill").evaluate(
        "element => element.offsetWidth"
      ) == 0
      assert finance_row.locator(".bar-track").get_attribute(
        "aria-valuenow"
      ) == "0"
      assert page.locator(
        ".application-bar-row",
        has_text="Checkout",
      ).locator(".bar-fill").evaluate("element => element.offsetWidth") > 0
    finally:
      browser.close()
