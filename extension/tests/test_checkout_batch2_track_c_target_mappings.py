from __future__ import annotations

import copy
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from extension.tools import current_policy_validation
from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.transformed_references import tree_sha256


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = (
  ROOT / "extension/artifact_validation/review-evidence/"
  "checkout-batch2-track-c-target-mappings"
)
INDEX = PACKAGE / "checkpoint-index.json"
CONTRACTS = (
  ROOT / "extension/artifact_validation/contracts/"
  "checkout-batch2-track-c-review-pending"
)
CASES = ("co-sem-012", "co-sem-014", "co-sem-107", "co-sem-108", "co-sem-109")
TARGETS = {
  "co-sem-012": "document>html[0]",
  "co-sem-014": "document>html[0]",
  "co-sem-107": "testid:address-form>div[0]>div[5]>label[0]>span[0]>#text[0]",
  "co-sem-108": "testid:address-form>div[0]>div[7]>label[0]>span[0]>#text[0]",
  "co-sem-109": "testid:address-form>div[0]>div[3]>label[0]>span[0]>#text[0]",
}
TRACK_A_INDEX = (
  ROOT / "extension/artifact_validation/review-evidence/"
  "checkout-batch2-18-formal-review/checkpoint-index.json"
)
TRACK_B_INDEX = (
  ROOT / "extension/artifact_validation/review-evidence/"
  "checkout-batch2-manual-contracts/manual-contract-index.json"
)


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _index() -> dict:
  return _json(INDEX)


def test_checkpoint_is_provisional_complete_and_preserves_prior_tracks() -> None:
  index = _index()
  assert index["schema_version"] == "checkout-batch2-track-c-target-mapping-checkpoint-v1"
  assert index["status"] == "provisional-contracts-pending-independent-review"
  assert index["case_ids"] == list(CASES)
  assert index["case_count"] == len(set(index["case_ids"])) == 5
  assert set(index["cases"]) == set(CASES)
  assert index["preserved_checkpoints"] == {
    "track_a_index_sha256": _sha256(TRACK_A_INDEX),
    "track_b_index_sha256": _sha256(TRACK_B_INDEX),
  }
  assert index["boundaries"] == {
    "formal_approvals_created": False,
    "active_policy_modified": False,
    "browser_acquisition_performed": False,
    "candidate_generation_performed": False,
    "llm_judgment_performed": False,
  }


@pytest.mark.parametrize("case_id", CASES)
def test_contract_identity_recovery_and_bounded_evidence(case_id: str) -> None:
  item = _index()["cases"][case_id]
  contract_path = CONTRACTS / f"{case_id}.json"
  contract = _json(contract_path)
  assert _sha256(contract_path) == item["contract"]["sha256"]
  assert contract["draft_review"]["status"] == "review-pending"
  assert contract["draft_review"]["formal_approval_created"] is False
  assert contract["draft_review"]["seeded_artifact_consulted"] is True
  assert contract["draft_review"]["clean_first_provenance_claimed"] is False
  assert contract["mutation_targets"] == [TARGETS[case_id]]
  assert item["target_declaration"]["authorized_dom_path"] == TARGETS[case_id]
  assert item["candidate"]["primary_cardinality"] == 1
  assert item["candidate"]["clean_recovery"] == "0/1"
  assert item["candidate"]["seeded_recovery"] == "1/1"
  assert item["strict_mutation_isolation"] == Status.PASS.value
  assert item["controls"] == "NOT_CONFIGURED"
  assert item["llm_confirmation_performed"] is False

  runs = PACKAGE / "observed-runs-v1" / case_id
  for role in ("clean", "seeded"):
    retained = item["retained_runs"][role]
    run = runs / role
    assert retained["file_count"] == len(retained["files"]) == 8
    assert retained["tree_sha256"] == tree_sha256(run)
    for file in retained["files"]:
      assert _sha256(run / file["path"]) == file["sha256"]
  report = validate_case(
    runs / "clean", runs / "seeded", contract_from_dict(contract))
  assert report["overall_status"] == Status.PASS.value, report
  assert report["missing_evidence"] == []
  assert report["unexpected_differences"] == []


def _tamper_seeded(tmp_path: Path, case_id: str, old: str, new: str) -> Path:
  source = PACKAGE / "observed-runs-v1" / case_id / "seeded"
  destination = tmp_path / case_id / hashlib.sha256(new.encode()).hexdigest()[:10]
  shutil.copytree(source, destination)
  state = _index()["cases"][case_id]["state"]["seeded"]
  dom = destination / "states" / state / "dom.html"
  text = dom.read_text(encoding="utf-8")
  assert text.count(old) == 1
  dom.write_text(text.replace(old, new, 1), encoding="utf-8")
  return destination


@pytest.mark.parametrize("case_id,list_id", [
  ("co-sem-012", "product-list"),
  ("co-sem-014", "cart-list"),
])
def test_language_targets_reject_unrelated_root_page_and_context_changes(
  tmp_path: Path, case_id: str, list_id: str,
) -> None:
  contract = contract_from_dict(_json(CONTRACTS / f"{case_id}.json"))
  clean = PACKAGE / "observed-runs-v1" / case_id / "clean"
  probes = (
    ('<html lang="en">', '<html lang="en" data-probe="true">'),
    ("<body>", '<body data-probe="true">'),
    (f'data-testid="{list_id}"', f'data-testid="{list_id}" data-probe="true"'),
  )
  for old, new in probes:
    seeded = _tamper_seeded(tmp_path, case_id, old, new)
    assert validate_case(clean, seeded, contract)["overall_status"] == Status.FAIL.value


@pytest.mark.parametrize("case_id,control", [
  ("co-sem-107", "address-country"),
  ("co-sem-108", "address-delivery-instructions"),
  ("co-sem-109", "address-city"),
])
def test_label_targets_reject_other_label_input_and_form_changes(
  tmp_path: Path, case_id: str, control: str,
) -> None:
  contract = contract_from_dict(_json(CONTRACTS / f"{case_id}.json"))
  clean = PACKAGE / "observed-runs-v1" / case_id / "clean"
  probes = (
    ('<label for="address-fullName">',
     '<label for="address-fullName" data-probe="true">'),
    (f'data-testid="{control}"', f'data-testid="{control}" data-probe="true"'),
    ('data-testid="address-form"', 'data-testid="address-form" data-probe="true"'),
  )
  for old, new in probes:
    seeded = _tamper_seeded(tmp_path, case_id, old, new)
    assert validate_case(clean, seeded, contract)["overall_status"] == Status.FAIL.value


@pytest.mark.parametrize("case_id", CASES)
def test_incorrect_target_state_is_rejected(case_id: str) -> None:
  value = copy.deepcopy(_json(CONTRACTS / f"{case_id}.json"))
  value["states"][0]["clean_state"] = "state_0000"
  value["states"][0]["seeded_state"] = "state_0000"
  runs = PACKAGE / "observed-runs-v1" / case_id
  report = validate_case(runs / "clean", runs / "seeded", contract_from_dict(value))
  assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value


def test_label_paths_preserve_control_associations() -> None:
  associations = {
    "co-sem-107": ("address-country", "Country/region", "State"),
    "co-sem-108": (
      "address-deliveryInstructions", "Delivery instructions", "Street address"),
    "co-sem-109": ("address-city", "City", "State"),
  }
  for case_id, (control_id, clean_text, seeded_text) in associations.items():
    contract = _json(CONTRACTS / f"{case_id}.json")
    difference = contract["states"][0]["dom_differences"]
    assert difference == [{
      "path": TARGETS[case_id],
      "kind": "text",
      "field": "value",
      "clean": clean_text,
      "seeded": seeded_text,
    }]
    for role in ("clean", "seeded"):
      state = _index()["cases"][case_id]["state"][role]
      dom = (PACKAGE / "observed-runs-v1" / case_id / role / "states" /
             state / "dom.html").read_text(encoding="utf-8")
      assert f'<label for="{control_id}">' in dom
      assert f'id="{control_id}"' in dom


def test_current_policy_selects_track_c_without_rewriting_historical_results() -> None:
  status = _json(ROOT / "extension/artifact_validation/implemented-current-policy-status.json")
  plan = _json(ROOT / "extension/artifact_validation/current-policy-validation-plan.json")
  active = {
    item["case_id"] for item in current_policy_validation.build_combined_manifest(plan)["cases"]
  }
  assert set(CASES).issubset(active)
  assert status["implemented_case_count"] == 233
  assert status["status_counts"] == {
    "PASS": 231,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 2,
    "UNCONTRACTED": 0,
  }
  active_record = _json(
    ROOT / "extension/artifact_validation/"
    "booking-33-artifact-policy-activation-results.json")
  serialized = json.dumps(active_record, sort_keys=True)
  assert all(case_id not in serialized for case_id in CASES)
