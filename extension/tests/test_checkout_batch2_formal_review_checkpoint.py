from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path, PurePosixPath

import pytest

from extension.tools import current_policy_validation
from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.materialize_observed_evidence import materialize_observed_evidence
from extension.tools.transformed_references import tree_sha256


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
INDEX_PATH = PACKAGE / "review-evidence/checkout-batch2-18-formal-review/checkpoint-index.json"
README_PATH = INDEX_PATH.with_name("README.md")
MANUAL_ROOT = PACKAGE / "review-evidence/checkout-batch2-manual-contracts"
MANUAL_INDEX_PATH = MANUAL_ROOT / "manual-contract-index.json"
A_CASES = [
  "co-sem-013", "co-sem-018", "co-sem-054", "co-sem-061", "co-sem-062",
  "co-sem-063", "co-sem-069", "co-sem-071", "co-sem-073", "co-sem-118",
  "co-sem-119", "co-sem-015", "co-sem-019", "co-sem-068", "co-sem-070",
  "co-sem-072", "co-sem-137", "co-sem-138",
]
MANUAL_CASES = ["co-sem-067", "co-sem-090", "co-sem-127", "co-sem-130"]
MAPPING_CASES = ["co-sem-012", "co-sem-014", "co-sem-107", "co-sem-108", "co-sem-109"]
PEER_TARGETS = {
  "co-sem-067": "product-category-tab-desk-accessories",
  "co-sem-090": "nav-cart",
  "co-sem-127": "checkout-progress-cart",
  "co-sem-130": "products-language-es",
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> tuple[int, int, str]:
  files = [path for path in root.rglob("*") if path.is_file()]
  return len(files), sum(path.stat().st_size for path in files), tree_sha256(root)


def _index() -> dict:
  return _json(INDEX_PATH)


def _manual_index() -> dict:
  return _json(MANUAL_INDEX_PATH)


def test_track_a_exact_membership_packages_and_boundaries() -> None:
  index = _index()
  assert index["schema_version"] == "checkout-batch2-18-inactive-checkpoint-index-v1"
  assert index["status"] == "implementation-pending-independent-review"
  assert index["case_ids"] == A_CASES
  assert len(set(index["case_ids"])) == index["case_count"] == 18
  assert set(index["cases"]) == set(A_CASES)
  assert index["assessment_counts"] == {
    "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS": 18,
    "NEEDS_ADDITIONAL_EVIDENCE": 0,
    "REJECT": 0,
    "BLOCKED": 0,
  }
  packages = index["external_packages"]
  assert packages["original_acquisition"]["package_manifest_sha256"] == (
    "1bf1e11d6f009a82d6990a4355b94ef991af4f331972d012f08dab0d92e23046")
  assert packages["state_correction"]["package_manifest_sha256"] == (
    "06fe6b1f52be216fb6ff9d4ec8e2caad40a9f46f33837e0fafca6890684db725")
  assert packages["targeted_clean"]["package_manifest_sha256"] == (
    "f85ad378a4565ea974a8d79344b335f27d6e7cfcfdc9ac080445704a1286c879")
  assert index["control_totals"] == {"not_configured": 18, "configured": 0}
  assert index["excluded_manual_cases"] == MANUAL_CASES
  assert index["excluded_mapping_cases"] == MAPPING_CASES
  assert index["boundaries"] == {
    "formal_approvals_created": False,
    "active_policy_modified": False,
    "llm_judgment_performed": False,
    "source_or_validator_modified": False,
  }
  assert index["readme_sha256"] == _sha(README_PATH)


@pytest.mark.parametrize("case_id", A_CASES)
def test_track_a_contract_proposal_and_mutation_state_binding(case_id: str) -> None:
  item = _index()["cases"][case_id]
  pending = ROOT / item["contract"]["pending_path"]
  reviewed = ROOT / item["contract"]["reviewed_path"]
  assert pending.read_bytes() == reviewed.read_bytes()
  assert _sha(pending) == _sha(reviewed) == item["contract"]["sha256"]
  contract = _json(reviewed)
  assert contract["draft_review"]["status"] == "review-pending"
  selected = contract["states"][0]
  assert selected["clean_state"] == item["selected_clean_state"]
  assert selected["seeded_state"] == item["selected_seeded_state"]
  for key in ("proposal", "cohort", "manifest", "mapping"):
    assert _sha(ROOT / item[key]["path"]) == item[key]["sha256"]
  proposal = _json(ROOT / item["proposal"]["path"])
  assert proposal["record_status"] == "pending-formal-decision"
  assert proposal["affirmative_formal_review_decision_recorded"] is False
  assert proposal["active_policy_acceptance_performed"] is False
  assert proposal["technical_evidence_review"]["decision_recommendation"] == (
    "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS")
  assert proposal["evidence_results"]["retained_candidate_id"] == item["candidate_id"]
  assert proposal["evidence_results"]["clean_recovery"] == "0/1"
  assert proposal["evidence_results"]["seeded_recovery"] == "1/1"
  assert proposal["evidence_results"]["target_state_binding"] == "PASS"
  assert proposal["evidence_results"]["package_level_control_status"] == "NOT_CONFIGURED"
  assert proposal["evidence_results"]["clean_first_provenance_claimed"] is False
  assert proposal["evidence_results"]["llm_judgment_performed"] is False
  assert proposal["formal_contract_review"] == {
    "decision": None,
    "reviewer_identity": None,
    "signature": None,
    "review_completed_on": None,
  }


@pytest.mark.parametrize("case_id", A_CASES)
def test_track_a_retained_evidence_matches_digest_index(case_id: str) -> None:
  item = _index()["cases"][case_id]
  mapping = _json(ROOT / item["mapping"]["path"])
  assert mapping["status"] == "inactive"
  assert mapping["accepted_current_policy_membership"] == 179
  for run in mapping["runs"]:
    role = run["role"]
    assert run["profile"] == (
      "checkout-clean-v1" if role == "clean" else f"checkout-{case_id}")
    assert run["canonical_state"] is not None
    assert run["focused_state"] is not None
    expected = item["retained_runs"][role]
    root = ROOT / run["source_path"]
    assert _inventory(root) == (
      expected["file_count"], expected["size_bytes"], expected["tree_sha256"])
    observed = {
      path.relative_to(root).as_posix(): _sha(path)
      for path in root.rglob("*") if path.is_file()
    }
    assert observed == {entry["path"]: entry["sha256"] for entry in expected["files"]}
    assert set(path.parts[0] for path in map(PurePosixPath, observed)) <= {
      "graph.json", "run_metadata.json", "transitions.json", "states"
    }


@pytest.mark.parametrize("case_id", A_CASES)
def test_track_a_materializes_and_validates(case_id: str, tmp_path: Path) -> None:
  item = _index()["cases"][case_id]
  artifact_root = tmp_path / case_id
  artifact_root.mkdir()
  report = materialize_observed_evidence(ROOT / item["mapping"]["path"], artifact_root)
  assert {run["action"] for run in report["runs"]} == {"materialize"}
  manifest = _json(ROOT / item["manifest"]["path"])["cases"][0]
  result = validate_case(
    artifact_root / manifest["clean_run"],
    artifact_root / manifest["seeded_run"],
    contract_from_dict(_json(ROOT / item["contract"]["reviewed_path"])),
  )
  assert result["overall_status"] == Status.PASS.value, result
  assert result["unexpected_differences"] == []
  assert result["missing_evidence"] == []
  for role in ("clean", "seeded"):
    state_id = item[f"selected_{role}_state"]
    metadata = _json(
      artifact_root / manifest[f"{role}_run"] / "states" / state_id / "metadata.json")
    contract_state = _json(ROOT / item["contract"]["reviewed_path"])["states"][0]
    assert metadata["route"] == contract_state["expected_route"]
    canonical_states = []
    if "benchmark_state_id" in metadata:
      canonical_states.append(metadata["benchmark_state_id"])
    if "focused_acquisition" in metadata:
      canonical_states.append(metadata["focused_acquisition"]["benchmark_state_id"])
    assert set(canonical_states) == {contract_state["expected_canonical_state"]}


def test_track_b_manual_membership_and_boundaries() -> None:
  index = _manual_index()
  assert index["schema_version"] == "checkout-batch2-four-manual-contracts-v1"
  assert index["status"] == "provisional-manual-contracts"
  assert index["case_ids"] == MANUAL_CASES
  assert len(set(index["case_ids"])) == index["case_count"] == 4
  assert set(index["cases"]) == set(MANUAL_CASES)
  assert index["readme_sha256"] == _sha(MANUAL_ROOT / "README.md")
  assert index["boundaries"] == {
    "formal_approvals_created": False,
    "active_policy_modified": False,
    "production_validator_modified": False,
    "llm_judgment_performed": False,
  }


@pytest.mark.parametrize("case_id", MANUAL_CASES)
def test_track_b_manual_primary_peer_contract_and_negative_probes(case_id: str) -> None:
  item = _manual_index()["cases"][case_id]
  contract_path = ROOT / item["contract"]["path"]
  assert _sha(contract_path) == item["contract"]["sha256"]
  value = _json(contract_path)
  assert value["draft_review"]["status"] == "review-pending"
  assert value["draft_review"]["preparation_method"] == "coordinated-manual-contract-v1"
  assert value["draft_review"]["formal_approval_created"] is False
  assert item["candidate"]["primary_cardinality"] == 1
  assert len(value["mutation_targets"]) == len(set(value["mutation_targets"])) == 2
  assert len(value["states"]) == 1
  assert len(value["states"][0]["dom_differences"]) == 2

  clean = MANUAL_ROOT / "observed-runs-v1" / case_id / "clean"
  seeded = MANUAL_ROOT / "observed-runs-v1" / case_id / "seeded"
  for role, run in (("clean", clean), ("seeded", seeded)):
    expected = item["retained_runs"][role]
    assert _inventory(run) == (
      expected["file_count"], expected["size_bytes"], expected["tree_sha256"])
  positive = validate_case(clean, seeded, contract_from_dict(value))
  assert positive["overall_status"] == Status.PASS.value, positive

  peer_path = f"testid:{PEER_TARGETS[case_id]}"
  peer_differences = [
    difference for difference in value["states"][0]["dom_differences"]
    if difference["path"] == peer_path
  ]
  assert len(peer_differences) == 1
  missing = copy.deepcopy(value)
  missing["states"][0]["dom_differences"] = [
    difference for difference in missing["states"][0]["dom_differences"]
    if difference["path"] != peer_path
  ]
  wrong = copy.deepcopy(value)
  next(
    difference for difference in wrong["states"][0]["dom_differences"]
    if difference["path"] == peer_path
  )["seeded"] = "__incorrect_peer_state__"
  assert validate_case(clean, seeded, contract_from_dict(missing))["overall_status"] == (
    Status.FAIL.value)
  assert validate_case(clean, seeded, contract_from_dict(wrong))["overall_status"] == (
    Status.FAIL.value)
  assert item["missing_peer_probe"] == item["wrong_peer_probe"] == "FAIL"


def test_all_27_cases_are_partitioned_once_and_remain_inactive() -> None:
  combined = A_CASES + MANUAL_CASES + MAPPING_CASES
  assert len(combined) == len(set(combined)) == 27
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  active = {
    item["case_id"] for item in current_policy_validation.build_combined_manifest(plan)["cases"]
  }
  assert len(active) == 179
  assert not set(combined) & active
  assert status["implemented_case_count"] == 179
  assert status["status_counts"] == {
    "PASS": 177, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0,
  }
  for case_id in A_CASES + MANUAL_CASES:
    assert not (PACKAGE / f"checkout-{case_id}-review.json").exists()


def test_documentation_is_truthful_and_has_no_control_bytes() -> None:
  track_a = README_PATH.read_text(encoding="utf-8")
  manual = (MANUAL_ROOT / "README.md").read_text(encoding="utf-8")
  assert "18 independently assessed Checkout contracts" in track_a
  assert "pending-formal-decision" in track_a
  assert "mutation-bearing state" in track_a
  assert "NOT_CONFIGURED" in track_a
  assert "no clean-first acquisition claim" in track_a
  assert "not LLM confirmation" in track_a
  assert "one scorer-matched primary candidate" in manual
  assert "peer is not a second primary candidate" in manual
  for path in (README_PATH, MANUAL_ROOT / "README.md"):
    assert {byte for byte in path.read_bytes() if byte < 32 and byte not in {9, 10, 13}} == set()
