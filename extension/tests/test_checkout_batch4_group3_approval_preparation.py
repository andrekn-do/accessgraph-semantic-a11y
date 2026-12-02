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
  "a55620e950462883cb6d3bfed9ef21eb18d5f136ee78d99e5a78c6ef17d9da19")

CASES = ["co-sem-060", "co-sem-087", "co-sem-088"]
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
  assert index["readme_sha256"] == _sha(README)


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
  assert len(plan["active_manifests"]) == 121
  assert status["implemented_case_count"] == 233
  assert status["status_counts"] == {
    "PASS": 231, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2,
    "UNCONTRACTED": 0,
  }
  assert len(list(PACKAGE.glob("checkout-co-sem-*-review.json"))) == 95
  for case_id in CASES:
    item = index["cases"][case_id]
    assert not (PACKAGE / f"checkout-{case_id}-review.json").exists()
    assert Path(item["manifest"]["path"]).name not in plan["active_manifests"]
  prep_files = [path for path in INDEX.parent.rglob("*") if path.is_file()]
  assert {path.suffix.lower() for path in prep_files} <= {".json", ".md"}
  content = README.read_text(encoding="utf-8")
  assert "pending-formal-decision" in content
  assert "not authoritative" in content
  assert "No Group 3 manifest is selected" in content
  assert {byte for byte in README.read_bytes()
          if byte < 32 and byte not in {9, 10, 13}} == set()
