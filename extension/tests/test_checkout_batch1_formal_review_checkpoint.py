from __future__ import annotations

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
INDEX_PATH = PACKAGE / "review-evidence/checkout-batch1-29-formal-review/checkpoint-index.json"
README_PATH = INDEX_PATH.with_name("README.md")
EXPECTED_CASES = [
  "co-sem-006", "co-sem-007", "co-sem-008", "co-sem-009", "co-sem-010",
  "co-sem-011", "co-sem-016", "co-sem-017", "co-sem-028", "co-sem-029",
  "co-sem-031", "co-sem-032", "co-sem-035", "co-sem-036", "co-sem-037",
  "co-sem-038", "co-sem-041", "co-sem-042", "co-sem-044", "co-sem-045",
  "co-sem-053", "co-sem-055", "co-sem-056", "co-sem-058", "co-sem-059",
  "co-sem-066", "co-sem-095", "co-sem-113", "co-sem-114",
]
MANUAL_CASES = ["co-sem-097", "co-sem-112", "co-sem-129", "co-sem-139"]
PACKAGE_MANIFEST = "b77066d292dfa902204014d945b007667abf7a05d21f39551dad4ae9b348e80e"
PACKAGE_TREE = "1f9586582227420dd6b7bc8a48747107f93f208cd986d18463d70ba3247a16bf"
HISTORICAL_README_SHA256 = "d40b7937456a22e74ce7011afe5b109fd26545985a6b01e1bc419dd2cdb8efae"
APPROVAL_COMPLETED_ON = "2026-11-30"


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> tuple[int, int, str]:
  files = [path for path in root.rglob("*") if path.is_file()]
  return len(files), sum(path.stat().st_size for path in files), tree_sha256(root)


def _index() -> dict:
  return _json(INDEX_PATH)


def test_checkpoint_membership_package_and_boundaries() -> None:
  index = _index()
  assert index["schema_version"] == "checkout-batch1-29-inactive-checkpoint-index-v1"
  assert index["status"] == "implementation-pending-independent-review"
  assert index["case_ids"] == EXPECTED_CASES
  assert len(set(index["case_ids"])) == index["case_count"] == 29
  assert set(index["cases"]) == set(EXPECTED_CASES)
  assert index["external_package"]["package_manifest_sha256"] == PACKAGE_MANIFEST
  assert index["external_package"]["package_tree_sha256"] == PACKAGE_TREE
  assert index["external_package"]["disposition_counts"] == {
    "READY_FOR_REVIEW": 29, "INSUFFICIENT_EVIDENCE": 4,
    "FAILED": 0, "BLOCKED": 0,
  }
  assert index["assessment_counts"] == {
    "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS": 29,
    "NEEDS_ADDITIONAL_EVIDENCE": 0, "REJECT": 0, "BLOCKED": 0,
  }
  assert index["control_totals"] == {"not_configured": 29, "configured": 0}
  assert set(index["manual_cases"]) == set(MANUAL_CASES)
  assert index["manual_cases"]["co-sem-097"]["coordinated_matched_candidates"] == 2
  assert index["manual_cases"]["co-sem-112"]["coordinated_matched_candidates"] == 2
  assert index["boundaries"] == {
    "formal_approvals_created": False,
    "active_policy_modified": False,
    "llm_judgment_performed": False,
    "source_or_validator_modified": False,
  }
  assert index["readme_sha256"] == HISTORICAL_README_SHA256


@pytest.mark.parametrize("case_id", EXPECTED_CASES)
def test_contract_copy_pending_proposal_and_bindings(case_id: str) -> None:
  item = _index()["cases"][case_id]
  pending = ROOT / item["contract"]["pending_path"]
  reviewed = ROOT / item["contract"]["reviewed_path"]
  assert pending.read_bytes() == reviewed.read_bytes()
  assert _sha(pending) == _sha(reviewed) == item["contract"]["sha256"]
  assert _json(reviewed)["draft_review"]["status"] == "review-pending"
  for key in ("proposal", "cohort", "manifest", "mapping"):
    assert _sha(ROOT / item[key]["path"]) == item[key]["sha256"]
  proposal = _json(ROOT / item["proposal"]["path"])
  mapping = _json(ROOT / item["mapping"]["path"])
  assert proposal["case_id"] == case_id
  assert proposal["record_status"] == "pending-formal-decision"
  assert proposal["affirmative_formal_review_decision_recorded"] is False
  assert proposal["active_policy_acceptance_performed"] is False
  assert proposal["technical_evidence_review"]["decision_recommendation"] == (
    "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS")
  assert proposal["technical_evidence_review"]["does_not_constitute_formal_contract_approval"] is True
  assert proposal["evidence_results"]["retained_candidate_id"] == item["candidate_id"]
  assert proposal["evidence_results"]["clean_recovery"] == "0/1"
  assert proposal["evidence_results"]["seeded_recovery"] == "1/1"
  assert proposal["evidence_results"]["browser_integration"] == "PASSED"
  assert proposal["evidence_results"]["mutation_isolation"] == "PASS"
  assert proposal["evidence_results"]["package_level_control_status"] == "NOT_CONFIGURED"
  assert proposal["evidence_results"]["llm_judgment_performed"] is False
  assert proposal["formal_contract_review"]["decision"] is None
  assert proposal["formal_contract_review"]["reviewer_identity"] is None
  assert proposal["formal_contract_review"]["signature"] is None
  assert mapping["status"] == "inactive"
  assert mapping["accepted_current_policy_membership"] == 179
  assert {(run["case_id"], run["role"]) for run in mapping["runs"]} == {
    (case_id, "clean"), (case_id, "seeded")}


@pytest.mark.parametrize("case_id", EXPECTED_CASES)
def test_retained_evidence_matches_digest_index(case_id: str) -> None:
  item = _index()["cases"][case_id]
  mapping = _json(ROOT / item["mapping"]["path"])
  for run in mapping["runs"]:
    role = run["role"]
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


@pytest.mark.parametrize("case_id", EXPECTED_CASES)
def test_materialization_is_idempotent_and_contract_valid(case_id: str, tmp_path: Path) -> None:
  item = _index()["cases"][case_id]
  mapping_path = ROOT / item["mapping"]["path"]
  artifact_root = tmp_path / case_id
  artifact_root.mkdir()
  first = materialize_observed_evidence(mapping_path, artifact_root)
  second = materialize_observed_evidence(mapping_path, artifact_root)
  assert {run["action"] for run in first["runs"]} == {"materialize"}
  assert {run["action"] for run in second["runs"]} == {"verified-existing"}
  manifest = _json(ROOT / item["manifest"]["path"])["cases"][0]
  result = validate_case(
    artifact_root / manifest["clean_run"],
    artifact_root / manifest["seeded_run"],
    contract_from_dict(_json(ROOT / item["contract"]["reviewed_path"])),
  )
  assert result["overall_status"] == Status.PASS.value, result
  assert result["missing_evidence"] == []
  assert result["unexpected_differences"] == []


def test_checkpoint_is_inactive_and_manual_cases_are_excluded() -> None:
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  accepted = [
    item["case_id"]
    for item in current_policy_validation.build_combined_manifest(plan)["cases"]
  ]
  assert len(accepted) == len(set(accepted)) == 253
  assert not set(EXPECTED_CASES) & set(accepted)
  assert not set(MANUAL_CASES) & set(accepted)
  assert status["implemented_case_count"] == 253
  assert status["status_counts"] == {
    "PASS": 251, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0,
  }
  for case_id in EXPECTED_CASES:
    assert (PACKAGE / f"checkout-{case_id}-review.json").is_file()
    assert f"checkout-{case_id}-reviewed-proposal-manifest.json" not in plan["active_manifests"]
  prospective = set(_json(PACKAGE / (
    "review-evidence/checkout-four-authoritative-approval/"
    "checkpoint-index.json"))["case_ids"])
  assert prospective == set(MANUAL_CASES)
  historical_approvals = {
    path.stem.removeprefix("checkout-").removesuffix("-review")
    for path in PACKAGE.glob("checkout-co-sem-*-review.json")
    if path.stem.removeprefix("checkout-").removesuffix("-review")
    not in prospective
  }
  for case_id in MANUAL_CASES:
    assert case_id not in historical_approvals
    assert (PACKAGE / f"checkout-{case_id}-review.json").is_file()
    assert f"checkout-{case_id}-reviewed-proposal-manifest.json" not in plan["active_manifests"]


def test_readme_is_accurate_and_has_no_control_bytes() -> None:
  content = README_PATH.read_text(encoding="utf-8")
  assert "29 independently assessed Checkout contracts" in content
  assert "pending-formal-decision" in content
  assert "NOT_CONFIGURED" in content
  assert "no clean-first acquisition claim" in content
  assert "not LLM-confirmed judgment" in content
  assert "active artifact policy remains 179 cases" in content
  assert {byte for byte in README_PATH.read_bytes() if byte < 32 and byte not in {9, 10, 13}} == set()


@pytest.mark.parametrize("case_id", EXPECTED_CASES)
def test_authoritative_checkout_reviews_bind_identity_and_limitations(
  case_id: str,
) -> None:
  item = _index()["cases"][case_id]
  proposal = _json(ROOT / item["proposal"]["path"])
  review = _json(PACKAGE / f"checkout-{case_id}-review.json")
  findings = " ".join(review["findings"])
  rationale = proposal["technical_evidence_review"]["case_specific_rationale"]

  assert review["schema_version"] == "artifact-contract-review-v1"
  assert review["cohort"] == f"checkout-{case_id}-reviewed"
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert review["review_completed_on"] == APPROVAL_COMPLETED_ON
  assert review["reviewed_contracts"] == [{
    "case_id": case_id,
    "sha256": item["contract"]["sha256"],
  }]
  assert review["semantic_justification"] == rationale
  assert rationale in findings
  assert all(target in findings for target in proposal["scenario"]["mutation_targets"])
  assert review["clean_first_provenance"] == item["proposal"]["path"].removeprefix(
    "extension/artifact_validation/")
  source = review["source_binding"]
  frozen = proposal["frozen_application_source"]
  assert source["candidate_id"] == item["candidate_id"]
  assert source["application_tree"] == frozen["git_tree"]
  assert source["application_sha256"] == frozen["sha256"]
  assert source["lockfile_sha256"] == frozen["lockfile_sha256"]
  assert source["review_checkpoint_commit"] == (
    "1e715fdf9195034b7c1719f111fd8b4ecd7a742d")
  assert source["review_checkpoint_tree"] == (
    "06a78eb99c4259c76d3599e1fd69cecbdbffc9ab")
  evidence = review["evidence_binding"]
  assert evidence["proposal_sha256"] == item["proposal"]["sha256"]
  assert evidence["mapping_sha256"] == item["mapping"]["sha256"]
  assert evidence["case_dossier_sha256"] == item["external_dossier_sha256"]
  assert evidence["retained_external_evidence_tree_sha256"] == (
    item["external_evidence_tree_sha256"])
  assert evidence["clean_retained_tree_sha256"] == (
    item["retained_runs"]["clean"]["tree_sha256"])
  assert evidence["seeded_retained_tree_sha256"] == (
    item["retained_runs"]["seeded"]["tree_sha256"])
  assert evidence["clean_recovery"] == "0/1"
  assert evidence["seeded_recovery"] == "1/1"
  assert evidence["package_level_control_status"] == "NOT_CONFIGURED"
  assert evidence["configured_controls"] == []
  assert evidence["browser_integration"] == "PASSED"
  assert evidence["mutation_isolation"] == "PASS"
  assert evidence["seeded_artifact_consulted"] is True
  assert evidence["clean_first_provenance_claimed"] is False
  assert evidence["llm_judgment_performed"] is False
  assert review["approval_boundary"] == {
    "active_policy_selected": False,
    "activation_authorized": False,
    "accepted_current_policy_membership": 179,
    "manual_checkout_cases_approved": False,
  }
  assert "reviewer_identity" not in review
  assert "signature" not in review


def test_exact_checkout_approval_inventory_preserves_batch1_membership() -> None:
  expected = {f"checkout-{case_id}-review.json" for case_id in EXPECTED_CASES}
  actual = {path.name for path in PACKAGE.glob("checkout-co-sem-*-review.json")}
  prospective = set(_json(PACKAGE / (
    "review-evidence/checkout-four-authoritative-approval/"
    "checkpoint-index.json"))["case_ids"])
  assert prospective == set(MANUAL_CASES)
  prospective_files = {f"checkout-{case_id}-review.json" for case_id in prospective}
  historical_actual = actual - prospective_files
  assert expected <= historical_actual
  assert len(expected) == 29
  for case_id in MANUAL_CASES:
    filename = f"checkout-{case_id}-review.json"
    assert filename not in historical_actual
    assert filename in actual
