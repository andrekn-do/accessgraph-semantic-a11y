from __future__ import annotations

import copy
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension/artifact_validation"
CHECKPOINT = PACKAGE / "review-evidence/checkout-batch4-group3-provisional"
CASES = {
  "co-sem-060": {
    "taxonomy": "page-title-not-descriptive",
    "candidate": "cand_55322c17c330",
    "element": None,
    "state": "state_0003",
    "route": "/checkout/payment",
    "canonical": "CO-S004",
    "path": "document>html[0]>head[0]>title[0]>#text[0]",
    "clean": "Payment | Brightlane Checkout",
    "seeded": "Shipping address | Brightlane Checkout",
  },
  "co-sem-087": {
    "taxonomy": "form-label-mismatch",
    "candidate": "cand_f0ae1db34f5a",
    "element": "e_881e4981",
    "state": "state_0002",
    "route": "/checkout/address",
    "canonical": "CO-S003",
    "path": "testid:address-form>div[0]>div[1]>label[0]>span[0]>#text[0]",
    "clean": "Email",
    "seeded": "Full name",
  },
  "co-sem-088": {
    "taxonomy": "form-label-mismatch",
    "candidate": "cand_328b7a43d0b0",
    "element": "e_ad4adaaf",
    "state": "state_0003",
    "route": "/checkout/payment",
    "canonical": "CO-S004",
    "path": "testid:payment-form>fieldset[0]>div[0]>div[1]>label[0]>span[0]>#text[0]",
    "clean": "Card number",
    "seeded": "Street address",
  },
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> tuple[int, int, str]:
  files = sorted(
    (path for path in root.rglob("*") if path.is_file()),
    key=lambda path: path.relative_to(root).as_posix(),
  )
  records = [
    {"path": path.relative_to(root).as_posix(), "sha256": _sha(path)}
    for path in files
  ]
  tree = hashlib.sha256(json.dumps(
    records, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
  return len(files), sum(path.stat().st_size for path in files), tree


def _case(case_id: str) -> tuple[dict, dict, Path, Path]:
  item = _json(CHECKPOINT / "checkpoint-index.json")["cases"][case_id]
  contract = _json(ROOT / item["contract"]["path"])
  runs = CHECKPOINT / "observed-runs-v1" / case_id
  return item, contract, runs / "clean", runs / "seeded"


def _candidate_errors(item: dict, expected: dict) -> list[str]:
  candidate = item.get("candidate", {})
  errors = []
  if item.get("taxonomy") != expected["taxonomy"]:
    errors.append("taxonomy")
  if candidate.get("ids") != [expected["candidate"]]:
    errors.append("candidate identity")
  if candidate.get("semantic_element_id") != expected["element"]:
    errors.append("semantic element identity")
  for field in ("expected_cardinality", "raw_match_cardinality",
                "unique_candidate_cardinality"):
    if candidate.get(field) != 1:
      errors.append(field)
  if candidate.get("clean_recovery") != "0/1":
    errors.append("clean recovery")
  if candidate.get("seeded_recovery") != "1/1":
    errors.append("seeded recovery")
  return errors


def test_checkpoint_membership_provenance_and_inactive_boundaries() -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")
  assert index["case_ids"] == list(CASES)
  assert index["case_count"] == 3
  assert index["readme_sha256"] == _sha(CHECKPOINT / "README.md")
  assert index["source_packages"]["acquisition"]["package_manifest_sha256"] == (
    "329308b7d6930f224469f1ba24fae7a17eb6cd8f78fafd6d56868fba1e3d9b8e")
  assert index["source_packages"]["original_offline_validation"][
    "package_manifest_sha256"] == (
      "b56c43c90caee55c232ab50d45b008771464991f2692d60b28cc133afe51e1a4")
  assert index["source_packages"]["corrected_isolation"]["package_manifest_sha256"] == (
    "c63773c42cbb4be9af6e7bb14eea79c8cb082c524858be3c0a9371d4d9c77809")
  assert index["shared_clean"]["physical_acquisition_count"] == 1
  assert index["shared_clean"]["bounded_per_case_copies"] == 3
  assert set(index["shared_clean"]["state_specific_bounded_clean_trees"]) == {
    "state_0002", "state_0003"}
  assert index["boundaries"] == {
    "formal_approvals_created": False,
    "active_policy_modified": False,
    "production_validator_modified": False,
    "llm_judgment_performed": False,
  }


@pytest.mark.parametrize("case_id", CASES)
def test_contract_identity_bounded_evidence_and_positive_validation(case_id: str) -> None:
  expected = CASES[case_id]
  item, contract, clean, seeded = _case(case_id)
  assert _sha(ROOT / item["contract"]["path"]) == item["contract"]["sha256"]
  assert _candidate_errors(item, expected) == []
  assert contract["schema_version"] == "artifact-isolation-contract-v1"
  assert contract["case_id"] == case_id
  assert contract["draft_review"]["status"] == "review-pending"
  assert contract["draft_review"]["formal_approval_created"] is False
  assert contract["draft_review"]["preparation_validation"] == {
    "status": "PASS",
    "source": "verified-checkout-batch4-group3-offline-and-correction-v1",
    "dom_isolation": "PASS",
    "ax_isolation": "PASS",
  }
  state = contract["states"][0]
  assert (state["clean_state"], state["seeded_state"]) == (
    expected["state"], expected["state"])
  assert state["expected_route"] == expected["route"]
  assert state["expected_canonical_state"] == expected["canonical"]
  assert contract["mutation_targets"] == [expected["path"]]
  assert state["dom_differences"] == [{
    "path": expected["path"], "kind": "text", "field": "value",
    "clean": expected["clean"], "seeded": expected["seeded"],
  }]
  for side, run in (("clean", clean), ("seeded", seeded)):
    retained = item["retained_runs"][side]
    assert _inventory(run) == (
      retained["file_count"], retained["size_bytes"], retained["tree_sha256"])
  report = validate_case(clean, seeded, contract_from_dict(contract))
  assert report["overall_status"] == Status.PASS.value, report
  assert report["dom_isolation_result"]["status"] == Status.PASS.value
  assert report["ax_isolation_result"]["status"] == Status.PASS.value
  assert report["unexpected_differences"] == []


def test_page_title_and_label_target_semantics_are_exact() -> None:
  page_item, page_contract, _, _ = _case("co-sem-060")
  assert page_item["semantic_target"] == {
    "kind": "page-level-document-title",
    "semantic_element_id": None,
    "element_id_intentionally_absent": True,
    "candidate_primary": {
      "url": "http://127.0.0.1:56530/checkout/payment",
      "title": "Shipping address | Brightlane Checkout",
      "document_lang": "en",
      "html_lang": "en",
    },
    "ax_snapshots_equal": True,
    "synthetic_ax_difference_declared": False,
  }
  assert page_contract["states"][0]["ax_replacements"] == []

  for case_id, control_id, label_for in (
    ("co-sem-087", "address-email", "address-email"),
    ("co-sem-088", "payment-cardNumber", "payment-cardNumber"),
  ):
    item, contract, _, seeded = _case(case_id)
    target = item["semantic_target"]
    assert target["control"]["id"] == control_id
    assert target["associated_label"]["for_value"] == label_for
    assert target["associated_label"]["method"] == "for"
    assert target["associated_label"]["relationship"] == "labels"
    dom = (seeded / f"states/{CASES[case_id]['state']}/dom.html").read_text(
      encoding="utf-8")
    assert f'<label for="{label_for}"><span>{CASES[case_id]["seeded"]}</span>' in dom
    assert f'<input id="{control_id}"' in dom
    assert len(contract["states"][0]["ax_replacements"]) == 1


def test_original_isolation_history_and_correction_are_not_conflated() -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")
  assert index["cases"]["co-sem-060"]["offline_validation"][
    "original_overall_isolation"] == "PASS"
  for case_id in ("co-sem-087", "co-sem-088"):
    history = index["cases"][case_id]["offline_validation"]
    assert history["original_overall_isolation"] == "INSUFFICIENT_EVIDENCE"
    assert history["corrected_overall_isolation"] == "PASS"
    assert "label-target-corrections" in history["corrected_isolation_report_path"]


@pytest.mark.parametrize("case_id", CASES)
def test_wrong_candidate_cardinality_identity_state_and_missing_evidence_reject(
  case_id: str, tmp_path: Path,
) -> None:
  expected = CASES[case_id]
  item, contract, clean, seeded = _case(case_id)
  wrong_id = copy.deepcopy(item)
  wrong_id["candidate"]["ids"] = ["cand_unrelated"]
  assert "candidate identity" in _candidate_errors(wrong_id, expected)
  duplicate = copy.deepcopy(item)
  duplicate["candidate"]["unique_candidate_cardinality"] = 2
  assert "unique_candidate_cardinality" in _candidate_errors(duplicate, expected)

  wrong_state = copy.deepcopy(contract)
  wrong_state["states"][0]["clean_state"] = "state_9999"
  wrong_state["states"][0]["seeded_state"] = "state_9999"
  assert validate_case(
    clean, seeded, contract_from_dict(wrong_state))["overall_status"] != "PASS"

  wrong_route = copy.deepcopy(contract)
  wrong_route["states"][0]["expected_route"] = "/unrelated"
  assert validate_case(
    clean, seeded, contract_from_dict(wrong_route))["overall_status"] != "PASS"

  clean_copy = tmp_path / "clean"
  seeded_copy = tmp_path / "seeded"
  shutil.copytree(clean, clean_copy)
  shutil.copytree(seeded, seeded_copy)
  (seeded_copy / f"states/{expected['state']}/dom.html").unlink()
  assert validate_case(
    clean_copy, seeded_copy, contract_from_dict(contract))["overall_status"] != "PASS"


@pytest.mark.parametrize("case_id", CASES)
def test_wrong_or_missing_authorized_dom_difference_rejects(case_id: str) -> None:
  _, contract, clean, seeded = _case(case_id)
  missing = copy.deepcopy(contract)
  missing["states"][0]["dom_differences"] = []
  assert validate_case(
    clean, seeded, contract_from_dict(missing))["overall_status"] != "PASS"
  wrong = copy.deepcopy(contract)
  wrong["states"][0]["dom_differences"][0]["seeded"] = "Unrelated value"
  assert validate_case(
    clean, seeded, contract_from_dict(wrong))["overall_status"] != "PASS"
  wrong_path = copy.deepcopy(contract)
  wrong_path["mutation_targets"] = ["document>html[0]>body[0]>#text[0]"]
  wrong_path["states"][0]["dom_differences"][0]["path"] = (
    "document>html[0]>body[0]>#text[0]")
  assert validate_case(
    clean, seeded, contract_from_dict(wrong_path))["overall_status"] != "PASS"


@pytest.mark.parametrize("case_id", CASES)
def test_unrelated_seeded_dom_mutation_rejects(case_id: str, tmp_path: Path) -> None:
  _, contract, clean_source, seeded_source = _case(case_id)
  clean = tmp_path / "clean"
  seeded = tmp_path / "seeded"
  shutil.copytree(clean_source, clean)
  shutil.copytree(seeded_source, seeded)
  dom = seeded / f"states/{CASES[case_id]['state']}/dom.html"
  content = dom.read_text(encoding="utf-8")
  assert "Brightlane Shop" in content
  dom.write_text(content.replace("Brightlane Shop", "Unrelated Shop", 1), encoding="utf-8")
  report = validate_case(clean, seeded, contract_from_dict(contract))
  assert report["overall_status"] == "FAIL"


@pytest.mark.parametrize(
  ("case_id", "association"),
  (("co-sem-087", "address-email"), ("co-sem-088", "payment-cardNumber")),
)
def test_broken_label_control_association_rejects(
  case_id: str, association: str, tmp_path: Path,
) -> None:
  _, contract, clean_source, seeded_source = _case(case_id)
  clean = tmp_path / "clean"
  seeded = tmp_path / "seeded"
  shutil.copytree(clean_source, clean)
  shutil.copytree(seeded_source, seeded)
  dom = seeded / f"states/{CASES[case_id]['state']}/dom.html"
  content = dom.read_text(encoding="utf-8")
  original = f'<label for="{association}">'
  assert original in content
  dom.write_text(content.replace(original, '<label for="unrelated-control">', 1),
                 encoding="utf-8")
  report = validate_case(clean, seeded, contract_from_dict(contract))
  assert report["overall_status"] == "FAIL"


def test_json_control_bytes_active_policy_and_approval_exclusion() -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")
  added_text = [CHECKPOINT / "README.md", CHECKPOINT / "checkpoint-index.json"]
  added_text.extend(ROOT / index["cases"][case_id]["contract"]["path"] for case_id in CASES)
  for path in added_text:
    data = path.read_bytes()
    assert not any(byte < 32 and byte not in {9, 10, 13} for byte in data), path
    if path.suffix == ".json":
      json.loads(data.decode("utf-8"))

  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  active = set()
  for relative in plan["active_manifests"]:
    manifest = _json(PACKAGE / relative)
    active.update(item["case_id"] for item in manifest["cases"])
  assert not active & set(CASES)
  for case_id in CASES:
    assert not list(PACKAGE.glob(f"*{case_id}*review.json"))
