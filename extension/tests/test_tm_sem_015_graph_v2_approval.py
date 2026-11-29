from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.current_policy_validation import (
  CURRENT_POLICY_APPLICATIONS,
  build_combined_manifest,
)
from extension.tools.validate_artifact_contracts import (
  ManifestIntegrityError,
  _load_manifest_entries,
  load_graph_validation_requirements,
)


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
CASE_ID = "tm-sem-015"
SOURCE_CONTRACT = (
  PACKAGE / "contracts" / "task-manager-tm-sem-015-graph-v2-review-pending"
  / f"{CASE_ID}.json")
REVIEWED_CONTRACT = (
  PACKAGE / "contracts" / "task-manager-tm-sem-015-graph-v2-reviewed"
  / f"{CASE_ID}.json")
REVIEWED_COHORT = (
  PACKAGE / "cohorts" / "task-manager-tm-sem-015-graph-v2-reviewed.json")
REVIEWED_MANIFEST = (
  PACKAGE / "task-manager-tm-sem-015-graph-v2-reviewed-manifest.json")
HISTORICAL_CONTRACT = (
  PACKAGE / "contracts" / "task-manager-tm-sem-015-reviewed" / f"{CASE_ID}.json")
HISTORICAL_REVIEW = PACKAGE / "task-manager-tm-sem-015-review.json"
HISTORICAL_PROPOSAL = (
  PACKAGE / "review-evidence" / CASE_ID / "review-inputs"
  / "tm-sem-015-formal-review-proposal.json")
V2_PROPOSAL = (
  PACKAGE / "review-evidence" / CASE_ID / "review-inputs"
  / "tm-sem-015-graph-v2-contract-revision-proposal.json")
V2_REVIEW = PACKAGE / "tm-sem-015-graph-v2-artifact-contract-review.json"
RUNS = PACKAGE / "review-evidence" / CASE_ID / "observed-runs-v1"
TASK_MANAGER_INDEX = (
  PACKAGE / "review-evidence" / "task-manager-17-formal-review"
  / "checkpoint-index.json")

V2_CONTRACT_SHA256 = (
  "f85a0800eda62ba6a532b708a18101d03ac87f86924208b090d0a0595236baa7")
V2_PROPOSAL_SHA256 = (
  "9edba41bc467ecabbfd27c69921d80bac908d03431253561994205c9ef8ba5cf")
V1_CONTRACT_SHA256 = (
  "96df571aea31491a1cbb8f655af3edf33dd007f53c1a79bede6f50f8417ccd6c")
V1_REVIEW_SHA256 = (
  "65eacbb72c0a461a0b6b8ea224ab5979fa304df90a29343191d332e9293206c7")
V1_PROPOSAL_SHA256 = (
  "4bd5ac1432f988b463c9af4ee4e8df27503f047d4803f4a275917eada404d080")


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def test_reviewed_v2_contract_is_byte_identical_and_authoritatively_bound() -> None:
  assert SOURCE_CONTRACT.read_bytes() == REVIEWED_CONTRACT.read_bytes()
  assert _sha256(REVIEWED_CONTRACT) == V2_CONTRACT_SHA256
  assert _sha256(V2_PROPOSAL) == V2_PROPOSAL_SHA256

  cohort = _json(REVIEWED_COHORT)
  manifest = _json(REVIEWED_MANIFEST)
  review = _json(V2_REVIEW)
  assert cohort["case_ids"] == [CASE_ID]
  assert [item["case_id"] for item in manifest["cases"]] == [CASE_ID]
  assert manifest["cases"][0]["contract"].endswith(
    "task-manager-tm-sem-015-graph-v2-reviewed/tm-sem-015.json")
  assert review["schema_version"] == "artifact-contract-review-v1"
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert review["reviewed_contracts"] == [{
    "case_id": CASE_ID, "sha256": V2_CONTRACT_SHA256}]
  assert review["revision"]["proposal"]["sha256"] == V2_PROPOSAL_SHA256
  assert review["revision"]["reviewed_contract"][
    "byte_identical_to_approved_source"] is True
  assert review["revision"]["revision_checkpoint"]["commit"] == (
    "d25db2fe46ef11f8f9c62342e60042103f2c16c1")


def test_v2_approval_binds_source_candidate_evidence_and_graph() -> None:
  review = _json(V2_REVIEW)
  assert review["source_binding"] == {
    "application_tree": "6b23cad87d5cf34e307fe07ec359cae17709f91c",
    "application_sha256": (
      "db31e0572141c092ade1d403499bf0d9c6c82f7e92744f0f65740618b455c439"),
    "candidate_id": "cand_9c40d0c2311f",
    "capture_baseline_commit": "b9e3e20786581d15d3db73007fcd5b10770084cc",
    "capture_baseline_tree": "b54be9232d32c2311cff4873e7f8ac6a93171ee7",
  }
  assert review["evidence_binding"]["clean_retained_tree_sha256"] == (
    "c54c6a70d2a4cb4672fa0a89387172011325323894ad91f78edeb2bc783c16bb")
  assert review["evidence_binding"]["seeded_retained_tree_sha256"] == (
    "0a1afc5932b29630febc83e93820c34c42ac04ebee0ef82a4c4843495315e0e7")
  assert review["evidence_binding"]["seeded_artifact_consulted"] is True
  assert review["evidence_binding"]["clean_first_provenance_claimed"] is False
  assert review["graph_binding"] == {
    "source_clean_state": "state_0000",
    "source_seeded_state": "state_0000",
    "destination_clean_state": "state_0001",
    "destination_seeded_state": "state_0001",
    "trigger_testid": "delete-task-dialog-confirm",
    "clean_accessible_name": "Delete",
    "seeded_accessible_name": "Save changes",
    "destination_route": "/tasks/completed",
    "destination_canonical_state": "TM-S13",
    "destination_relation": "equivalent",
    "destination_comparison_label": "completed-empty-destination",
  }


def test_reviewed_v2_graph_semantics_remain_enforced() -> None:
  contract_data = _json(REVIEWED_CONTRACT)
  result = validate_case(
    RUNS / "clean", RUNS / "seeded", contract_from_dict(contract_data))
  assert result["overall_status"] == Status.PASS.value
  assert result["transition"]["status"] == Status.PASS.value
  assert result["destination_isolation"]["status"] == Status.PASS.value

  wrong_trigger = copy.deepcopy(contract_data)
  wrong_trigger["transition"]["clean"]["trigger"]["data_testid"] = "wrong"
  trigger_result = validate_case(
    RUNS / "clean", RUNS / "seeded", contract_from_dict(wrong_trigger))
  assert trigger_result["overall_status"] != Status.PASS.value
  assert trigger_result["transition"]["status"] == Status.FAIL.value

  wrong_destination = copy.deepcopy(contract_data)
  wrong_destination["transition"]["clean"]["destination_state"] = "missing"
  destination_result = validate_case(
    RUNS / "clean", RUNS / "seeded", contract_from_dict(wrong_destination))
  assert destination_result["overall_status"] != Status.PASS.value
  assert destination_result["transition"]["status"] == (
    Status.INSUFFICIENT_EVIDENCE.value)


def test_v1_history_and_v2_approval_scope_are_separate() -> None:
  assert _sha256(HISTORICAL_CONTRACT) == V1_CONTRACT_SHA256
  assert _sha256(HISTORICAL_REVIEW) == V1_REVIEW_SHA256
  assert _sha256(HISTORICAL_PROPOSAL) == V1_PROPOSAL_SHA256
  review = _json(V2_REVIEW)
  predecessor = review["revision"]["historical_predecessor"]
  assert predecessor["contract_sha256"] == V1_CONTRACT_SHA256
  assert predecessor["approval_sha256"] == V1_REVIEW_SHA256
  assert predecessor["approval_inherited"] is False
  assert review["approval_boundary"] == {
    "version": "graph-v2-only",
    "historical_v1_approval_inherited": False,
    "active_policy_selected": False,
    "activation_authorized": False,
    "current_policy_application_compatibility_deferred": True,
    "graph_requirement_compatibility_deferred": True,
  }
  assert "reviewer_identity" not in review
  assert "signature" not in review


def test_v2_is_isolated_and_dual_version_selection_is_rejected() -> None:
  manifest = _json(REVIEWED_MANIFEST)
  assert [item["case_id"] for item in manifest["cases"]] == [CASE_ID]
  assert manifest["cases"][0]["contract"].endswith(
    "task-manager-tm-sem-015-graph-v2-reviewed/tm-sem-015.json")
  assert "task-manager-tm-sem-015-reviewed" not in (
    manifest["cases"][0]["contract"])
  assert CURRENT_POLICY_APPLICATIONS == frozenset({
    "course-portal", "finance-portal", "task-manager",
  })
  v2_plan = {
    "schema_version": "artifact-current-policy-validation-plan-v1",
    "active_manifests": [REVIEWED_MANIFEST.name],
  }
  assert [
    item["case_id"] for item in build_combined_manifest(v2_plan)["cases"]
  ] == [CASE_ID]
  dual_plan = {
    "schema_version": "artifact-current-policy-validation-plan-v1",
    "active_manifests": [
      "task-manager-tm-sem-015-reviewed-proposal-manifest.json",
      REVIEWED_MANIFEST.name,
    ],
  }
  with pytest.raises(
    ManifestIntegrityError, match="duplicate active case across manifests: tm-sem-015"
  ):
    build_combined_manifest(dual_plan)


def test_v2_matches_the_registered_task_manager_graph_requirement() -> None:
  requirements = load_graph_validation_requirements()
  requirement = requirements[CASE_ID]
  assert requirement["application"] == "task-manager"
  assert requirement["destination_relation"] == "equivalent"
  assert requirement["strategy"] == "paired_transition_invariants"
  assert requirement["source"] == {
    "clean_state": "state_0000",
    "seeded_state": "state_0000",
    "route": "/tasks/completed",
    "canonical_state": "TM-S11",
  }
  assert requirement["clean_destination"]["trigger"]["accessible_name"] == "Delete"
  assert requirement["seeded_destination"]["trigger"]["accessible_name"] == "Save changes"
  assert requirement["clean_destination"]["canonical_state"] == "TM-S13"
  assert requirement["seeded_destination"]["canonical_state"] == "TM-S13"
  entries = _load_manifest_entries(REVIEWED_MANIFEST, {CASE_ID}, requirements)
  assert [entry["case_id"] for entry in entries] == [CASE_ID]


def test_future_146_case_selection_uses_only_graph_v2_for_tm_sem_015() -> None:
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  index = _json(TASK_MANAGER_INDEX)
  task_manifests = [
    Path(item["manifest"]["path"]).name
    for case_id, item in index["cases"].items()
    if case_id != CASE_ID
  ]
  future_plan = {
    "schema_version": "artifact-current-policy-validation-plan-v1",
    "active_manifests": [
      *plan["active_manifests"], *task_manifests, REVIEWED_MANIFEST.name,
    ],
  }
  combined = build_combined_manifest(future_plan)
  entries = {item["case_id"]: item for item in combined["cases"]}
  assert len(entries) == len(combined["cases"]) == 146
  assert entries[CASE_ID]["contract"].endswith(
    "task-manager-tm-sem-015-graph-v2-reviewed/tm-sem-015.json")
  assert all(
    "task-manager-tm-sem-015-reviewed" not in item["contract"]
    for item in combined["cases"])


def test_v2_approval_does_not_activate_current_policy() -> None:
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  assert REVIEWED_MANIFEST.name not in plan["active_manifests"]
  assert "task-manager-tm-sem-015-reviewed-proposal-manifest.json" not in (
    plan["active_manifests"])
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  assert status["implemented_case_count"] == 129
  assert status["status_counts"] == {
    "PASS": 127,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 2,
    "UNCONTRACTED": 0,
  }
