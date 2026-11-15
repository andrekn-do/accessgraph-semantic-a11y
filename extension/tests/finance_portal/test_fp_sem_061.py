"""fp-sem-061: Show more statements replaces the list instead of adding to it (button-label-mismatch, graph context)."""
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

CASE = "fp-sem-061"


async def settle(page):
  await page.locator('[data-testid="savings-statements-status"]:not(:empty)').wait_for()


async def inspect(page):
  return {
    "months": await page.get_by_test_id("savings-statement-list").locator("a").all_inner_texts(),
    "status": await page.get_by_test_id("savings-statements-status").inner_text(),
  }


def test_fp_sem_061_requires_the_observed_result_state():
  assert_registered(CASE, "finance.statements.showMoreStatements", "loadMode")
  variant = registry_variant(CASE)
  assert variant["graph_context_needed"] == "required"
  assert variant["expected_state"] == {"benchmark_state_ids": ["FP-S006"], "routes": ["/statements"]}


def test_fp_sem_061_only_observed_replacement_is_recovered(finance_spa, finance_browser, tmp_path):
  seen = {}
  for label, profile, destination_state in (
    ("source-only", profile_for(CASE), None),
    ("clean", CLEAN, "statements"),
    ("seeded", profile_for(CASE), "statements"),
  ):
    manifest, seen[label] = run_async(finance_browser, acquire_transition(
      finance_browser, finance_spa.base_url, tmp_path / label, profile=profile, state="statements",
      source_name="statements", trigger_testid="show-more-statements", transition_text="activate Show more statements",
      destination_state=destination_state, settle=settle, inspect=inspect,
    ))
    assert manifest["transition_count"] == (0 if destination_state is None else 1)

  older = [f"Download {month} 2025 savings statement (PDF)" for month in ("October", "November", "December")]
  recent = [f"Download {month} 2026 savings statement (PDF)" for month in ("January", "February", "March")]
  assert seen["clean"] == {
    "months": recent + older, "status": "Showing 6 savings statements, October 2025 to March 2026.",
  }
  assert seen["seeded"] == {
    "months": older, "status": "Showing 3 savings statements, October 2025 to December 2025.",
  }

  assert score(tmp_path / "clean", CASE, "clean") == (0, 0)
  assert score(tmp_path / "seeded", CASE, "seeded") == (1, 1)
  # Without the observed transition the unchanged list and button are not enough.
  assert score(tmp_path / "source-only", CASE, "source-only") == (0, 0)
  # Source states (January to March shown) are identical before activation.
  check_single_fault(tmp_path / "clean", tmp_path / "seeded", "state_0000")
