from __future__ import annotations

import csv
import json
from copy import deepcopy
from pathlib import Path

import pytest

from extension.tools.validate_artifact_contracts import (
  CHECKOUT_GRAPH_APPLICATION,
  CHECKOUT_TRACKER_APPLICATION,
  DEFAULT_CHECKOUT_TRACKER,
  ManifestIntegrityError,
  load_graph_validation_requirements,
)


CHECKOUT_CASES = (
  "co-sem-027", "co-sem-089", "co-sem-102", "co-sem-103", "co-sem-104",
)


def _requirement(case_id: str, application: str = CHECKOUT_GRAPH_APPLICATION) -> dict:
  return {
    "case_id": case_id,
    "application": application,
    "destination_relation": "different",
    "strategy": "paired_transition_invariants",
    "source": {
      "clean_state": "source-clean",
      "seeded_state": "source-seeded",
      "route": "/source",
      "canonical_state": "CO-S001",
    },
    "clean_destination": {
      "state": "clean-destination",
      "route": "/clean",
      "canonical_state": "CO-S008",
      "trigger": {"data_testid": "clean-trigger"},
    },
    "seeded_destination": {
      "state": "seeded-destination",
      "route": "/seeded",
      "canonical_state": "CO-S009",
      "trigger": {"data_testid": "seeded-trigger"},
    },
    "inventory_membership": "contracted",
    "destination_references": {
      "clean": f"checkout-{case_id}-clean",
      "seeded": f"checkout-{case_id}-seeded",
    },
  }


def _write_requirements(tmp_path: Path, *items: dict) -> Path:
  path = tmp_path / "graph-requirements.json"
  path.write_text(json.dumps({
    "schema_version": "graph-validation-requirements-v1",
    "cases": list(items),
  }), encoding="utf-8")
  return path


def _write_extension_tracker_without_graph_cases(tmp_path: Path) -> Path:
  path = tmp_path / "extension-tracker.csv"
  path.write_text(
    "case_id,status,app,notes\n"
    "cp-sem-001,implemented,course-portal,\n",
    encoding="utf-8",
  )
  return path


def _write_combined_requirements(
  tmp_path: Path, *checkout_items: dict, omit_case_id: str | None = None,
) -> Path:
  current_path = (
    Path(__file__).resolve().parents[1]
    / "artifact_validation" / "graph-validation-requirements.json")
  current = json.loads(current_path.read_text(encoding="utf-8"))
  replacement_ids = {item["case_id"] for item in checkout_items}
  if omit_case_id is not None:
    current["cases"] = [
      item for item in current["cases"] if item["case_id"] != omit_case_id
    ]
  current["cases"] = [
    item for item in current["cases"] if item["case_id"] not in replacement_ids
  ]
  current["cases"].extend(checkout_items)
  path = tmp_path / "combined-graph-requirements.json"
  path.write_text(json.dumps(current), encoding="utf-8")
  return path


@pytest.mark.parametrize("case_id", CHECKOUT_CASES)
def test_loader_accepts_authoritative_checkout_case(
  tmp_path: Path, case_id: str,
) -> None:
  loaded = load_graph_validation_requirements(
    _write_requirements(tmp_path, _requirement(case_id)),
    tracker_path=_write_extension_tracker_without_graph_cases(tmp_path))

  assert loaded[case_id]["application"] == CHECKOUT_GRAPH_APPLICATION
  assert set(loaded) == {case_id}
  assert "co-sem-092" not in loaded


def test_loader_accepts_checkout_alongside_existing_requirements(
  tmp_path: Path,
) -> None:
  loaded = load_graph_validation_requirements(
    _write_combined_requirements(tmp_path, _requirement("co-sem-102")))

  assert len(loaded) == 34
  assert loaded["co-sem-102"]["application"] == CHECKOUT_GRAPH_APPLICATION


def test_loader_rejects_checkout_only_with_default_extension_tracker(
  tmp_path: Path,
) -> None:
  with pytest.raises(
    ManifestIntegrityError, match="do not match authoritative tracker",
  ):
    load_graph_validation_requirements(
      _write_requirements(tmp_path, _requirement("co-sem-102")))


def test_loader_rejects_combined_requirements_missing_extension_case(
  tmp_path: Path,
) -> None:
  with pytest.raises(
    ManifestIntegrityError, match="do not match authoritative tracker",
  ):
    load_graph_validation_requirements(_write_combined_requirements(
      tmp_path, _requirement("co-sem-102"), omit_case_id="cp-sem-014"))


def test_loader_rejects_unknown_checkout_case_in_complete_combined_document(
  tmp_path: Path,
) -> None:
  with pytest.raises(ManifestIntegrityError, match="absent from.*Checkout tracker"):
    load_graph_validation_requirements(
      _write_combined_requirements(tmp_path, _requirement("co-sem-999")))


@pytest.mark.parametrize("application", ["course-portal", "finance-portal"])
def test_loader_rejects_checkout_case_owned_by_another_application(
  tmp_path: Path, application: str,
) -> None:
  with pytest.raises(ManifestIntegrityError, match="contradicts app"):
    load_graph_validation_requirements(
      _write_requirements(tmp_path, _requirement("co-sem-102", application)))


@pytest.mark.parametrize("case_id", ["cp-sem-014", "fp-sem-024"])
def test_loader_rejects_non_checkout_case_owned_by_checkout(
  tmp_path: Path, case_id: str,
) -> None:
  with pytest.raises(ManifestIntegrityError, match="contradicts app"):
    load_graph_validation_requirements(
      _write_requirements(tmp_path, _requirement(case_id)))


def test_loader_rejects_unknown_checkout_case(tmp_path: Path) -> None:
  with pytest.raises(ManifestIntegrityError, match="absent from.*Checkout tracker"):
    load_graph_validation_requirements(
      _write_requirements(tmp_path, _requirement("co-sem-999")),
      tracker_path=_write_extension_tracker_without_graph_cases(tmp_path))


def test_loader_rejects_malformed_checkout_case(tmp_path: Path) -> None:
  with pytest.raises(ManifestIntegrityError, match="contradicts app"):
    load_graph_validation_requirements(
      _write_requirements(tmp_path, _requirement("co-sem-10x")))


@pytest.mark.parametrize("application", ["checkout", "checkout-app", ""])
def test_loader_rejects_checkout_aliases_and_missing_application(
  tmp_path: Path, application: str,
) -> None:
  requirement = _requirement("co-sem-102", application)
  with pytest.raises(ManifestIntegrityError, match="application|contradicts app"):
    load_graph_validation_requirements(
      _write_requirements(tmp_path, requirement))


def test_loader_rejects_checkout_case_not_marked_implemented(tmp_path: Path) -> None:
  with DEFAULT_CHECKOUT_TRACKER.open(encoding="utf-8-sig", newline="") as handle:
    reader = csv.DictReader(handle)
    rows = list(reader)
    fieldnames = reader.fieldnames
  assert fieldnames is not None
  next(row for row in rows if row["case_id"] == "co-sem-102")["status"] = "planned"
  tracker = tmp_path / "checkout-tracker.csv"
  with tracker.open("w", encoding="utf-8", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

  with pytest.raises(ManifestIntegrityError, match="not implemented"):
    load_graph_validation_requirements(
      _write_requirements(tmp_path, _requirement("co-sem-102")),
      tracker_path=_write_extension_tracker_without_graph_cases(tmp_path),
      checkout_tracker_path=tracker)


def test_loader_rejects_invalid_destination_reference_sides(tmp_path: Path) -> None:
  requirement = deepcopy(_requirement("co-sem-102"))
  requirement["destination_references"].pop("seeded")

  with pytest.raises(ManifestIntegrityError, match="must contain clean and seeded"):
    load_graph_validation_requirements(_write_requirements(tmp_path, requirement))


def test_existing_graph_requirements_retain_application_isolation() -> None:
  requirements = load_graph_validation_requirements()

  assert len(requirements) == 34
  assert sum(
    item["application"] == "booking-scheduler" for item in requirements.values()) == 2
  assert sum(
    item["application"] == "course-portal" for item in requirements.values()) == 14
  assert sum(
    item["application"] == "finance-portal" for item in requirements.values()) == 13
  assert sum(
    item["application"] == "task-manager" for item in requirements.values()) == 1
  checkout = {
    case_id for case_id, item in requirements.items()
    if item["application"] == CHECKOUT_GRAPH_APPLICATION
  }
  assert checkout == {"co-sem-089", "co-sem-102", "co-sem-103", "co-sem-104"}
  assert CHECKOUT_TRACKER_APPLICATION == "checkout"
