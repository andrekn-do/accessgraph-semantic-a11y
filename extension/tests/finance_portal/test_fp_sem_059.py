"""fp-sem-059: Reset filters clears only the search text (button-label-mismatch, graph context)."""
from __future__ import annotations

from extension.tests.finance_portal.helpers import (
  CLEAN,
  acquire_transition,
  assert_registered,
  check_single_fault,
  profile_for,
  registry_variant,
  run_async,
  score,
)

CASE = "fp-sem-059"


async def search_and_filter(page):
  await page.get_by_label("Search transactions").fill("coffee")
  await page.get_by_role("button", name="Search", exact=True).click()
  await page.get_by_test_id("search-results").wait_for()
  await page.get_by_role("button", name="Show filters").click()
  await page.get_by_label("Category").select_option("Groceries")
  await page.get_by_test_id("apply-filters").click()
  await page.get_by_test_id("filter-status").filter(has_text="Filters applied").wait_for()


async def settle(page):
  await page.get_by_test_id("filter-status").filter(has_text="Filters reset").wait_for()


async def inspect(page):
  return {
    "status": await page.get_by_test_id("filter-status").inner_text(),
    "category": await page.get_by_label("Category").input_value(),
    "search_results": await page.get_by_test_id("search-results").count(),
    "range": await page.get_by_test_id("transactions-range").inner_text(),
  }


def test_fp_sem_059_requires_the_observed_result_state():
  assert_registered(CASE, "finance.transactions.resetFilters", "keepsCategory")
  variant = registry_variant(CASE)
  assert variant["graph_context_needed"] == "required"
  assert variant["expected_state"] == {"benchmark_state_ids": ["FP-S002"], "routes": ["/transactions"]}


def test_fp_sem_059_only_observed_partial_reset_is_recovered(finance_spa, finance_browser, tmp_path):
  seen = {}
  for label, profile, destination_state in (
    ("source-only", profile_for(CASE), None),
    ("clean", CLEAN, "transactions"),
    ("seeded", profile_for(CASE), "transactions"),
  ):
    manifest, seen[label] = run_async(finance_browser, acquire_transition(
      finance_browser, finance_spa.base_url, tmp_path / label, profile=profile, state="transactions",
      source_name="transactions-filtered", trigger_testid="reset-filters", transition_text="activate Reset filters",
      destination_state=destination_state, interact=search_and_filter, settle=settle, inspect=inspect,
    ))
    assert manifest["transition_count"] == (0 if destination_state is None else 1)

  assert seen["clean"] == {
    "status": "Filters reset. Showing 30 transactions.", "category": "", "search_results": 0,
    "range": "Showing transactions 1 to 10 of 30",
  }
  assert seen["seeded"] == {
    "status": "Filters reset. Showing 6 transactions.", "category": "Groceries", "search_results": 0,
    "range": "Showing transactions 1 to 6 of 6",
  }

  assert score(tmp_path / "clean", CASE, "clean") == (0, 0)
  assert score(tmp_path / "seeded", CASE, "seeded") == (1, 1)
  # Without the observed transition the filtered source state is not enough.
  assert score(tmp_path / "source-only", CASE, "source-only") == (0, 0)
  # Source states (coffee search, Groceries filter) are identical before activation.
  check_single_fault(tmp_path / "clean", tmp_path / "seeded", "state_0000")
