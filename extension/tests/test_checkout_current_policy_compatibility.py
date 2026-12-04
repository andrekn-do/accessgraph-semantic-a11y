from __future__ import annotations

import csv
import json
from copy import deepcopy
from pathlib import Path

import pytest

from extension.tools import current_policy_validation as current_policy
from extension.tools.validate_artifact_contracts import (
  ManifestIntegrityError,
  load_expected_case_ids,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
ARTIFACT_ROOT = REPOSITORY_ROOT / "extension" / "artifact_validation"
ACTIVE_PLAN = ARTIFACT_ROOT / "current-policy-validation-plan.json"
CHECKPOINT = (
  ARTIFACT_ROOT / "review-evidence"
  / "checkout-batch2-27-approval-preparation" / "checkpoint-index.json")
TARGET_CASES = frozenset({
  "co-sem-012", "co-sem-013", "co-sem-014", "co-sem-015", "co-sem-018",
  "co-sem-019", "co-sem-054", "co-sem-061", "co-sem-062", "co-sem-063",
  "co-sem-064", "co-sem-065", "co-sem-067", "co-sem-068", "co-sem-069",
  "co-sem-070", "co-sem-071", "co-sem-072", "co-sem-073", "co-sem-074",
  "co-sem-075", "co-sem-076", "co-sem-077", "co-sem-078", "co-sem-079",
  "co-sem-080", "co-sem-081", "co-sem-086", "co-sem-090", "co-sem-093",
  "co-sem-107", "co-sem-108", "co-sem-109", "co-sem-110", "co-sem-111",
  "co-sem-118", "co-sem-119", "co-sem-120", "co-sem-121", "co-sem-122",
  "co-sem-123", "co-sem-124", "co-sem-125", "co-sem-126", "co-sem-127",
  "co-sem-128", "co-sem-130", "co-sem-131", "co-sem-132", "co-sem-134",
  "co-sem-135", "co-sem-136", "co-sem-137", "co-sem-138",
  "co-sem-020", "co-sem-021", "co-sem-023", "co-sem-024", "co-sem-027",
  "co-sem-047", "co-sem-052", "co-sem-060", "co-sem-087", "co-sem-088",
  "co-sem-089", "co-sem-091", "co-sem-094", "co-sem-100", "co-sem-101",
  "co-sem-102", "co-sem-103", "co-sem-104", "co-sem-116", "co-sem-117",
  "co-sem-006", "co-sem-007", "co-sem-008", "co-sem-009", "co-sem-010",
  "co-sem-011", "co-sem-016", "co-sem-017", "co-sem-028", "co-sem-029",
  "co-sem-031", "co-sem-032", "co-sem-035", "co-sem-036", "co-sem-037",
  "co-sem-038", "co-sem-041", "co-sem-042", "co-sem-044", "co-sem-045",
  "co-sem-053", "co-sem-055", "co-sem-056", "co-sem-058", "co-sem-059",
  "co-sem-066", "co-sem-095", "co-sem-097", "co-sem-112", "co-sem-113",
  "co-sem-114", "co-sem-129", "co-sem-139",
})
TRACKER_FIELDS = (
  "case_id", "violation_type", "app", "short_description", "pattern", "tier",
  "baseline", "mutation", "why_unambiguous", "interaction_path",
  "evidence_state", "batch_id", "status", "notes",
)


def _read_json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _write_tracker(path: Path, rows: list[dict[str, str]]) -> Path:
  with path.open("w", encoding="utf-8", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=TRACKER_FIELDS)
    writer.writeheader()
    writer.writerows(rows)
  return path


def _root_tracker_rows() -> list[dict[str, str]]:
  with current_policy.DEFAULT_CHECKOUT_TRACKER.open(
    encoding="utf-8-sig", newline="",
  ) as handle:
    return list(csv.DictReader(handle))


def _row(case_id: str, *, app: str = "checkout",
         status: str = "implemented") -> dict[str, str]:
  return {
    field: ({"case_id": case_id, "app": app, "status": status}.get(field, ""))
    for field in TRACKER_FIELDS
  }


def _prospective_plan() -> dict:
  return deepcopy(_read_json(ACTIVE_PLAN))


def test_checkout_tracker_membership_is_narrow_and_normalized() -> None:
  checkout = load_expected_case_ids(
    current_policy.DEFAULT_CHECKOUT_TRACKER,
    applications=frozenset({current_policy.CHECKOUT_TRACKER_APPLICATION}),
  )

  assert current_policy.CHECKOUT_TRACKER_APPLICATION == "checkout"
  assert current_policy.CHECKOUT_POLICY_APPLICATION == "checkout-flow"
  assert current_policy.CHECKOUT_POLICY_APPLICATION in (
    current_policy.CURRENT_POLICY_APPLICATIONS)
  assert len(checkout) == 108
  assert all(case_id.startswith("co-sem-") for case_id in checkout)


def test_active_policy_matches_prospectively_validated_286_case_membership() -> None:
  active = current_policy.build_combined_manifest(_read_json(ACTIVE_PLAN))
  prospective = current_policy.build_combined_manifest(_prospective_plan())
  active_ids = {item["case_id"] for item in active["cases"]}
  prospective_ids = {item["case_id"] for item in prospective["cases"]}

  assert len(active_ids) == 286
  assert {case_id for case_id in active_ids if case_id.startswith("co-sem-")} == (
    TARGET_CASES)
  assert len(prospective_ids) == 286
  assert prospective_ids == active_ids


@pytest.mark.parametrize("status", ["planned", "blocked", "rejected"])
def test_selected_checkout_case_must_be_implemented(
  tmp_path: Path, status: str,
) -> None:
  rows = _root_tracker_rows()
  next(row for row in rows if row["case_id"] == "co-sem-013")["status"] = status
  tracker = _write_tracker(tmp_path / "tracker.csv", rows)

  with pytest.raises(ManifestIntegrityError, match="co-sem-013"):
    current_policy.build_combined_manifest(
      _prospective_plan(), checkout_tracker_path=tracker)


def test_selected_checkout_case_must_exist_in_tracker(tmp_path: Path) -> None:
  rows = [
    row for row in _root_tracker_rows() if row["case_id"] != "co-sem-013"]
  tracker = _write_tracker(tmp_path / "tracker.csv", rows)

  with pytest.raises(ManifestIntegrityError, match="co-sem-013"):
    current_policy.build_combined_manifest(
      _prospective_plan(), checkout_tracker_path=tracker)


def test_checkout_tracker_rejects_wrong_case_prefix(tmp_path: Path) -> None:
  tracker = _write_tracker(
    tmp_path / "tracker.csv", [_row("fp-sem-999")])

  with pytest.raises(ManifestIntegrityError, match="contradicts app"):
    load_expected_case_ids(tracker, applications=frozenset({"checkout"}))


def test_policy_rejects_contract_name_in_root_tracker_application(
  tmp_path: Path,
) -> None:
  rows = _root_tracker_rows()
  next(row for row in rows if row["case_id"] == "co-sem-013")["app"] = (
    "checkout-flow")
  tracker = _write_tracker(tmp_path / "tracker.csv", rows)

  with pytest.raises(ManifestIntegrityError, match="co-sem-013"):
    current_policy.build_combined_manifest(
      _prospective_plan(), checkout_tracker_path=tracker)


def test_checkout_tracker_rejects_duplicate_membership(tmp_path: Path) -> None:
  rows = _root_tracker_rows()
  duplicate = dict(next(row for row in rows if row["case_id"] == "co-sem-013"))
  duplicate["status"] = "planned"
  tracker = _write_tracker(tmp_path / "tracker.csv", [*rows, duplicate])

  with pytest.raises(ManifestIntegrityError, match="duplicate case ids"):
    load_expected_case_ids(tracker, applications=frozenset({"checkout"}))


def test_unrelated_root_tracker_records_are_not_extension_members(
  tmp_path: Path,
) -> None:
  tracker = _write_tracker(tmp_path / "tracker.csv", [
    _row("bs-sem-999", app="booking-scheduler"),
    _row("co-sem-014"),
  ])

  observed = load_expected_case_ids(
    tracker, applications=frozenset({"checkout"}))
  assert observed == frozenset({"co-sem-014"})


def test_only_selected_checkout_membership_is_active() -> None:
  implemented = current_policy.load_current_policy_implemented_case_ids()
  active = current_policy.build_combined_manifest(_read_json(ACTIVE_PLAN))
  active_ids = {item["case_id"] for item in active["cases"]}

  assert "co-sem-020" in implemented
  assert "co-sem-020" in active_ids
  assert {case_id for case_id in active_ids if case_id.startswith("co-sem-")} == (
    TARGET_CASES)
