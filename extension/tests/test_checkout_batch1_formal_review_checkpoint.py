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
  assert _sha(README_PATH) == index["readme_sha256"]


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
  assert len(accepted) == len(set(accepted)) == 179
  assert not set(EXPECTED_CASES) & set(accepted)
  assert not set(MANUAL_CASES) & set(accepted)
  assert status["implemented_case_count"] == 179
  assert status["status_counts"] == {
    "PASS": 177, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0,
  }
  for case_id in EXPECTED_CASES:
    assert not (PACKAGE / f"checkout-{case_id}-review.json").exists()
    assert f"checkout-{case_id}-reviewed-proposal-manifest.json" not in plan["active_manifests"]


def test_readme_is_accurate_and_has_no_control_bytes() -> None:
  content = README_PATH.read_text(encoding="utf-8")
  assert "29 independently assessed Checkout contracts" in content
  assert "pending-formal-decision" in content
  assert "NOT_CONFIGURED" in content
  assert "no clean-first provenance claim" in content
  assert "not LLM semantic confirmation" in content
  assert "active artifact policy remains 179 cases" in content
  assert {byte for byte in README_PATH.read_bytes() if byte < 32 and byte not in {9, 10, 13}} == set()
