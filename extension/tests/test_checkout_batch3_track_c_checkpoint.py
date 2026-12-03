from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from src.analysis.evaluation.benchmark_registry import load_benchmark_registry


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension/artifact_validation"
REVIEW = PACKAGE / "review-evidence/checkout-batch3-track-c-11-provisional"
INDEX = REVIEW / "checkpoint-index.json"
CASES = [
  "co-sem-076", "co-sem-077", "co-sem-078", "co-sem-079",
  "co-sem-080", "co-sem-081", "co-sem-086", "co-sem-111",
  "co-sem-134", "co-sem-135", "co-sem-136",
]
ERROR_PATHS = {
  "co-sem-076": "id:address-email-error>#text[0]",
  "co-sem-077": "id:address-postalCode-error>#text[0]",
  "co-sem-078": "id:address-fullName-error>#text[0]",
  "co-sem-079": "id:payment-cardNumber-error>#text[0]",
  "co-sem-080": "id:payment-securityCode-error>#text[0]",
  "co-sem-081": "id:payment-expiry-error>#text[0]",
  "co-sem-134": "id:address-postalCode-error>#text[0]",
  "co-sem-135": "id:address-email-error>#text[0]",
  "co-sem-136": "id:payment-securityCode-error>#text[0]",
}
COORDINATED_PATHS = [
  "testid:payment-form>fieldset[0]>div[0]>div[1]>label[0]>span[0]>#text[0]",
  "testid:payment-form>fieldset[0]>div[0]>div[3]>label[0]>span[0]>#text[0]",
]
CARDHOLDER_PATH = (
  "testid:payment-form>fieldset[0]>div[0]>div[0]>label[0]>span[0]>#text[0]")


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _index() -> dict:
  return _json(INDEX)


def test_checkpoint_membership_boundaries_and_predecessor_identity() -> None:
  index = _index()
  assert index["case_ids"] == CASES
  assert index["case_count"] == 11
  assert index["status"] == "provisional-contracts-pending-independent-review"
  assert index["readme_sha256"] == _sha(REVIEW / "README.md")
  assert index["targeted_validation"]["sha256"] == _sha(
    ROOT / index["targeted_validation"]["path"])
  assert index["track_a_checkpoint_index_sha256"] == _sha(
    PACKAGE / "review-evidence/checkout-batch3-14-provisional/checkpoint-index.json")
  assert index["track_b_manual_index_sha256"] == _sha(
    PACKAGE
    / "review-evidence/checkout-batch3-two-manual-contracts/manual-contract-index.json")
  assert index["boundaries"]["formal_approvals_created"] is False
  assert index["boundaries"]["active_policy_modified"] is False
  assert index["boundaries"]["browser_acquisition_performed"] is False
  assert index["boundaries"]["candidate_generation_performed"] is False


@pytest.mark.parametrize("case_id", CASES)
def test_contract_identity_cardinality_and_bounded_validation(case_id: str) -> None:
  item = _index()["cases"][case_id]
  contract_path = ROOT / item["contract"]["path"]
  value = _json(contract_path)
  expected = 2 if case_id == "co-sem-086" else 1

  assert _sha(contract_path) == item["contract"]["sha256"]
  assert value["draft_review"]["status"] == "review-pending"
  assert value["draft_review"]["formal_approval_created"] is False
  assert value["draft_review"]["preparation_validation"] == {
    "status": "PASS",
    "source": "track-c-targeted-correction-verification-v1",
    "dom_isolation": "PASS",
    "ax_isolation": "PASS",
  }
  assert item["candidate"]["expected_cardinality"] == expected
  assert item["candidate"]["logical_candidate_cardinality"] == expected
  assert item["candidate"]["clean_recovery"] == f"0/{expected}"
  assert item["candidate"]["seeded_recovery"] == f"{expected}/{expected}"
  assert len(item["candidate"]["ids"]) == expected

  runs = REVIEW / "observed-runs-v1" / case_id
  report = validate_case(
    runs / "clean", runs / "seeded", contract_from_dict(value))
  assert report["overall_status"] == Status.PASS.value, report
  assert report["dom_isolation_result"]["status"] == Status.PASS.value
  assert report["ax_isolation_result"]["status"] == Status.PASS.value
  assert report["unexpected_differences"] == []


@pytest.mark.parametrize("case_id", CASES)
@pytest.mark.parametrize("role", ["clean", "seeded"])
def test_bounded_evidence_is_byte_identical_to_retained_source(
  case_id: str, role: str,
) -> None:
  item = _index()["cases"][case_id]
  binding = item["source_binding"]
  if role == "clean":
    source_binding = binding["clean"]
    package = Path(source_binding["package_path"])
    source = (
      package / Path(source_binding["run_path"])
      if "run_path" in source_binding
      else package / "physical-clean-captures" / source_binding["capture_id"]
    )
  else:
    source_binding = binding["seeded"]
    source = Path(_index()["source_packages"]["seeded"]["path"]) / Path(
      source_binding["capture_path"])
  retained = item["retained_runs"][role]
  destination = REVIEW / "observed-runs-v1" / case_id / role
  assert retained["file_count"] == 8
  for record in retained["files"]:
    relative = Path(record["path"])
    assert _sha(destination / relative) == record["sha256"]
    assert (destination / relative).read_bytes() == (source / relative).read_bytes()


def test_registry_declares_only_the_exact_track_c_paths() -> None:
  registry = load_benchmark_registry(
    ROOT / "benchmarks/registry/benchmark-case-registry.json")
  variants = {item["variant_id"]: item for item in registry["variants"]}
  for case_id, path in ERROR_PATHS.items():
    targets = variants[case_id]["mutation_targets"]
    assert len(targets) == 1
    assert targets[0]["validation_target_dom_path"] == path
  assert [
    target["validation_target_dom_path"]
    for target in variants["co-sem-086"]["mutation_targets"]
  ] == COORDINATED_PATHS
  assert variants["co-sem-111"]["mutation_targets"][0][
    "validation_target_dom_path"] == CARDHOLDER_PATH


def test_co_sem_086_requires_both_candidates_labels_and_controls() -> None:
  item = _index()["cases"]["co-sem-086"]
  value = _json(ROOT / item["contract"]["path"])
  runs = REVIEW / "observed-runs-v1/co-sem-086"
  assert value["draft_review"]["preparation_method"] == (
    "coordinated-manual-contract-v1")
  assert item["candidate"]["ids"] == [
    "cand_13c3c2136b52", "cand_fd2ab532e459"]
  assert value["mutation_targets"] == COORDINATED_PATHS
  assert len(value["effects"]) == 2
  assert len(value["states"][0]["dom_differences"]) == 2

  missing = copy.deepcopy(value)
  missing["states"][0]["dom_differences"].pop()
  assert validate_case(
    runs / "clean", runs / "seeded", contract_from_dict(missing)
  )["overall_status"] != Status.PASS.value

  wrong_label = copy.deepcopy(value)
  wrong_label["states"][0]["dom_differences"][1]["seeded"] = "Unrelated"
  assert validate_case(
    runs / "clean", runs / "seeded", contract_from_dict(wrong_label)
  )["overall_status"] != Status.PASS.value

  wrong_control = copy.deepcopy(value)
  wrong_control["effects"][1]["subject_id"] = "checkout.payment.cardholder"
  assert validate_case(
    runs / "clean", runs / "seeded", contract_from_dict(wrong_control)
  )["overall_status"] == Status.FAIL.value

  unrelated = copy.deepcopy(value)
  unrelated["mutation_targets"].append("payment-form")
  assert validate_case(
    runs / "clean", runs / "seeded", contract_from_dict(unrelated)
  )["overall_status"] == Status.FAIL.value


def test_wrong_state_binding_and_broader_error_parent_are_rejected() -> None:
  item = _index()["cases"]["co-sem-076"]
  value = _json(ROOT / item["contract"]["path"])
  runs = REVIEW / "observed-runs-v1/co-sem-076"

  wrong_state = copy.deepcopy(value)
  wrong_state["states"][0]["clean_state"] = "state_0002"
  assert validate_case(
    runs / "clean", runs / "seeded", contract_from_dict(wrong_state)
  )["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value

  parent = copy.deepcopy(value)
  parent["mutation_targets"] = ["id:address-email-error"]
  assert validate_case(
    runs / "clean", runs / "seeded", contract_from_dict(parent)
  )["overall_status"] == Status.FAIL.value


def test_track_c_is_active_and_approved_without_rewriting_checkpoint() -> None:
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  assert len(plan["active_manifests"]) == 141
  active = set()
  for relative in plan["active_manifests"]:
    active.update(
      item["case_id"] for item in _json(PACKAGE / relative)["cases"])
  assert len(active) == 253
  assert active.intersection(CASES) == set(CASES)
  for case_id in CASES:
    assert (PACKAGE / f"checkout-{case_id}-review.json").is_file()
