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
  "review-evidence/checkout-batch4-group3-approval-preparation/"
  "checkpoint-index.json")
README = INDEX.with_name("README.md")
SOURCE_INDEX = PACKAGE / (
  "review-evidence/checkout-batch4-group3-provisional/checkpoint-index.json")
SOURCE_INDEX_SHA256 = (
  "b26853f532c557ff6c2897ec3f010c6f3b6b13ea0100fddcfce8741473e780f9")
CURRENT_PLAN_SHA256 = (
  "db3d8476d80fd9f93418b527b1b4d754aa0adbfbb5e3a0515bdeaaace93b83d7")
HISTORICAL_README_SHA256 = (
  "c4ada916624d916cee5f801ec7af30832f04dac6c6c6a603e2b7bb412f6716ee")
HISTORICAL_APPROVAL_INVENTORY_SHA256 = (
  "ab7a75a53d48ba678b8ce92f93d8764781a9887265b045688b6e8455da970e5f")

CASES = ["co-sem-060", "co-sem-087", "co-sem-088"]
APPROVALS = {
  "co-sem-060": "2e4048120a6d5297842d541b2f46b16338766ccacc13088c1b038b845643afc2",
  "co-sem-087": "d6454c2bc39031286ff13cb6723fce50c40fe036b93d44ccaf247c3e8548e36b",
  "co-sem-088": "16bd59a442f4ce4a932de3a670926d3183a75ea9af0b0e3a0d974271cbc1490d",
}
CONTRACTS = {
  "co-sem-060": "860a57cad6c2a3cf22e7d8111c1fc51a7da12341252bccc52a2f7a08321067c7",
  "co-sem-087": "8b812fdf3530633269dea7f87e90e9a1366e24709241ba143ef1dc6d0934bf1f",
  "co-sem-088": "1cfc408d047e1ebf5f57b138508399acdf170e5fd89f0fc8cdf9c0d36766a1a6",
}
CANDIDATES = {
  "co-sem-060": "cand_55322c17c330",
  "co-sem-087": "cand_f0ae1db34f5a",
  "co-sem-088": "cand_328b7a43d0b0",
}
SEMANTIC_ELEMENTS = {
  "co-sem-060": None,
  "co-sem-087": "e_881e4981",
  "co-sem-088": "e_ad4adaaf",
}
STATES = {
  "co-sem-060": ("state_0003", "/checkout/payment", "CO-S004"),
  "co-sem-087": ("state_0002", "/checkout/address", "CO-S003"),
  "co-sem-088": ("state_0003", "/checkout/payment", "CO-S004"),
}
TARGETS = {
  "co-sem-060": ["document>html[0]>head[0]>title[0]>#text[0]"],
  "co-sem-087": [
    "testid:address-form>div[0]>div[1]>label[0]>span[0]>#text[0]"],
  "co-sem-088": [
    "testid:payment-form>fieldset[0]>div[0]>div[1]>label[0]>span[0]>#text[0]"],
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
  return (
    index,
    _json(ROOT / item["proposal"]["path"]),
    _json(ROOT / item["mapping"]["path"]),
    _json(ROOT / item["manifest"]["path"]),
    ROOT / item["contract"]["reviewed_path"],
  )


def _validate_preparation_binding(
  case_id: str,
  index: dict,
  proposal: dict,
  mapping: dict,
  manifest: dict,
  reviewed: Path,
) -> None:
  assert index["case_ids"] == CASES
  assert len(index["case_ids"]) == len(set(index["case_ids"])) == 3
  item = index["cases"][case_id]
  state, route, canonical = STATES[case_id]
  assert reviewed.is_file()
  assert _sha(reviewed) == item["contract"]["sha256"] == CONTRACTS[case_id]
  assert proposal["case_id"] == case_id
  assert proposal["record_status"] == "pending-formal-decision"
  assert proposal["source_checkpoint"] == index["source_checkpoint"]
  assert proposal["evidence_results"]["retained_candidate_id"] == (
    item["candidate_id"])
  assert item["candidate_id"] == CANDIDATES[case_id]
  assert proposal["evidence_results"]["semantic_element_id"] == (
    item["semantic_element_id"])
  assert item["semantic_element_id"] == SEMANTIC_ELEMENTS[case_id]
  assert proposal["scenario"]["semantic_target"] == item["semantic_target"]
  assert proposal["evidence_results"]["semantic_target"] == item["semantic_target"]
  assert mapping["case_evidence"]["semantic_target"] == item["semantic_target"]
  assert proposal["evidence_results"]["clean_state"] == state
  assert proposal["evidence_results"]["seeded_state"] == state
  assert proposal["evidence_results"]["route"] == route
  assert proposal["evidence_results"]["canonical_state"] == canonical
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
      f"checkout-batch4-group3-provisional/observed-runs-v1/{case_id}/{role}")
    assert runs[role]["runtime_path"] == (
      "versioned-observed-runs/checkout-batch4-group3-approval-v1/"
      f"{case_id}/{role}")
  assert runs["clean"]["tree_sha256"] == item["evidence"]["clean_tree_sha256"]
  assert runs["seeded"]["tree_sha256"] == item["evidence"]["seeded_tree_sha256"]
  assert manifest["cases"] == [{
    "case_id": case_id,
    "contract": item["contract"]["reviewed_path"].removeprefix(
      "extension/artifact_validation/"),
    "clean_run": (
      f"versioned-observed-runs/checkout-batch4-group3-approval-v1/"
      f"{case_id}/clean"),
    "seeded_run": (
      f"versioned-observed-runs/checkout-batch4-group3-approval-v1/"
      f"{case_id}/seeded"),
  }]
  assert len(proposal["scenario"]["effects"]) == item["evidence"][
    "authoritative_effect_count"]
  if case_id == "co-sem-060":
    assert item["semantic_element_id"] is None
    assert item["semantic_target"]["element_id_intentionally_absent"] is True
    assert item["semantic_target"]["ax_snapshots_equal"] is True
    assert item["authorized_scope"]["ax_replacements"] == []
  else:
    expected_for = "address-email" if case_id == "co-sem-087" else "payment-cardNumber"
    assert item["semantic_target"]["associated_label"]["for_value"] == expected_for
    assert item["semantic_target"]["associated_label"]["method"] == "for"
    assert item["semantic_target"]["mutated_text_node"] == TARGETS[case_id][0]


def _validate_authoritative_review_binding(case_id: str, review: dict) -> None:
  index = _index()
  item = index["cases"][case_id]
  proposal = _json(ROOT / item["proposal"]["path"])
  mapping = _json(ROOT / item["mapping"]["path"])
  state, route, canonical = STATES[case_id]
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
  assert source["semantic_element_id"] == SEMANTIC_ELEMENTS[case_id]
  assert source["candidate_identity_scope"] == "case-and-run-local"
  assert source["review_checkpoint_commit"] == (
    "2381fc0d56642e3d6cd63a7933dca27cab7e8a36")
  assert source["review_checkpoint_tree"] == (
    "e124b319f9540fada68ea323819ef9922e4639b0")
  assert source["review_checkpoint_index_sha256"] == (
    "9df88cd8d0fa506d9d207a5071476fc390a9977cac04129353f2c2ecbfdd9ce9")
  assert source["source_checkpoint_commit"] == index["source_checkpoint"][
    "commit"]
  assert source["source_checkpoint_tree"] == index["source_checkpoint"]["tree"]
  assert source["source_checkpoint_index_sha256"] == SOURCE_INDEX_SHA256
  assert source["application_tree"] == index["frozen_application_source"][
    "git_tree"]
  assert source["capture_baseline_commit"] == index["capture_baseline"][
    "commit"]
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
  assert evidence["clean_state"] == evidence["seeded_state"] == state
  assert evidence["route"] == route
  assert evidence["canonical_state"] == canonical
  assert evidence["taxonomy"] == item["taxonomy"]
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
  target = evidence["semantic_target"]
  assert target["semantic_element_id"] == SEMANTIC_ELEMENTS[case_id]
  assert target["authorized_dom_path"] == TARGETS[case_id][0]
  if case_id == "co-sem-060":
    assert target == {
      "kind": "page-level-document-title",
      "semantic_element_id": None,
      "element_id_intentionally_absent": True,
      "authorized_dom_path": TARGETS[case_id][0],
      "clean_title": "Payment | Brightlane Checkout",
      "seeded_title": "Shipping address | Brightlane Checkout",
      "ax_snapshots_equal": True,
      "ax_replacements": [],
    }
  else:
    expected_control = (
      "address-email" if case_id == "co-sem-087" else "payment-cardNumber")
    expected_selector = (
      "input#address-email" if case_id == "co-sem-087"
      else "input#payment-cardNumber")
    assert target["kind"] == "form-control-with-associated-label"
    assert target["control_id"] == expected_control
    assert target["control_selector"] == expected_selector
    assert target["associated_label_for"] == expected_control
    assert target["association_method"] == "for"
  history = evidence["isolation_history"]
  source_history = item["isolation_history"]
  assert history["original_report_sha256"] == source_history[
    "original_isolation_report_sha256"]
  assert history["original_dom_isolation"] == source_history[
    "original_dom_isolation"]
  assert history["original_ax_isolation"] == source_history[
    "original_ax_isolation"]
  assert history["corrected_report_sha256"] == source_history[
    "corrected_isolation_report_sha256"]
  assert history["corrected_dom_isolation"] == "PASS"
  assert history["corrected_ax_isolation"] == "PASS"
  assert history["correction_commit"] == source_history["correction_commit"]
  manifests = evidence["source_package_manifests"]
  assert manifests["acquisition"] == index["source_packages"]["acquisition"][
    "package_manifest_sha256"]
  assert manifests["original_offline_validation"] == index[
    "source_packages"]["original_offline_validation"]["package_manifest_sha256"]
  expected_correction = None if case_id == "co-sem-060" else index[
    "source_packages"]["corrected_isolation"]["package_manifest_sha256"]
  assert manifests["corrected_isolation"] == expected_correction
  assert evidence["shared_physical_clean_tree_sha256"] == index[
    "shared_clean"]["physical_run_tree_sha256"]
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
    TARGETS[case_id][0],
  ):
    assert required in findings
  if SEMANTIC_ELEMENTS[case_id] is None:
    assert "no semantic element ID" in findings
  else:
    assert SEMANTIC_ELEMENTS[case_id] in findings


def _validate_authoritative_review_set(reviews: list[dict]) -> None:
  identities = [review["reviewed_contracts"][0]["case_id"]
                for review in reviews]
  assert identities == CASES
  assert len(identities) == len(set(identities)) == 3
  for case_id, review in zip(CASES, reviews, strict=True):
    _validate_authoritative_review_binding(case_id, review)


def test_exact_membership_assessment_and_boundaries() -> None:
  index = _index()
  assert index["case_ids"] == CASES
  assert index["case_count"] == len(set(CASES)) == 3
  assert index["assessment_counts"] == {
    "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS": 3,
    "NEEDS_ADDITIONAL_EVIDENCE": 0,
    "REJECT": 0,
    "BLOCKED": 0,
  }
  assert index["approval_counts"] == {
    "authoritative_pass": 0, "pending_formal_decision": 3}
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
      "checkout-batch4-group3-provisional/checkpoint-index.json"),
    "index_sha256": SOURCE_INDEX_SHA256,
    "commit": "2823dbfc5f28c5d9130a40f359c396e167821664",
    "tree": "dcbb27f1848a30dd34555cd1fde9107227106e51",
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
    "wrong-semantic-element",
    "wrong-state",
    "wrong-route",
    "wrong-proposal-digest",
    "wrong-mapping-digest",
    "missing-required-limitation",
    "duplicate-approval-identity",
    "unrelated-approval-identity",
    "incorrect-source-checkpoint",
    "premature-active-policy-claim",
    "fabricated-page-element-id",
    "incorrect-label-control-binding",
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
  elif mutation == "wrong-semantic-element":
    reviews[1]["source_binding"]["semantic_element_id"] = "e_wrong"
  elif mutation == "wrong-state":
    reviews[0]["evidence_binding"]["clean_state"] = "state_9999"
  elif mutation == "wrong-route":
    reviews[1]["evidence_binding"]["route"] = "/wrong"
  elif mutation == "wrong-proposal-digest":
    reviews[0]["evidence_binding"]["proposal_sha256"] = "0" * 64
  elif mutation == "wrong-mapping-digest":
    reviews[0]["evidence_binding"]["mapping_sha256"] = "0" * 64
  elif mutation == "missing-required-limitation":
    reviews[0]["findings"] = [finding for finding in reviews[0]["findings"]
                              if "Seeded evidence" not in finding]
  elif mutation == "duplicate-approval-identity":
    reviews[-1] = copy.deepcopy(reviews[0])
  elif mutation == "unrelated-approval-identity":
    reviews[-1]["reviewed_contracts"][0]["case_id"] = "co-sem-999"
  elif mutation == "incorrect-source-checkpoint":
    reviews[0]["source_binding"]["review_checkpoint_commit"] = "0" * 40
  elif mutation == "premature-active-policy-claim":
    reviews[0]["approval_boundary"]["active_policy_selected"] = True
  elif mutation == "fabricated-page-element-id":
    reviews[0]["evidence_binding"]["semantic_target"][
      "semantic_element_id"] = "e_fabricated"
  elif mutation == "incorrect-label-control-binding":
    reviews[1]["evidence_binding"]["semantic_target"][
      "associated_label_for"] = "unrelated-control"
  with pytest.raises(AssertionError):
    _validate_authoritative_review_set(reviews)


def test_exact_authoritative_review_membership() -> None:
  reviews = [_json(PACKAGE / f"checkout-{case_id}-review.json")
             for case_id in CASES]
  _validate_authoritative_review_set(reviews)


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


@pytest.mark.parametrize(
  "mutation",
  [
    "missing-reviewed-contract",
    "wrong-contract-digest",
    "wrong-candidate",
    "wrong-state",
    "wrong-route",
    "wrong-clean-evidence-tree",
    "wrong-seeded-evidence-tree",
    "wrong-observed-run-mapping",
    "wrong-case-membership",
    "duplicate-membership",
    "unrelated-membership",
    "incorrect-source-checkpoint",
    "premature-active-status",
    "fabricated-page-element-id",
    "incorrect-087-associated-label-binding",
    "incorrect-088-associated-label-binding",
  ],
)
def test_invalid_approval_layer_bindings_are_rejected(
  mutation: str, tmp_path: Path,
) -> None:
  if mutation == "fabricated-page-element-id":
    case_id = "co-sem-060"
  elif mutation == "incorrect-087-associated-label-binding":
    case_id = "co-sem-087"
  else:
    case_id = "co-sem-088"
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
  elif mutation == "wrong-state":
    proposal["evidence_results"]["clean_state"] = "state_9999"
  elif mutation == "wrong-route":
    proposal["evidence_results"]["route"] = "/wrong"
  elif mutation == "wrong-clean-evidence-tree":
    mapping["runs"][0]["tree_sha256"] = "0" * 64
  elif mutation == "wrong-seeded-evidence-tree":
    mapping["runs"][1]["tree_sha256"] = "0" * 64
  elif mutation == "wrong-observed-run-mapping":
    mapping["runs"][0]["source_path"] = "extension/artifact_validation/wrong"
  elif mutation == "wrong-case-membership":
    proposal["case_id"] = "co-sem-999"
  elif mutation == "duplicate-membership":
    index["case_ids"].append(case_id)
  elif mutation == "unrelated-membership":
    index["case_ids"][-1] = "co-sem-999"
  elif mutation == "incorrect-source-checkpoint":
    proposal["source_checkpoint"]["commit"] = "0" * 40
  elif mutation == "premature-active-status":
    mapping["status"] = "active"
  elif mutation == "fabricated-page-element-id":
    proposal["evidence_results"]["semantic_element_id"] = "e_fabricated"
  elif mutation in {"incorrect-087-associated-label-binding",
                    "incorrect-088-associated-label-binding"}:
    proposal["scenario"]["semantic_target"]["associated_label"][
      "for_value"] = "unrelated-control"
  with pytest.raises((AssertionError, FileNotFoundError)):
    _validate_preparation_binding(
      case_id, index, proposal, mapping, manifest, reviewed)


def test_isolation_history_and_case_specific_semantics_are_truthful() -> None:
  index = _index()
  item060 = index["cases"]["co-sem-060"]
  assert item060["isolation_history"]["original_dom_isolation"] == "PASS"
  assert item060["isolation_history"]["original_ax_isolation"] == "PASS"
  assert item060["authorized_scope"]["ax_replacements"] == []
  for case_id in ("co-sem-087", "co-sem-088"):
    history = index["cases"][case_id]["isolation_history"]
    assert history["original_dom_isolation"] == "INSUFFICIENT_EVIDENCE"
    assert history["original_ax_isolation"] == "PASS"
    assert history["corrected_dom_isolation"] == "PASS"
    assert history["corrected_ax_isolation"] == "PASS"
    assert history["correction_commit"] == (
      "5ae22a04ce50aca82c9240c9748037eeed081652")


def test_no_orphans_approvals_activation_or_raw_evidence_duplication() -> None:
  index = _index()
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  assert _sha(PACKAGE / "current-policy-validation-plan.json") == (
    CURRENT_PLAN_SHA256)
  assert len(plan["active_manifests"]) == 174
  assert status["implemented_case_count"] == 286
  assert status["status_counts"] == {
    "PASS": 284, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2,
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
  predecessor = [path for path in approvals if path.stem.removeprefix(
    "checkout-").removesuffix("-review") not in CASES]
  assert len(predecessor) == 95
  inventory = "".join(
    f"{path.name}\t{_sha(path)}\n" for path in predecessor).encode("utf-8")
  assert hashlib.sha256(inventory).hexdigest() == (
    HISTORICAL_APPROVAL_INVENTORY_SHA256)
  for case_id in CASES:
    item = index["cases"][case_id]
    assert (PACKAGE / f"checkout-{case_id}-review.json").is_file()
    assert Path(item["manifest"]["path"]).name in plan["active_manifests"]
  prep_files = [path for path in INDEX.parent.rglob("*") if path.is_file()]
  assert {path.suffix.lower() for path in prep_files} <= {".json", ".md"}
  content = README.read_text(encoding="utf-8")
  assert "pending-formal-decision" in content
  assert "uncommitted" in content
  assert "95 committed Checkout approvals" in content
  assert "raise that inventory to 98" in content
  assert "No Group 3 manifest is selected" in content
  assert {byte for byte in README.read_bytes()
          if byte < 32 and byte not in {9, 10, 13}} == set()
