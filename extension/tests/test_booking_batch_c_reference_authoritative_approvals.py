from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.graph_reference_approvals import validate_approval_files


ROOT = Path(__file__).resolve().parents[2]
CHECKPOINT = (
  ROOT
  / "extension/artifact_validation/review-evidence/booking-14-contract-recovery"
  / "batch-c/reference-authoritative-approval"
)
PACKAGE = Path(
  "D:/Thesis/checkpoint-reviews/"
  "accessgraph-booking-batch-c-four-destination-references-4c1559c2-v1"
)
RECORDS = {
  "booking-bs-sem-115-clean-schedule": (
    "booking-bs-sem-115-clean-schedule-authoritative-approval.json",
    "bs-sem-115",
    "/services",
    "BS-S001",
    "continue-to-schedule",
    "/schedule",
    "BS-S002",
  ),
  "booking-bs-sem-115-clean-services": (
    "booking-bs-sem-115-clean-services-authoritative-approval.json",
    "bs-sem-115",
    "/confirmation",
    None,
    "book-another-appointment",
    "/services",
    "BS-S001",
  ),
  "booking-bs-sem-124-clean-confirmation": (
    "booking-bs-sem-124-clean-confirmation-authoritative-approval.json",
    "bs-sem-124",
    "/review",
    "BS-S004",
    "confirm-booking",
    "/confirmation",
    None,
  ),
  "booking-bs-sem-124-clean-details": (
    "booking-bs-sem-124-clean-details-authoritative-approval.json",
    "bs-sem-124",
    "/schedule",
    "BS-S002",
    "continue-to-details",
    "/details",
    "BS-S003",
  ),
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.skipif(
  not PACKAGE.is_dir(),
  reason="retained external Booking reference package is unavailable",
)
def test_all_four_real_records_pass_the_production_validator() -> None:
  paths = [CHECKPOINT / item[0] for item in RECORDS.values()]
  results = validate_approval_files(paths, repo_root=ROOT)

  assert len(results) == 4
  assert {result["reference_id"] for result in results} == set(RECORDS)
  assert {result["decision"] for result in results} == {"APPROVED"}


@pytest.mark.parametrize("reference_id", RECORDS)
def test_individual_decisions_bind_exact_reference_transitions(
  reference_id: str,
) -> None:
  filename, case_id, source_route, source_canonical, action, route, canonical = (
    RECORDS[reference_id]
  )
  record = _json(CHECKPOINT / filename)

  assert record["reference"] == {
    "reference_id": reference_id,
    "case_id": case_id,
    "application": "booking-scheduler",
    "profile": "booking-clean",
  }
  assert record["transition"]["source"] == {
    "route": source_route,
    "canonical_state": source_canonical,
  }
  assert record["transition"]["action"] == action
  assert record["transition"]["destination"] == {
    "route": route,
    "canonical_state": canonical,
  }
  assert record["decision"]["reviewer"] == {
    "identity": "Andre Khoi Nguyen Do",
    "role": "AccessGraph dataset maintainer",
    "authority_basis": (
      "Maintainer of the AccessGraph benchmark dataset who explicitly selected "
      "the MAINTAINER_APPROVAL workflow for these four Booking Batch C graph "
      "references in the current project review conversation."
    ),
  }


def test_checkpoint_binds_exact_record_bytes() -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")
  assert index["status"] == "MAINTAINER_APPROVED_WITH_DOCUMENTED_LIMITATIONS"
  assert index["authority"]["independent_human_signoff_claimed"] is False
  assert index["authority"]["cryptographic_authentication_claimed"] is False
  assert set(index["approvals"]) == set(RECORDS)

  for reference_id, item in index["approvals"].items():
    path = ROOT / item["path"]
    assert path.name == RECORDS[reference_id][0]
    assert item["sha256"] == _sha256(path)


def test_approval_checkpoint_does_not_configure_or_activate_batch_c() -> None:
  artifact_root = ROOT / "extension/artifact_validation"
  plan = _json(artifact_root / "current-policy-validation-plan.json")
  active_cases: list[str] = []
  for manifest_name in plan["active_manifests"]:
    manifest = _json(artifact_root / manifest_name)
    active_cases.extend(case["case_id"] for case in manifest["cases"])

  configured_references = {
    reference_id
    for source in plan["reference_sources"]
    for reference_id in source["references"]
  }
  requirements = _json(artifact_root / "graph-validation-requirements.json")
  requirement_cases = {case["case_id"] for case in requirements["cases"]}

  assert len(plan["active_manifests"]) == 174
  assert len(active_cases) == len(set(active_cases)) == 286
  assert len(configured_references) == 54
  assert len(requirement_cases) == 35
  assert not {"bs-sem-115", "bs-sem-124"}.intersection(active_cases)
  assert not set(RECORDS).intersection(configured_references)
  assert not {"bs-sem-115", "bs-sem-124"}.intersection(requirement_cases)


def test_batch_c_contract_results_remain_insufficient_and_co_sem_092_inactive() -> None:
  artifact_root = ROOT / "extension/artifact_validation"
  batch_c = _json(
    artifact_root
    / "review-evidence/booking-14-contract-recovery/batch-c/checkpoint-index.json"
  )
  plan = _json(artifact_root / "current-policy-validation-plan.json")
  active_cases = {
    case["case_id"]
    for manifest_name in plan["active_manifests"]
    for case in _json(artifact_root / manifest_name)["cases"]
  }

  assert batch_c["cases"]["bs-sem-115"]["technical_validation"]["overall"] == (
    "INSUFFICIENT_EVIDENCE"
  )
  assert batch_c["cases"]["bs-sem-124"]["technical_validation"]["overall"] == (
    "INSUFFICIENT_EVIDENCE"
  )
  assert "co-sem-092" not in active_cases
