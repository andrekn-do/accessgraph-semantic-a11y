from __future__ import annotations

import copy
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.validate_artifact_contracts import (
  ManifestIntegrityError,
  _load_manifest_entries,
)


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
CASE_ID = "tm-sem-015"
HISTORICAL_CONTRACT = (
  PACKAGE / "contracts" / "task-manager-tm-sem-015-reviewed" / f"{CASE_ID}.json")
HISTORICAL_REVIEW = PACKAGE / "task-manager-tm-sem-015-review.json"
REVISED_CONTRACT = (
  PACKAGE / "contracts" / "task-manager-tm-sem-015-graph-v2-review-pending"
  / f"{CASE_ID}.json")
PENDING_COHORT = (
  PACKAGE / "cohorts" / "task-manager-tm-sem-015-graph-v2-review-pending.json")
PENDING_MANIFEST = (
  PACKAGE / "task-manager-tm-sem-015-graph-v2-review-pending-manifest.json")
PENDING_PROPOSAL = (
  PACKAGE / "review-evidence" / CASE_ID / "review-inputs"
  / "tm-sem-015-graph-v2-contract-revision-proposal.json")
RUNS = PACKAGE / "review-evidence" / CASE_ID / "observed-runs-v1"

HISTORICAL_CONTRACT_SHA256 = (
  "96df571aea31491a1cbb8f655af3edf33dd007f53c1a79bede6f50f8417ccd6c")
HISTORICAL_REVIEW_SHA256 = (
  "65eacbb72c0a461a0b6b8ea224ab5979fa304df90a29343191d332e9293206c7")
REVISED_CONTRACT_SHA256 = (
  "f85a0800eda62ba6a532b708a18101d03ac87f86924208b090d0a0595236baa7")
PENDING_PROPOSAL_SHA256 = (
  "9edba41bc467ecabbfd27c69921d80bac908d03431253561994205c9ef8ba5cf")


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _requirement() -> dict:
  common = {
    "type": "click",
    "selector": '[data-testid="delete-task-dialog-confirm"]',
    "data_testid": "delete-task-dialog-confirm",
    "dom_path": "div#root>div>dialog>div:nth-of-type(3)>button:nth-of-type(2)",
    "button_type": "button",
    "tag_name": "button",
  }
  return {
    "case_id": CASE_ID,
    "application": "task-manager",
    "destination_relation": "equivalent",
    "strategy": "paired_transition_invariants",
    "source": {
      "clean_state": "state_0000",
      "seeded_state": "state_0000",
      "route": "/tasks/completed",
      "canonical_state": "TM-S11",
    },
    "clean_destination": {
      "state": "state_0001",
      "route": "/tasks/completed",
      "canonical_state": "TM-S13",
      "url": "/tasks/completed",
      "trigger": {**common, "text": "Delete", "accessible_name": "Delete"},
    },
    "seeded_destination": {
      "state": "state_0001",
      "route": "/tasks/completed",
      "canonical_state": "TM-S13",
      "url": "/tasks/completed",
      "trigger": {
        **common,
        "text": "Save changes",
        "accessible_name": "Save changes",
      },
    },
    "inventory_membership": "contracted",
  }


def test_graph_v2_contract_parses_and_validates_retained_evidence() -> None:
  data = _json(REVISED_CONTRACT)
  contract = contract_from_dict(data)
  assert contract.transition is not None
  assert contract.transition.source_clean_state == "state_0000"
  assert contract.transition.source_seeded_state == "state_0000"
  assert contract.transition.clean.destination_state == "state_0001"
  assert contract.transition.seeded.destination_state == "state_0001"
  assert contract.transition.destination_comparison_label == (
    "completed-empty-destination")

  result = validate_case(RUNS / "clean", RUNS / "seeded", contract)
  assert result["overall_status"] == Status.PASS.value, result
  assert result["transition"]["status"] == Status.PASS.value
  assert result["transition"]["clean"]["trigger"]["text"] == "Delete"
  assert result["transition"]["seeded"]["trigger"]["text"] == "Save changes"
  assert result["destination_isolation"]["status"] == Status.PASS.value
  assert result["destination_isolation"]["clean_state_id"] == "state_0001"
  assert result["destination_isolation"]["seeded_state_id"] == "state_0001"
  assert result["missing_evidence"] == []
  assert result["unexpected_differences"] == []


def test_graph_v2_contract_matches_authoritative_requirement_shape() -> None:
  entries = _load_manifest_entries(
    PENDING_MANIFEST, {CASE_ID}, {CASE_ID: _requirement()})
  assert [entry["case_id"] for entry in entries] == [CASE_ID]


def test_authoritative_requirement_rejects_missing_transition(tmp_path: Path) -> None:
  data = _json(REVISED_CONTRACT)
  data["transition"] = None
  contract_path = tmp_path / "tm-sem-015.json"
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
  ("mutation", "expected_transition_status"),
  [
    ("wrong-trigger", Status.FAIL.value),
    ("wrong-destination", Status.INSUFFICIENT_EVIDENCE.value),
  ],
)
def test_graph_v2_rejects_wrong_trigger_or_destination(
  mutation: str, expected_transition_status: str,
) -> None:
  data = _json(REVISED_CONTRACT)
  if mutation == "wrong-trigger":
    data["transition"]["clean"]["trigger"]["data_testid"] = "wrong-trigger"
  else:
    data["transition"]["clean"]["destination_state"] = "missing-state"
  result = validate_case(
    RUNS / "clean", RUNS / "seeded", contract_from_dict(data))
  assert result["overall_status"] != Status.PASS.value
  assert result["transition"]["status"] == expected_transition_status


def test_graph_v2_rejects_missing_graph_edge(tmp_path: Path) -> None:
  clean = tmp_path / "clean"
  seeded = tmp_path / "seeded"
  shutil.copytree(RUNS / "clean", clean)
  shutil.copytree(RUNS / "seeded", seeded)
  graph_path = clean / "graph.json"
  graph = _json(graph_path)
  graph["edges"] = []
  graph_path.write_text(json.dumps(graph), encoding="utf-8")

  result = validate_case(
    clean, seeded, contract_from_dict(_json(REVISED_CONTRACT)))
  assert result["overall_status"] != Status.PASS.value
  assert result["transition"]["status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert "expected one observed transition, found 0" in (
    result["transition"]["clean"]["error"])


def test_graph_v2_preserves_history_and_has_no_implicit_approval() -> None:
  assert _sha256(HISTORICAL_CONTRACT) == HISTORICAL_CONTRACT_SHA256
  assert _sha256(HISTORICAL_REVIEW) == HISTORICAL_REVIEW_SHA256
  assert _sha256(REVISED_CONTRACT) == REVISED_CONTRACT_SHA256
  assert _sha256(PENDING_PROPOSAL) == PENDING_PROPOSAL_SHA256
  assert _json(HISTORICAL_CONTRACT)["transition"] is None

  proposal = _json(PENDING_PROPOSAL)
  assert proposal["review_status"] == "pending-independent-review"
  assert proposal["human_approval_recorded"] is False
  assert proposal["approval_inherited_from_historical_contract"] is False
  assert proposal["active_policy_selected"] is False
  assert proposal["historical_contract"]["sha256"] == HISTORICAL_CONTRACT_SHA256
  assert proposal["historical_approval"]["sha256"] == HISTORICAL_REVIEW_SHA256

  cohort = _json(PENDING_COHORT)
  manifest = _json(PENDING_MANIFEST)
  active_plan = _json(PACKAGE / "current-policy-validation-plan.json")
  assert cohort["case_ids"] == [CASE_ID]
  assert [item["case_id"] for item in manifest["cases"]] == [CASE_ID]
  assert manifest["cases"][0]["contract"].endswith(
    "task-manager-tm-sem-015-graph-v2-review-pending/tm-sem-015.json")
  assert PENDING_MANIFEST.name not in active_plan["active_manifests"]
  assert "task-manager-tm-sem-015-reviewed-proposal-manifest.json" not in (
    active_plan["active_manifests"])
