from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.materialize_observed_evidence import materialize_observed_evidence


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
INDEX = PACKAGE / (
  "review-evidence/checkout-batch4-group2-approval-preparation/"
  "checkpoint-index.json")
README = INDEX.with_name("README.md")
SOURCE_INDEX = PACKAGE / (
  "review-evidence/checkout-batch4-group2-provisional/checkpoint-index.json")
SOURCE_INDEX_SHA256 = (
  "ccff5f8f2dbede9c2c7e50fe9d3ec62dc6d7f7768f66373adfa24119ee8ab428")
CURRENT_PLAN_SHA256 = (
  "a338e400010ef7836f058a5e7dfceb9c1d5a5f88d6611bd8a01ede5cd0a9d6cf")
HISTORICAL_README_SHA256 = (
  "3bef38bf3e7db7365d429ff8ee3c551c41d59593a4f3e81d25a364ecfa75b37f")
EXISTING_APPROVAL_INVENTORY_SHA256 = (
  "07483a266beef72bc59a095862e37b8fb737557a7630ce044775305679913f0c")
CURRENT_GROUP2_APPROVAL_INVENTORY_SHA256 = (
  "ab7a75a53d48ba678b8ce92f93d8764781a9887265b045688b6e8455da970e5f")

CASES = ["co-sem-047", "co-sem-091", "co-sem-094", "co-sem-116", "co-sem-117"]
APPROVALS = {
  "co-sem-047": "eb0e45dec047392a480e5892f435774e2fcac1cb8acb5f51771ca9403aaa8712",
  "co-sem-091": "bde8c5bc062246a9bacd4bdbab217c4cd2e70dc0686985cadd00959e52ded560",
  "co-sem-094": "07411c80f54558523d6090ea0b28e06749b5081fc11117c4b204c39a2b804f53",
  "co-sem-116": "7ad9cdfb5804afaacf1d25ade2b63cb285e025769a7f8e8e2cc3080f3be5ef4e",
  "co-sem-117": "6d4264e9a7d30910f78aa5236a7c4cdc65d93b8ff4ceff6457621ea7255be5fe",
}
CONTRACTS = {
  "co-sem-047": "3b04eb40c3a53d9e3d6bd4c96a6f8685db2391a3a59dc6d6ef97a8bca339dcee",
  "co-sem-091": "8ba21a44adf63f458ab3dc84c85fd330e2c256ef466331f59d961577990bb5bc",
  "co-sem-094": "0859db21ba8a12ac3a290245fcfaea736abe237256a6d7c3747d0662686c67aa",
  "co-sem-116": "7ba4865b671fef9588fafbd7acbaa22aa1cfe2c8dc65f81e94d459d5bd52afd8",
  "co-sem-117": "49f7a4d184def325a4dfe4a32d9d079e7dcc1f60fce9c75a7005916c99be87b5",
}
CANDIDATES = {
  "co-sem-047": "cand_2804963c2532",
  "co-sem-091": "cand_4c257b9bc9b0",
  "co-sem-094": "cand_0864f2e3c245",
  "co-sem-116": "cand_e745925b2c8c",
  "co-sem-117": "cand_1fd8be7b223a",
}
SEMANTIC_ELEMENTS = {
  "co-sem-047": "e_dcf0d55b",
  "co-sem-091": "e_70df8cb5",
  "co-sem-094": "e_dcf0d55b",
  "co-sem-116": "e_4ff67b81",
  "co-sem-117": "e_6b9b0279",
}
TARGETS = {
  "co-sem-047": ["testid:route-cart>div[0]>h1[0]>#text[0]"],
  "co-sem-091": ["testid:route-cart>div[0]>h1[0]>#text[0]"],
  "co-sem-094": [
    "testid:route-cart>div[0]>h1[0]>#text[0]",
    "testid:route-cart>div[0]>p[0]>#text[0]",
  ],
  "co-sem-116": [
    "testid:checkout-benchmark-app>header[0]>nav[0]@aria-label"],
  "co-sem-117": [
    "testid:checkout-progress@aria-label",
    "testid:checkout-progress@aria-labelledby",
  ],
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _index() -> dict:
  return _json(INDEX)


def _documents(case_id: str) -> tuple[dict, dict, dict, dict, Path]:
  index = _index()
  item = index["cases"][case_id]
  proposal = _json(ROOT / item["proposal"]["path"])
  mapping = _json(ROOT / item["mapping"]["path"])
  manifest = _json(ROOT / item["manifest"]["path"])
  reviewed = ROOT / item["contract"]["reviewed_path"]
  return index, proposal, mapping, manifest, reviewed


def _validate_preparation_binding(
  case_id: str,
  index: dict,
  proposal: dict,
  mapping: dict,
  manifest: dict,
  reviewed: Path,
) -> None:
  assert index["case_ids"] == CASES
  assert len(index["case_ids"]) == len(set(index["case_ids"])) == 5
  item = index["cases"][case_id]
  assert reviewed.is_file()
  assert _sha(reviewed) == item["contract"]["sha256"] == CONTRACTS[case_id]
  assert proposal["case_id"] == case_id
  assert proposal["record_status"] == "pending-formal-decision"
  assert proposal["evidence_results"]["retained_candidate_id"] == (
    item["candidate_id"])
  assert item["candidate_id"] == CANDIDATES[case_id]
  assert item["semantic_element_id"] == SEMANTIC_ELEMENTS[case_id]
  assert proposal["evidence_results"]["clean_state"] == item["state"]["clean"]
  assert proposal["evidence_results"]["seeded_state"] == item["state"]["seeded"]
  assert item["state"]["clean"] == item["state"]["seeded"] == "state_0001"
  assert proposal["evidence_results"]["route"] == "/cart"
  assert proposal["evidence_results"]["canonical_state"] == "CO-S002"
  assert proposal["scenario"]["authorized_dom_paths"] == TARGETS[case_id]
  assert proposal["evidence_results"]["authorized_dom_paths"] == TARGETS[case_id]
  assert mapping["status"] == "inactive"
  assert mapping["accepted_current_policy_membership"] == 233
  runs = {run["role"]: run for run in mapping["runs"]}
  assert set(runs) == {"clean", "seeded"}
  for role in ("clean", "seeded"):
    assert runs[role]["case_id"] == case_id
    assert runs[role]["source_path"] == (
      "extension/artifact_validation/review-evidence/"
      f"checkout-batch4-group2-provisional/observed-runs-v1/{case_id}/{role}")
    assert runs[role]["runtime_path"] == (
      "versioned-observed-runs/checkout-batch4-group2-approval-v1/"
      f"{case_id}/{role}")
  assert runs["clean"]["tree_sha256"] == item["evidence"]["clean_tree_sha256"]
  assert runs["seeded"]["tree_sha256"] == item["evidence"]["seeded_tree_sha256"]
  assert manifest["cases"] == [{
    "case_id": case_id,
    "contract": item["contract"]["reviewed_path"].removeprefix(
      "extension/artifact_validation/"),
    "clean_run": (
      f"versioned-observed-runs/checkout-batch4-group2-approval-v1/"
      f"{case_id}/clean"),
    "seeded_run": (
      f"versioned-observed-runs/checkout-batch4-group2-approval-v1/"
      f"{case_id}/seeded"),
  }]
  assert len(proposal["scenario"]["effects"]) == item["evidence"][
    "authoritative_effect_count"]


def _validate_authoritative_review_binding(case_id: str, review: dict) -> None:
  index = _index()
  item = index["cases"][case_id]
  proposal = _json(ROOT / item["proposal"]["path"])
  mapping = _json(ROOT / item["mapping"]["path"])
  assert review["schema_version"] == "artifact-contract-review-v1"
  assert review["cohort"] == f"checkout-{case_id}-reviewed"
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == (
    "PASS_WITH_DOCUMENTED_LIMITATIONS")
  assert review["semantic_justification"] == item["semantic_justification"]
  assert review["reviewed_contracts"] == [{
    "case_id": case_id, "sha256": CONTRACTS[case_id]}]
  source = review["source_binding"]
  assert source["candidate_id"] == CANDIDATES[case_id]
  assert source["candidate_ids"] == [CANDIDATES[case_id]]
  assert source["candidate_identity_scope"] == "case-and-run-local"
  assert source["review_checkpoint_commit"] == (
    "be9dbfd783d92601e53434450b7c818d191f8ccf")
  assert source["review_checkpoint_tree"] == (
    "032ff7225b718a9cc57cb18418b1b749e3e780ac")
  assert source["review_checkpoint_index_sha256"] == (
    "940cff4c56ea500eecb6992cedc161fdf771691ba94a1d8d6de61a93b4b15484")
  assert source["source_checkpoint_commit"] == index["source_checkpoint"][
    "commit"]
  assert source["source_checkpoint_tree"] == index["source_checkpoint"]["tree"]
  assert source["source_checkpoint_index_sha256"] == SOURCE_INDEX_SHA256
  assert source["application_tree"] == index["frozen_application_source"][
    "git_tree"]
  evidence = review["evidence_binding"]
  assert evidence["proposal_path"] == item["proposal"]["path"]
  assert evidence["proposal_sha256"] == item["proposal"]["sha256"]
  assert evidence["mapping_path"] == item["mapping"]["path"]
  assert evidence["mapping_sha256"] == item["mapping"]["sha256"]
  assert evidence["clean_retained_tree_sha256"] == item["evidence"][
    "clean_tree_sha256"]
  assert evidence["seeded_retained_tree_sha256"] == item["evidence"][
    "seeded_tree_sha256"]
  assert evidence["clean_recovery"] == "0/1"
  assert evidence["seeded_recovery"] == "1/1"
  assert evidence["candidate_cardinality"] == 1
  assert evidence["clean_state"] == evidence["seeded_state"] == "state_0001"
  assert evidence["route"] == "/cart"
  assert evidence["canonical_state"] == "CO-S002"
  assert evidence["package_level_control_status"] == "NOT_CONFIGURED"
  assert evidence["configured_controls"] == []
  assert evidence["contract_validation"] == "PASS"
  assert evidence["mutation_isolation"] == "PASS"
  assert evidence["target_state_binding"] == "PASS"
  assert evidence["dom_isolation"] == evidence["ax_isolation"] == "PASS"
  assert evidence["seeded_artifact_consulted"] is True
  assert evidence["clean_first_provenance_claimed"] is False
  assert evidence["llm_judgment_performed"] is False
  assert evidence["authoritative_effect_count"] == item["evidence"][
    "authoritative_effect_count"]
  assert review["formal_assessment_provenance"] == item[
    "formal_assessment_provenance"]
  assert review["approval_boundary"] == {
    "active_policy_selected": False,
    "activation_authorized": False,
    "accepted_current_policy_membership": 233,
  }
  assert proposal["record_status"] == "pending-formal-decision"
  assert mapping["status"] == "inactive"
  assert "reviewer_identity" not in review
  assert "signature" not in review
  findings = "\n".join(review["findings"])
  for required in (
    "Seeded evidence was consulted",
    "no clean-first provenance is claimed",
    "not LLM confirmation",
    "No independent human accessibility-expert confirmation is claimed",
    item["taxonomy"],
    item["semantic_element_id"],
  ):
    assert required in findings
  for target in TARGETS[case_id]:
    assert target in findings
  if case_id == "co-sem-094":
    coordinated = evidence["coordinated_requirements"]
    assert coordinated == {
      "logical_candidate_count": 1,
      "mandatory_effect_count": 2,
      "required_dom_paths": TARGETS[case_id],
      "required_effects": item["authorized_scope"]["effects"],
      "supporting_context": "heading_scope",
      "combined_ax_replacement_required": True,
      "unrelated_paragraph_authorized": False,
      "broad_subtree_authorized": False,
      "negative_validation": "PASS_REUSED",
      "all_required": True,
    }


def _validate_authoritative_review_set(reviews: list[dict]) -> None:
  identities = [review["reviewed_contracts"][0]["case_id"]
                for review in reviews]
  assert identities == CASES
  assert len(identities) == len(set(identities)) == 5
  for case_id, review in zip(CASES, reviews, strict=True):
    _validate_authoritative_review_binding(case_id, review)


def test_exact_membership_assessment_and_boundaries() -> None:
  index = _index()
  assert index["case_ids"] == CASES
  assert index["case_count"] == len(set(CASES)) == 5
  assert index["assessment_counts"] == {
    "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS": 5,
    "NEEDS_ADDITIONAL_EVIDENCE": 0,
    "REJECT": 0,
    "BLOCKED": 0,
  }
  assert index["approval_counts"] == {
    "authoritative_pass": 0, "pending_formal_decision": 5}
  assert index["boundaries"] == {
    "authoritative_approval_created": False,
    "active_policy_changed": False,
    "evidence_duplicated": False,
    "llm_judgment_performed": False,
    "human_expert_confirmation_claimed": False,
  }
  assert _sha(SOURCE_INDEX) == SOURCE_INDEX_SHA256
  assert index["source_checkpoint"] == {
    "index_path": (
      "extension/artifact_validation/review-evidence/"
      "checkout-batch4-group2-provisional/checkpoint-index.json"),
    "index_sha256": SOURCE_INDEX_SHA256,
    "commit": "f8eacf4e1bce81d5afb29818fd3c431e87dc3c4d",
    "tree": "76b951c5e38036913f49eb58a5d6bce3732cbfbd",
  }
  assert index["readme_sha256"] == HISTORICAL_README_SHA256
  assert _sha(README) != HISTORICAL_README_SHA256


@pytest.mark.parametrize("case_id", CASES)
def test_approval_layer_is_digest_bound_pending_and_inactive(case_id: str) -> None:
  index, proposal, mapping, manifest, reviewed = _documents(case_id)
  item = index["cases"][case_id]
  pending = ROOT / item["contract"]["pending_path"]
  assert pending.read_bytes() == reviewed.read_bytes()
  for key in ("proposal", "cohort", "manifest", "mapping"):
    assert _sha(ROOT / item[key]["path"]) == item[key]["sha256"]
  _validate_preparation_binding(
    case_id, index, proposal, mapping, manifest, reviewed)
  assert proposal["formal_contract_review"] == {
    "status": "pending-separate-authorization-and-decision",
    "decision": None,
    "reviewer_identity": None,
    "signature": None,
    "review_completed_on": None,
  }
  assert not proposal["affirmative_formal_review_decision_recorded"]
  assert not proposal["active_policy_acceptance_performed"]
  assert proposal["formal_semantic_assessment"]["provenance"] == {
    "kind": "prior-codex-read-only-report-in-task-context",
    "standalone_committed_artifact": None,
    "standalone_digest": None,
  }
  cohort = _json(ROOT / item["cohort"]["path"])
  assert cohort["case_ids"] == [case_id]


@pytest.mark.parametrize("case_id", CASES)
def test_production_materialization_and_contract_validation(
  case_id: str, tmp_path: Path,
) -> None:
  item = _index()["cases"][case_id]
  artifact_root = tmp_path / case_id
  artifact_root.mkdir()
  result = materialize_observed_evidence(
    ROOT / item["mapping"]["path"], artifact_root)
  assert result["status"] == "PASS"
  assert len(result["runs"]) == 2
  manifest = _json(ROOT / item["manifest"]["path"])["cases"][0]
  validation = validate_case(
    artifact_root / manifest["clean_run"],
    artifact_root / manifest["seeded_run"],
    contract_from_dict(_json(ROOT / item["contract"]["reviewed_path"])),
  )
  assert validation["overall_status"] == Status.PASS.value, validation
  assert validation["unexpected_differences"] == []
  assert validation["missing_evidence"] == []


@pytest.mark.parametrize("case_id", CASES)
def test_authoritative_approval_is_digest_bound_and_inactive(case_id: str) -> None:
  review_path = PACKAGE / f"checkout-{case_id}-review.json"
  assert _sha(review_path) == APPROVALS[case_id]
  _validate_authoritative_review_binding(case_id, _json(review_path))
  item = _index()["cases"][case_id]
  assert Path(item["manifest"]["path"]).name in _json(
    PACKAGE / "current-policy-validation-plan.json")["active_manifests"]


@pytest.mark.parametrize(
  "mutation",
  [
    "wrong-contract-digest",
    "wrong-candidate",
    "wrong-source-state",
    "wrong-case-membership",
    "incorrect-preparation-reference",
    "missing-required-limitation",
    "incorrect-094-coordinated-binding",
    "duplicate-approval-identity",
    "premature-active-policy-claim",
  ],
)
def test_invalid_authoritative_review_bindings_are_rejected(
  mutation: str,
) -> None:
  reviews = [copy.deepcopy(_json(
    PACKAGE / f"checkout-{case_id}-review.json")) for case_id in CASES]
  if mutation == "wrong-contract-digest":
    reviews[0]["reviewed_contracts"][0]["sha256"] = "0" * 64
  elif mutation == "wrong-candidate":
    reviews[0]["source_binding"]["candidate_id"] = "cand_wrong"
  elif mutation == "wrong-source-state":
    reviews[0]["evidence_binding"]["clean_state"] = "state_9999"
  elif mutation == "wrong-case-membership":
    reviews[0]["reviewed_contracts"][0]["case_id"] = "co-sem-999"
  elif mutation == "incorrect-preparation-reference":
    reviews[0]["source_binding"]["review_checkpoint_commit"] = "0" * 40
  elif mutation == "missing-required-limitation":
    reviews[0]["findings"] = [finding for finding in reviews[0]["findings"]
                              if "Seeded evidence" not in finding]
  elif mutation == "incorrect-094-coordinated-binding":
    reviews[2]["evidence_binding"]["coordinated_requirements"][
      "mandatory_effect_count"] = 1
  elif mutation == "duplicate-approval-identity":
    reviews[-1] = copy.deepcopy(reviews[0])
  elif mutation == "premature-active-policy-claim":
    reviews[0]["approval_boundary"]["active_policy_selected"] = True
  with pytest.raises(AssertionError):
    _validate_authoritative_review_set(reviews)


def test_exact_authoritative_review_membership() -> None:
  reviews = [_json(PACKAGE / f"checkout-{case_id}-review.json")
             for case_id in CASES]
  _validate_authoritative_review_set(reviews)


@pytest.mark.parametrize(
  "mutation",
  [
    "missing-reviewed-contract",
    "wrong-contract-digest",
    "wrong-candidate",
    "wrong-evidence-tree",
    "wrong-state",
    "wrong-target",
    "wrong-observed-run-mapping",
    "duplicate-membership",
    "unrelated-membership",
    "premature-active-status",
    "incorrect-094-coordinated-binding",
  ],
)
def test_invalid_approval_layer_bindings_are_rejected(
  mutation: str, tmp_path: Path,
) -> None:
  case_id = "co-sem-094" if mutation == "incorrect-094-coordinated-binding" else "co-sem-047"
  index, proposal, mapping, manifest, reviewed = _documents(case_id)
  index = copy.deepcopy(index)
  proposal = copy.deepcopy(proposal)
  mapping = copy.deepcopy(mapping)
  manifest = copy.deepcopy(manifest)
  if mutation == "missing-reviewed-contract":
    reviewed = tmp_path / "missing.json"
  elif mutation == "wrong-contract-digest":
    index["cases"][case_id]["contract"]["sha256"] = "0" * 64
  elif mutation == "wrong-candidate":
    proposal["evidence_results"]["retained_candidate_id"] = "cand_wrong"
  elif mutation == "wrong-evidence-tree":
    mapping["runs"][0]["tree_sha256"] = "0" * 64
  elif mutation == "wrong-state":
    proposal["evidence_results"]["clean_state"] = "state_9999"
  elif mutation == "wrong-target":
    proposal["scenario"]["authorized_dom_paths"] = ["testid:unrelated"]
  elif mutation == "wrong-observed-run-mapping":
    mapping["runs"][0]["source_path"] = "extension/artifact_validation/wrong"
  elif mutation == "duplicate-membership":
    index["case_ids"].append(case_id)
  elif mutation == "unrelated-membership":
    index["case_ids"][-1] = "co-sem-999"
  elif mutation == "premature-active-status":
    mapping["status"] = "active"
  elif mutation == "incorrect-094-coordinated-binding":
    proposal["scenario"]["effects"].pop()
  with pytest.raises((AssertionError, FileNotFoundError)):
    _validate_preparation_binding(
      case_id, index, proposal, mapping, manifest, reviewed)


def test_case_specific_semantic_and_coordinated_requirements() -> None:
  index = _index()
  c047 = _json(ROOT / index["cases"]["co-sem-047"]["contract"]["reviewed_path"])
  assert c047["effects"][0]["value"]["expected_candidate"][
    "selection_reason"] == "heading_with_section_context_evidence"
  item094 = index["cases"]["co-sem-094"]
  proposal094 = _json(ROOT / item094["proposal"]["path"])
  assert item094["evidence"]["candidate_cardinality"] == 1
  assert item094["evidence"]["authoritative_effect_count"] == 2
  assert proposal094["evidence_results"]["coordinated_contract"] == {
    "logical_candidate_count": 1,
    "mandatory_effect_count": 2,
    "supporting_context": "heading_scope",
    "unrelated_paragraph_authorized": False,
    "broad_subtree_authorized": False,
    "negative_validation": "PASS_REUSED",
  }
  assert proposal094["scenario"]["authorized_dom_paths"] == TARGETS["co-sem-094"]
  proposal116 = _json(ROOT / index["cases"]["co-sem-116"]["proposal"]["path"])
  assert proposal116["scenario"]["authorized_dom_paths"] == TARGETS["co-sem-116"]
  proposal117 = _json(ROOT / index["cases"]["co-sem-117"]["proposal"]["path"])
  assert proposal117["scenario"]["authorized_dom_paths"] == TARGETS["co-sem-117"]


def test_recovery_history_is_truthful() -> None:
  index = _index()
  for case_id in ("co-sem-047", "co-sem-094"):
    history = index["cases"][case_id]["recovery_history"]
    assert history["original_result"] == "FAIL_RETAINED"
    assert history["corrected_recovery"] == "PASS"
    assert history["correction_commit"] == (
      "e8af2b8b157a5aef2d93a4e8e6d9898af022395f")
  for case_id in set(CASES) - {"co-sem-047", "co-sem-094"}:
    assert index["cases"][case_id]["recovery_history"][
      "original_result"] == "PASS"


def test_no_orphans_activation_or_raw_evidence_duplication() -> None:
  index = _index()
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  assert _sha(PACKAGE / "current-policy-validation-plan.json") == (
    CURRENT_PLAN_SHA256)
  assert len(plan["active_manifests"]) == 141
  assert status["implemented_case_count"] == 253
  assert status["status_counts"] == {
    "PASS": 251, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2,
    "UNCONTRACTED": 0,
  }
  current_prospective = {"co-sem-097", "co-sem-112", "co-sem-129", "co-sem-139"}
  approvals = sorted(path for path in PACKAGE.glob("checkout-co-sem-*-review.json")
                     if path.stem.removeprefix("checkout-").removesuffix("-review")
                     not in current_prospective)
  prospective_index = _json(PACKAGE / (
    "review-evidence/checkout-batch4-five-authoritative-approval/"
    "checkpoint-index.json"))
  prospective_cases = set(prospective_index["case_ids"])
  assert len(approvals) == 103
  approvals = [path for path in approvals if path.stem.removeprefix(
    "checkout-").removesuffix("-review") not in prospective_cases]
  assert len(approvals) == 98
  group3_index = _json(PACKAGE / (
    "review-evidence/checkout-batch4-group3-approval-preparation/"
    "checkpoint-index.json"))
  group3_cases = set(group3_index["case_ids"])
  historical = [path for path in approvals if path.stem.removeprefix(
    "checkout-").removesuffix("-review") not in group3_cases]
  assert len(historical) == 95
  current_inventory = "".join(
    f"{path.name}\t{_sha(path)}\n" for path in historical).encode("utf-8")
  assert hashlib.sha256(current_inventory).hexdigest() == (
    CURRENT_GROUP2_APPROVAL_INVENTORY_SHA256)
  predecessor = [path for path in historical if path.stem.removeprefix(
    "checkout-").removesuffix("-review") not in CASES]
  assert len(predecessor) == 90
  inventory = "".join(
    f"{path.name}\t{_sha(path)}\n" for path in predecessor).encode("utf-8")
  assert hashlib.sha256(inventory).hexdigest() == EXISTING_APPROVAL_INVENTORY_SHA256
  for case_id in CASES:
    item = index["cases"][case_id]
    assert (PACKAGE / f"checkout-{case_id}-review.json").is_file()
    assert Path(item["manifest"]["path"]).name in plan["active_manifests"]
  prep_files = [path for path in INDEX.parent.rglob("*") if path.is_file()]
  assert {path.suffix.lower() for path in prep_files} <= {".json", ".md"}
  content = README.read_text(encoding="utf-8")
  assert "authoritative `PASS` decisions" in content
  assert "proposals remain `pending-formal-decision`" in content
  assert "exactly 95 records" in content
  assert "None of the five Batch 4 Group 2 manifests is selected" in content
  assert {byte for byte in README.read_bytes()
          if byte < 32 and byte not in {9, 10, 13}} == set()
