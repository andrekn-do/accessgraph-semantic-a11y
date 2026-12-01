from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension/artifact_validation"
A_ROOT = PACKAGE / "review-evidence/checkout-batch3-14-provisional"
B_ROOT = PACKAGE / "review-evidence/checkout-batch3-two-manual-contracts"
C_ROOT = PACKAGE / "review-evidence/checkout-batch3-target-mapping-diagnosis"
A_CASES = [
  "co-sem-064", "co-sem-065", "co-sem-074", "co-sem-075",
  "co-sem-093", "co-sem-110", "co-sem-120", "co-sem-121",
  "co-sem-122", "co-sem-123", "co-sem-124", "co-sem-125",
  "co-sem-126", "co-sem-131",
]
B_CASES = ["co-sem-128", "co-sem-132"]
C_CASES = [
  "co-sem-076", "co-sem-077", "co-sem-078", "co-sem-079",
  "co-sem-080", "co-sem-081", "co-sem-086", "co-sem-111",
  "co-sem-134", "co-sem-135", "co-sem-136",
]
PEERS = {
  "co-sem-128": "checkout-progress-address",
  "co-sem-132": "review-order-line-total-prod-notebook-set",
}
ERROR_TEXT_PATHS = {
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


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> tuple[int, int, str]:
  files = [path for path in root.rglob("*") if path.is_file()]
  records = [
    {"path": path.relative_to(root).as_posix(), "sha256": _sha(path)}
    for path in sorted(files, key=lambda item: item.relative_to(root).as_posix())
  ]
  tree = hashlib.sha256(json.dumps(
    records, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
  return len(files), sum(path.stat().st_size for path in files), tree


def _index(root: Path, name: str) -> dict:
  return _json(root / name)


def test_track_membership_boundaries_and_diagnosis_only() -> None:
  a = _index(A_ROOT, "checkpoint-index.json")
  b = _index(B_ROOT, "manual-contract-index.json")
  c = _index(C_ROOT, "diagnosis.json")
  assert a["case_ids"] == A_CASES
  assert b["case_ids"] == B_CASES
  assert c["case_ids"] == C_CASES
  assert len(set(A_CASES + B_CASES + C_CASES)) == 27
  for index, root in ((a, A_ROOT), (b, B_ROOT)):
    assert index["readme_sha256"] == _sha(root / "README.md")
    assert index["boundaries"] == {
      "formal_approvals_created": False,
      "active_policy_modified": False,
      "production_validator_modified": False,
      "llm_judgment_performed": False,
    }
  assert c["boundaries"] == {
    "registry_modified": False,
    "resolver_modified": False,
    "scorer_modified": False,
    "validator_modified": False,
    "formal_approval_created": False,
  }


@pytest.mark.parametrize("case_id", A_CASES)
def test_track_a_contract_identity_evidence_and_validation(case_id: str) -> None:
  item = _index(A_ROOT, "checkpoint-index.json")["cases"][case_id]
  contract_path = ROOT / item["contract"]["path"]
  assert _sha(contract_path) == item["contract"]["sha256"]
  value = _json(contract_path)
  assert value["draft_review"]["status"] == "review-pending"
  assert value["draft_review"]["formal_approval_created"] is False
  assert value["draft_review"]["preparation_validation"] == {
    "status": "PASS",
    "source": "verified-checkout-batch3-offline-validation-v1",
    "dom_isolation": "PASS",
    "ax_isolation": "PASS",
  }
  assert item["candidate"]["clean_recovery"] == "0/1"
  assert item["candidate"]["seeded_recovery"] == "1/1"
  assert item["candidate"]["expected_cardinality"] == 1
  assert item["candidate"]["raw_match_cardinality"] == 1
  assert item["candidate"]["unique_candidate_cardinality"] == 1
  for role in ("clean", "seeded"):
    run = A_ROOT / "observed-runs-v1" / case_id / role
    expected = item["retained_runs"][role]
    assert _inventory(run) == (
      expected["file_count"], expected["size_bytes"], expected["tree_sha256"])
  report = validate_case(
    A_ROOT / "observed-runs-v1" / case_id / "clean",
    A_ROOT / "observed-runs-v1" / case_id / "seeded",
    contract_from_dict(value),
  )
  assert report["overall_status"] == Status.PASS.value, report
  assert report["dom_isolation_result"]["status"] == Status.PASS.value
  assert report["ax_isolation_result"]["status"] == Status.PASS.value
  assert report["unexpected_differences"] == []


def test_track_a_preserves_case_specific_distinctions() -> None:
  index = _index(A_ROOT, "checkpoint-index.json")["cases"]
  assert index["co-sem-074"]["candidate"]["ids"] == ["cand_afa4625790d4"]
  assert index["co-sem-075"]["candidate"]["ids"] == ["cand_afa4625790d4"]
  assert index["co-sem-074"]["source_binding"]["seeded"]["capture_path"] != (
    index["co-sem-075"]["source_binding"]["seeded"]["capture_path"])
  c110 = _json(ROOT / index["co-sem-110"]["contract"]["path"])
  assert all(difference["kind"] != "text"
             for difference in c110["states"][0]["dom_differences"])
  assert c110["states"][0]["ax_replacements"]
  c131 = _json(ROOT / index["co-sem-131"]["contract"]["path"])
  assert c131["states"][0]["clean_state"] == "state_0004"
  assert "co-s005-two-items" in index["co-sem-131"]["source_binding"]["clean"]["capture_id"]
  for case_id in ("co-sem-120", "co-sem-121"):
    contract = _json(ROOT / index[case_id]["contract"]["path"])
    assert any("title" in difference["path"]
               for difference in contract["states"][0]["dom_differences"])


@pytest.mark.parametrize("case_id", B_CASES)
def test_track_b_manual_contract_primary_peer_and_negative_probes(case_id: str) -> None:
  item = _index(B_ROOT, "manual-contract-index.json")["cases"][case_id]
  value = _json(ROOT / item["contract"]["path"])
  assert _sha(ROOT / item["contract"]["path"]) == item["contract"]["sha256"]
  assert value["draft_review"]["preparation_method"] == "coordinated-manual-contract-v1"
  assert item["candidate"]["unique_candidate_cardinality"] == 1
  assert item["candidate"]["expected_cardinality"] == 2
  assert len(value["mutation_targets"]) == 2
  assert len(value["states"][0]["dom_differences"]) == 2
  clean = B_ROOT / "observed-runs-v1" / case_id / "clean"
  seeded = B_ROOT / "observed-runs-v1" / case_id / "seeded"
  positive = validate_case(clean, seeded, contract_from_dict(value))
  assert positive["overall_status"] == Status.PASS.value, positive

  peer = f"testid:{PEERS[case_id]}"
  missing = copy.deepcopy(value)
  missing["states"][0]["dom_differences"] = [
    item for item in missing["states"][0]["dom_differences"]
    if item["path"] != peer
  ]
  assert validate_case(clean, seeded, contract_from_dict(missing))["overall_status"] != "PASS"

  wrong = copy.deepcopy(value)
  peer_difference = next(
    item for item in wrong["states"][0]["dom_differences"] if item["path"] == peer)
  peer_difference["seeded"] = "unrelated-value"
  assert validate_case(clean, seeded, contract_from_dict(wrong))["overall_status"] != "PASS"

  unrelated = copy.deepcopy(value)
  unrelated["mutation_targets"].append("unrelated-checkout-target")
  assert validate_case(clean, seeded, contract_from_dict(unrelated))["overall_status"] == "FAIL"


def test_track_b_exact_primary_peer_identities() -> None:
  cases = _index(B_ROOT, "manual-contract-index.json")["cases"]
  assert cases["co-sem-128"]["candidate"]["ids"] == ["cand_a137e9999852"]
  assert cases["co-sem-128"]["authorized_scope"]["mutation_targets"] == [
    "checkout-progress-address", "checkout-progress-cart"]
  assert cases["co-sem-132"]["candidate"]["ids"] == ["cand_45505c2ff1ed"]
  assert cases["co-sem-132"]["authorized_scope"]["mutation_targets"] == [
    "review-order-line-total-prod-desk-lamp",
    "review-order-line-total-prod-notebook-set",
  ]


def test_track_c_diagnosis_preserves_exact_paths_and_pending_compatibility() -> None:
  diagnosis = _index(C_ROOT, "diagnosis.json")
  shared = diagnosis["shared_findings"]
  projection = shared["error_candidate_projection_duplication"]
  assert projection["case_specific_cardinality_override_recommended"] is False
  assert projection["shared_scorer_correction_required"] is True
  closure = shared["sibling_dom_target_closure"]
  assert closure["existing_validation_target_dom_path_schema_suffices"] is False
  assert closure["dom_index_supports_unique_id_anchors"] is True
  assert closure["id_anchor_cases"] == list(ERROR_TEXT_PATHS)
  assert closure["existing_supported_prefix_cases"] == [
    "co-sem-086", "co-sem-111"]
  assert closure["currently_supported_resolver_prefixes"] == ["document>", "testid:"]
  assert closure["id_anchor_compatibility_extension_required"] is True
  assert closure["production_validator_change_required"] is True
  for case_id, item in diagnosis["cases"].items():
    assert item["implementation_performed"] is False
    assert item["remaining_evidence_limitations"] == []
    assert item["unauthorized_dom_differences"]
    assert item["dom_isolation"] == "INSUFFICIENT_EVIDENCE"
    assert item["interaction_history"]
    assert item["target_relationships"]
  for case_id, path in ERROR_TEXT_PATHS.items():
    item = diagnosis["cases"][case_id]
    assert item["existing_schema_suffices_for_target_mapping"] is False
    assert item["shared_code_change_required"] is True
    assert item["minimum_correction"]["registry"][
      "add_validation_target_dom_path"] == path
    assert item["minimum_correction"][
      "case_specific_expected_cardinality_change"] is False
    assert item["target_relationships"][0]["relationship"] == "aria-describedby"
    assert item["target_relationships"][0]["authorized_changed_node"] == path

  c111 = diagnosis["cases"]["co-sem-111"]
  assert c111["existing_schema_suffices_for_target_mapping"] is True
  assert c111["shared_code_change_required"] is False
  assert c111["minimum_correction"]["registry"][
    "add_validation_target_dom_path"] == (
      "testid:payment-form>fieldset[0]>div[0]>div[0]>label[0]>span[0]>#text[0]")

  c086 = diagnosis["cases"]["co-sem-086"]
  assert c086["existing_schema_suffices_for_target_mapping"] is True
  assert c086["shared_code_change_required"] is False
  assert len(c086["minimum_correction"]["registry"]) == 2
  assert all(item["add_validation_target_dom_path"].startswith("testid:")
             for item in c086["minimum_correction"]["registry"])


def test_all_batch3_cases_remain_inactive_and_unapproved() -> None:
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  active = set()
  for relative in plan["active_manifests"]:
    manifest = _json(PACKAGE / relative)
    active.update(item["case_id"] for item in manifest["cases"])
  all_cases = set(A_CASES + B_CASES + C_CASES)
  assert not active & all_cases
  for case_id in A_CASES + B_CASES:
    assert not (PACKAGE / f"checkout-{case_id}-review.json").exists()
