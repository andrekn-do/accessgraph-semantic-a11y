from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension/artifact_validation"
CHECKPOINT = PACKAGE / "review-evidence/checkout-batch4-five-graph-provisional"
CONTRACTS = PACKAGE / "contracts/checkout-scaled-batch-review-pending"

CASES = {
  "co-sem-027": ("link-text-mismatch", "cand_25d9625c1eed", "e_bd63f685", "support-returns"),
  "co-sem-102": ("link-text-mismatch", "cand_7dda73bffe32", "e_ba5b7c56", "support-shipping"),
  "co-sem-089": ("button-label-mismatch", "cand_fe645c58a91c", "e_42938aaf", "delivery-estimate-trigger"),
  "co-sem-104": ("button-label-mismatch", "cand_6424c2229c4d", "e_12d0953f", "cart-increment-prod-desk-lamp"),
  "co-sem-103": ("button-label-mismatch", "cand_113eac03307e", "e_8079e32f", "continue-to-payment"),
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> tuple[int, int, str]:
  files = sorted((path for path in root.rglob("*") if path.is_file()),
                 key=lambda path: path.relative_to(root).as_posix())
  records = [{"path": path.relative_to(root).as_posix(), "sha256": _sha(path)}
             for path in files]
  tree = hashlib.sha256(json.dumps(
    records, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
  return len(files), sum(path.stat().st_size for path in files), tree


def _case(case_id: str) -> tuple[dict, dict, Path, Path]:
  item = _json(CHECKPOINT / "checkpoint-index.json")["cases"][case_id]
  contract = _json(CONTRACTS / f"{case_id}.json")
  runs = CHECKPOINT / "observed-runs-v1" / case_id
  return item, contract, runs / "clean", runs / "seeded"


def test_exact_membership_provenance_and_inactive_boundaries() -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")
  assert index["case_ids"] == ["co-sem-027", "co-sem-102", "co-sem-089", "co-sem-104", "co-sem-103"]
  assert index["case_count"] == 5
  assert index["readme_sha256"] == _sha(CHECKPOINT / "README.md")
  assert index["boundaries"] == {
    "formal_semantic_assessment_performed": False,
    "formal_approval_created": False,
    "active_policy_modified": False,
    "production_validator_modified": False,
    "llm_judgment_performed": False,
  }
  assert index["historical_dependency_provenance"]["historical_packages_unchanged"] is True


@pytest.mark.parametrize("case_id", CASES)
def test_contract_identity_candidate_binding_and_bounded_evidence(case_id: str) -> None:
  item, contract, clean, seeded = _case(case_id)
  taxonomy, candidate, element, testid = CASES[case_id]
  assert item["taxonomy"] == taxonomy
  assert item["candidate"]["candidate_id"] == candidate
  assert item["candidate"]["semantic_element_id"] == element
  assert item["candidate"]["target_testid"] == testid
  assert item["candidate"]["clean_recovery"] == "0/1"
  assert item["candidate"]["seeded_recovery"] == "1/1"
  assert item["contract"]["sha256"] == _sha(CONTRACTS / f"{case_id}.json")
  assert contract["schema_version"] == "artifact-isolation-contract-v1"
  assert contract["draft_review"]["status"] == "review-pending"
  assert contract["draft_review"]["formal_approval_created"] is False
  assert contract["transition"] is not None
  for side, run in (("clean", clean), ("seeded", seeded)):
    retained = item["retained_runs"][side]
    assert _inventory(run) == (
      retained["file_count"], retained["size_bytes"], retained["tree_sha256"])


@pytest.mark.parametrize("case_id", CASES)
def test_production_validation_enforces_dom_ax_transition_and_destination(case_id: str) -> None:
  _, contract, clean, seeded = _case(case_id)
  report = validate_case(clean, seeded, contract_from_dict(contract))
  assert report["dom_isolation_result"]["status"] == Status.PASS.value
  assert report["ax_isolation_result"]["status"] == Status.PASS.value
  assert report["transition"]["status"] == Status.PASS.value
  if contract["transition"]["destinations_equivalent"]:
    assert report["overall_status"] == Status.PASS.value, report
    assert report["destination_isolation"]["status"] == Status.PASS.value
  else:
    assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value, report
    assert report["destination_isolation"]["clean"]["status"] == Status.PASS.value
    assert report["destination_isolation"]["seeded"]["status"] == Status.PASS.value
    assert report["destination_isolation"]["reference_comparison"]["status"] == Status.INSUFFICIENT_EVIDENCE.value


@pytest.mark.parametrize("case_id", CASES)
def test_wrong_trigger_and_destination_are_rejected(case_id: str) -> None:
  _, contract, clean, seeded = _case(case_id)
  wrong_trigger = copy.deepcopy(contract)
  wrong_trigger["transition"]["seeded"]["trigger"]["data_testid"] = "unrelated-trigger"
  report = validate_case(clean, seeded, contract_from_dict(wrong_trigger))
  assert report["overall_status"] != Status.PASS.value
  wrong_destination = copy.deepcopy(contract)
  wrong_destination["transition"]["seeded"]["expected_route"] = "/unrelated"
  report = validate_case(clean, seeded, contract_from_dict(wrong_destination))
  assert report["overall_status"] != Status.PASS.value


def test_distinct_destination_invariants_are_content_specific() -> None:
  for case_id in ("co-sem-102", "co-sem-089", "co-sem-104", "co-sem-103"):
    _, contract, clean, seeded = _case(case_id)
    assert contract["transition"]["destinations_equivalent"] is False
    for side in ("clean_invariant", "seeded_invariant"):
      assert contract["transition"][side]["dom_facts"]
      assert contract["transition"][side]["ax_fragments"]
    missing = copy.deepcopy(contract)
    missing["transition"]["seeded_invariant"] = None
    report = validate_case(clean, seeded, contract_from_dict(missing))
    assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value


def test_json_control_bytes_active_policy_exclusion_and_no_approval() -> None:
  paths = [CHECKPOINT / "README.md", CHECKPOINT / "checkpoint-index.json"]
  paths.extend(CONTRACTS / f"{case_id}.json" for case_id in CASES)
  paths.extend(CHECKPOINT.rglob("*.json"))
  for path in paths:
    data = path.read_bytes()
    assert not any(byte < 32 and byte not in {9, 10, 13} for byte in data), path
    if path.suffix == ".json":
      json.loads(data.decode("utf-8"))
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  active = set()
  for relative in plan["active_manifests"]:
    active.update(item["case_id"] for item in _json(PACKAGE / relative)["cases"])
  assert active.isdisjoint(CASES)
  for case_id in CASES:
    assert not (PACKAGE / f"checkout-{case_id}-review.json").exists()
