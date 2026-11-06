"""fp-sem-044: transfer amount field declares the currency purpose (autocomplete-purpose-mismatch)."""
from __future__ import annotations

from extension.tests.finance_portal.helpers import (
  CLEAN,
  acquire,
  assert_registered,
  check_single_fault,
  profile_for,
  registry_variant,
  run_async,
  score,
  score_counterfactual,
)

CASE = "fp-sem-044"


async def inspect(page):
  return {
    "amount": await page.get_by_label("Amount", exact=True).get_attribute("autocomplete"),
    "currency": await page.get_by_label("Currency").get_attribute("autocomplete"),
  }


def test_fp_sem_044_is_registered_as_initial_transfer_case():
  assert_registered(CASE, "finance.transfer.amount", "autocomplete")
  variant = registry_variant(CASE)
  assert variant["graph_context_needed"] == "not_required"
  assert variant["expected_state"] == {"benchmark_state_ids": ["FP-S003"], "routes": ["/transfer"]}


def test_fp_sem_044_only_seeded_amount_autocomplete_is_recovered(finance_spa, finance_browser, tmp_path):
  runs = {label: tmp_path / label for label in ("clean", "seeded")}
  seen = {}
  for label, profile in (("clean", CLEAN), ("seeded", profile_for(CASE))):
    seen[label] = run_async(finance_browser, acquire(
      finance_browser, finance_spa.base_url, runs[label], profile=profile, state="transfer",
      focused_state_name="transfer", action_path=["open Transfer"], inspect=inspect,
    ))

  assert seen["clean"] == {"amount": "transaction-amount", "currency": "transaction-currency"}
  assert seen["seeded"] == {"amount": "transaction-currency", "currency": "transaction-currency"}

  assert score(runs["clean"], CASE, "clean") == (0, 0)
  assert score(runs["seeded"], CASE, "seeded") == (1, 1)
  # Counterfactual: the Currency selector, which legitimately declares transaction-currency, does not match.
  def retarget(variant):
    evidence = variant["expected_evidence"]
    evidence.update(selector_hint="select#currency", control={"id": "currency"})
    evidence["attributes"].update(tag="select", accessible_name="Currency")
    evidence["attributes"].pop("type")

  assert score_counterfactual(runs["seeded"], CASE, "currency-select", tmp_path, retarget) == (0, 0)
  check_single_fault(runs["clean"], runs["seeded"], "FP-S003", scope=("amount",))
