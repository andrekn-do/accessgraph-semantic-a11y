from __future__ import annotations

import copy
import csv
import json
import shutil
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.current_policy_validation import build_combined_manifest
from extension.tools.validate_artifact_contracts import (
  ManifestIntegrityError,
  _load_manifest_entries,
  load_expected_case_ids,
  load_graph_validation_requirements,
)


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
TRACKER = ROOT / "extension" / "benchmarks" / "case-tracker-extension.csv"
SOURCE_TRACKER = ROOT / "benchmarks" / "case-tracker.csv"
APPROVED_SUFFIXES = (
  "112", "113", "114", "117", "120", "121", "122", "123", "125",
  "126", "127", "131", "132", "135", "136", "137", "141", "142",
  "143", "144", "145", "147", "148", "149", "150", "151", "152",
  "153", "154", "155", "156", "157", "158",
)
APPROVED_CASES = frozenset(f"bs-sem-{suffix}" for suffix in APPROVED_SUFFIXES)
GRAPH_CASES = frozenset({"bs-sem-123", "bs-sem-125"})
CONTRACTS = {
  "bs-sem-123": (
    PACKAGE / "contracts" / "booking-bs-sem-123-reviewed" / "bs-sem-123.json"),
  "bs-sem-125": (
    PACKAGE / "contracts" / "booking-bs-sem-125-graph-v2-reviewed"
    / "bs-sem-125.json"),
}
MANIFESTS = {
  "bs-sem-123": PACKAGE / "booking-bs-sem-123-reviewed-proposal-manifest.json",
  "bs-sem-125": PACKAGE / "booking-bs-sem-125-graph-v2-reviewed-manifest.json",
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _tracker_rows(path: Path) -> list[dict[str, str]]:
  with path.open(encoding="utf-8-sig", newline="") as handle:
    return list(csv.DictReader(handle))


def _runs(case_id: str) -> Path:
  return PACKAGE / "review-evidence" / case_id / "observed-runs-v1"


def _changed_manifest(
  tmp_path: Path, case_id: str, contract_data: dict,
) -> Path:
  contract_path = tmp_path / f"{case_id}.json"
  contract_path.write_text(json.dumps(contract_data), encoding="utf-8")
  manifest = _json(MANIFESTS[case_id])
  manifest["cases"][0]["contract"] = str(contract_path)
  manifest_path = tmp_path / f"{case_id}-manifest.json"
  manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
  return manifest_path


def test_tracker_registers_exactly_the_33_approved_booking_cases() -> None:
  rows = _tracker_rows(TRACKER)
  source_rows = {
    row["case_id"]: row for row in _tracker_rows(SOURCE_TRACKER)
    if row["case_id"] in APPROVED_CASES
  }
  booking_rows = [row for row in rows if row["app"] == "booking-scheduler"]

  assert len(booking_rows) == 33
  assert {row["case_id"] for row in booking_rows} == APPROVED_CASES
  assert len({row["case_id"] for row in rows}) == len(rows)
  assert all(row["status"] == "implemented" for row in booking_rows)
  assert {
    row["case_id"] for row in booking_rows
    if "graph-context: required" in row["notes"].casefold()
  } == GRAPH_CASES
  for row in booking_rows:
    source = source_rows[row["case_id"]]
    assert all(row[key] == source[key] for key in row if key != "notes")
    assert row["notes"].endswith(source["notes"])


def test_booking_application_cohort_uses_the_authoritative_prefix() -> None:
  assert load_expected_case_ids(
    TRACKER, applications=frozenset({"booking-scheduler"}),
  ) == APPROVED_CASES


def test_booking_graph_requirements_match_both_approved_contracts() -> None:
  requirements = load_graph_validation_requirements()
  booking = {
    case_id: item for case_id, item in requirements.items()
    if item["application"] == "booking-scheduler"
  }
  assert set(booking) == GRAPH_CASES
  assert booking["bs-sem-123"]["source"] == {
    "clean_state": "state_0000", "seeded_state": "state_0000",
    "route": "/details", "canonical_state": "BS-S003",
  }
  assert booking["bs-sem-123"]["clean_destination"]["canonical_state"] == (
    "BS-S004")
  assert booking["bs-sem-123"]["seeded_destination"]["trigger"][
    "accessible_name"] == (
      "Continue to review; this action also confirms the booking now")
  assert booking["bs-sem-125"]["source"] == {
    "clean_state": "state_0000", "seeded_state": "state_0000",
    "route": "/confirmation", "canonical_state": None,
  }
  assert booking["bs-sem-125"]["clean_destination"]["canonical_state"] == (
    "BS-S001")
  assert booking["bs-sem-125"]["seeded_destination"]["trigger"][
    "accessible_name"] == "View appointment"
  for case_id in GRAPH_CASES:
    assert booking[case_id]["strategy"] == "paired_transition_invariants"
    assert booking[case_id]["destination_relation"] == "equivalent"
    assert booking[case_id]["inventory_membership"] == "contracted"
    entries = _load_manifest_entries(
      MANIFESTS[case_id], {case_id}, {case_id: booking[case_id]})
    assert [entry["case_id"] for entry in entries] == [case_id]


@pytest.mark.parametrize("case_id", sorted(GRAPH_CASES))
def test_booking_graph_evidence_passes_required_checks(case_id: str) -> None:
  result = validate_case(
    _runs(case_id) / "clean", _runs(case_id) / "seeded",
    contract_from_dict(_json(CONTRACTS[case_id])),
  )
  assert result["overall_status"] == Status.PASS.value
  assert result["transition"]["status"] == Status.PASS.value
  assert result["destination_isolation"]["status"] == Status.PASS.value
  assert result["transition"]["status"] != Status.NOT_APPLICABLE.value
  assert result["destination_isolation"]["status"] != Status.NOT_APPLICABLE.value


@pytest.mark.parametrize("case_id", sorted(GRAPH_CASES))
def test_booking_graph_contract_mismatches_are_rejected(
  tmp_path: Path, case_id: str,
) -> None:
  requirement = load_graph_validation_requirements()[case_id]
  contract = _json(CONTRACTS[case_id])

  missing_transition = copy.deepcopy(contract)
  missing_transition["transition"] = None
  with pytest.raises(
    ManifestIntegrityError,
    match="requires source, transition, and destination validation",
  ):
    _load_manifest_entries(
      _changed_manifest(tmp_path, case_id, missing_transition),
      {case_id}, {case_id: requirement})

  wrong_trigger = copy.deepcopy(contract)
  wrong_trigger["transition"]["clean"]["trigger"]["data_testid"] = "wrong"
  with pytest.raises(ManifestIntegrityError, match="destination contradicts"):
    _load_manifest_entries(
      _changed_manifest(tmp_path, case_id, wrong_trigger),
      {case_id}, {case_id: requirement})

  wrong_destination = copy.deepcopy(contract)
  wrong_destination["transition"]["seeded"]["expected_route"] = "/wrong"
  with pytest.raises(ManifestIntegrityError, match="destination contradicts"):
    _load_manifest_entries(
      _changed_manifest(tmp_path, case_id, wrong_destination),
      {case_id}, {case_id: requirement})


@pytest.mark.parametrize("case_id", sorted(GRAPH_CASES))
def test_booking_broken_graph_edges_fail(tmp_path: Path, case_id: str) -> None:
  clean = tmp_path / case_id / "clean"
  seeded = tmp_path / case_id / "seeded"
  shutil.copytree(_runs(case_id) / "clean", clean)
  shutil.copytree(_runs(case_id) / "seeded", seeded)
  graph_path = clean / "graph.json"
  graph = _json(graph_path)
  graph["edges"] = []
  graph_path.write_text(json.dumps(graph), encoding="utf-8")

  result = validate_case(clean, seeded, contract_from_dict(_json(CONTRACTS[case_id])))
  assert result["overall_status"] != Status.PASS.value
  assert result["transition"]["status"] == Status.INSUFFICIENT_EVIDENCE.value


def test_historical_bs_sem_125_v1_cannot_satisfy_graph_v2_requirement() -> None:
  requirements = load_graph_validation_requirements()
  with pytest.raises(ManifestIntegrityError, match="source identity contradicts"):
    _load_manifest_entries(
      PACKAGE / "booking-bs-sem-125-reviewed-proposal-manifest.json",
      {"bs-sem-125"}, {"bs-sem-125": requirements["bs-sem-125"]})


def test_future_179_case_manifest_selects_only_graph_v2() -> None:
  active_plan = _json(PACKAGE / "current-policy-validation-plan.json")
  active = build_combined_manifest(active_plan)
  booking_manifests = [
    f"booking-bs-sem-{suffix}-reviewed-proposal-manifest.json"
    for suffix in APPROVED_SUFFIXES if suffix != "125"
  ]
  booking_manifests.append("booking-bs-sem-125-graph-v2-reviewed-manifest.json")
  proposed_plan = {
    "schema_version": "artifact-current-policy-validation-plan-v1",
    "active_manifests": [*active_plan["active_manifests"], *booking_manifests],
  }
  proposed = build_combined_manifest(proposed_plan)
  active_ids = {item["case_id"] for item in active["cases"]}
  proposed_ids = {item["case_id"] for item in proposed["cases"]}

  assert len(active_ids) == 146
  assert len(proposed_ids) == 179
  assert proposed_ids - active_ids == APPROVED_CASES
  assert "booking-bs-sem-125-reviewed-proposal-manifest.json" not in booking_manifests
  bs125 = next(item for item in proposed["cases"] if item["case_id"] == "bs-sem-125")
  assert bs125["contract"].endswith(
    "booking-bs-sem-125-graph-v2-reviewed/bs-sem-125.json")


def test_active_policy_and_results_remain_unchanged() -> None:
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  manifest = build_combined_manifest(plan)
  status = _json(PACKAGE / "implemented-current-policy-status.json")

  assert len(manifest["cases"]) == 146
  assert all(not item["case_id"].startswith("bs-sem-") for item in manifest["cases"])
  assert status["implemented_case_count"] == 146
  assert status["status_counts"] == {
    "PASS": 144, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0,
  }
