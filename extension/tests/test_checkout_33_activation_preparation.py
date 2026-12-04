from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from pathlib import Path

import pytest

from extension.tools import current_policy_validation as current_policy
from extension.tools.validate_artifact_contracts import ManifestIntegrityError


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
PLAN_PATH = PACKAGE / "current-policy-validation-plan.json"
STATUS_PATH = PACKAGE / "implemented-current-policy-status.json"
RESULTS_253_PATH = (
  PACKAGE / "checkout-batch4-20-artifact-policy-activation-results.json")
CHECKPOINT = (
  PACKAGE / "review-evidence" / "checkout-33-activation-preparation")

PLAN_SHA256 = "db3d8476d80fd9f93418b527b1b4d754aa0adbfbb5e3a0515bdeaaace93b83d7"
RESULTS_253_SHA256 = (
  "2579c4629df5855bef3a1540743f9dee5eb4a2c081f088526104c6dd9508f096")
BASELINE_MANIFEST_PREFIX_SHA256 = (
  "c7a1850b193c0438c12e5586055cb8f0366fec52224b18fb0a9cb20a94335dde")
BASELINE_CASE_CONFIG_SHA256 = (
  "2d7d2dbcc048b29f293e820149710df86e96fb3f0e224d4d731b4d1cacbf248d")
REFERENCE_SOURCES_SHA256 = (
  "056e9cb404753c765da85dcd7a81477d8c1782fb19660a3b7f8a6087e526befa")
TRANSFORMED_REFERENCES_SHA256 = (
  "08fadb8e086343f658082b6ada7cd3026932a3ea4586a0abfb7fc2887303bdd5")
GRAPH_REQUIREMENTS_SHA256 = (
  "dbf1fb7056e72114e3f9c3a85028ed73c1613c259f12f59467f6032a64503598")
APPROVAL_INVENTORY_SHA256 = (
  "5aabe9e9ecd58218f620e284dc99348f56ac57a99d23a3f3643507a335e99456")

CASES = (
  "co-sem-006", "co-sem-007", "co-sem-008", "co-sem-009", "co-sem-010",
  "co-sem-011", "co-sem-016", "co-sem-017", "co-sem-028", "co-sem-029",
  "co-sem-031", "co-sem-032", "co-sem-035", "co-sem-036", "co-sem-037",
  "co-sem-038", "co-sem-041", "co-sem-042", "co-sem-044", "co-sem-045",
  "co-sem-053", "co-sem-055", "co-sem-056", "co-sem-058", "co-sem-059",
  "co-sem-066", "co-sem-095", "co-sem-113", "co-sem-114", "co-sem-097",
  "co-sem-112", "co-sem-129", "co-sem-139",
)
MANIFESTS = tuple(
  f"checkout-{case_id}-reviewed-proposal-manifest.json" for case_id in CASES)


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _canonical_sha(value: object) -> str:
  payload = json.dumps(
    value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
  ).encode("utf-8")
  return hashlib.sha256(payload).hexdigest()


def _plan() -> dict:
  return _json(PLAN_PATH)


def _assert_case_configurations(manifest: dict) -> list[dict]:
  entries = manifest["cases"]
  ids = [entry["case_id"] for entry in entries]
  assert len(entries) == len(set(ids)) == 286
  assert _canonical_sha(entries[:253]) == BASELINE_CASE_CONFIG_SHA256, (
    "original 253 case configuration digest changed")
  assert tuple(ids[253:]) == CASES
  assert not set(ids[:253]).intersection(CASES)
  assert "co-sem-092" not in ids
  return entries


def _checkout_approval_records() -> list[dict[str, str]]:
  records = []
  owners = set()
  for path in sorted(PACKAGE.glob("*.json"), key=lambda item: item.name):
    try:
      review = _json(path)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
      continue
    if review.get("schema_version") != "artifact-contract-review-v1":
      continue
    contracts = review.get("reviewed_contracts")
    if not isinstance(contracts, list) or not contracts:
      continue
    case_ids = [
      item.get("case_id") for item in contracts if isinstance(item, dict)]
    if not case_ids or any(
      not isinstance(case_id, str) or not case_id.startswith("co-sem-")
      for case_id in case_ids
    ):
      continue
    assert len(case_ids) == 1
    case_id = case_ids[0]
    assert case_id not in owners
    assert review["verdict"] == "PASS"
    assert review["source_review_verdict"] == (
      "PASS_WITH_DOCUMENTED_LIMITATIONS")
    owners.add(case_id)
    records.append({
      "case_id": case_id,
      "filename": path.name,
      "sha256": _sha(path),
    })
  return records


def _approval_inventory_sha(records: list[dict[str, str]]) -> str:
  payload = "".join(
    f"{item['filename']}\t{item['sha256']}\n" for item in records
  ).encode("utf-8")
  return hashlib.sha256(payload).hexdigest()


def _assert_activation_plan(
  plan: dict, requirements: dict | None = None,
) -> dict:
  assert len(plan["active_manifests"]) == 174
  assert len(plan["active_manifests"]) == len(set(plan["active_manifests"]))
  assert tuple(plan["active_manifests"][-len(MANIFESTS):]) == MANIFESTS
  assert _canonical_sha(plan["active_manifests"][:141]) == (
    BASELINE_MANIFEST_PREFIX_SHA256)
  assert _canonical_sha(plan["reference_sources"]) == REFERENCE_SOURCES_SHA256
  assert _canonical_sha(plan["transformed_references"]) == (
    TRANSFORMED_REFERENCES_SHA256)
  assert sum(len(item["references"]) for item in plan["reference_sources"]) == 54

  manifest = current_policy.build_combined_manifest(plan)
  _assert_case_configurations(manifest)

  requirements = (
    current_policy.load_graph_validation_requirements()
    if requirements is None else requirements)
  assert len(requirements) == 35
  assert _canonical_sha(requirements) == GRAPH_REQUIREMENTS_SHA256
  return manifest


def test_exact_policy_identity_and_selection_delta() -> None:
  assert _sha(PLAN_PATH) == PLAN_SHA256
  _assert_activation_plan(_plan())


@pytest.mark.parametrize("case_id", CASES)
def test_each_added_case_has_an_authoritative_pass_binding(case_id: str) -> None:
  review_path = PACKAGE / f"checkout-{case_id}-review.json"
  manifest_path = PACKAGE / f"checkout-{case_id}-reviewed-proposal-manifest.json"
  review = _json(review_path)
  manifest = _json(manifest_path)

  assert review["schema_version"] == "artifact-contract-review-v1"
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert review["manifest"] == manifest_path.name
  assert len(manifest["cases"]) == 1
  entry = manifest["cases"][0]
  assert entry["case_id"] == case_id
  contract = PACKAGE / entry["contract"]
  assert review["reviewed_contracts"] == [{
    "case_id": case_id,
    "sha256": _sha(contract),
  }]
  mapping = ROOT / review["evidence_binding"]["mapping_path"]
  assert review["evidence_binding"]["mapping_sha256"] == _sha(mapping)
  assert _json(mapping)["status"] == "inactive"


def test_checkout_approval_inventory_and_exclusion() -> None:
  checkpoint = _json(CHECKPOINT / "checkpoint-index.json")
  records = _checkout_approval_records()
  assert len(records) == 107
  assert len({item["case_id"] for item in records}) == 107
  assert _approval_inventory_sha(records) == APPROVAL_INVENTORY_SHA256
  assert checkpoint["preserved_configuration"][
    "checkout_approval_inventory_sha256"] == APPROVAL_INVENTORY_SHA256

  mutated = deepcopy(records)
  mutated[0]["sha256"] = "0" * 64
  assert len({item["case_id"] for item in mutated}) == 107
  assert _approval_inventory_sha(mutated) != APPROVAL_INVENTORY_SHA256
  assert not (PACKAGE / "checkout-co-sem-092-review.json").exists()
  assert "checkout-co-sem-092-reviewed-proposal-manifest.json" not in (
    _plan()["active_manifests"])


def test_reciprocal_and_semantic_limitations_are_preserved() -> None:
  reciprocal_097 = _json(PACKAGE / "checkout-co-sem-097-review.json")
  reciprocal_112 = _json(PACKAGE / "checkout-co-sem-112-review.json")
  language = _json(PACKAGE / "checkout-co-sem-129-review.json")
  captions = _json(PACKAGE / "checkout-co-sem-139-review.json")

  for review in (reciprocal_097, reciprocal_112):
    binding = review["evidence_binding"]
    assert binding["candidate_cardinality"] == 2
    assert binding["seeded_recovery"] == "2/2"
    assert len(binding["candidate_bindings"]) == 2

  language_behavior = language["evidence_binding"]["case_specific_evidence"]
  assert language_behavior["seeded_behavior"]["document_language"] == "en"
  assert language_behavior["seeded_behavior"]["visible_content_language"] == (
    "English")

  provenance = captions["formal_assessment_provenance"]
  media = captions["evidence_binding"]["media_binding"]
  assert provenance["confidence"] == "MODERATE"
  assert provenance["independent_audio_verification"] is False
  assert media["reference_source"] == "supervisor_provided"
  assert media["cue_index"] == 4
  assert (media["start_time"], media["end_time"]) == (13.4, 16.8)
  assert "Review" in media["clean_text"]
  assert "Cart" in media["seeded_text"]


def test_historical_result_and_prospective_boundary_are_preserved() -> None:
  result = _json(RESULTS_253_PATH)
  status = _json(STATUS_PATH)
  checkpoint = _json(CHECKPOINT / "checkpoint-index.json")
  content = (PACKAGE / "README.md").read_text(encoding="utf-8")

  assert _sha(RESULTS_253_PATH) == RESULTS_253_SHA256
  assert result["active_policy_binding"]["active_case_count"] == 253
  assert result["post_activation_validation"]["cohort_result"][
    "status_counts"] == {
      "PASS": 251,
      "FAIL": 0,
      "INSUFFICIENT_EVIDENCE": 2,
      "NOT_APPLICABLE": 0,
    }
  assert status["implemented_case_count"] == 286
  assert status["status_counts"] == {
    "PASS": 284, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0}
  assert status["status_count_basis"] == (
    "prospective-checkout-33-286-case-validation")
  assert checkpoint["post_activation_validation_required"] is True
  assert "post-activation production validation remains required" in content


def test_missing_duplicate_unapproved_and_mutated_inputs_are_rejected() -> None:
  plan = _plan()

  missing = deepcopy(plan)
  missing["active_manifests"].pop()
  with pytest.raises(AssertionError):
    _assert_activation_plan(missing)

  duplicate = deepcopy(plan)
  duplicate["active_manifests"].append(MANIFESTS[0])
  with pytest.raises(ManifestIntegrityError, match="duplicate active case"):
    current_policy.build_combined_manifest(duplicate)

  unapproved = deepcopy(plan)
  unapproved["active_manifests"][-1] = (
    "checkout-co-sem-092-reviewed-proposal-manifest.json")
  with pytest.raises(ManifestIntegrityError, match="invalid current-policy input"):
    current_policy.build_combined_manifest(unapproved)

  manifest = _assert_activation_plan(plan)
  changed_baseline = deepcopy(manifest)
  changed_baseline["cases"][0]["clean_run"] += "-altered"
  assert len(changed_baseline["cases"]) == 286
  assert len({item["case_id"] for item in changed_baseline["cases"]}) == 286
  assert tuple(
    item["case_id"] for item in changed_baseline["cases"][253:]) == CASES
  assert _canonical_sha(changed_baseline["cases"][:253]) != (
    BASELINE_CASE_CONFIG_SHA256)
  with pytest.raises(
    AssertionError, match="original 253 case configuration digest changed"
  ):
    _assert_case_configurations(changed_baseline)

  changed_references = deepcopy(plan)
  first_source = changed_references["reference_sources"][0]
  first_source["references"].pop(next(iter(first_source["references"])))
  with pytest.raises(AssertionError):
    _assert_activation_plan(changed_references)

  changed_requirements = deepcopy(
    current_policy.load_graph_validation_requirements())
  changed_requirements.pop(next(iter(changed_requirements)))
  with pytest.raises(AssertionError):
    _assert_activation_plan(plan, changed_requirements)
