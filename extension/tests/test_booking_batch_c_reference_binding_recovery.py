from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.current_policy_validation import build_combined_manifest
from extension.tools.graph_reference_approvals import (
  VALID_STATUS,
  validate_approval_files,
)
from extension.tools.validate_artifact_contracts import (
  ManifestIntegrityError,
  validate_manifest,
)


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension/artifact_validation"
BATCH_C = PACKAGE / "review-evidence/booking-14-contract-recovery/batch-c"
CHECKPOINT = BATCH_C / "reference-binding-recovery"
APPROVALS = BATCH_C / "reference-authoritative-approval"
REFERENCE_PACKAGE = Path(
  r"D:\Thesis\checkpoint-reviews\accessgraph-booking-batch-c-four-"
  r"destination-references-4c1559c2-v1")
ARTIFACT_ROOT = Path(
  r"D:\Thesis\checkpoint-reviews\accessgraph-booking-50-preparation-"
  r"ce5a0a10-v1\work")
CASES = ("bs-sem-115", "bs-sem-124")
REFERENCES = {
  "bs-sem-115": {
    "clean": "booking-bs-sem-115-clean-schedule",
    "seeded": "booking-bs-sem-115-clean-services",
  },
  "bs-sem-124": {
    "clean": "booking-bs-sem-124-clean-confirmation",
    "seeded": "booking-bs-sem-124-clean-details",
  },
}
APPROVAL_DIGESTS = {
  "booking-bs-sem-115-clean-schedule": (
    "c45bc381bede67deda3029e9f5162c15a647130613c6f01c1ec8791d23415620"),
  "booking-bs-sem-115-clean-services": (
    "d2ed8701c31269130399ad1f939221127c36afde15f27fee77dbf0daf3b916a7"),
  "booking-bs-sem-124-clean-confirmation": (
    "6f04c872619737ed7fc766e485cf6006060668280bf0c9ca0dd80dea417fd77e"),
  "booking-bs-sem-124-clean-details": (
    "d2894d064189879fc08d56ae4678fabcad3cadeb43972f040d5b5ff7dcf78ed7"),
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _approval_path(reference_id: str) -> Path:
  return APPROVALS / f"{reference_id}-authoritative-approval.json"


def _validate(output_dir: Path | None = None, *, manifest: Path | None = None,
              recipes: Path | None = None) -> dict:
  return validate_manifest(
    manifest or CHECKPOINT / "manifest.json",
    ARTIFACT_ROOT,
    CASES,
    output_dir=output_dir,
    graph_reference_root=REFERENCE_PACKAGE / "payload/references",
    graph_recipes_path=recipes or CHECKPOINT / "acquisition-recipes.json",
    graph_requirements_path=CHECKPOINT / "prospective-graph-requirements.json",
    tracker_path=CHECKPOINT / "prospective-tracker.csv",
    graph_inventory_path=PACKAGE / "remaining-case-inventory.json",
    graph_recipe_root=CHECKPOINT,
    checkout_tracker_path=CHECKPOINT / "prospective-tracker.csv",
  )


def test_four_reference_approvals_are_exact_and_authoritative() -> None:
  paths = []
  for case_id in CASES:
    for reference_id in REFERENCES[case_id].values():
      path = _approval_path(reference_id)
      assert _sha(path) == APPROVAL_DIGESTS[reference_id]
      paths.append(path)
  results = validate_approval_files(paths, repo_root=ROOT)
  assert len(results) == 4
  assert {result["status"] for result in results} == {VALID_STATUS}
  assert {result["reference_id"] for result in results} == set(
    APPROVAL_DIGESTS)


def test_prospective_requirements_exactly_bind_contracts_and_references() -> None:
  requirements = _json(CHECKPOINT / "prospective-graph-requirements.json")
  manifest = _json(CHECKPOINT / "manifest.json")
  assert [item["case_id"] for item in requirements["cases"]] == list(CASES)
  assert [item["case_id"] for item in manifest["cases"]] == list(CASES)
  for requirement, entry in zip(requirements["cases"], manifest["cases"]):
    case_id = requirement["case_id"]
    contract = _json((CHECKPOINT / entry["contract"]).resolve())
    assert requirement["strategy"] == "paired_transition_invariants"
    assert requirement["destination_relation"] == "different"
    assert requirement["destination_references"] == REFERENCES[case_id]
    assert entry["destination_references"] == REFERENCES[case_id]
    assert requirement["source"] == {
      "clean_state": contract["transition"]["source_clean_state"],
      "seeded_state": contract["transition"]["source_seeded_state"],
      "route": contract["states"][0]["expected_route"],
      "canonical_state": contract["states"][0]["expected_canonical_state"],
    }
    for side in ("clean", "seeded"):
      expected = contract["transition"][side]
      observed = requirement[f"{side}_destination"]
      assert observed == {
        "state": expected["destination_state"],
        "route": expected["expected_route"],
        "canonical_state": expected["expected_canonical_state"],
        "url": expected["expected_url"],
        "trigger": expected["trigger"],
      }
  confirmation = requirements["cases"][1]["clean_destination"]
  assert "canonical_state" in confirmation
  assert confirmation["canonical_state"] is None


def test_production_validator_consumes_prospective_bindings(tmp_path: Path) -> None:
  summary = _validate(tmp_path)
  assert summary["case_count"] == 2
  assert summary["status_counts"] == {
    "PASS": 0,
    "FAIL": 2,
    "INSUFFICIENT_EVIDENCE": 0,
    "NOT_APPLICABLE": 0,
  }
  assert summary["cases"] == {case_id: "FAIL" for case_id in CASES}
  for case_id in CASES:
    report = _json(tmp_path / f"{case_id}.json")
    assert report["batch_status"] == "FAIL"
    assert report["transition"]["status"] == "PASS"
    assert report["destination_isolation"]["status"] == "FAIL"
    assert report["destination_isolation"]["clean"]["status"] == "PASS"
    assert report["destination_isolation"]["seeded"]["status"] == "PASS"
    assert report["destination_isolation"]["reference_comparison"]["status"] == (
      "FAIL")
    references = report["destination_graph_references"]
    assert set(references) == {"clean", "seeded"}
    assert {item["status"] for item in references.values()} == {"PASS"}


def test_cross_case_reference_substitution_is_rejected(tmp_path: Path) -> None:
  manifest = copy.deepcopy(_json(CHECKPOINT / "manifest.json"))
  for item in manifest["cases"]:
    item["contract"] = str((CHECKPOINT / item["contract"]).resolve())
  manifest["cases"][0]["destination_references"]["clean"] = (
    REFERENCES["bs-sem-124"]["clean"])
  path = tmp_path / "substituted-manifest.json"
  path.write_text(json.dumps(manifest), encoding="utf-8")
  with pytest.raises(
      ManifestIntegrityError,
      match="contradict authoritative requirements",
  ):
    _validate(manifest=path)


def test_tracked_results_match_the_production_summary() -> None:
  summary = _json(CHECKPOINT / "production-validation/summary.json")
  assert summary["case_count"] == 2
  assert summary["status_counts"]["PASS"] == 0
  assert summary["status_counts"]["FAIL"] == 2
  assert summary["cases"] == {case_id: "FAIL" for case_id in CASES}
  for case_id in CASES:
    report = _json(CHECKPOINT / f"production-validation/{case_id}.json")
    assert report["overall_status"] == "FAIL"
    assert report["batch_status"] == "FAIL"
    assert report["missing_evidence"] == []
    assert all(
      item["status"] == "PASS"
      for item in report["destination_graph_references"].values())


def test_historical_checkpoint_and_active_policy_remain_unchanged() -> None:
  historical = _json(BATCH_C / "checkpoint-index.json")
  assert historical["technical_validation_summary"] == {
    "case_count": 2,
    "pass": 0,
    "fail": 0,
    "insufficient_evidence": 2,
    "transition_pass": 2,
    "destination_invariant_pass": 2,
    "destination_reference_complete": 0,
  }
  for case_id in CASES:
    contract = _json(BATCH_C / f"contracts/{case_id}.json")
    assert contract["draft_review"]["preparation_validation"]["status"] == (
      "INSUFFICIENT_EVIDENCE")

  active_requirements = _json(PACKAGE / "graph-validation-requirements.json")
  assert len(active_requirements["cases"]) == 35
  assert set(CASES).isdisjoint(
    item["case_id"] for item in active_requirements["cases"])
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  configured_references = {
    reference_id
    for source in plan["reference_sources"]
    for reference_id in source["references"]
  }
  assert len(configured_references) == 54
  assert set(APPROVAL_DIGESTS).isdisjoint(configured_references)
  combined = build_combined_manifest(plan)
  assert len(plan["active_manifests"]) == 174
  assert len(combined["cases"]) == 286
  assert set(CASES).isdisjoint(item["case_id"] for item in combined["cases"])


def test_checkpoint_index_digests_are_complete() -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")
  assert index["case_ids"] == list(CASES)
  assert index["summary"]["technical_pass_count"] == 0
  assert index["summary"]["technical_fail_count"] == 2
  assert index["summary"]["aggregate_recovered_count"] == 12
  for entry in index["files"]:
    path = ROOT / entry["path"]
    assert path.is_file()
    assert _sha(path) == entry["sha256"]
