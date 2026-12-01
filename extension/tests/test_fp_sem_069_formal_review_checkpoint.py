from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath

import pytest

from extension.tools import current_policy_validation
from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.materialize_observed_evidence import (
  ObservedEvidenceError,
  materialize_observed_evidence,
)
from extension.tools.transformed_references import tree_sha256


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
PROPOSAL = (
  PACKAGE / "review-evidence" / "fp-sem-069" / "review-inputs"
  / "fp-sem-069-formal-review-proposal.json"
)
REVIEW = PACKAGE / "finance-fp-sem-069-review.json"
MAPPING = PACKAGE / "fp-sem-069-observed-runs-v1.json"
ACTIVATION_RESULTS = PACKAGE / "fp-sem-069-artifact-policy-activation-results.json"
MANIFEST = PACKAGE / "finance-fp-sem-069-reviewed-proposal-manifest.json"
COHORT = PACKAGE / "cohorts" / "finance-fp-sem-069-reviewed-proposal.json"
PENDING_CONTRACT = PACKAGE / "contracts" / "finance-review-pending" / "fp-sem-069.json"
PROPOSED_CONTRACT = (
  PACKAGE / "contracts" / "finance-fp-sem-069-reviewed" / "fp-sem-069.json"
)
CONTRACT_SHA256 = "8309856d1804df452e8a4b72551a0d83b21ae8591c594ecd00b645a473234c06"
PROPOSAL_SHA256 = "87bcc997f08234327b3a20f3b50c1dc9790b971973586932ae443fd5259dd148"
ACTIVATION_RESULTS_SHA256 = (
  "6773e8c0ab6ccf62501b42707104c5d778bc0cab8a4fcac03990bba9e4ddf32f")
BASELINE_COMPARISON_SHA256 = (
  "21d412a49b06e0bd5a98bd7c5244e33d0107e7c35a56f5ac259fb61616883518")
ACTIVATION_COMMIT = "d7f6ed4a3fb6774d03ea87c48bcb44b15dc89069"
ACTIVATION_TREE = "9f7c241b5149382a6697d49fa4dbd488b37ff5f2"
EXPECTED_RUNS = {
  "clean": (
    8, 402101, "c67c85e4e8c8cbc3328110ca1c90fff77a6395279c3f42a3d40cbe8606b10b26"),
  "seeded": (
    8, 402124, "111cf570af7916ea7b60d28e4770aed17843d62b78e239e477d3fcd6fd5822db"),
}
EXPECTED_LIMITATIONS = [
  "Original transient counterfactual input bytes were not retained.",
  (
    "Reconstructed counterfactual inputs are deterministic equivalents, not "
    "authenticated historical copies."
  ),
  "The original mixed-shell transcript is not directly replayable.",
  "A replacement PowerShell replay procedure was independently verified.",
  "Process-local execution-policy bypass was necessary on the review host.",
  "Browser-context UUIDs were not retained.",
  (
    "Empty transitions are acceptable only under this state-local contract, "
    "whose transition is null and whose graph context is not required."
  ),
  "Windows long-temporary-path portability remains a limitation.",
]


def _read_json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _canonical_text_sha256(path: Path) -> str:
  return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def _inventory(root: Path) -> tuple[int, int, str]:
  files = [path for path in root.rglob("*") if path.is_file()]
  return len(files), sum(path.stat().st_size for path in files), tree_sha256(root)


def _tree_bytes(root: Path) -> dict[str, bytes]:
  return {
    path.relative_to(root).as_posix(): path.read_bytes()
    for path in root.rglob("*") if path.is_file()
  }


def test_formal_review_decision_is_authoritative_and_digest_bound() -> None:
  proposal = _read_json(PROPOSAL)
  review = _read_json(REVIEW)

  assert _sha256(PROPOSAL) == PROPOSAL_SHA256
  assert proposal["schema_version"] == "artifact-contract-review-proposal-v1"
  assert proposal["target_review_schema"] == "artifact-contract-review-v1"
  assert proposal["record_status"] == "pending-formal-decision"
  assert proposal["active_policy_acceptance_performed"] is False
  assert proposal["technical_evidence_review"]["verdict"] == (
    "PASS_WITH_DOCUMENTED_LIMITATIONS")
  assert proposal["technical_evidence_review"][
    "does_not_constitute_formal_contract_approval"] is True
  assert proposal["repository"] == {
    "branch": "main",
    "commit": "6aa63228805f925e998cc335f33858dbe756d381",
    "tree": "d425a4bdb252d539afbc8546b72b142bd9b98391",
  }
  assert proposal["frozen_application_source"] == {
    "root": "extension/apps/finance-portal",
    "file_count": 23,
    "sha256": "118051b323e2959aa42f0e5cc1b1f0aa54be74534f2e728b617801f6d2c2fbb2",
  }
  assert proposal["original_evidence_package"]["package_tree_sha256"] == (
    "32e2f2f90ff2bacb6d57723011c5ce07f83aa8db31a8afb701c7d3df1ed0ed8f")
  assert proposal["provenance_supplement"]["package_tree_sha256"] == (
    "e0bc2d8fa833b0450ec7cb4197df627ac9a20361d4032486c8880feb3909a106")
  assert proposal["observed_runs"]["clean"]["packaged_raw_tree_sha256"] == (
    EXPECTED_RUNS["clean"][2])
  assert proposal["observed_runs"]["seeded"]["packaged_raw_tree_sha256"] == (
    EXPECTED_RUNS["seeded"][2])
  assert proposal["policy_boundary"]["accepted_unique_cases"] == 121
  assert proposal["policy_boundary"]["fp_sem_069_included"] is False

  assert review["schema_version"] == "artifact-contract-review-v1"
  assert review["cohort"] == "finance-fp-sem-069-reviewed"
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert review["contract_count"] == 1
  assert review["contract_directory"] == "contracts/finance-fp-sem-069-reviewed"
  assert review["manifest"] == MANIFEST.name
  assert review["expected_cohort"] == (
    "cohorts/finance-fp-sem-069-reviewed-proposal.json")
  assert review["clean_first_provenance"] == (
    "review-evidence/fp-sem-069/review-inputs/"
    "fp-sem-069-formal-review-proposal.json"
  )
  assert review["review_completed_on"] == "2026-11-26"
  assert review["completion_marker"] == (
    "ACCESSGRAPH_EXTENSION_FP_SEM_069_FORMAL_REVIEW_READY")
  assert review["reviewed_contracts"] == [{
    "case_id": "fp-sem-069",
    "sha256": CONTRACT_SHA256,
  }]
  assert all(limitation in review["findings"] for limitation in EXPECTED_LIMITATIONS)
  assert any(
    "no clean-first acquisition provenance is claimed" in finding
    for finding in review["findings"]
  )
  bindings = " ".join(review["findings"])
  for identity in (
    PROPOSAL_SHA256,
    "6aa63228805f925e998cc335f33858dbe756d381",
    "9c79e6cb9923d2bcd3f3a5c69cf65b93e7af296e",
    "118051b323e2959aa42f0e5cc1b1f0aa54be74534f2e728b617801f6d2c2fbb2",
    "32e2f2f90ff2bacb6d57723011c5ce07f83aa8db31a8afb701c7d3df1ed0ed8f",
    "e0bc2d8fa833b0450ec7cb4197df627ac9a20361d4032486c8880feb3909a106",
    EXPECTED_RUNS["clean"][2],
    EXPECTED_RUNS["seeded"][2],
  ):
    assert identity in bindings


def test_proposed_contract_is_byte_identical_and_still_review_pending() -> None:
  assert PENDING_CONTRACT.read_bytes() == PROPOSED_CONTRACT.read_bytes()
  assert _sha256(PENDING_CONTRACT) == CONTRACT_SHA256
  assert _sha256(PROPOSED_CONTRACT) == CONTRACT_SHA256

  contract = _read_json(PROPOSED_CONTRACT)
  assert contract["case_id"] == "fp-sem-069"
  assert contract["application"] == "finance-portal"
  assert contract["profile"] == "finance-portal-fp-sem-069"
  assert contract["states"][0]["label"] == "accounts-yearly-view"
  assert contract["states"][0]["expected_route"] == "/accounts"
  assert contract["states"][0]["expected_canonical_state"] == "FP-S001"
  assert contract["transition"] is None
  assert contract["draft_review"]["status"] == "review-pending"
  assert contract["draft_review"]["seeded_artifact_consulted"] is True
  assert contract["draft_review"][
    "expected_changes_derived_before_seeded_comparison"] is False


def test_inactive_manifest_and_cohort_bind_exact_case_and_runs() -> None:
  manifest = _read_json(MANIFEST)
  cohort = _read_json(COHORT)
  mapping = _read_json(MAPPING)
  item = manifest["cases"][0]

  assert cohort["case_ids"] == ["fp-sem-069"]
  assert len(manifest["cases"]) == 1
  assert item == {
    "case_id": "fp-sem-069",
    "contract": "contracts/finance-fp-sem-069-reviewed/fp-sem-069.json",
    "clean_run": "versioned-observed-runs/fp-sem-069-v1/fp-sem-069/clean",
    "seeded_run": "versioned-observed-runs/fp-sem-069-v1/fp-sem-069/seeded",
  }
  assert mapping["status"] == "inactive"
  assert mapping["accepted_current_policy_membership"] == 121
  assert {(run["case_id"], run["role"]) for run in mapping["runs"]} == {
    ("fp-sem-069", "clean"), ("fp-sem-069", "seeded")}


def test_observed_run_sources_match_exact_packaged_raw_trees() -> None:
  mapping = _read_json(MAPPING)

  for run in mapping["runs"]:
    role = run["role"]
    source = ROOT / run["source_path"]
    assert _inventory(source) == EXPECTED_RUNS[role]
    assert (run["file_count"], run["size_bytes"], run["tree_sha256"]) == (
      EXPECTED_RUNS[role])
    assert run["profile"] == (
      "finance-portal-clean" if role == "clean"
      else "finance-portal-fp-sem-069")
    assert run["route"] == "/accounts"
    assert run["canonical_state"] == "FP-S001"
    assert run["focused_state"] == "accounts-yearly-view"
    assert run["transition"] is None


def test_materialization_is_exact_idempotent_and_refuses_modified_output(
  tmp_path: Path,
) -> None:
  artifact_root = tmp_path / "artifacts"
  artifact_root.mkdir()
  first = materialize_observed_evidence(MAPPING, artifact_root)
  second = materialize_observed_evidence(MAPPING, artifact_root)

  assert first["status"] == "PASS"
  assert {item["action"] for item in first["runs"]} == {"materialize"}
  assert {item["action"] for item in second["runs"]} == {"verified-existing"}
  for run in _read_json(MAPPING)["runs"]:
    source = ROOT / run["source_path"]
    destination = artifact_root / run["runtime_path"]
    assert _inventory(destination) == EXPECTED_RUNS[run["role"]]
    assert _tree_bytes(destination) == _tree_bytes(source)

  seeded_dom = (
    artifact_root / "versioned-observed-runs" / "fp-sem-069-v1"
    / "fp-sem-069" / "seeded" / "states" / "state_0000" / "dom.html")
  seeded_dom.write_bytes(seeded_dom.read_bytes() + b"modified")
  with pytest.raises(ObservedEvidenceError, match="identity mismatch"):
    materialize_observed_evidence(MAPPING, artifact_root)


def test_mapping_paths_are_relative_unique_and_non_overlapping() -> None:
  runs = _read_json(MAPPING)["runs"]
  destinations = [PurePosixPath(run["runtime_path"]) for run in runs]

  assert len(destinations) == len(set(destinations))
  for path in destinations:
    assert not path.is_absolute()
    assert ".." not in path.parts
  for index, left in enumerate(destinations):
    for right in destinations[index + 1:]:
      assert left not in right.parents
      assert right not in left.parents


def test_materialized_runs_pass_the_proposed_contract(tmp_path: Path) -> None:
  artifact_root = tmp_path / "artifacts"
  artifact_root.mkdir()
  materialize_observed_evidence(MAPPING, artifact_root)
  manifest_item = _read_json(MANIFEST)["cases"][0]
  contract = contract_from_dict(_read_json(PROPOSED_CONTRACT))

  result = validate_case(
    artifact_root / manifest_item["clean_run"],
    artifact_root / manifest_item["seeded_run"],
    contract,
  )
  assert result["overall_status"] == Status.PASS.value, result
  assert result["unexpected_differences"] == []
  assert result["missing_evidence"] == []


def test_current_policy_selects_reviewed_case_without_rewriting_historical_mapping() -> None:
  plan = _read_json(PACKAGE / "current-policy-validation-plan.json")
  status = _read_json(PACKAGE / "implemented-current-policy-status.json")
  historical_mapping = _read_json(PACKAGE / "versioned-observed-runs-v2.json")
  combined = current_policy_validation.build_combined_manifest(plan)
  accepted = [item["case_id"] for item in combined["cases"]]

  assert MANIFEST.name in plan["active_manifests"]
  assert len(accepted) == 233
  assert len(set(accepted)) == 233
  assert "fp-sem-069" in accepted
  assert {
    "cp-sem-010",
    "cp-sem-077",
    "fp-sem-036",
    "fp-sem-039",
  }.issubset(accepted)
  assert {"fp-sem-024", "fp-sem-033", "fp-sem-065"}.issubset(accepted)
  assert status["implemented_case_count"] == 233
  assert status["status_counts"] == {
    "PASS": 231,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 2,
    "UNCONTRACTED": 0,
  }
  assert status["status_count_basis"] == (
    "post-activation-checkout-batch3-27-233-case-validation")
  assert status["fp_sem_069_activation"] == {
    "review_status": "active-validation-complete-with-documented-limitations",
    "case_id": "fp-sem-069",
    "formal_review": "finance-fp-sem-069-review.json",
    "activation_results": "fp-sem-069-artifact-policy-activation-results.json",
    "activation_commit": ACTIVATION_COMMIT,
    "activation_tree": ACTIVATION_TREE,
    "post_activation_validation_status": "complete-with-documented-limitations",
    "actual_case_status": "PASS",
  }
  assert historical_mapping["accepted_current_policy_membership"] == 121
  assert len(historical_mapping["runs"]) == 6
  assert all(run["case_id"] != "fp-sem-069" for run in historical_mapping["runs"])


def test_post_activation_result_binds_actual_run_and_preserves_boundaries() -> None:
  assert _canonical_text_sha256(ACTIVATION_RESULTS) == ACTIVATION_RESULTS_SHA256
  result = _read_json(ACTIVATION_RESULTS)

  assert result["schema_version"] == "artifact-policy-case-activation-results-v1"
  assert result["review_status"] == "implementation-pending-independent-review"
  assert result["activation"] == {
    "status": "active-and-post-activation-validated",
    "commit": ACTIVATION_COMMIT,
    "tree": ACTIVATION_TREE,
    "parent_commit": "748c485b8d3efb6f643376624acad1dbef8c4cc1",
    "patch_sha256": (
      "2749b4e5a124d9228bfe024c6d6f85458c8c755ad57a055f415bbdd04e82b72e"),
    "accepted_current_policy_membership": 122,
  }
  assert result["formal_approval"]["sha256"] == _sha256(REVIEW)
  assert result["formal_approval"]["reviewed_contract"]["sha256"] == (
    _sha256(PROPOSED_CONTRACT))
  assert result["case_evidence"]["manifest"]["sha256"] == _sha256(MANIFEST)
  assert result["case_evidence"]["observed_mapping"]["sha256"] == _sha256(MAPPING)
  assert result["case_evidence"]["observed_mapping"]["status"] == "inactive"
  assert {
    run["role"]: (run["file_count"], run["size_bytes"], run["tree_sha256"])
    for run in result["case_evidence"]["runs"]
  } == EXPECTED_RUNS

  policy = result["active_policy_binding"]
  assert policy["current_policy_plan"]["sha256"] == (
    "dfd23c3ec6614fec9220dcfbe888122ccca1ca8f6d6ab3c4d1959a99977742f3")
  assert policy["graph_validation_requirements"]["sha256"] == (
    "b71d401b99bce986b40c88b7667aafa29943deb8889e53cefabeb75bdfac4183")
  assert policy["active_manifests"] == [
    "approved-manifest.json",
    "pilot-manifest-v2.json",
    "batch-a-manifest.json",
    "batch-b-manifest.json",
    "batch-c-group-1-manifest.json",
    "batch-c-group-2-manifest.json",
    "batch-c-group-3-manifest.json",
    "batch-c-group-4-manifest-v2.json",
    "batch-c-group-5-manifest-v2.json",
    "finance-fp-sem-069-reviewed-proposal-manifest.json",
  ]

  package = result["post_activation_validation"]["package"]
  assert package["total_file_count"] == 887
  assert package["package_digest_sha256"] == (
    "cb7ff017f7c3b7d94a5174ca7a411909a702a64d49dcd07dd41d861a2e58614b")
  assert package["package_tree_sha256"] == (
    "959252c99e7c69634b515e179898889654df70865a99e7cf8273a226532542b5")
  assert package["files"]["payload_manifest"]["sha256"] == (
    "cc69d8ba9140c0dc1915e2b0961391d4c30ce79a361465db4277d1615582d914")
  assert package["files"]["results"]["sha256"] == (
    "272f00016618947b764ee830d754f8515c2e0d589777951b691538bded83fc9c")
  assert package["files"]["baseline_comparison"] == {
    "path": "comparisons/baseline-121-comparison.json",
    "sha256": BASELINE_COMPARISON_SHA256,
  }

  cohort = result["post_activation_validation"]["cohort_result"]
  assert cohort["case_count"] == cohort["unique_case_count"] == 122
  assert cohort["report_count"] == 122
  assert cohort["status_counts"] == {
    "PASS": 120,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 2,
    "NOT_APPLICABLE": 0,
  }
  assert cohort["insufficient_evidence_cases"] == ["fp-sem-029", "fp-sem-063"]
  assert cohort["missing_reports"] == cohort["unexpected_reports"] == []
  assert cohort["duplicate_case_ids"] == cohort["silent_skips"] == []
  assert cohort["baseline_121_statuses_unchanged"] is True
  assert cohort["only_added_case"] == "fp-sem-069"
  assert cohort["prospective_status_map_identical"] is True

  activated = result["activated_case"]
  assert activated["status"] == "PASS"
  assert activated["report"]["sha256"] == (
    "cf874396604dd3e5876200003ec9aaf7a288e2aee86d1586f84e7607095bc074")
  assert activated["exact_result_fields"]["overall_status"] == "PASS"
  assert activated["exact_result_fields"]["unexpected_differences"] == []
  assert activated["exact_result_fields"]["missing_evidence"] == []

  assert policy["active_reference_id_count"] == 46
  assert policy["unique_reference_id_count"] == 46
  assert policy["duplicate_reference_ids"] == []
  assert result["boundaries"] == {
    "modifies_active_policy": False,
    "modifies_graph_requirements": False,
    "modifies_accepted_policy_membership": False,
    "accepted_current_policy_membership": 122,
    "accepts_other_pending_course_finance_cases": False,
    "rewrites_historical_evidence": False,
    "modifies_reference_identities": False,
    "claims_all_historical_artifacts_validated": False,
    "claims_all_implemented_benchmark_cases_validated": False,
    "claims_122_pass_results": False,
    "claims_llm_confirmation": False,
    "claims_independent_review_of_this_record": False,
  }
