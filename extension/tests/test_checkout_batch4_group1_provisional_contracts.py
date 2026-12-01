from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension/artifact_validation"
CHECKPOINT = PACKAGE / "review-evidence/checkout-batch4-group1-provisional"
CASES = {
  "co-sem-020": ("link-text-mismatch", "cand_e688f9e80cf7", "e_8ec4fe36"),
  "co-sem-021": ("link-text-mismatch", "cand_bf2ad161918a", "e_8ec4fe36"),
  "co-sem-023": ("link-text-mismatch", "cand_2c98d0c8d3c8", "e_9a936a95"),
  "co-sem-024": ("link-text-mismatch", "cand_9104c3fbe4a4", "e_9a936a95"),
  "co-sem-052": ("landmark-purpose-mismatch", "cand_d121cd0c8aea", "e_c8c07f72"),
  "co-sem-100": ("link-text-mismatch", "cand_c36a2aa4e4ed", "e_ff15238a"),
  "co-sem-101": ("link-text-mismatch", "cand_7b4ab5abd02a", "e_ba5b7c56"),
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> tuple[int, int, str]:
  files = sorted((path for path in root.rglob("*") if path.is_file()),
                 key=lambda path: path.relative_to(root).as_posix())
  records = [
    {"path": path.relative_to(root).as_posix(), "sha256": _sha(path)}
    for path in files
  ]
  tree = hashlib.sha256(json.dumps(
    records, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
  return len(files), sum(path.stat().st_size for path in files), tree


def _candidate_errors(item: dict, expected: tuple[str, str, str]) -> list[str]:
  taxonomy, candidate_id, element_id = expected
  candidate = item.get("candidate", {})
  errors = []
  if item.get("taxonomy") != taxonomy:
    errors.append("taxonomy")
  if candidate.get("ids") != [candidate_id]:
    errors.append("candidate identity")
  if candidate.get("semantic_element_id") != element_id:
    errors.append("semantic element identity")
  if candidate.get("expected_cardinality") != 1:
    errors.append("expected cardinality")
  if candidate.get("raw_match_cardinality") != 1:
    errors.append("raw cardinality")
  if candidate.get("unique_candidate_cardinality") != 1:
    errors.append("logical cardinality")
  if candidate.get("clean_recovery") != "0/1" or candidate.get("seeded_recovery") != "1/1":
    errors.append("recovery")
  return errors


def test_checkpoint_membership_boundaries_and_shared_clean_truth() -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")
  assert index["case_ids"] == list(CASES)
  assert index["case_count"] == 7
  assert index["readme_sha256"] == _sha(CHECKPOINT / "README.md")
  assert index["boundaries"] == {
    "formal_approvals_created": False,
    "active_policy_modified": False,
    "production_validator_modified": False,
    "llm_judgment_performed": False,
  }
  clean_sources = {
    item["source_binding"]["clean"]["physical_run_tree_sha256"]
    for item in index["cases"].values()
  }
  assert clean_sources == {
    "4a3ca077850c8568c389da251163b91d2d6ce8d327e523b0886de35f83d4c86d"
  }
  assert all(item["source_binding"]["clean"]["shared_physical_acquisition"]
             for item in index["cases"].values())


@pytest.mark.parametrize("case_id", CASES)
def test_contract_identity_bounded_evidence_and_positive_validation(case_id: str) -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")
  item = index["cases"][case_id]
  contract_path = ROOT / item["contract"]["path"]
  assert _sha(contract_path) == item["contract"]["sha256"]
  assert _candidate_errors(item, CASES[case_id]) == []
  value = _json(contract_path)
  assert value["draft_review"]["status"] == "review-pending"
  assert value["draft_review"]["formal_approval_created"] is False
  assert value["draft_review"]["preparation_validation"] == {
    "status": "PASS",
    "source": "verified-checkout-batch4-group1-offline-v1",
    "dom_isolation": "PASS",
    "ax_isolation": "PASS",
  }
  clean = CHECKPOINT / "observed-runs-v1" / case_id / "clean"
  seeded = CHECKPOINT / "observed-runs-v1" / case_id / "seeded"
  for side, run in (("clean", clean), ("seeded", seeded)):
    retained = item["retained_runs"][side]
    assert _inventory(run) == (
      retained["file_count"], retained["size_bytes"], retained["tree_sha256"])
  report = validate_case(clean, seeded, contract_from_dict(value))
  assert report["overall_status"] == Status.PASS.value, report
  assert report["dom_isolation_result"]["status"] == Status.PASS.value
  assert report["ax_isolation_result"]["status"] == Status.PASS.value
  assert report["unexpected_differences"] == []


@pytest.mark.parametrize("case_id", CASES)
def test_contract_rejects_wrong_state_target_scope_and_value(case_id: str) -> None:
  item = _json(CHECKPOINT / "checkpoint-index.json")["cases"][case_id]
  value = _json(ROOT / item["contract"]["path"])
  clean = CHECKPOINT / "observed-runs-v1" / case_id / "clean"
  seeded = CHECKPOINT / "observed-runs-v1" / case_id / "seeded"

  wrong_state = copy.deepcopy(value)
  wrong_state["states"][0]["clean_state"] = "state_0001"
  assert validate_case(clean, seeded, contract_from_dict(wrong_state))["overall_status"] != "PASS"

  wrong_target = copy.deepcopy(value)
  wrong_target["mutation_targets"].append("unrelated-checkout-target")
  assert validate_case(clean, seeded, contract_from_dict(wrong_target))["overall_status"] == "FAIL"

  wrong_scope = copy.deepcopy(value)
  difference = wrong_scope["states"][0]["dom_differences"][0]
  difference["path"] = "testid:nav-products" if case_id != "co-sem-100" else "testid:nav-cart"
  assert validate_case(clean, seeded, contract_from_dict(wrong_scope))["overall_status"] != "PASS"

  wrong_value = copy.deepcopy(value)
  wrong_value["states"][0]["dom_differences"][0]["seeded"] = "unrelated-value"
  assert validate_case(clean, seeded, contract_from_dict(wrong_value))["overall_status"] != "PASS"


def test_visible_text_accessible_name_landmark_and_destination_mechanisms_remain_distinct() -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")["cases"]
  for case_id in ("co-sem-020", "co-sem-023"):
    difference = _json(ROOT / index[case_id]["contract"]["path"])["states"][0]["dom_differences"][0]
    assert (difference["kind"], difference["field"]) == ("text", "value")
    assert difference["path"].endswith(">#text[0]")
  for case_id in ("co-sem-021", "co-sem-024"):
    difference = _json(ROOT / index[case_id]["contract"]["path"])["states"][0]["dom_differences"][0]
    assert (difference["kind"], difference["field"]) == ("attribute", "aria-label")
    assert not difference["path"].endswith(">#text[0]")
  landmark = _json(ROOT / index["co-sem-052"]["contract"]["path"])["states"][0]["dom_differences"][0]
  assert landmark == {
    "path": "testid:checkout-benchmark-app>header[0]>nav[0]",
    "kind": "attribute", "field": "aria-label",
    "clean": "Checkout routes", "seeded": "Order totals",
  }
  for case_id in ("co-sem-100", "co-sem-101"):
    contract = _json(ROOT / index[case_id]["contract"]["path"])
    difference = contract["states"][0]["dom_differences"][0]
    assert (difference["kind"], difference["field"]) == ("attribute", "href")
    assert len(contract["states"][0]["ax_replacements"]) == 1
    assert "/url:" in contract["states"][0]["ax_replacements"][0]["clean"]


@pytest.mark.parametrize("case_id", ("co-sem-020", "co-sem-021", "co-sem-023", "co-sem-024"))
def test_visible_text_and_accessible_name_mechanisms_cannot_substitute(case_id: str) -> None:
  item = _json(CHECKPOINT / "checkpoint-index.json")["cases"][case_id]
  value = _json(ROOT / item["contract"]["path"])
  clean = CHECKPOINT / "observed-runs-v1" / case_id / "clean"
  seeded = CHECKPOINT / "observed-runs-v1" / case_id / "seeded"
  substituted = copy.deepcopy(value)
  difference = substituted["states"][0]["dom_differences"][0]
  if case_id in {"co-sem-020", "co-sem-023"}:
    difference.update({
      "path": "testid:nav-cart", "kind": "attribute", "field": "aria-label",
      "clean": None,
    })
  else:
    difference.update({
      "path": "testid:nav-cart>#text[0]", "kind": "text", "field": "value",
      "clean": "Cart",
    })
  assert validate_case(clean, seeded, contract_from_dict(substituted))["overall_status"] != "PASS"


def test_candidate_metadata_negative_probes() -> None:
  cases = _json(CHECKPOINT / "checkpoint-index.json")["cases"]
  for case_id, expected in CASES.items():
    assert _candidate_errors(cases[case_id], expected) == []
    missing = copy.deepcopy(cases[case_id])
    missing["candidate"]["ids"] = []
    assert "candidate identity" in _candidate_errors(missing, expected)
    wrong = copy.deepcopy(cases[case_id])
    wrong["candidate"]["ids"] = ["cand_wrong"]
    assert "candidate identity" in _candidate_errors(wrong, expected)
    unrelated = copy.deepcopy(cases[case_id])
    unrelated["candidate"]["semantic_element_id"] = "e_unrelated"
    assert "semantic element identity" in _candidate_errors(unrelated, expected)
    duplicate = copy.deepcopy(cases[case_id])
    duplicate["candidate"]["unique_candidate_cardinality"] = 2
    assert "logical cardinality" in _candidate_errors(duplicate, expected)


def test_destination_limitations_and_inactive_unapproved_boundary() -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")["cases"]
  assert index["co-sem-100"]["destination_evidence"]["mutated_control_activated"] is False
  assert index["co-sem-100"]["destination_evidence"]["captured_destination_state"] == "state_0001"
  assert index["co-sem-101"]["destination_evidence"]["external_destination_visited"] is False
  assert index["co-sem-101"]["destination_evidence"]["captured_transition"] is False
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  active = set()
  for relative in plan["active_manifests"]:
    manifest = _json(PACKAGE / relative)
    active.update(item["case_id"] for item in manifest["cases"])
  assert not active & set(CASES)
  for case_id in CASES:
    assert not (PACKAGE / f"checkout-{case_id}-review.json").exists()
