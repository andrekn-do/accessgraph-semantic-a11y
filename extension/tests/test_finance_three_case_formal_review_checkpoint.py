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
CASES = {
  "fp-sem-033": {
    "contract_sha": "3476a8abbbd96458abb397c761c53fd74aaab7da61397bcc7c56c3ff8222d07d",
    "route": "/transactions", "state": "FP-S002", "focused": "transactions",
    "profile": "finance-portal-fp-sem-033", "counterfactuals": 8,
    "clean": (8, 504361, "030c901465657faed7fd3d6ce3e1a578aa5a21000f895647a21646999c314b3d"),
    "seeded": (8, 503956, "6ea1493f16f6254d0ac8b3127e0e9f2fd6fbe72d2732d8568999ffcb1669255e"),
  },
  "fp-sem-065": {
    "contract_sha": "8b4d883ef9534821e7d53b8e0bc8ab0e8b8f9c11ba76ccac309923155a34bad2",
    "route": "/transactions", "state": "FP-S002", "focused": "transactions-search-rent",
    "profile": "finance-portal-fp-sem-065", "counterfactuals": 8,
    "clean": (8, 529971, "70fac194ba496356d47b8e7f5e9622240b3707095f5f1a19a486b29d9a2f9959"),
    "seeded": (8, 530614, "1ba1ffd8dad9eaef541392a62d5c2297c9bc15e33f5d960bafb81dde8dd1ed59"),
  },
  "fp-sem-024": {
    "contract_sha": "debc85c4c0379a254e95bc7ac6c57ef2662e60e92c6030b0ccf28653b67be987",
    "route": "/profile", "state": "FP-S007", "focused": "profile",
    "profile": "finance-portal-fp-sem-024", "counterfactuals": 7,
    "clean": (8, 426709, "33b9bbdd5a78378f59f43082016b273e72baffa8227ed47f54a5e9be27943664"),
    "seeded": (8, 426726, "66129b262ac767688bbd6d3eb278fdede6de91afe316b37bd35d6032fba74b3d"),
  },
}
BATCH_TREE = "5359076018e384271f12f4496ae52eb6104a89a99209ad4fa5c6c9ccb2e9aaaa"


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> tuple[int, int, str]:
  files = [path for path in root.rglob("*") if path.is_file()]
  return len(files), sum(path.stat().st_size for path in files), tree_sha256(root)


def _tree_bytes(root: Path) -> dict[str, bytes]:
  return {path.relative_to(root).as_posix(): path.read_bytes()
          for path in root.rglob("*") if path.is_file()}


@pytest.mark.parametrize("case_id", CASES)
def test_contract_proposals_are_byte_identical_review_pending(case_id: str) -> None:
  expected = CASES[case_id]
  source = PACKAGE / "contracts" / "finance-review-pending" / f"{case_id}.json"
  proposal = PACKAGE / "contracts" / f"finance-{case_id}-reviewed" / f"{case_id}.json"
  assert source.read_bytes() == proposal.read_bytes()
  assert _sha(source) == _sha(proposal) == expected["contract_sha"]
  assert _json(proposal)["draft_review"]["status"] == "review-pending"


@pytest.mark.parametrize("case_id", CASES)
def test_pending_proposals_bind_verified_package_without_approval(case_id: str) -> None:
  proposal = _json(PACKAGE / "review-evidence" / case_id / "review-inputs"
                   / f"{case_id}-formal-review-proposal.json")
  assert proposal["record_status"] == "pending-formal-decision"
  assert proposal["affirmative_formal_review_decision_recorded"] is False
  assert proposal["active_policy_acceptance_performed"] is False
  assert proposal["evidence_package"]["batch_tree_sha256"] == BATCH_TREE
  assert proposal["technical_evidence_review"]["verdict"] == (
    "PASS_WITH_DOCUMENTED_LIMITATIONS")
  assert proposal["technical_evidence_review"][
    "does_not_constitute_formal_contract_approval"] is True
  assert proposal["evidence_results"]["clean_recovery"] == "0/1"
  assert proposal["evidence_results"]["seeded_recovery"] == "1/1"
  assert proposal["evidence_results"]["counterfactual_count"] == (
    CASES[case_id]["counterfactuals"])
  assert proposal["formal_contract_review"]["decision"] is None
  assert proposal["formal_contract_review"]["reviewer_identity"] is None
  assert not (PACKAGE / f"finance-{case_id}-review.json").exists()


@pytest.mark.parametrize("case_id", CASES)
def test_inactive_manifest_cohort_mapping_and_evidence(case_id: str) -> None:
  expected = CASES[case_id]
  mapping = _json(PACKAGE / f"{case_id}-observed-runs-v1.json")
  manifest = _json(PACKAGE / f"finance-{case_id}-reviewed-proposal-manifest.json")
  cohort = _json(PACKAGE / "cohorts" / f"finance-{case_id}-reviewed-proposal.json")
  assert cohort["case_ids"] == [case_id]
  assert len(manifest["cases"]) == 1
  assert manifest["cases"][0]["case_id"] == case_id
  assert mapping["status"] == "inactive"
  assert mapping["accepted_current_policy_membership"] == 122
  assert mapping["reviewed_sources"]["finance_three_case_evidence_batch"][
    "batch_tree_sha256"] == BATCH_TREE
  assert {(run["case_id"], run["role"]) for run in mapping["runs"]} == {
    (case_id, "clean"), (case_id, "seeded")}
  for run in mapping["runs"]:
    role = run["role"]
    source = ROOT / run["source_path"]
    assert _inventory(source) == expected[role]
    assert (run["file_count"], run["size_bytes"], run["tree_sha256"]) == expected[role]
    assert run["route"] == expected["route"]
    assert run["canonical_state"] == expected["state"]
    assert run["focused_state"] == expected["focused"]
    assert run["transition"] is None
    assert run["profile"] == ("finance-portal-clean" if role == "clean"
                              else expected["profile"])


@pytest.mark.parametrize("case_id", CASES)
def test_materialization_is_exact_idempotent_and_contract_valid(
  case_id: str, tmp_path: Path,
) -> None:
  mapping_path = PACKAGE / f"{case_id}-observed-runs-v1.json"
  mapping = _json(mapping_path)
  root = tmp_path / case_id
  root.mkdir()
  first = materialize_observed_evidence(mapping_path, root)
  second = materialize_observed_evidence(mapping_path, root)
  assert {item["action"] for item in first["runs"]} == {"materialize"}
  assert {item["action"] for item in second["runs"]} == {"verified-existing"}
  for run in mapping["runs"]:
    source = ROOT / run["source_path"]
    destination = root / run["runtime_path"]
    assert _tree_bytes(destination) == _tree_bytes(source)
  item = _json(PACKAGE / f"finance-{case_id}-reviewed-proposal-manifest.json")["cases"][0]
  contract = contract_from_dict(_json(
    PACKAGE / "contracts" / f"finance-{case_id}-reviewed" / f"{case_id}.json"))
  result = validate_case(root / item["clean_run"], root / item["seeded_run"], contract)
  assert result["overall_status"] == Status.PASS.value, result
  assert result["unexpected_differences"] == []
  assert result["missing_evidence"] == []


def test_materializer_rejects_unsafe_path_and_conflicting_existing_tree(tmp_path: Path) -> None:
  mapping_path = PACKAGE / "fp-sem-033-observed-runs-v1.json"
  mapping = _json(mapping_path)
  unsafe = json.loads(json.dumps(mapping))
  unsafe["runs"][0]["runtime_path"] = "../escape"
  unsafe_path = tmp_path / "unsafe.json"
  unsafe_path.write_text(json.dumps(unsafe), encoding="utf-8")
  root = tmp_path / "unsafe-root"
  root.mkdir()
  with pytest.raises(ObservedEvidenceError, match="unsafe|relative|traversal"):
    materialize_observed_evidence(unsafe_path, root)

  conflict_root = tmp_path / "conflict-root"
  conflict_root.mkdir()
  materialize_observed_evidence(mapping_path, conflict_root)
  seeded_dom = (conflict_root / mapping["runs"][1]["runtime_path"]
                / "states" / "state_0000" / "dom.html")
  seeded_dom.write_bytes(seeded_dom.read_bytes() + b"modified")
  with pytest.raises(ObservedEvidenceError, match="identity mismatch"):
    materialize_observed_evidence(mapping_path, conflict_root)


def test_mapping_destinations_are_unique_relative_and_non_overlapping() -> None:
  destinations = []
  for case_id in CASES:
    mapping = _json(PACKAGE / f"{case_id}-observed-runs-v1.json")
    destinations.extend(PurePosixPath(run["runtime_path"]) for run in mapping["runs"])
  assert len(destinations) == len(set(destinations))
  for path in destinations:
    assert not path.is_absolute()
    assert ".." not in path.parts
  for index, left in enumerate(destinations):
    for right in destinations[index + 1:]:
      assert left not in right.parents
      assert right not in left.parents


def test_active_policy_remains_122_and_excludes_all_three_cases() -> None:
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  combined = current_policy_validation.build_combined_manifest(plan)
  accepted = [item["case_id"] for item in combined["cases"]]
  inactive = {
    f"finance-{case_id}-reviewed-proposal-manifest.json" for case_id in CASES}
  assert len(accepted) == len(set(accepted)) == 122
  assert set(CASES).isdisjoint(accepted)
  assert inactive.isdisjoint(plan["active_manifests"])
  assert status["implemented_case_count"] == 122
  assert status["status_counts"] == {
    "PASS": 120, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0}
