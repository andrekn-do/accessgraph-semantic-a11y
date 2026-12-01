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
  "co-sem-067", "co-sem-068", "co-sem-069", "co-sem-070", "co-sem-071",
  "co-sem-072", "co-sem-073", "co-sem-090", "co-sem-107", "co-sem-108",
  "co-sem-109", "co-sem-118", "co-sem-119", "co-sem-127", "co-sem-130",
  "co-sem-137", "co-sem-138",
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
  plan = deepcopy(_read_json(ACTIVE_PLAN))
  checkpoint = _read_json(CHECKPOINT)
  plan["active_manifests"].extend(
    Path(checkpoint["cases"][case_id]["manifest"]["path"]).name
    for case_id in checkpoint["case_ids"])
  return plan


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


def test_current_and_prospective_policy_membership_preflight() -> None:
  active = current_policy.build_combined_manifest(_read_json(ACTIVE_PLAN))
  prospective = current_policy.build_combined_manifest(_prospective_plan())
  active_ids = {item["case_id"] for item in active["cases"]}
  prospective_ids = {item["case_id"] for item in prospective["cases"]}

  assert len(active_ids) == 179
  assert not any(case_id.startswith("co-sem-") for case_id in active_ids)
  assert len(prospective_ids) == 206
  assert prospective_ids - active_ids == TARGET_CASES
  assert active_ids <= prospective_ids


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


def test_implemented_checkout_membership_does_not_activate_cases() -> None:
  implemented = current_policy.load_current_policy_implemented_case_ids()
  active = current_policy.build_combined_manifest(_read_json(ACTIVE_PLAN))
  active_ids = {item["case_id"] for item in active["cases"]}

  assert "co-sem-020" in implemented
  assert "co-sem-020" not in active_ids
  assert not any(case_id.startswith("co-sem-") for case_id in active_ids)
