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
  "a55620e950462883cb6d3bfed9ef21eb18d5f136ee78d99e5a78c6ef17d9da19")

CASES = [
  "co-sem-020", "co-sem-021", "co-sem-023", "co-sem-024",
  "co-sem-052", "co-sem-100", "co-sem-101",
]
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
  assert len(list(PACKAGE.glob("checkout-co-sem-*-review.json"))) == 83
  for case_id in CASES:
    item = index["cases"][case_id]
    assert not (PACKAGE / f"checkout-{case_id}-review.json").exists()
    assert Path(item["manifest"]["path"]).name not in plan["active_manifests"]
  prep_files = [path for path in INDEX.parent.rglob("*") if path.is_file()]
  assert {path.suffix.lower() for path in prep_files} <= {".json", ".md"}
  assert {byte for byte in README.read_bytes()
          if byte < 32 and byte not in {9, 10, 13}} == set()
