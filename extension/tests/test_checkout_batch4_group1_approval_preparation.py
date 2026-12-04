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
  "review-evidence/checkout-batch4-group1-approval-preparation/"
  "checkpoint-index.json")
README = INDEX.with_name("README.md")
SOURCE_INDEX = PACKAGE / (
  "review-evidence/checkout-batch4-group1-provisional/checkpoint-index.json")
SOURCE_INDEX_SHA256 = (
  "ef440a7ececb0499b0d793fe56141aef3c8e4329ea1877f65c6414a672f40c68")
CURRENT_PLAN_SHA256 = (
  "a338e400010ef7836f058a5e7dfceb9c1d5a5f88d6611bd8a01ede5cd0a9d6cf")
HISTORICAL_README_SHA256 = (
  "7d6d7ebcbbe27923a3a53e1df776bca121d6b0328bb1711de950035ac25c407b")
EXISTING_APPROVAL_INVENTORY_SHA256 = (
  "64fa9cfa199368d5628c49532688d053a94c809c2606d8dca3834d9769160489")

CASES = [
  "co-sem-020", "co-sem-021", "co-sem-023", "co-sem-024",
  "co-sem-052", "co-sem-100", "co-sem-101",
]
APPROVALS = {
  "co-sem-020": "04d798e5f1b7511fab460975e1c07dc8543835cfe8ee21bca17bae7974407d92",
  "co-sem-021": "9abce31369898149f9d745f35aaa49c0cd1d647a09abe6c76e495bc5551c463c",
  "co-sem-023": "a55c5d8a676c0bfc8743bb59014543ebafb7e5f2d83ec1b545ea72dfc05ffe30",
  "co-sem-024": "dbcd9d9a8e60b75ff4815b8a682a0c4f1cc1665bb6d962d1996373bf6e5203a7",
  "co-sem-052": "e30f5b1e5c23dc3b49547bc7ec629823ab290ebea3bd9cfa86b101eff2829b24",
  "co-sem-100": "1d07231bd8abdb1406f03437f2b551b7052a98e8ca35bc79ef56297694e7f99a",
  "co-sem-101": "e2a3c014c2f4574fedb44b4a9162820550327810b2ec484d127280ce8e0f1a3d",
}
CONTRACTS = {
  "co-sem-020": "1fcef9a7ac51fd3b5734a8ec784940dda3335b187e1b3b35232f13d31e2f8556",
  "co-sem-021": "2e1f54db8a1b5fa9d2666cfd96cbd129e26212072d8c58c0bdb8f7213aff66ea",
  "co-sem-023": "00cebafd29e1d6c4d3ba4ae2ce3dc1fbe14ee1843973ac7453c643d1b9e004af",
  "co-sem-024": "bb59ce909604ab2fd3a56fc22c79e782e0aafd5dc9f8f176fd221530bcaaee8e",
  "co-sem-052": "d25ce26d7e1a6bab840321fe65422755c701d6141387b1e2e1ce129bac1f789a",
  "co-sem-100": "2d35ca4f73f33e0b0db8ce3cbdf3f2076188e1c9fc4cf97544e9812a65014ab3",
  "co-sem-101": "691688cec96621b093cfc5d5be059cb88506d1900fcf8d55d3d8ab6dc3b3ac76",
}
CANDIDATES = {
  "co-sem-020": "cand_e688f9e80cf7",
  "co-sem-021": "cand_bf2ad161918a",
  "co-sem-023": "cand_2c98d0c8d3c8",
  "co-sem-024": "cand_9104c3fbe4a4",
  "co-sem-052": "cand_d121cd0c8aea",
  "co-sem-100": "cand_c36a2aa4e4ed",
  "co-sem-101": "cand_7b4ab5abd02a",
}
TARGETS = {
  "co-sem-020": "testid:nav-cart>#text[0]",
  "co-sem-021": "testid:nav-cart@aria-label",
  "co-sem-023": "testid:nav-cart>#text[0]",
  "co-sem-024": "testid:nav-cart@aria-label",
  "co-sem-052": "testid:checkout-benchmark-app>header[0]>nav[0]@aria-label",
  "co-sem-100": "testid:nav-products@href",
  "co-sem-101": "testid:support-shipping@href",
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
  assert len(index["case_ids"]) == len(set(index["case_ids"])) == 7
  item = index["cases"][case_id]
  assert reviewed.is_file()
  assert _sha(reviewed) == item["contract"]["sha256"] == CONTRACTS[case_id]
  assert proposal["case_id"] == case_id
  assert proposal["record_status"] == "pending-formal-decision"
  assert proposal["evidence_results"]["retained_candidate_id"] == (
    item["candidate_id"])
  assert item["candidate_id"] == CANDIDATES[case_id]
  assert proposal["evidence_results"]["clean_state"] == item["state"]["clean"]
  assert item["state"]["clean"] == "state_0000"
  assert proposal["evidence_results"]["seeded_state"] == item["state"]["seeded"]
  assert item["state"]["seeded"] == "state_0000"
  assert proposal["scenario"]["authorized_dom_paths"] == [TARGETS[case_id]]
  assert proposal["evidence_results"]["authorized_dom_paths"] == [
    TARGETS[case_id]]
  assert mapping["status"] == "inactive"
  assert mapping["accepted_current_policy_membership"] == 233
  runs = {run["role"]: run for run in mapping["runs"]}
  assert runs["clean"]["tree_sha256"] == item["evidence"]["clean_tree_sha256"]
  assert runs["seeded"]["tree_sha256"] == item["evidence"]["seeded_tree_sha256"]
  assert manifest["cases"] == [{
    "case_id": case_id,
    "contract": item["contract"]["reviewed_path"].removeprefix(
      "extension/artifact_validation/"),
    "clean_run": (
      f"versioned-observed-runs/checkout-batch4-group1-approval-v1/"
      f"{case_id}/clean"),
    "seeded_run": (
      f"versioned-observed-runs/checkout-batch4-group1-approval-v1/"
      f"{case_id}/seeded"),
  }]


def test_exact_membership_assessment_and_boundaries() -> None:
  index = _index()
  assert index["case_ids"] == CASES
  assert index["case_count"] == len(set(CASES)) == 7
  assert index["assessment_counts"] == {
    "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS": 7,
    "NEEDS_ADDITIONAL_EVIDENCE": 0,
    "REJECT": 0,
    "BLOCKED": 0,
  }
  assert index["approval_counts"] == {
    "authoritative_pass": 0, "pending_formal_decision": 7}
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
      "checkout-batch4-group1-provisional/checkpoint-index.json"),
    "index_sha256": SOURCE_INDEX_SHA256,
    "commit": "c7158078c5c1411c5173e0f40f4c513baee20e64",
    "tree": "fcc246081f7b2908aacae33f31b69e29a3f32c14",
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


@pytest.mark.parametrize(
  "mutation",
  [
    "missing-reviewed-contract",
    "wrong-contract-digest",
    "wrong-candidate",
    "wrong-evidence-tree",
    "wrong-state",
    "wrong-target",
    "duplicate-membership",
    "unrelated-membership",
    "premature-active-status",
  ],
)
def test_invalid_approval_layer_bindings_are_rejected(
  mutation: str, tmp_path: Path,
) -> None:
  case_id = "co-sem-020"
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
  elif mutation == "duplicate-membership":
    index["case_ids"].append(case_id)
  elif mutation == "unrelated-membership":
    index["case_ids"][-1] = "co-sem-999"
  elif mutation == "premature-active-status":
    mapping["status"] = "active"
  with pytest.raises((AssertionError, FileNotFoundError)):
    _validate_preparation_binding(
      case_id, index, proposal, mapping, manifest, reviewed)


@pytest.mark.parametrize("case_id", CASES)
def test_authoritative_approval_is_digest_bound_and_inactive(case_id: str) -> None:
  index, proposal, mapping, manifest, reviewed = _documents(case_id)
  item = index["cases"][case_id]
  review_path = PACKAGE / f"checkout-{case_id}-review.json"
  review = _json(review_path)
  assert _sha(review_path) == APPROVALS[case_id]
  assert review["schema_version"] == "artifact-contract-review-v1"
  assert review["cohort"] == f"checkout-{case_id}-reviewed"
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == (
    "PASS_WITH_DOCUMENTED_LIMITATIONS")
  assert review["reviewed_contracts"] == [{
    "case_id": case_id, "sha256": CONTRACTS[case_id]}]
  source = review["source_binding"]
  assert source["candidate_id"] == CANDIDATES[case_id]
  assert source["candidate_ids"] == [CANDIDATES[case_id]]
  assert source["candidate_identity_scope"] == "case-and-run-local"
  assert source["review_checkpoint_commit"] == (
    "30e181428fed04c509b8a94bb2d6a1cd7829ab62")
  assert source["review_checkpoint_tree"] == (
    "642cb84cd17f3b7b11099e41d796246e22fccd96")
  assert source["review_checkpoint_index_sha256"] == (
    "e5d0eb8b6436807a3d5f020a72f743e91dbca59441475d1f5689bca2f31dfb5d")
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
  assert evidence["clean_state"] == evidence["seeded_state"] == "state_0000"
  assert evidence["route"] == "/products"
  assert evidence["canonical_state"] == "CO-S001"
  assert evidence["package_level_control_status"] == "NOT_CONFIGURED"
  assert evidence["configured_controls"] == []
  assert evidence["contract_validation"] == "PASS"
  assert evidence["mutation_isolation"] == "PASS"
  assert evidence["target_state_binding"] == "PASS"
  assert evidence["dom_isolation"] == evidence["ax_isolation"] == "PASS"
  assert evidence["seeded_artifact_consulted"] is True
  assert evidence["clean_first_provenance_claimed"] is False
  assert evidence["llm_judgment_performed"] is False
  assert review["formal_assessment_provenance"] == item[
    "formal_assessment_provenance"]
  assert review["approval_boundary"] == {
    "active_policy_selected": False,
    "activation_authorized": False,
    "accepted_current_policy_membership": 233,
  }
  assert mapping["status"] == "inactive"
  assert Path(item["manifest"]["path"]).name in _json(
    PACKAGE / "current-policy-validation-plan.json")["active_manifests"]
  assert "reviewer_identity" not in review
  assert "signature" not in review
  findings = "\n".join(review["findings"])
  assert item["taxonomy"] in findings
  assert item["semantic_element_id"] in findings
  assert TARGETS[case_id] in findings


def test_special_context_and_destination_limitations_are_preserved() -> None:
  index = _index()
  assert "contextual references" in index["cases"]["co-sem-052"][
    "semantic_justification"]
  proposal_100 = _json(ROOT / index["cases"]["co-sem-100"]["proposal"]["path"])
  proposal_101 = _json(ROOT / index["cases"]["co-sem-101"]["proposal"]["path"])
  assert any("mutated Products control itself was not activated" in limitation
             for limitation in proposal_100["limitations"])
  assert any("external destination was not visited" in limitation
             for limitation in proposal_101["limitations"])
  assert all(proposal["scenario"]["graph_transition"] is None
             for proposal in (proposal_100, proposal_101))
  findings_052 = "\n".join(_json(
    PACKAGE / "checkout-co-sem-052-review.json")["findings"])
  findings_100 = "\n".join(_json(
    PACKAGE / "checkout-co-sem-100-review.json")["findings"])
  findings_101 = "\n".join(_json(
    PACKAGE / "checkout-co-sem-101-review.json")["findings"])
  assert "single intended candidate" in findings_052
  assert "two contained links are contextual references" in findings_052
  assert "mutated Products link itself was not activated" in findings_100
  assert "no observed transition through that link is claimed" in findings_100
  assert "external Returns destination was not visited" in findings_101
  assert "no destination-content or observed-transition claim" in findings_101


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
  group2_index = _json(PACKAGE / (
    "review-evidence/checkout-batch4-group2-approval-preparation/"
    "checkpoint-index.json"))
  group3_index = _json(PACKAGE / (
    "review-evidence/checkout-batch4-group3-approval-preparation/"
    "checkpoint-index.json"))
  later_cases = set(group2_index["case_ids"] + group3_index["case_ids"])
  historical = [path for path in approvals if path.stem.removeprefix(
    "checkout-").removesuffix("-review") not in later_cases]
  assert len(historical) == 90
  predecessor = [path for path in historical if path.stem.removeprefix(
    "checkout-").removesuffix("-review") not in CASES]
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
  assert "exactly 90 records" in content
  assert "None of the seven Batch 4 Group 1 manifests is selected" in content
  assert {byte for byte in README.read_bytes()
          if byte < 32 and byte not in {9, 10, 13}} == set()
