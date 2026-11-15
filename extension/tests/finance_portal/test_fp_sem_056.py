"""fp-sem-056: transaction detail link opens a different transaction (link-text-mismatch, graph context)."""
from __future__ import annotations

from urllib.parse import urlsplit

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

CASE = "fp-sem-056"


async def settle(page):
  await page.wait_for_url("**/transaction-details?id=*")
  await page.get_by_test_id("transaction-details").wait_for()


async def inspect(page):
  return {
    "query": urlsplit(page.url).query,
    "h1": await page.locator("main h1").inner_text(),
    "amount": await page.get_by_test_id("detail-amount").inner_text(),
    "date": await page.get_by_test_id("detail-date").inner_text(),
  }


def test_fp_sem_056_requires_the_observed_destination():
  assert_registered(CASE, "finance.transactions.coffeeCornerDetails", "activationTarget")
  variant = registry_variant(CASE)
  assert variant["graph_context_needed"] == "required"
  assert variant["expected_state"] == {"benchmark_state_ids": ["FP-S002"], "routes": ["/transactions"]}
  assert variant["expected_candidate"]["destination_heading"] == "Bakery Lane"


def test_fp_sem_056_only_observed_wrong_transaction_is_recovered(finance_spa, finance_browser, tmp_path):
  seen = {}
  for label, profile, destination_state in (
    ("source-only", profile_for(CASE), None),
    ("clean", CLEAN, "transaction-details"),
    ("seeded", profile_for(CASE), "transaction-details"),
  ):
    manifest, seen[label] = run_async(finance_browser, acquire_transition(
      finance_browser, finance_spa.base_url, tmp_path / label, profile=profile, state="transactions",
      source_name="transactions", trigger_testid="details-p02", transition_text="activate View details (Coffee Corner)",
      destination_state=destination_state, settle=settle, inspect=inspect,
    ))
    assert manifest["transition_count"] == (0 if destination_state is None else 1)

  assert seen["clean"] == {"query": "id=p02", "h1": "Coffee Corner", "amount": "-4.50 euros", "date": "31 March 2026"}
  assert seen["seeded"] == {"query": "id=p01", "h1": "Bakery Lane", "amount": "-6.20 euros", "date": "30 March 2026"}

  assert score(tmp_path / "clean", CASE, "clean") == (0, 0)
  assert score(tmp_path / "seeded", CASE, "seeded") == (1, 1)
  # Without the observed transition the unchanged row link is not enough.
  assert score(tmp_path / "source-only", CASE, "source-only") == (0, 0)
  # Source states are identical: link text and href are unchanged.
  check_single_fault(tmp_path / "clean", tmp_path / "seeded", "state_0000")
