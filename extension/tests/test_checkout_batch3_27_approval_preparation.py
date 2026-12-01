from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.materialize_observed_evidence import materialize_observed_evidence


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
INDEX = PACKAGE / "review-evidence/checkout-batch3-27-approval-preparation/checkpoint-index.json"
README = INDEX.with_name("README.md")
APPROVAL_COMPLETED_ON = "2026-12-01"
REVIEW_CHECKPOINT_COMMIT = "b22dc6acfa6e9a7f192537199a5b611631ae29e0"
REVIEW_CHECKPOINT_TREE = "951e09674670f935dfcc1bec3d154cfd2e0de302"
REVIEW_CHECKPOINT_INDEX_SHA256 = (
  "d3d044194472da1cd0d6d1c6f1f71aebd1376754fd5f7f5fa791f1eee623fb9f")
HISTORICAL_README_SHA256 = (
  "6012dd08b9b4c9cb2f8555b38164521f325b0891a06554be6bab1457b645bf66")
TRACKS = {
  "A": ["co-sem-064", "co-sem-065", "co-sem-074", "co-sem-075",
        "co-sem-093", "co-sem-110", "co-sem-120", "co-sem-121",
        "co-sem-122", "co-sem-123", "co-sem-124", "co-sem-125",
        "co-sem-126", "co-sem-131"],
  "B": ["co-sem-128", "co-sem-132"],
  "C": ["co-sem-076", "co-sem-077", "co-sem-078", "co-sem-079",
        "co-sem-080", "co-sem-081", "co-sem-086", "co-sem-111",
        "co-sem-134", "co-sem-135", "co-sem-136"],
}
ERROR_CASES = {"co-sem-076", "co-sem-077", "co-sem-078", "co-sem-079",
               "co-sem-080", "co-sem-081", "co-sem-134", "co-sem-135",
               "co-sem-136"}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _index() -> dict:
  return _json(INDEX)


def test_exact_membership_assessment_and_boundaries() -> None:
  index = _index()
  cases = TRACKS["A"] + TRACKS["B"] + TRACKS["C"]
  assert index["case_ids"] == cases
  assert len(cases) == len(set(cases)) == index["case_count"] == 27
  assert index["tracks"] == TRACKS
  assert index["assessment_counts"] == {
    "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS": 27,
    "NEEDS_ADDITIONAL_EVIDENCE": 0,
    "REJECT": 0,
    "BLOCKED": 0,
  }
  assert index["approval_counts"] == {
    "authoritative_pass": 0, "pending_formal_decision": 27}
  assert index["boundaries"] == {
    "authoritative_approval_created": False,
    "active_policy_changed": False,
    "evidence_duplicated": False,
    "llm_judgment_performed": False,
    "human_expert_confirmation_claimed": False,
  }


def test_source_checkpoint_identities_are_exact() -> None:
  index = _index()
  for source in index["source_checkpoints"].values():
    assert _sha(ROOT / source["index_path"]) == source["index_sha256"]
  targeted = index["track_c_targeted_validation"]
  assert _sha(ROOT / targeted["path"]) == targeted["sha256"]
  assert index["readme_sha256"] == HISTORICAL_README_SHA256


@pytest.mark.parametrize("case_id", _index()["case_ids"])
def test_approval_layer_is_digest_bound_pending_and_inactive(case_id: str) -> None:
  item = _index()["cases"][case_id]
  pending = ROOT / item["contract"]["pending_path"]
  reviewed = ROOT / item["contract"]["reviewed_path"]
  assert pending.read_bytes() == reviewed.read_bytes()
  assert _sha(pending) == _sha(reviewed) == item["contract"]["sha256"]
  for key in ("proposal", "cohort", "manifest", "mapping"):
    assert _sha(ROOT / item[key]["path"]) == item[key]["sha256"]
  proposal = _json(ROOT / item["proposal"]["path"])
  cohort = _json(ROOT / item["cohort"]["path"])
  manifest = _json(ROOT / item["manifest"]["path"])
  mapping = _json(ROOT / item["mapping"]["path"])
  assert proposal["record_status"] == "pending-formal-decision"
  assert proposal["formal_contract_review"]["decision"] is None
  assert not proposal["affirmative_formal_review_decision_recorded"]
  assert not proposal["active_policy_acceptance_performed"]
  assert not proposal["formal_semantic_assessment"]["authoritative_approval_created"]
  assert proposal["formal_semantic_assessment"]["provenance"] == {
    "kind": "prior-codex-read-only-report-in-task-context",
    "standalone_committed_artifact": None,
    "standalone_digest": None,
  }
  assert cohort["case_ids"] == [case_id]
  assert manifest["cases"][0]["case_id"] == case_id
  assert mapping["status"] == "inactive"
  assert mapping["accepted_current_policy_membership"] == 206
  assert item["formal_assessment_decision"] == (
    "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS")


@pytest.mark.parametrize("case_id", _index()["case_ids"])
def test_materialization_and_contract_validation(case_id: str, tmp_path: Path) -> None:
  item = _index()["cases"][case_id]
  root = tmp_path / case_id
  root.mkdir()
  report = materialize_observed_evidence(ROOT / item["mapping"]["path"], root)
  assert report["status"] == "PASS"
  assert len(report["runs"]) == 2
  manifest = _json(ROOT / item["manifest"]["path"])["cases"][0]
  result = validate_case(
    root / manifest["clean_run"],
    root / manifest["seeded_run"],
    contract_from_dict(_json(ROOT / item["contract"]["reviewed_path"])),
  )
  assert result["overall_status"] == Status.PASS.value, result
  assert result["unexpected_differences"] == []
  assert result["missing_evidence"] == []


@pytest.mark.parametrize("case_id", sorted(ERROR_CASES))
def test_error_cases_preserve_grouped_evidence_and_association(case_id: str) -> None:
  item = _index()["cases"][case_id]
  requirements = item["specialized_requirements"]
  assert len(requirements["mandatory_evidence_projections"]) == 2
  assert requirements["evidence_group_validation"] == "PASS"
  assert requirements["one_logical_candidate_after_grouping"] is True
  assert requirements["error_message_target"].startswith("id:")
  assert requirements["aria_describedby"] in requirements["error_message_target"]
  proposal = _json(ROOT / item["proposal"]["path"])
  results = proposal["evidence_results"]
  assert results["candidate_cardinality"] == 1
  assert results["raw_evidence_projection_cardinality"] == 2


def test_coordinated_cases_preserve_all_required_elements() -> None:
  index = _index()
  case_086 = index["cases"]["co-sem-086"]
  assert case_086["candidate_ids"] == [
    "cand_13c3c2136b52", "cand_fd2ab532e459"]
  assert case_086["candidate_id"] is None
  assert len(case_086["specialized_requirements"][
    "coordinated_requirements"]["required_mutation_targets"]) == 2
  for case_id in ("co-sem-128", "co-sem-132"):
    requirements = index["cases"][case_id]["specialized_requirements"]
    assert requirements["coordinated_requirements"]["all_required"] is True
    assert requirements["required_peer"]
    assert requirements["missing_peer_probe"] == "REJECTED"
    assert requirements["wrong_peer_probe"] == "REJECTED"


@pytest.mark.parametrize("case_id", ["co-sem-134", "co-sem-135", "co-sem-136"])
def test_stale_errors_preserve_empty_to_malformed_history(case_id: str) -> None:
  requirements = _index()["cases"][case_id]["specialized_requirements"]
  actions = [entry["action"] for entry in requirements["clean_interaction_history"]]
  assert requirements["empty_to_malformed_context_preserved"] is True
  assert any("empty" in action for action in actions)
  assert any("malformed" in action for action in actions)


@pytest.mark.parametrize("case_id", _index()["case_ids"])
def test_authoritative_reviews_bind_identity_evidence_and_limitations(
  case_id: str,
) -> None:
  index = _index()
  item = index["cases"][case_id]
  proposal = _json(ROOT / item["proposal"]["path"])
  review = _json(PACKAGE / f"checkout-{case_id}-review.json")
  findings = " ".join(review["findings"])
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
  assert review["formal_assessment_provenance"] == (
    proposal["formal_semantic_assessment"]["provenance"])

  source = review["source_binding"]
  frozen = proposal["frozen_application_source"]
  assert source["application_tree"] == frozen["git_tree"]
  assert source["application_sha256"] == frozen["sha256"]
  assert source["lockfile_sha256"] == frozen["lockfile_sha256"]
  assert source["candidate_id"] == item["candidate_id"]
  assert source["candidate_ids"] == item["candidate_ids"]
  assert source["candidate_identity_scope"] == item["candidate_identity_scope"]
  assert source["review_checkpoint_commit"] == REVIEW_CHECKPOINT_COMMIT
  assert source["review_checkpoint_tree"] == REVIEW_CHECKPOINT_TREE
  assert source["review_checkpoint_index_sha256"] == (
    REVIEW_CHECKPOINT_INDEX_SHA256)
  assert source["source_checkpoint_commit"] == source_checkpoint["commit"]
  assert source["source_checkpoint_tree"] == source_checkpoint["tree"]
  assert source["source_checkpoint_index_path"] == source_checkpoint["index_path"]
  assert source["source_checkpoint_index_sha256"] == (
    source_checkpoint["index_sha256"])

  evidence = review["evidence_binding"]
  assert evidence["proposal_path"] == item["proposal"]["path"]
  assert evidence["proposal_sha256"] == item["proposal"]["sha256"]
  assert evidence["mapping_path"] == item["mapping"]["path"]
  assert evidence["mapping_sha256"] == item["mapping"]["sha256"]
  assert evidence["clean_retained_tree_sha256"] == (
    item["evidence"]["clean_tree_sha256"])
  assert evidence["seeded_retained_tree_sha256"] == (
    item["evidence"]["seeded_tree_sha256"])
  assert evidence["clean_recovery"] == item["evidence"]["clean_recovery"]
  assert evidence["seeded_recovery"] == item["evidence"]["seeded_recovery"]
  assert evidence["clean_state"] == item["state"]["clean"]
  assert evidence["seeded_state"] == item["state"]["seeded"]
  assert evidence["route"] == item["state"]["route"]
  assert evidence["canonical_state"] == item["state"]["canonical_state"]
  assert evidence["package_level_control_status"] == "NOT_CONFIGURED"
  assert evidence["configured_controls"] == []
  assert evidence["contract_validation"] == "PASS"
  assert evidence["mutation_isolation"] == "PASS"
  assert evidence["target_state_binding"] == "PASS"
  assert evidence["dom_isolation"] == "PASS"
  assert evidence["ax_isolation"] == "PASS"
  assert evidence["seeded_artifact_consulted"] is True
  assert evidence["clean_first_provenance_claimed"] is False
  assert evidence["llm_judgment_performed"] is False
  for key, value in item["specialized_requirements"].items():
    assert evidence[key] == value
  assert review["approval_boundary"] == {
    "active_policy_selected": False,
    "activation_authorized": False,
    "accepted_current_policy_membership": 206,
  }
  assert "reviewer_identity" not in review
  assert "signature" not in review


def test_exact_checkout_approval_inventory_includes_batch3() -> None:
  batch1 = _json(
    PACKAGE / "review-evidence/checkout-batch1-29-formal-review/checkpoint-index.json")
  batch2 = _json(
    PACKAGE / "review-evidence/checkout-batch2-27-approval-preparation/checkpoint-index.json")
  expected = {
    f"checkout-{case_id}-review.json"
    for case_id in batch1["case_ids"] + batch2["case_ids"] + _index()["case_ids"]
  }
  actual = {path.name for path in PACKAGE.glob("checkout-co-sem-*-review.json")}
  assert actual == expected
  assert len(actual) == 83


def test_batch3_approvals_are_selected_without_rewriting_preparation_history() -> None:
  index = _index()
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  assert status["implemented_case_count"] == 233
  assert status["status_counts"] == {
    "PASS": 231, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0}
  for case_id in index["case_ids"]:
    assert f"checkout-{case_id}-reviewed-proposal-manifest.json" in (
      plan["active_manifests"])
    assert (PACKAGE / f"checkout-{case_id}-review.json").is_file()
  assert len(list(PACKAGE.glob("checkout-co-sem-*-review.json"))) == 83
  content = README.read_text(encoding="utf-8")
  assert "authoritative `PASS` review record" in content
  assert "proposals remain `pending-formal-decision`" in content
  assert "No Batch 3 manifest is selected by the current 206-case policy" in content
  assert "no clean-first provenance is claimed" in content
  assert "not LLM confirmation" in content
  assert "neither establishes LLM detection correctness nor activates a case" in content
  assert {byte for byte in README.read_bytes()
          if byte < 32 and byte not in {9, 10, 13}} == set()
