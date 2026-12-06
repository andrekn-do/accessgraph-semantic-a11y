from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
VALIDATION = ROOT / "extension/artifact_validation"
CHECKPOINT = (
  VALIDATION
  / "review-evidence/booking-14-contract-recovery/batch-c"
  / "reference-context-reacquisition-v2"
)
PREPARATION = CHECKPOINT / "reference-approval-preparation"
REFERENCE_IDS = (
  "booking-bs-sem-115-clean-schedule-historical-v2",
  "booking-bs-sem-115-clean-services-historical-v2",
  "booking-bs-sem-124-clean-confirmation-historical-v2",
  "booking-bs-sem-124-clean-details-historical-v2",
)
EXPECTED = {
  REFERENCE_IDS[0]: {
    "case": "bs-sem-115",
    "side": "clean",
    "action": "change-appointment",
    "destination": ("/schedule", "BS-S002"),
  },
  REFERENCE_IDS[1]: {
    "case": "bs-sem-115",
    "side": "seeded",
    "action": "change-service",
    "destination": ("/services", "BS-S001"),
  },
  REFERENCE_IDS[2]: {
    "case": "bs-sem-124",
    "side": "clean",
    "action": "confirm-booking",
    "destination": ("/confirmation", None),
  },
  REFERENCE_IDS[3]: {
    "case": "bs-sem-124",
    "side": "seeded",
    "action": "edit-details",
    "destination": ("/details", "BS-S003"),
  },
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


def _proposal(reference_id: str) -> dict:
  return _json(PREPARATION / f"{reference_id}-approval-proposal.json")


def test_exact_membership_ownership_and_pending_authority_boundary() -> None:
  paths = sorted(PREPARATION.glob("*-approval-proposal.json"))
  assert tuple(
    path.name.removesuffix("-approval-proposal.json") for path in paths
  ) == REFERENCE_IDS
  assert not list(PREPARATION.glob("*-authoritative-approval.json"))

  proposal_ids = set()
  for reference_id, expected in EXPECTED.items():
    proposal = _proposal(reference_id)
    proposal_ids.add(proposal["proposal_id"])
    assert proposal["reference_id"] == reference_id
    assert proposal["case_id"] == expected["case"]
    assert proposal["contract_invariant"] == expected["side"]
    assert proposal["application"] == "booking-scheduler"
    assert proposal["profile"] == "booking-clean"
    assert proposal["status"]["technical_validation"] == "TECHNICALLY_CHECKED"
    assert proposal["technical_validation"]["production_loader_validation"] == (
      "PASS")
    assert proposal["status"]["approval_recommendation"] == (
      "READY_FOR_APPROVAL")
    assert proposal["status"]["authoritative_decision"] == (
      "PENDING_EXPLICIT_MAINTAINER_DECISION")
    assert proposal["decision_readiness"]["route"] == "MAINTAINER_APPROVAL"
    assert proposal["decision_readiness"][
      "reference_specific_decision_recorded"] is False
    boundary = proposal["approval_boundary"]
    assert boundary["authoritative_approval_created"] is False
    assert boundary["authoritative_approval_id"] is None
    assert boundary["v1_approval_reused"] is False
  assert len(proposal_ids) == 4


def test_transition_and_technical_bindings_match_committed_v2_records() -> None:
  mappings = _json(CHECKPOINT / "reference-mappings.json")
  mapping_by_id = {item["reference_id"]: item for item in mappings["references"]}
  validation = _json(CHECKPOINT / "loader-compatibility/validation-summary.json")
  result_by_id = {item["reference_id"]: item for item in validation["references"]}

  assert tuple(mapping_by_id) == REFERENCE_IDS
  assert tuple(result_by_id) == REFERENCE_IDS
  for reference_id, expected in EXPECTED.items():
    proposal = _proposal(reference_id)
    mapping = mapping_by_id[reference_id]
    result = result_by_id[reference_id]
    assert proposal["acquisition"]["run_id"] == mapping["run_id"]
    assert proposal["transition"]["source"] == {
      "route": "/review", "canonical_state": "BS-S004"}
    assert proposal["transition"]["trigger"]["data_testid"] == (
      expected["action"])
    assert proposal["transition"]["destination"] == {
      "route": expected["destination"][0],
      "canonical_state": expected["destination"][1],
    }
    assert proposal["evidence"]["reference_capture_sha256"] == (
      mapping["reference_capture_sha256"])
    assert proposal["evidence"]["graph_sha256"] == mapping["graph_sha256"]
    assert proposal["evidence"]["transitions_sha256"] == (
      mapping["transitions_sha256"])
    assert proposal["evidence"]["destination"]["dom_sha256"] == (
      mapping["destination_dom_sha256"])
    assert proposal["evidence"]["destination"]["ax_sha256"] == (
      mapping["destination_ax_sha256"])
    assert proposal["evidence"]["destination"]["screenshot_sha256"] == (
      mapping["destination_screenshot_sha256"])
    assert set(result["results"].values()) == {"PASS"}
    assert proposal["technical_validation"]["production_loader_validation"] == (
      "PASS")


def test_confirmation_uses_literal_canonical_null() -> None:
  proposal = _proposal(REFERENCE_IDS[2])
  assert proposal["transition"]["destination"]["canonical_state"] is None
  raw = (
    PREPARATION
    / f"{REFERENCE_IDS[2]}-approval-proposal.json"
  ).read_text(encoding="utf-8")
  assert '"canonical_state": null' in raw
  assert '"canonical_state": ""' not in raw


def test_package_source_tooling_and_checkpoint_bindings_are_exact() -> None:
  provenance = _json(
    CHECKPOINT / "loader-compatibility/provenance-bindings.json")
  validation_path = CHECKPOINT / "loader-compatibility/validation-summary.json"
  provenance_path = CHECKPOINT / "loader-compatibility/provenance-bindings.json"
  for reference_id in REFERENCE_IDS:
    proposal = _proposal(reference_id)
    package = proposal["external_package"]
    assert package["package_manifest_sha256"] == (
      provenance["package"]["manifest_sha256"])
    assert package["package_tree_sha256"] == (
      provenance["package"]["package_tree_sha256"])
    assert proposal["source_revision"]["repository_commit"] == (
      provenance["historical_application"]["repository_commit"])
    assert proposal["source_revision"]["application_subtree"] == (
      provenance["historical_application"]["application_subtree"])
    assert proposal["acquisition_tooling"]["repository_commit"] == (
      provenance["acquisition_tooling"]["repository_commit"])
    assert proposal["acquisition_tooling"]["repository_tree"] == (
      provenance["acquisition_tooling"]["repository_tree"])
    assert proposal["technical_validation"]["validation_summary"]["sha256"] == (
      _sha(validation_path))
    assert proposal["technical_validation"]["provenance_bindings"][
      "sha256"] == _sha(provenance_path)


def test_checkpoint_index_digests_and_policy_preservation() -> None:
  index = _json(PREPARATION / "checkpoint-index.json")
  assert index["status"] == "AUTHORITY_METADATA_REQUIRED"
  assert tuple(index["reference_ids"]) == REFERENCE_IDS
  assert index["authority"]["completed_approval_count"] == 0
  for reference_id in REFERENCE_IDS:
    item = index["references"][reference_id]
    assert _sha(ROOT / item["proposal"]["path"]) == item["proposal"]["sha256"]
    assert item["approval_status"] == "PENDING_EXPLICIT_MAINTAINER_DECISION"
  for item in index["checkpoint_files"]:
    path = ROOT / item["path"]
    if path == Path(__file__).resolve():
      assert item["hash_mode"] == "sha256-lf-normalized"
      assert _test_source_sha(path.read_bytes()) == item["sha256"]
    else:
      assert "hash_mode" not in item
      assert _sha(path) == item["sha256"]

  plan = _json(VALIDATION / "current-policy-validation-plan.json")
  status = _json(VALIDATION / "implemented-current-policy-status.json")
  requirements = _json(VALIDATION / "graph-validation-requirements.json")
  assert len(plan["active_manifests"]) == 174
  assert sum(len(item["references"]) for item in plan["reference_sources"]) == 54
  assert len(requirements["cases"]) == 35
  assert status["implemented_case_count"] == 286
  assert status["status_counts"] == {
    "PASS": 284,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 2,
    "UNCONTRACTED": 0,
  }
  active_content = json.dumps(plan, sort_keys=True)
  requirement_content = json.dumps(requirements, sort_keys=True)
  for reference_id in REFERENCE_IDS:
    assert reference_id not in active_content
    assert reference_id not in requirement_content
  assert "bs-sem-115" not in plan["active_manifests"]
  assert "bs-sem-124" not in plan["active_manifests"]


def test_json_control_bytes_and_no_v1_identity_reuse() -> None:
  v1_ids = {
    "booking-bs-sem-115-clean-schedule",
    "booking-bs-sem-115-clean-services",
    "booking-bs-sem-124-clean-confirmation",
    "booking-bs-sem-124-clean-details",
  }
  for path in PREPARATION.iterdir():
    if not path.is_file():
      continue
    data = path.read_bytes()
    assert not any(byte < 32 and byte not in {9, 10, 13} for byte in data)
    if path.suffix == ".json":
      parsed = json.loads(data.decode("utf-8"))
      if "reference_id" in parsed:
        assert parsed["reference_id"] not in v1_ids
