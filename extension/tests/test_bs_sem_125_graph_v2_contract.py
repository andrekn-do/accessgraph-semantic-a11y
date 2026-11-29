from __future__ import annotations

import copy
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.current_policy_validation import build_combined_manifest
from extension.tools.validate_artifact_contracts import ManifestIntegrityError, _load_manifest_entries


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
CASE_ID = "bs-sem-125"
HISTORICAL_CONTRACT = PACKAGE / "contracts" / "booking-bs-sem-125-reviewed" / "bs-sem-125.json"
HISTORICAL_PROPOSAL = PACKAGE / "review-evidence" / CASE_ID / "review-inputs" / "bs-sem-125-formal-review-proposal.json"
HISTORICAL_MAPPING = PACKAGE / "bs-sem-125-observed-runs-v1.json"
REVISED_CONTRACT = PACKAGE / "contracts" / "booking-bs-sem-125-graph-v2-review-pending" / "bs-sem-125.json"
PENDING_COHORT = PACKAGE / "cohorts" / "booking-bs-sem-125-graph-v2-review-pending.json"
PENDING_MANIFEST = PACKAGE / "booking-bs-sem-125-graph-v2-review-pending-manifest.json"
PENDING_PROPOSAL = PACKAGE / "review-evidence" / CASE_ID / "review-inputs" / "bs-sem-125-graph-v2-contract-revision-proposal.json"
RUNS = PACKAGE / "review-evidence" / CASE_ID / "observed-runs-v1"
HISTORICAL_CONTRACT_SHA256 = "c278d91c3d77f4c88a497422f7521c51987a2eec4dc76590b32ccf916c10d724"
HISTORICAL_PROPOSAL_SHA256 = "c433a81776d32e7bf1cd5436195a99a4bed8ea487eaec79e1828b9a6902aad9c"
HISTORICAL_MAPPING_SHA256 = "9301229afea73c99082c0c61d607406a2cb619899a5c8c82bf5f907cb2bd1608"
REVISED_CONTRACT_SHA256 = "c944a152a38ed5658a6caf8f2656aba9e4d1784aaaf176be9c9335088b0bf5f6"
PENDING_PROPOSAL_SHA256 = "9c540f5872fa1d424fa8b52969b37f67d74ea0b8071caf7a04ce4561717e2c54"


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _requirement() -> dict:
  common = {
    "type": "click",
    "selector": '[data-testid="book-another-appointment"]',
    "data_testid": "book-another-appointment",
    "dom_path": "div#root>div>main>div:nth-of-type(2)>section>button",
    "button_type": "button",
    "tag_name": "button",
  }
  return {
    "case_id": CASE_ID,
    "application": "booking-scheduler",
    "destination_relation": "equivalent",
    "strategy": "paired_transition_invariants",
    "source": {
      "clean_state": "state_0000",
      "seeded_state": "state_0000",
      "route": "/confirmation",
    },
    "clean_destination": {
      "state": "state_0001",
      "route": "/services",
      "canonical_state": "BS-S001",
      "url": "/services",
      "trigger": {
        **common,
        "text": "Book another appointment",
        "accessible_name": "Book another appointment",
      },
    },
    "seeded_destination": {
      "state": "state_0001",
      "route": "/services",
      "canonical_state": "BS-S001",
      "url": "/services",
      "trigger": {
        **common,
        "text": "View appointment",
        "accessible_name": "View appointment",
      },
    },
    "inventory_membership": "contracted",
  }


def test_graph_v2_contract_parses_and_validates_retained_evidence() -> None:
  data = _json(REVISED_CONTRACT)
  assert data["states"][0]["expected_canonical_state"] is None
  contract = contract_from_dict(data)
  result = validate_case(RUNS / "clean", RUNS / "seeded", contract)
  assert result["overall_status"] == Status.PASS.value, result
  assert result["transition"]["status"] == Status.PASS.value
  assert result["destination_isolation"]["status"] == Status.PASS.value
  assert result["transition"]["status"] != Status.NOT_APPLICABLE.value
  assert result["destination_isolation"]["status"] != Status.NOT_APPLICABLE.value


def test_graph_v2_matches_authoritative_requirement_shape() -> None:
  entries = _load_manifest_entries(
    PENDING_MANIFEST, {CASE_ID}, {CASE_ID: _requirement()})
  assert [entry["case_id"] for entry in entries] == [CASE_ID]


def test_graph_v2_requirement_rejects_missing_transition(tmp_path: Path) -> None:
  data = _json(REVISED_CONTRACT)
  data["transition"] = None
  contract_path = tmp_path / "bs-sem-125.json"
  contract_path.write_text(json.dumps(data), encoding="utf-8")
  manifest = _json(PENDING_MANIFEST)
  manifest["cases"][0]["contract"] = str(contract_path)
  manifest_path = tmp_path / "manifest.json"
  manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
  with pytest.raises(
    ManifestIntegrityError,
    match="requires source, transition, and destination validation",
  ):
    _load_manifest_entries(manifest_path, {CASE_ID}, {CASE_ID: _requirement()})


@pytest.mark.parametrize(
  ("mutation", "expected_status"),
  [
    ("wrong-trigger", Status.FAIL.value),
    ("wrong-destination", Status.INSUFFICIENT_EVIDENCE.value),
  ],
)
def test_graph_v2_rejects_wrong_trigger_or_destination(
  mutation: str, expected_status: str,
) -> None:
  data = _json(REVISED_CONTRACT)
  if mutation == "wrong-trigger":
    data["transition"]["clean"]["trigger"]["data_testid"] = "wrong-trigger"
  else:
    data["transition"]["clean"]["destination_state"] = "missing-state"
  result = validate_case(RUNS / "clean", RUNS / "seeded", contract_from_dict(data))
  assert result["overall_status"] != Status.PASS.value
  assert result["transition"]["status"] == expected_status


def test_graph_v2_rejects_broken_graph_reference(tmp_path: Path) -> None:
  clean = tmp_path / "clean"
  seeded = tmp_path / "seeded"
  shutil.copytree(RUNS / "clean", clean)
  shutil.copytree(RUNS / "seeded", seeded)
  graph_path = clean / "graph.json"
  graph = _json(graph_path)
  graph["edges"] = []
  graph_path.write_text(json.dumps(graph), encoding="utf-8")
  result = validate_case(clean, seeded, contract_from_dict(_json(REVISED_CONTRACT)))
  assert result["overall_status"] != Status.PASS.value
  assert result["transition"]["status"] == Status.INSUFFICIENT_EVIDENCE.value


def test_graph_v2_preserves_history_and_has_no_implicit_approval() -> None:
  assert _sha(HISTORICAL_CONTRACT) == HISTORICAL_CONTRACT_SHA256
  assert _sha(HISTORICAL_PROPOSAL) == HISTORICAL_PROPOSAL_SHA256
  assert _sha(HISTORICAL_MAPPING) == HISTORICAL_MAPPING_SHA256
  assert _sha(REVISED_CONTRACT) == REVISED_CONTRACT_SHA256
  assert _sha(PENDING_PROPOSAL) == PENDING_PROPOSAL_SHA256
  assert _json(HISTORICAL_CONTRACT)["states"][0]["expected_canonical_state"] == ""
  proposal = _json(PENDING_PROPOSAL)
  assert proposal["review_status"] == "pending-independent-review"
  assert proposal["human_approval_recorded"] is False
  assert proposal["approval_inherited_from_historical_contract"] is False
  assert proposal["active_policy_selected"] is False
  assert proposal["historical_authoritative_approval"] == {
    "exists": False,
    "approval_inherited": False,
  }
  assert not (PACKAGE / "booking-bs-sem-125-review.json").exists()


def test_graph_v2_is_inactive_and_dual_selection_is_rejected() -> None:
  cohort = _json(PENDING_COHORT)
  manifest = _json(PENDING_MANIFEST)
  assert cohort["case_ids"] == [CASE_ID]
  assert [entry["case_id"] for entry in manifest["cases"]] == [CASE_ID]
  active_plan = _json(PACKAGE / "current-policy-validation-plan.json")
  assert PENDING_MANIFEST.name not in active_plan["active_manifests"]
  assert "booking-bs-sem-125-reviewed-proposal-manifest.json" not in (
    active_plan["active_manifests"])
  dual_plan = {
    "schema_version": "artifact-current-policy-validation-plan-v1",
    "active_manifests": [
      "booking-bs-sem-125-reviewed-proposal-manifest.json",
      PENDING_MANIFEST.name,
    ],
  }
  with pytest.raises(
    ManifestIntegrityError,
    match="duplicate active case across manifests: bs-sem-125",
  ):
    build_combined_manifest(dual_plan)
