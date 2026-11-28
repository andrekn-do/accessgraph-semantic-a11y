from __future__ import annotations

import pytest

from scripts.benchmarks.explorer import coverage as coverage_module
from scripts.benchmarks.explorer.coverage import (
  CoverageDataError,
  build_coverage_payload,
  coverage_csv,
  load_coverage_payload,
)


def test_live_coverage_reconciles_authoritative_repository_sources():
  payload = load_coverage_payload()
  accepted_case_ids = coverage_module.load_accepted_current_policy_case_ids()
  tracker_rows = coverage_module.load_tracker_cases()
  accepted_by_app = {
    app: sum(
      case_id in accepted_case_ids
      for case_id, row in tracker_rows.items()
      if row["app"] == app
    )
    for app in {row["app"] for row in tracker_rows.values()}
  }

  assert payload["summary"] == {
    "designs": 329,
    "implemented": 304,
    "planned": 20,
    "blocked": 3,
    "rejected": 2,
    "taxonomy_families": 15,
    "applications": 5,
    "accepted_current_policy": len(accepted_case_ids),
  }
  assert {
    item["app"]: (
      item["designs"],
      item["implemented"],
      item["accepted_current_policy"],
    )
    for item in payload["applications"]
  } == {
    "checkout": (115, 108, accepted_by_app["checkout"]),
    "booking-scheduler": (51, 50, accepted_by_app["booking-scheduler"]),
    "task-manager": (17, 17, accepted_by_app["task-manager"]),
    "course-portal": (77, 70, accepted_by_app["course-portal"]),
    "finance-portal": (69, 59, accepted_by_app["finance-portal"]),
  }
  assert payload["interaction"] == {
    "available": True,
    "initial": 123,
    "post_interaction": 181,
    "missing_case_ids": [],
  }
  assert payload["graph_context"] == {
    "available": True,
    "required": 37,
    "not_required": 267,
    "missing_case_ids": [],
  }


def test_matrices_reconcile_to_implemented_and_accepted_totals():
  payload = load_coverage_payload()
  accepted_case_ids = coverage_module.load_accepted_current_policy_case_ids()

  implemented = sum(
    cell["count"]
    for row in payload["matrix"]["implemented"]["rows"]
    for cell in row["cells"]
  )
  accepted = sum(
    cell["count"]
    for row in payload["matrix"]["accepted"]["rows"]
    for cell in row["cells"]
  )
  taxonomy_implemented = sum(item["implemented"] for item in payload["taxonomy"])
  app_implemented = sum(item["implemented"] for item in payload["applications"])

  assert implemented == taxonomy_implemented == app_implemented == 304
  assert accepted == len(accepted_case_ids)
  assert set(payload["accepted_case_ids"]) == accepted_case_ids
  assert len(payload["matrix"]["implemented"]["rows"]) == 15


def test_synthetic_authoritative_input_changes_derived_totals():
  rows = {
    "co-sem-900": tracker_row(
      "co-sem-900", status="planned", violation_type="link-text-mismatch"
    ),
  }

  before = build_coverage_payload(
    rows,
    ["link-text-mismatch"],
    accepted_case_ids=[],
    graph_context_by_case={},
  )
  rows["co-sem-900"]["status"] = "implemented"
  after = build_coverage_payload(
    rows,
    ["link-text-mismatch"],
    accepted_case_ids=[],
    graph_context_by_case={"co-sem-900": "required"},
  )

  assert before["summary"]["implemented"] == 0
  assert before["summary"]["planned"] == 1
  assert after["summary"]["implemented"] == 1
  assert after["summary"]["planned"] == 0
  assert after["matrix"]["implemented"]["rows"][0]["cells"][0]["case_ids"] == [
    "co-sem-900"
  ]


def test_empty_family_and_missing_metadata_remain_visible_and_explicit():
  rows = {
    "co-sem-900": tracker_row(
      "co-sem-900",
      status="implemented",
      violation_type="link-text-mismatch",
      evidence_state="unknown",
    ),
  }

  payload = build_coverage_payload(
    rows,
    ["link-text-mismatch", "error-message-mismatch"],
    accepted_case_ids=[],
    graph_context_by_case={},
  )

  empty_family = payload["taxonomy"][1]
  assert empty_family["violation_type"] == "error-message-mismatch"
  assert empty_family["designs"] == 0
  assert empty_family["implemented"] == 0
  assert payload["interaction"]["available"] is False
  assert payload["interaction"]["missing_case_ids"] == ["co-sem-900"]
  assert payload["graph_context"]["available"] is False
  assert payload["graph_context"]["missing_case_ids"] == ["co-sem-900"]


@pytest.mark.parametrize("status", ["", "complete", "IMPLEMENTED"])
def test_unknown_or_missing_status_is_rejected(status):
  rows = {
    "co-sem-900": tracker_row(
      "co-sem-900", status=status, violation_type="link-text-mismatch"
    ),
  }

  with pytest.raises(
    CoverageDataError,
    match=rf"co-sem-900 has invalid status {status!r}",
  ):
    build_coverage_payload(
      rows,
      ["link-text-mismatch"],
      accepted_case_ids=[],
      graph_context_by_case={},
    )


@pytest.mark.parametrize("app", ["", "unknown-spa"])
def test_blank_or_unknown_application_is_rejected(app):
  rows = {
    "co-sem-900": {
      **tracker_row(
        "co-sem-900", status="implemented", violation_type="link-text-mismatch"
      ),
      "app": app,
    },
  }

  with pytest.raises(
    CoverageDataError,
    match=rf"co-sem-900 has invalid application {app!r}",
  ):
    build_coverage_payload(
      rows,
      ["link-text-mismatch"],
      accepted_case_ids=[],
      graph_context_by_case={},
    )


def test_invalid_graph_context_is_rejected_but_missing_is_explicit():
  rows = {
    "co-sem-900": tracker_row(
      "co-sem-900", status="implemented", violation_type="link-text-mismatch"
    ),
  }

  with pytest.raises(
    CoverageDataError,
    match="co-sem-900 has invalid graph_context_needed value 'sometimes'",
  ):
    build_coverage_payload(
      rows,
      ["link-text-mismatch"],
      accepted_case_ids=[],
      graph_context_by_case={"co-sem-900": "sometimes"},
    )

  payload = build_coverage_payload(
    rows,
    ["link-text-mismatch"],
    accepted_case_ids=[],
    graph_context_by_case={},
  )
  assert payload["graph_context"] == {
    "available": False,
    "required": 0,
    "not_required": 0,
    "missing_case_ids": ["co-sem-900"],
  }


@pytest.mark.parametrize(
  "value",
  [123, True, [], {}, None, "", "sometimes"],
)
def test_present_malformed_registry_graph_context_is_rejected(
  monkeypatch,
  value,
):
  monkeypatch.setattr(
    coverage_module,
    "load_benchmark_registry",
    lambda _path: {
      "variants": [{
        "variant_id": "co-sem-900",
        "graph_context_needed": value,
      }],
    },
  )

  with pytest.raises(
    CoverageDataError,
    match="co-sem-900 has invalid graph_context_needed value",
  ):
    coverage_module.load_graph_context_by_case()


@pytest.mark.parametrize("value", sorted(coverage_module.GRAPH_CONTEXT_VALUES))
def test_documented_registry_graph_context_values_are_accepted(
  monkeypatch,
  value,
):
  monkeypatch.setattr(
    coverage_module,
    "load_benchmark_registry",
    lambda _path: {
      "variants": [{
        "variant_id": "co-sem-900",
        "graph_context_needed": value,
      }],
    },
  )

  assert coverage_module.load_graph_context_by_case() == {
    "co-sem-900": value,
  }


def test_absent_registry_graph_context_remains_explicitly_unavailable(monkeypatch):
  monkeypatch.setattr(
    coverage_module,
    "load_benchmark_registry",
    lambda _path: {"variants": [{"variant_id": "co-sem-900"}]},
  )
  rows = {
    "co-sem-900": tracker_row(
      "co-sem-900",
      status="implemented",
      violation_type="link-text-mismatch",
    ),
  }

  graph_context = coverage_module.load_graph_context_by_case()
  payload = build_coverage_payload(
    rows,
    ["link-text-mismatch"],
    accepted_case_ids=[],
    graph_context_by_case=graph_context,
  )

  assert graph_context == {}
  assert payload["graph_context"] == {
    "available": False,
    "required": 0,
    "not_required": 0,
    "missing_case_ids": ["co-sem-900"],
  }


def test_accepted_tracker_status_counts_as_implemented_everywhere():
  rows = {
    "co-sem-900": tracker_row(
      "co-sem-900", status="accepted", violation_type="link-text-mismatch"
    ),
  }

  payload = build_coverage_payload(
    rows,
    ["link-text-mismatch"],
    accepted_case_ids=["co-sem-900"],
    graph_context_by_case={"co-sem-900": "not_required"},
  )

  assert payload["summary"]["implemented"] == 1
  assert sum(item["implemented"] for item in payload["applications"]) == 1
  assert payload["taxonomy"][0]["implemented"] == 1
  assert payload["matrix"]["implemented"]["rows"][0]["cells"][0]["count"] == 1


def test_reconciliation_rejects_a_corrupted_matrix(monkeypatch):
  rows = {
    "co-sem-900": tracker_row(
      "co-sem-900", status="implemented", violation_type="link-text-mismatch"
    ),
  }

  monkeypatch.setattr(
    coverage_module,
    "_build_matrix",
    lambda *_args, **_kwargs: {
      "apps": [],
      "rows": [{"violation_type": "link-text-mismatch", "cells": []}],
    },
  )

  with pytest.raises(
    CoverageDataError,
    match="implemented matrix total.*0 != 1",
  ):
    build_coverage_payload(
      rows,
      ["link-text-mismatch"],
      accepted_case_ids=[],
      graph_context_by_case={"co-sem-900": "not_required"},
    )


def test_accepted_policy_must_reference_an_implemented_tracker_case():
  rows = {
    "co-sem-900": tracker_row(
      "co-sem-900", status="planned", violation_type="link-text-mismatch"
    ),
  }

  with pytest.raises(CoverageDataError, match="not implemented"):
    build_coverage_payload(
      rows,
      ["link-text-mismatch"],
      accepted_case_ids=["co-sem-900"],
      graph_context_by_case={},
    )


def test_csv_exports_use_aggregated_values():
  payload = load_coverage_payload()

  applications = coverage_csv(payload, "applications")
  taxonomy = coverage_csv(payload, "taxonomy")

  finance = next(item for item in payload["applications"]
                 if item["app"] == "finance-portal")
  assert (
    "finance-portal,Finance Portal,69,59,10,0,0,"
    f"{finance['accepted_current_policy']}"
  ) in applications
  assert "image-alt-not-descriptive,1.1.1,Critical" in taxonomy


def tracker_row(
  case_id: str,
  *,
  status: str,
  violation_type: str,
  evidence_state: str = "initial",
) -> dict[str, str]:
  return {
    "case_id": case_id,
    "violation_type": violation_type,
    "app": "checkout",
    "status": status,
    "evidence_state": evidence_state,
  }
