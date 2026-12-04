from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
INDEX = PACKAGE / "review-evidence/checkout-batch2-27-approval-preparation/checkpoint-index.json"
README = INDEX.with_name("README.md")
TRACK_B = {"co-sem-067", "co-sem-090", "co-sem-127", "co-sem-130"}
TRACK_C = {"co-sem-012", "co-sem-014", "co-sem-107", "co-sem-108", "co-sem-109"}
APPROVAL_COMPLETED_ON = "2026-12-01"
REVIEW_CHECKPOINT_COMMIT = "2feda04ae3670dfecc2d33b93fa7c96c5cac11e1"
REVIEW_CHECKPOINT_TREE = "716013b199f2e3a24030d8fdd2584fe06c611a58"
REVIEW_CHECKPOINT_INDEX_SHA256 = (
  "73a0a3bd2b6f7421357792fb1be82af554551595f1e0d5617981bf8d3c0b8885")
HISTORICAL_README_SHA256 = (
  "d23a984009a96f4f7f757aa1fafc5965f397089be6029397ac58add30e6beb43")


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


def test_batch2_approvals_are_selected_without_rewriting_review_history() -> None:
  index = _json(INDEX)
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  assert status["implemented_case_count"] == 286
  assert status["status_counts"] == {
    "PASS": 284, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0}
  for case_id in index["case_ids"]:
    assert f"checkout-{case_id}-reviewed-proposal-manifest.json" in plan["active_manifests"]
    assert (PACKAGE / f"checkout-{case_id}-review.json").is_file()


@pytest.mark.parametrize("case_id", _json(INDEX)["case_ids"])
def test_authoritative_reviews_bind_contract_candidate_state_and_limitations(
  case_id: str,
) -> None:
  index = _json(INDEX)
  item = index["cases"][case_id]
  proposal = _json(ROOT / item["proposal"]["path"])
  review = _json(PACKAGE / f"checkout-{case_id}-review.json")
  findings = " ".join(review["findings"])
  route = item["state"].get("route", proposal["scenario"]["routes"][0])
  canonical = item["state"].get(
    "canonical_state", proposal["scenario"]["canonical_states"][0])
  source_checkpoint = index["source_checkpoints"][f"track_{item['track'].lower()}"]

  assert review["schema_version"] == "artifact-contract-review-v1"
  assert review["cohort"] == f"checkout-{case_id}-reviewed"
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert review["review_completed_on"] == APPROVAL_COMPLETED_ON
  assert review["reviewed_contracts"] == [{
    "case_id": case_id,
    "sha256": item["contract"]["sha256"],
  }]
  assert review["semantic_justification"] == item["semantic_justification"]
  assert item["semantic_justification"] in findings
  assert all(target in findings for target in proposal["scenario"]["mutation_targets"])
  assert "no clean-first provenance is claimed" in findings
  assert "NOT_CONFIGURED" in findings
  assert "not LLM confirmation" in findings
  assert "does not independently establish LLM detection correctness" in findings
  assert "remains inactive" in findings

  source = review["source_binding"]
  frozen = proposal["frozen_application_source"]
  assert source["application_tree"] == frozen["git_tree"]
  assert source["application_sha256"] == frozen["sha256"]
  assert source["lockfile_sha256"] == frozen["lockfile_sha256"]
  assert source["candidate_id"] == item["candidate_id"]
  assert source["review_checkpoint_commit"] == REVIEW_CHECKPOINT_COMMIT
  assert source["review_checkpoint_tree"] == REVIEW_CHECKPOINT_TREE
  assert source["review_checkpoint_index_sha256"] == REVIEW_CHECKPOINT_INDEX_SHA256
  assert source["source_checkpoint_commit"] == source_checkpoint["commit"]
  assert source["source_checkpoint_tree"] == source_checkpoint["tree"]
  assert source["source_checkpoint_index_path"] == source_checkpoint["index_path"]
  assert source["source_checkpoint_index_sha256"] == source_checkpoint["index_sha256"]

  evidence = review["evidence_binding"]
  assert evidence["proposal_path"] == item["proposal"]["path"]
  assert evidence["proposal_sha256"] == item["proposal"]["sha256"]
  assert evidence["mapping_path"] == item["mapping"]["path"]
  assert evidence["mapping_sha256"] == item["mapping"]["sha256"]
  assert evidence["clean_retained_tree_sha256"] == item["evidence"]["clean_tree_sha256"]
  assert evidence["seeded_retained_tree_sha256"] == item["evidence"]["seeded_tree_sha256"]
  assert evidence["clean_state"] == item["state"]["clean"]
  assert evidence["seeded_state"] == item["state"]["seeded"]
  assert evidence["route"] == route
  assert evidence["canonical_state"] == canonical
  assert evidence["clean_recovery"] == "0/1"
  assert evidence["seeded_recovery"] == "1/1"
  assert evidence["package_level_control_status"] == "NOT_CONFIGURED"
  assert evidence["configured_controls"] == []
  assert evidence["mutation_isolation"] == "PASS"
  assert evidence["target_state_binding"] == "PASS"
  assert evidence["seeded_artifact_consulted"] is True
  assert evidence["clean_first_provenance_claimed"] is False
  assert evidence["llm_judgment_performed"] is False
  if case_id in TRACK_B:
    assert evidence["required_peer"] == item["required_peer"]
    assert evidence["missing_peer_probe"] == "REJECTED"
    assert evidence["wrong_peer_probe"] == "REJECTED"
  if case_id in TRACK_C:
    assert evidence["target_declaration"] == item["target_declaration"]
  assert review["approval_boundary"] == {
    "active_policy_selected": False,
    "activation_authorized": False,
    "accepted_current_policy_membership": 179,
  }
  assert "reviewer_identity" not in review
  assert "signature" not in review


def test_exact_checkout_approval_inventory_includes_batch3() -> None:
  batch1 = _json(
    PACKAGE / "review-evidence/checkout-batch1-29-formal-review/checkpoint-index.json")
  batch2 = _json(INDEX)
  batch3 = _json(
    PACKAGE / "review-evidence/checkout-batch3-27-approval-preparation/checkpoint-index.json")
  batch4_group1 = _json(
    PACKAGE / "review-evidence/checkout-batch4-group1-approval-preparation/checkpoint-index.json")
  batch4_group2 = _json(
    PACKAGE / "review-evidence/checkout-batch4-group2-approval-preparation/checkpoint-index.json")
  batch4_group3 = _json(
    PACKAGE / "review-evidence/checkout-batch4-group3-approval-preparation/checkpoint-index.json")
  prospective = _json(PACKAGE / (
    "review-evidence/checkout-batch4-five-authoritative-approval/"
    "checkpoint-index.json"))
  expected = {
    f"checkout-{case_id}-review.json"
    for case_id in (batch1["case_ids"] + batch2["case_ids"] +
                    batch3["case_ids"] + batch4_group1["case_ids"] +
                    batch4_group2["case_ids"] + batch4_group3["case_ids"])
  }
  current_prospective = {"co-sem-097", "co-sem-112", "co-sem-129", "co-sem-139"}
  actual = {path.name for path in PACKAGE.glob("checkout-co-sem-*-review.json")
            if path.stem.removeprefix("checkout-").removesuffix("-review")
            not in current_prospective}
  prospective_files = {
    f"checkout-{case_id}-review.json" for case_id in prospective["case_ids"]}
  assert actual == expected | prospective_files
  assert len(expected) == 98
  assert len(actual) == 103


def test_approval_documentation_is_truthful_and_preserves_history() -> None:
  index = _json(INDEX)
  content = README.read_text(encoding="utf-8")
  assert index["readme_sha256"] == HISTORICAL_README_SHA256
  assert "authoritative `PASS` decisions" in content
  assert "proposals remain `pending-formal-decision`" in content
  assert "No manifest is selected by the 179-case active policy" in content
  assert "no clean-first provenance is claimed" in content
  assert "controls remain `NOT_CONFIGURED`" in content
  assert "not LLM confirmation" in content
  assert "neither establishes LLM detection correctness nor activates a case" in content
  assert {byte for byte in README.read_bytes() if byte < 32 and byte not in {9, 10, 13}} == set()
