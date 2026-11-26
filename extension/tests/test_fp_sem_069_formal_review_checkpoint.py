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
MAPPING = PACKAGE / "fp-sem-069-observed-runs-v1.json"
MANIFEST = PACKAGE / "finance-fp-sem-069-reviewed-proposal-manifest.json"
COHORT = PACKAGE / "cohorts" / "finance-fp-sem-069-reviewed-proposal.json"
PENDING_CONTRACT = PACKAGE / "contracts" / "finance-review-pending" / "fp-sem-069.json"
PROPOSED_CONTRACT = (
  PACKAGE / "contracts" / "finance-fp-sem-069-reviewed" / "fp-sem-069.json"
)
CONTRACT_SHA256 = "8309856d1804df452e8a4b72551a0d83b21ae8591c594ecd00b645a473234c06"
EXPECTED_RUNS = {
  "clean": (
    8, 402101, "c67c85e4e8c8cbc3328110ca1c90fff77a6395279c3f42a3d40cbe8606b10b26"),
  "seeded": (
    8, 402124, "111cf570af7916ea7b60d28e4770aed17843d62b78e239e477d3fcd6fd5822db"),
}


def _read_json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> tuple[int, int, str]:
  files = [path for path in root.rglob("*") if path.is_file()]
  return len(files), sum(path.stat().st_size for path in files), tree_sha256(root)


def _tree_bytes(root: Path) -> dict[str, bytes]:
  return {
    path.relative_to(root).as_posix(): path.read_bytes()
    for path in root.rglob("*") if path.is_file()
  }


def test_formal_review_record_is_pending_and_digest_bound() -> None:
  proposal = _read_json(PROPOSAL)

  assert proposal["schema_version"] == "artifact-contract-review-proposal-v1"
  assert proposal["target_review_schema"] == "artifact-contract-review-v1"
  assert proposal["record_status"] == "pending-formal-decision"
  assert proposal["affirmative_formal_review_decision_recorded"] is False
  assert proposal["active_policy_acceptance_performed"] is False
  assert proposal["formal_contract_review"]["decision"] is None
  assert proposal["technical_evidence_review"]["verdict"] == (
    "PASS_WITH_DOCUMENTED_LIMITATIONS")
  assert proposal["technical_evidence_review"][
    "does_not_constitute_formal_contract_approval"] is True
  assert proposal["repository"] == {
    "branch": "main",
    "commit": "6aa63228805f925e998cc335f33858dbe756d381",
    "tree": "d425a4bdb252d539afbc8546b72b142bd9b98391",
  }
  assert proposal["original_evidence_package"]["package_tree_sha256"] == (
    "32e2f2f90ff2bacb6d57723011c5ce07f83aa8db31a8afb701c7d3df1ed0ed8f")
  assert proposal["provenance_supplement"]["package_tree_sha256"] == (
    "e0bc2d8fa833b0450ec7cb4197df627ac9a20361d4032486c8880feb3909a106")
  assert proposal["policy_boundary"]["accepted_unique_cases"] == 121
  assert proposal["policy_boundary"]["fp_sem_069_included"] is False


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


def test_current_policy_and_historical_mapping_remain_unchanged() -> None:
  plan = _read_json(PACKAGE / "current-policy-validation-plan.json")
  status = _read_json(PACKAGE / "implemented-current-policy-status.json")
  historical_mapping = _read_json(PACKAGE / "versioned-observed-runs-v2.json")
  combined = current_policy_validation.build_combined_manifest(plan)
  accepted = [item["case_id"] for item in combined["cases"]]

  assert MANIFEST.name not in plan["active_manifests"]
  assert len(accepted) == 121
  assert len(set(accepted)) == 121
  assert "fp-sem-069" not in accepted
  assert status["implemented_case_count"] == 121
  assert status["status_counts"] == {
    "PASS": 119,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 2,
    "UNCONTRACTED": 0,
  }
  assert historical_mapping["accepted_current_policy_membership"] == 121
  assert len(historical_mapping["runs"]) == 6
  assert all(run["case_id"] != "fp-sem-069" for run in historical_mapping["runs"])
