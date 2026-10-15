from __future__ import annotations

import csv
import json

import pytest

from scripts.benchmarks import case_metadata


def test_resolve_implemented_checkout_case_uses_registry_profile():
  benchmark_case = case_metadata.resolve_case("co-sem-052")

  assert benchmark_case.case_id == "co-sem-052"
  assert benchmark_case.app == "checkout"
  assert benchmark_case.registry_app == "checkout-flow"
  assert benchmark_case.status == "implemented"
  assert benchmark_case.violation_type == "landmark-purpose-mismatch"
  assert benchmark_case.pattern == "landmark-navigation-wrong-accessible-label"
  assert benchmark_case.tier == "hard"
  assert benchmark_case.evidence_state == "initial"
  assert benchmark_case.executable_profile == "checkout-co-sem-052"
  assert benchmark_case.is_launchable


def test_resolve_planned_case_is_not_launchable(
  tmp_path,
  planned_benchmark_case,
  planned_tracker_row,
):
  tracker_path = tmp_path / "case-tracker.csv"
  registry_path = tmp_path / "benchmark-case-registry.json"
  with tracker_path.open("w", encoding="utf-8", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=case_metadata.TRACKER_FIELDS)
    writer.writeheader()
    writer.writerow(planned_tracker_row)
  registry_path.write_text(
    json.dumps({"seeded_configurations": []}),
    encoding="utf-8",
  )

  benchmark_case = case_metadata.resolve_case(
    planned_benchmark_case.case_id,
    tracker_path=tracker_path,
    registry_path=registry_path,
  )

  assert benchmark_case.case_id == planned_benchmark_case.case_id
  assert benchmark_case.status == "planned"
  assert benchmark_case.executable_profile is None
  assert not benchmark_case.is_launchable


def test_current_tracker_catalogue_is_fully_launchable():
  cases = [
    case_metadata.resolve_case(case_id)
    for case_id in case_metadata.load_tracker_cases()
  ]

  assert len(cases) == 66
  assert all(case.status == "implemented" for case in cases)
  assert all(case.is_launchable for case in cases)


def test_unknown_case_reports_available_ids():
  with pytest.raises(case_metadata.UnknownBenchmarkCaseError) as exc_info:
    case_metadata.resolve_case("co-sem-999")

  assert exc_info.value.case_id == "co-sem-999"
  assert "co-sem-052" in exc_info.value.available_case_ids


def test_tracker_registry_app_mismatch_is_rejected(tmp_path):
  tracker_path = tmp_path / "case-tracker.csv"
  registry_path = tmp_path / "benchmark-case-registry.json"
  with tracker_path.open("w", encoding="utf-8", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=case_metadata.TRACKER_FIELDS)
    writer.writeheader()
    writer.writerow(
      {
        "case_id": "co-sem-900",
        "violation_type": "landmark-purpose-mismatch",
        "app": "checkout",
        "short_description": "Mismatch fixture",
        "pattern": "mismatch-fixture",
        "tier": "hard",
        "baseline": "Correct landmark.",
        "mutation": "Wrong landmark.",
        "why_unambiguous": "The app values disagree.",
        "interaction_path": "Products page (initial state)",
        "evidence_state": "initial",
        "status": "implemented",
        "notes": "",
      }
    )

  registry_path.write_text(
    json.dumps(
      {
        "seeded_configurations": [
          {
            "configuration_id": "booking-co-sem-900",
            "app": "booking-flow",
            "seed_ids": ["co-sem-900"],
            "status": "implemented",
          }
        ]
      }
    ),
    encoding="utf-8",
  )

  with pytest.raises(case_metadata.CaseConfigurationError, match="tracker app"):
    case_metadata.resolve_case(
      "co-sem-900",
      tracker_path=tracker_path,
      registry_path=registry_path,
    )
