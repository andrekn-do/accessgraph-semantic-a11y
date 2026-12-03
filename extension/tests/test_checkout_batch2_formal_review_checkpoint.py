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
RESULTS_RECORD = PACKAGE / "checkout-batch2-27-artifact-policy-activation-results.json"
RESULTS_RECORD_SHA = (
  "23d096da6d369331977245f7bc58af26285033c71e3e5b17ccccc3768692a38c")
ACTIVE_PLAN_SHA = (
  "0d7784a602990f6983e37e4f43aa108348eac3d811e9f1e0143eac00ae6b3228")
ACTIVE_GRAPH_REQUIREMENTS_SHA = (
  "8120743a95a9910ac22d4def974e3c7fd1df538d2c775dfeb29deadb5b12584e")
STATUS_SHA = "1a88d7d9e17349b019b4321421f447e729075b6aaac4981c56ba021d8e34dfe2"
CURRENT_PLAN_SHA = "a338e400010ef7836f058a5e7dfceb9c1d5a5f88d6611bd8a01ede5cd0a9d6cf"
CURRENT_STATUS_SHA = "b9ae176e795f17791cd5dd832cfc7f5d7a37fd98aef145f5d92002bbd2ed4ac5"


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


def test_all_27_cases_are_partitioned_once_and_selected() -> None:
  combined = A_CASES + MANUAL_CASES + MAPPING_CASES
  assert len(combined) == len(set(combined)) == 27
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  active = {
    item["case_id"] for item in current_policy_validation.build_combined_manifest(plan)["cases"]
  }
  assert len(active) == 253
  assert set(combined).issubset(active)
  assert status["implemented_case_count"] == 253
  assert status["status_counts"] == {
    "PASS": 251, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0,
  }
  for case_id in combined:
    assert (PACKAGE / f"checkout-{case_id}-review.json").is_file()


def test_post_activation_result_binds_complete_committed_run() -> None:
  record = _json(RESULTS_RECORD)
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  selected = {
    item["case_id"]
    for item in current_policy_validation.build_combined_manifest(plan)["cases"]
  }
  validation = record["post_activation_validation"]
  cohort = validation["cohort_result"]
  outcomes = validation["all_case_outcomes"]

  assert _sha(RESULTS_RECORD) == RESULTS_RECORD_SHA
  assert _sha(PACKAGE / "current-policy-validation-plan.json") == CURRENT_PLAN_SHA
  assert _sha(PACKAGE / "implemented-current-policy-status.json") == CURRENT_STATUS_SHA
  assert record["review_status"] == "implementation-pending-independent-review"
  assert record["activation"] == {
    "status": "active-and-post-activation-validated",
    "commit": "c3c0199e91c27ad4efe012e55f26c6e95b8801db",
    "tree": "b90b40a7f8f8085b645e4581fd8a745dd773a191",
    "parent_commit": "b3de23f7ba5c0a0f197193671ac80d4664541376",
    "patch_sha256": (
      "faaa10bd946914c1f8759d7694b2e3cecaf42e2c7a197fbc92e41c80a5b62b04"),
    "accepted_current_policy_membership": 206,
    "validated_branch": "feature/checkout-scaled-batch",
    "local_main_at_validation": "658b692329057a7b2b54be76cfcca276a6e3d594",
  }
  policy_binding = record["active_policy_binding"]
  assert policy_binding["current_policy_plan"] == {
    "path": "extension/artifact_validation/current-policy-validation-plan.json",
    "sha256": ACTIVE_PLAN_SHA,
  }
  assert policy_binding["graph_validation_requirements"] == {
    "path": "extension/artifact_validation/graph-validation-requirements.json",
    "sha256": ACTIVE_GRAPH_REQUIREMENTS_SHA,
  }
  assert policy_binding["active_manifests"] == plan["active_manifests"][:94]
  assert len(policy_binding["active_manifests"]) == 94
  historical_plan = dict(plan)
  historical_plan["active_manifests"] = policy_binding["active_manifests"]
  historical_selected = {
    item["case_id"] for item in
    current_policy_validation.build_combined_manifest(historical_plan)["cases"]
  }
  for case_id in A_CASES + MANUAL_CASES + MAPPING_CASES:
    approval = record["formal_approvals"][case_id]
    assert _sha(ROOT / approval["path"]) == approval["sha256"]
    assert approval["verdict"] == "PASS"
    assert approval["source_review_verdict"] == (
      "PASS_WITH_DOCUMENTED_LIMITATIONS")
    assert _sha(ROOT / approval["reviewed_contract"]["path"]) == (
      approval["reviewed_contract"]["sha256"])
    assert _sha(ROOT / approval["formal_review_proposal"]["path"]) == (
      approval["formal_review_proposal"]["sha256"])
    assert _sha(ROOT / approval["observed_run_mapping"]["path"]) == (
      approval["observed_run_mapping"]["sha256"])
    assert approval["provenance"] == {
      "seeded_artifact_consulted": True,
      "clean_first_provenance_claimed": False,
      "llm_judgment_performed": False,
    }
  batch3 = set(_json(
    PACKAGE / "review-evidence/checkout-batch3-27-approval-preparation/"
    "checkpoint-index.json")["case_ids"])
  assert len(batch3) == 27
  assert set(outcomes) == historical_selected
  assert historical_selected <= selected
  assert batch3.issubset(selected)
  assert len(outcomes) == cohort["case_count"] == cohort["report_count"] == 206
  assert cohort["executed_case_count"] == 205
  assert cohort["preclassified_case_count"] == 1
  assert cohort["status_counts"] == {
    "PASS": 204, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "NOT_APPLICABLE": 0,
  }
  assert {case_id for case_id, value in outcomes.items()
          if value == "INSUFFICIENT_EVIDENCE"} == {"fp-sem-029", "fp-sem-063"}
  assert all(outcomes[case_id] == "PASS"
             for case_id in A_CASES + MANUAL_CASES + MAPPING_CASES)
  assert validation["execution"]["exit_code"] == 0
  assert validation["execution"]["production_cli_used"] is True
  assert validation["execution"]["external_validation_helper_used"] is False
  assert validation["production_output"]["results_sha256"] == (
    "b21e116dd8733acadf5f65dc5ed13fabc52edbfcbc1bc73be34d65b877eb0999")
  assert validation["package"] == {
    "path": (
      "D:\\Thesis\\checkpoint-reviews\\accessgraph-checkout-batch2-27-206-"
      "postactivation-c3c0199e-v1"),
    "manifest_sha256": (
      "219b53d1ad52eac1c6534423963abf52d9128e32bffd27d355bcd5ff0db0440e"),
    "package_tree_sha256": (
      "c2c72c4e4fba7597712141def08632da1d28159954890d2262b01044459e977d"),
    "payload_manifest_sha256": (
      "90ae57ec9925ff30150f86cea79667deb5ba4d5e5d456f733055de6218148ffe"),
    "payload_file_count": 950,
  }
  assert status["status_count_basis"] == (
    "post-activation-checkout-batch4-20-253-case-validation")
  assert record["boundaries"]["claims_independent_review_of_this_record"] is False


def test_post_activation_result_preserves_track_and_historical_bindings() -> None:
  record = _json(RESULTS_RECORD)
  track = record["checkout_track_validation"]
  assert track["status"] == "PASS"
  assert track["track_b_cases"] == MANUAL_CASES
  assert track["track_c_cases"] == MAPPING_CASES
  for case_id, item in track["cases"].items():
    assert case_id in set(MANUAL_CASES + MAPPING_CASES)
    assert item["overall_status"] == "PASS"
    assert item["provenance_status"] == "PASS"
    assert item["target_coverage_status"] == "PASS"
    assert item["dom_isolation_status"] == "PASS"
    assert item["ax_isolation_status"] == "PASS"
    assert item["mutation_targets"]
    assert item["unexpected_differences"] == []
    assert item["missing_evidence"] == []

  prior = record["prior_result_bindings"]
  expected = {
    "historical_179_case_record": (
      "extension/artifact_validation/booking-33-artifact-policy-activation-results.json",
      "23276af19f7371f63651f54bf5c72c70f72185bdfdcca1b4ddadaf3a119d3b60"),
    "historical_146_case_record": (
      "extension/artifact_validation/task-manager-17-artifact-policy-activation-results.json",
      "4ccf16f6ee2c17bf9df6cd32292d3e53624cf111f2c992962b607fda712ecaa6"),
    "historical_129_case_record": (
      "extension/artifact_validation/four-case-artifact-policy-activation-results.json",
      "9c3d50a5554a6abdbc6450285ceaf6d75a9828eb1bfdbafe882c63e2e64f6a95"),
    "historical_125_case_record": (
      "extension/artifact_validation/finance-three-case-artifact-policy-activation-results.json",
      "4e9aaa3059654d2b4bd948e592ddfd08f9ba3956d11c0b87b9e493e358e80106"),
    "historical_122_case_record": (
      "extension/artifact_validation/fp-sem-069-artifact-policy-activation-results.json",
      "6773e8c0ab6ccf62501b42707104c5d778bc0cab8a4fcac03990bba9e4ddf32f"),
  }
  for key, (path, digest) in expected.items():
    assert prior[key] == path
    assert prior[f"{key}_sha256"] == digest
    assert prior[f"{key}_unchanged"] is True
    assert _sha(ROOT / path) == digest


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
