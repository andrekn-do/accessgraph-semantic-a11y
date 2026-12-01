from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
INDEX = PACKAGE / "review-evidence/checkout-batch2-27-approval-preparation/checkpoint-index.json"
TRACK_B = {"co-sem-067", "co-sem-090", "co-sem-127", "co-sem-130"}
TRACK_C = {"co-sem-012", "co-sem-014", "co-sem-107", "co-sem-108", "co-sem-109"}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def test_combined_checkpoint_has_exact_membership_and_boundaries() -> None:
  index = _json(INDEX)
  assert index["case_count"] == 27
  assert len(index["case_ids"]) == len(set(index["case_ids"])) == 27
  assert {key: len(value) for key, value in index["tracks"].items()} == {
    "A": 18, "B": 4, "C": 5}
  assert index["assessment_counts"] == {
    "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS": 27,
    "NEEDS_ADDITIONAL_EVIDENCE": 0,
    "REJECT": 0,
    "BLOCKED": 0,
  }
  assert index["approval_counts"] == {
    "authoritative_pass": 0, "pending_formal_decision": 27}
  assert not index["boundaries"]["authoritative_approval_created"]
  assert not index["boundaries"]["active_policy_changed"]


def test_source_checkpoint_identities_and_track_a_are_reused() -> None:
  index = _json(INDEX)
  expected = {
    "track_a": "8897d3712a85a68550b95129841f6e4d6726f5724121bdca1f10e164efaa7617",
    "track_b": "0f250be4d8f5ac0a6b3b4ae967725d934deb5fbf23176bac8eadbad457eab5b6",
    "track_c": "5854c612d853da28e889eefab676973cd9276dec835739fe2dccd19c003edfc0",
  }
  for track, digest in expected.items():
    source = index["source_checkpoints"][track]
    assert _sha256(ROOT / source["index_path"]) == digest
  track_a = _json(ROOT / index["source_checkpoints"]["track_a"]["index_path"])
  for case_id in index["tracks"]["A"]:
    for artifact in ("contract", "proposal", "cohort", "manifest", "mapping"):
      assert index["cases"][case_id][artifact] == track_a["cases"][case_id][artifact]
    assert index["cases"][case_id]["candidate_id"] == track_a["cases"][case_id]["candidate_id"]


@pytest.mark.parametrize("case_id", sorted(TRACK_B | TRACK_C))
def test_new_approval_layer_is_digest_bound_pending_and_inactive(case_id: str) -> None:
  item = _json(INDEX)["cases"][case_id]
  for artifact in ("contract", "proposal", "cohort", "manifest", "mapping"):
    path = ROOT / item[artifact]["reviewed_path" if artifact == "contract" else "path"]
    assert _sha256(path) == item[artifact]["sha256"]
  assert (ROOT / item["contract"]["pending_path"]).read_bytes() == (
    ROOT / item["contract"]["reviewed_path"]).read_bytes()
  proposal = _json(ROOT / item["proposal"]["path"])
  mapping = _json(ROOT / item["mapping"]["path"])
  manifest = _json(ROOT / item["manifest"]["path"])
  cohort = _json(ROOT / item["cohort"]["path"])
  assert proposal["record_status"] == "pending-formal-decision"
  assert proposal["formal_contract_review"]["decision"] is None
  assert not proposal["affirmative_formal_review_decision_recorded"]
  assert not proposal["active_policy_acceptance_performed"]
  assert mapping["status"] == "inactive"
  assert cohort["case_ids"] == [case_id]
  assert manifest["cases"][0]["case_id"] == case_id


@pytest.mark.parametrize("case_id", sorted(TRACK_B))
def test_track_b_preserves_primary_and_independent_peer(case_id: str) -> None:
  index = _json(INDEX)
  source = _json(ROOT / index["source_checkpoints"]["track_b"]["index_path"])
  item = index["cases"][case_id]
  assert item["candidate_id"] == source["cases"][case_id]["candidate"]["id"]
  assert item["required_peer"] == source["cases"][case_id]["required_peer"]
  proposal = _json(ROOT / item["proposal"]["path"])
  assert proposal["evidence_results"]["required_peer"] == item["required_peer"]
  assert proposal["evidence_results"]["missing_peer_probe"] == "REJECTED"
  assert proposal["evidence_results"]["wrong_peer_probe"] == "REJECTED"


@pytest.mark.parametrize("case_id", sorted(TRACK_C))
def test_track_c_preserves_exact_semantic_target(case_id: str) -> None:
  index = _json(INDEX)
  source = _json(ROOT / index["source_checkpoints"]["track_c"]["index_path"])
  item = index["cases"][case_id]
  assert item["target_declaration"] == source["cases"][case_id]["target_declaration"]
  proposal = _json(ROOT / item["proposal"]["path"])
  assert proposal["evidence_results"]["target_declaration"] == item["target_declaration"]


def test_all_27_proposals_remain_pending_without_decisions() -> None:
  index = _json(INDEX)
  for case_id in index["case_ids"]:
    proposal = _json(ROOT / index["cases"][case_id]["proposal"]["path"])
    assert proposal["record_status"] == "pending-formal-decision"
    assert not proposal["affirmative_formal_review_decision_recorded"]
    assert proposal["formal_contract_review"]["decision"] is None


def test_no_batch2_approval_or_activation_is_introduced() -> None:
  index = _json(INDEX)
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  assert status["implemented_case_count"] == 179
  assert status["status_counts"] == {
    "PASS": 177, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0}
  for case_id in index["case_ids"]:
    assert f"checkout-{case_id}-reviewed-proposal-manifest.json" not in plan["active_manifests"]
    assert not (PACKAGE / f"checkout-{case_id}-review.json").exists()
