from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.graph_reference_approvals import (
  GraphReferenceApprovalValidationError,
  validate_approval_files,
  validate_approval_record,
)


ROOT = Path(__file__).resolve().parents[2]
VALIDATION = ROOT / "extension/artifact_validation"
V2_ROOT = (
  VALIDATION
  / "review-evidence/booking-14-contract-recovery/batch-c"
  / "reference-context-reacquisition-v2"
)
APPROVALS = V2_ROOT / "reference-authoritative-approval"
RECORDS = {
  "booking-bs-sem-115-clean-schedule-historical-v2": (
    "booking-bs-sem-115-clean-schedule-historical-v2-approval.json",
    "bs-sem-115",
    "change-appointment",
    "/schedule",
    "BS-S002",
  ),
  "booking-bs-sem-115-clean-services-historical-v2": (
    "booking-bs-sem-115-clean-services-historical-v2-approval.json",
    "bs-sem-115",
    "change-service",
    "/services",
    "BS-S001",
  ),
  "booking-bs-sem-124-clean-confirmation-historical-v2": (
    "booking-bs-sem-124-clean-confirmation-historical-v2-approval.json",
    "bs-sem-124",
    "confirm-booking",
    "/confirmation",
    None,
  ),
  "booking-bs-sem-124-clean-details-historical-v2": (
    "booking-bs-sem-124-clean-details-historical-v2-approval.json",
    "bs-sem-124",
    "edit-details",
    "/details",
    "BS-S003",
  ),
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _test_source_sha(source: bytes) -> str:
  return hashlib.sha256(source.replace(b"\r\n", b"\n")).hexdigest()


def test_source_digest_ignores_only_crlf_conversion() -> None:
  source = Path(__file__).read_bytes().replace(b"\r\n", b"\n")
  expected = hashlib.sha256(source).hexdigest()
  assert _test_source_sha(source) == expected
  assert _test_source_sha(source.replace(b"\n", b"\r\n")) == expected
  assert _test_source_sha(source + b"\n# Changed source content.\n") != expected


def _record(reference_id: str) -> dict:
  return _json(APPROVALS / RECORDS[reference_id][0])


def test_all_four_records_pass_the_production_validator() -> None:
  paths = [APPROVALS / item[0] for item in RECORDS.values()]
  results = validate_approval_files(paths, repo_root=ROOT)
  assert len(results) == 4
  assert {result["status"] for result in results} == {
    "VALID_AUTHORITATIVE_REFERENCE_APPROVAL"}
  assert {result["reference_id"] for result in results} == set(RECORDS)
  assert {result["decision"] for result in results} == {"APPROVED"}


@pytest.mark.parametrize("reference_id", RECORDS)
def test_individual_ownership_transition_and_decision(reference_id: str) -> None:
  _, case_id, action, route, canonical = RECORDS[reference_id]
  record = _record(reference_id)
  assert record["reference"] == {
    "reference_id": reference_id,
    "case_id": case_id,
    "application": "booking-scheduler",
    "profile": "booking-clean",
  }
  assert record["transition"]["source"] == {
    "route": "/review", "canonical_state": "BS-S004"}
  assert record["transition"]["action"] == action
  assert record["transition"]["destination"] == {
    "route": route, "canonical_state": canonical}
  assert record["decision"]["outcome"] == "APPROVED"
  assert record["decision"]["reviewer"]["identity"] == "Andre Khoi Nguyen Do"
  assert record["decision"]["reviewer"]["role"] == (
    "AccessGraph dataset maintainer")
  assert "explicitly affirmed" in record["decision"]["reviewer"][
    "authority_basis"]


def test_confirmation_preserves_literal_canonical_null() -> None:
  reference_id = "booking-bs-sem-124-clean-confirmation-historical-v2"
  path = APPROVALS / RECORDS[reference_id][0]
  assert _record(reference_id)["transition"]["destination"][
    "canonical_state"] is None
  raw = path.read_text(encoding="utf-8")
  assert '"canonical_state": null' in raw
  assert '"canonical_state": ""' not in raw


@pytest.mark.parametrize("mutation", ("reference", "case", "proposal_digest"))
def test_cross_reference_case_and_proposal_substitutions_are_rejected(
  mutation: str,
) -> None:
  record = copy.deepcopy(_record(next(iter(RECORDS))))
  if mutation == "reference":
    record["reference"]["reference_id"] = next(iter(tuple(RECORDS)[1:]))
  elif mutation == "case":
    record["reference"]["case_id"] = "bs-sem-124"
  else:
    record["proposal"]["sha256"] = "0" * 64
  with pytest.raises(GraphReferenceApprovalValidationError):
    validate_approval_record(record, repo_root=ROOT)


def test_checkpoint_binds_exact_records_and_corrected_proposals() -> None:
  index = _json(APPROVALS / "checkpoint-index.json")
  assert index["status"] == "MAINTAINER_APPROVED_WITH_DOCUMENTED_LIMITATIONS"
  assert tuple(index["reference_ids"]) == tuple(RECORDS)
  assert index["authority"]["completed_approval_count"] == 4
  for reference_id, item in index["approvals"].items():
    assert item["decision"] == "APPROVED"
    assert item["validator_status"] == (
      "VALID_AUTHORITATIVE_REFERENCE_APPROVAL")
    assert _sha(ROOT / item["path"]) == item["sha256"]
    record = _record(reference_id)
    assert _sha(ROOT / record["proposal"]["path"]) == record["proposal"][
      "sha256"]
  for item in index["checkpoint_files"]:
    path = ROOT / item["path"]
    if path == Path(__file__).resolve():
      assert item["hash_mode"] == "sha256-lf-normalized"
      assert _test_source_sha(path.read_bytes()) == item["sha256"]
    else:
      assert "hash_mode" not in item
      assert _sha(path) == item["sha256"]


def test_active_policy_and_batch_c_lifecycle_remain_unchanged() -> None:
  plan = _json(VALIDATION / "current-policy-validation-plan.json")
  status = _json(VALIDATION / "implemented-current-policy-status.json")
  requirements = _json(VALIDATION / "graph-validation-requirements.json")
  active_cases = {
    case["case_id"]
    for manifest_name in plan["active_manifests"]
    for case in _json(VALIDATION / manifest_name)["cases"]
  }
  configured_references = {
    reference_id
    for source in plan["reference_sources"]
    for reference_id in source["references"]
  }
  assert len(plan["active_manifests"]) == 174
  assert len(active_cases) == 286
  assert len(configured_references) == 54
  assert len(requirements["cases"]) == 35
  assert status["implemented_case_count"] == 286
  assert status["status_counts"] == {
    "PASS": 284,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 2,
    "UNCONTRACTED": 0,
  }
  assert not {"bs-sem-115", "bs-sem-124", "co-sem-092"}.intersection(
    active_cases)
  assert not set(RECORDS).intersection(configured_references)
