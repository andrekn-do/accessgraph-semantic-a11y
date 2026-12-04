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
RESULTS_286_PATH = (
  PACKAGE / "checkout-33-artifact-policy-activation-results.json")
RESULTS_253_PATH = (
  PACKAGE / "checkout-batch4-20-artifact-policy-activation-results.json")
CHECKPOINT = (
  PACKAGE / "review-evidence" / "checkout-33-activation-preparation")

PLAN_SHA256 = "db3d8476d80fd9f93418b527b1b4d754aa0adbfbb5e3a0515bdeaaace93b83d7"
RESULTS_286_SHA256 = "e8e8cbdc6c518952ee863be6ad8eb405625ce8e664a9427fb9da760857dd0a61"
STATUS_SHA256 = "b30f57aef0771831b24f1408bd88cea4139fb4d19e952cae81a70b67329e7b60"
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


def test_historical_result_and_current_boundary_are_preserved() -> None:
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
    "post-activation-checkout-33-286-case-validation")
  assert status["checkout_33_activation"]["activation_results_sha256"] == (
    RESULTS_286_SHA256)
  assert checkpoint["post_activation_validation_required"] is True
  assert "completed 286-case post-activation run" in content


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


def _assert_results_record(record: dict) -> None:
  assert record["schema_version"] == "artifact-policy-case-activation-results-v1"
  assert record["activation"]["commit"] == "54fe5f594a000b2bfa9af17e54efe9eb16ce2f2f"
  assert record["activation"]["tree"] == "77e15dddf16e4e6e0934132e784f83a9a8e474e6"
  policy = record["active_policy_binding"]
  assert policy["current_policy_plan"]["sha256"] == PLAN_SHA256
  assert policy["active_case_count"] == 286
  assert policy["active_manifest_count"] == 174
  assert policy["only_cases_added_to_prior_policy"] == list(CASES)
  assert len(policy["only_cases_added_to_prior_policy"]) == len(CASES)
  assert len(set(policy["only_cases_added_to_prior_policy"])) == len(CASES)
  assert policy["configured_reference_count"] == 54
  assert policy["graph_requirement_case_count"] == 35
  assert policy["checkout_approval_count"] == 107
  assert policy["co_sem_092_selected"] is False

  validation = record["post_activation_validation"]
  cohort = validation["cohort_result"]
  outcomes = validation["all_case_outcomes"]
  assert cohort["status_counts"] == {
    "PASS": 284, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2,
    "NOT_APPLICABLE": 0,
  }
  assert cohort["executed_case_count"] == 285
  assert cohort["preclassified_case_count"] == 1
  assert len(outcomes) == len(set(outcomes)) == 286
  assert {case_id for case_id, value in outcomes.items()
          if value == "INSUFFICIENT_EVIDENCE"} == {
            "fp-sem-029", "fp-sem-063"}
  assert all(outcomes[case_id] == "PASS" for case_id in CASES)
  preclassified = validation["preclassified_result"]
  assert preclassified["case_id"] == "fp-sem-029"
  assert preclassified["status"] == "INSUFFICIENT_EVIDENCE"
  assert preclassified["executed_by_validator"] is False
  assert preclassified["reported_by_cli"] is True

  package = validation["package"]
  assert package["package_manifest"]["sha256"] == (
    "014482e2731b0b506c252a5d3d8636937bd874b59cb67ed79882cc3b17e144c9")
  assert package["package_tree_sha256"] == (
    "da5198108e407a6a5cf3866920dc5b4673860b2170c86dd3ce2baee1198595ea")
  assert package["payload_manifest"]["sha256"] == (
    "1f675649a3f5776ee6a46398375d4f75e2d426646b13db53589d1a4f3699251c")
  assert package["results"]["sha256"] == (
    "9fdedda5659764ad40fd6caac958e0f06fa82a1a62c5566dfbcbb7031ced3999")
  assert record["comparisons"]["prospective"]["normalized_results_sha256"] == (
    "fd97ab4e5481ef7343435780b2fefc40fc9255e2b6a6af94ffca158d51fe3cb9")
  assert record["comparisons"]["prospective"]["raw_results_byte_identical"] is False
  assert record["comparisons"]["prospective"]["raw_result_difference_count"] == 520
  assert record["prior_result_bindings"][
    "historical_253_case_record_sha256"] == RESULTS_253_SHA256
  assert record["prior_result_bindings"][
    "historical_253_case_record_unchanged"] is True
  assert record["prior_result_bindings"]["prospective_package"][
    "classification"] == "prospective-production-validation"
  assert record["boundaries"]["claims_independent_review_of_this_record"] is False


def test_completed_286_case_results_checkpoint_is_bound_and_complete() -> None:
  assert _sha(RESULTS_286_PATH) == RESULTS_286_SHA256
  assert _sha(STATUS_PATH) == STATUS_SHA256
  record = _json(RESULTS_286_PATH)
  _assert_results_record(record)

  historical = _json(RESULTS_253_PATH)
  historical_outcomes = historical["post_activation_validation"][
    "all_case_outcomes"]
  current_outcomes = record["post_activation_validation"]["all_case_outcomes"]
  assert {case_id: current_outcomes[case_id] for case_id in historical_outcomes} == (
    historical_outcomes)
  assert _sha(RESULTS_253_PATH) == RESULTS_253_SHA256


@pytest.mark.parametrize("case_id", CASES)
def test_results_checkpoint_binds_each_activated_case(case_id: str) -> None:
  record = _json(RESULTS_286_PATH)
  approval = record["formal_approvals"][case_id]
  result = record["activated_cases"][case_id]
  approval_path = ROOT / approval["path"]

  assert _sha(approval_path) == approval["sha256"]
  assert approval["verdict"] == "PASS"
  assert approval["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert approval["provenance"] == {
    "seeded_artifact_consulted": True,
    "clean_first_provenance_claimed": False,
    "llm_judgment_performed": False,
  }
  assert result["status"] == "PASS"
  assert result["approval_sha256"] == approval["sha256"]


def test_results_checkpoint_negative_mutations_are_rejected() -> None:
  record = _json(RESULTS_286_PATH)

  mutations = []
  wrong_plan = deepcopy(record)
  wrong_plan["active_policy_binding"]["current_policy_plan"]["sha256"] = "0" * 64
  mutations.append(wrong_plan)

  wrong_result = deepcopy(record)
  wrong_result["post_activation_validation"]["package"]["results"]["sha256"] = (
    "0" * 64)
  mutations.append(wrong_result)

  missing_case = deepcopy(record)
  missing_case["active_policy_binding"]["only_cases_added_to_prior_policy"].pop()
  mutations.append(missing_case)

  duplicate_case = deepcopy(record)
  duplicate_case["active_policy_binding"]["only_cases_added_to_prior_policy"][-1] = (
    duplicate_case["active_policy_binding"]["only_cases_added_to_prior_policy"][0])
  mutations.append(duplicate_case)

  wrong_aggregate = deepcopy(record)
  wrong_aggregate["post_activation_validation"]["cohort_result"]["status_counts"][
    "PASS"] = 285
  mutations.append(wrong_aggregate)

  wrong_preclassification = deepcopy(record)
  wrong_preclassification["post_activation_validation"]["preclassified_result"][
    "case_id"] = "fp-sem-063"
  mutations.append(wrong_preclassification)

  replaced_history = deepcopy(record)
  replaced_history["prior_result_bindings"][
    "historical_253_case_record_sha256"] = RESULTS_286_SHA256
  mutations.append(replaced_history)

  prospective_as_post = deepcopy(record)
  prospective_as_post["prior_result_bindings"]["prospective_package"][
    "classification"] = "post-activation-production-validation"
  mutations.append(prospective_as_post)

  for mutation in mutations:
    with pytest.raises(AssertionError):
      _assert_results_record(mutation)
