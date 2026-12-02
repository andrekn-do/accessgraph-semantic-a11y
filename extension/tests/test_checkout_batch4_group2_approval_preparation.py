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
  "a55620e950462883cb6d3bfed9ef21eb18d5f136ee78d99e5a78c6ef17d9da19")

CASES = ["co-sem-047", "co-sem-091", "co-sem-094", "co-sem-116", "co-sem-117"]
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
  assert len(list(PACKAGE.glob("checkout-co-sem-*-review.json"))) == 90
  for case_id in CASES:
    item = index["cases"][case_id]
    assert not (PACKAGE / f"checkout-{case_id}-review.json").exists()
    assert Path(item["manifest"]["path"]).name not in plan["active_manifests"]
  prep_files = [path for path in INDEX.parent.rglob("*") if path.is_file()]
  assert {path.suffix.lower() for path in prep_files} <= {".json", ".md"}
  assert {byte for byte in README.read_bytes()
          if byte < 32 and byte not in {9, 10, 13}} == set()
