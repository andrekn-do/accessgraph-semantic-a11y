from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from pathlib import Path

import pytest

from extension.tools import current_policy_validation as current_policy
from extension.tools.graph_references import load_graph_reference_recipes
from extension.tools.validate_artifact_contracts import ManifestIntegrityError


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
PLAN_PATH = PACKAGE / "current-policy-validation-plan.json"
ACTIVATION_RESULTS = (
  PACKAGE / "checkout-batch4-20-artifact-policy-activation-results.json")
CURRENT_286_RESULTS = (
  PACKAGE / "checkout-33-artifact-policy-activation-results.json")
HISTORICAL_233_RESULTS = (
  PACKAGE / "checkout-batch3-27-artifact-policy-activation-results.json")
ACTIVATION_RESULTS_SHA256 = "2579c4629df5855bef3a1540743f9dee5eb4a2c081f088526104c6dd9508f096"
CURRENT_286_RESULTS_SHA256 = "e8e8cbdc6c518952ee863be6ad8eb405625ce8e664a9427fb9da760857dd0a61"
HISTORICAL_233_RESULTS_SHA256 = "e84cf539baf740ff45f8bca5db4e8a55b0717a6e30998539b2f13d4582d93ed1"
HISTORICAL_253_PLAN_SHA256 = (
  "a338e400010ef7836f058a5e7dfceb9c1d5a5f88d6611bd8a01ede5cd0a9d6cf")

CASES = (
  "co-sem-020", "co-sem-021", "co-sem-023", "co-sem-024", "co-sem-052",
  "co-sem-100", "co-sem-101", "co-sem-047", "co-sem-091", "co-sem-094",
  "co-sem-116", "co-sem-117", "co-sem-060", "co-sem-087", "co-sem-088",
  "co-sem-027", "co-sem-089", "co-sem-102", "co-sem-103", "co-sem-104",
)
GRAPH_CASES = frozenset({
  "co-sem-027", "co-sem-089", "co-sem-102", "co-sem-103", "co-sem-104",
})
REFERENCE_CASES = GRAPH_CASES - {"co-sem-027"}
MANIFESTS = tuple(
  f"checkout-{case_id}-reviewed-proposal-manifest.json" for case_id in CASES)
REFERENCE_PINS = {
  "checkout-co-sem-089-clean-delivery-estimate": (
    "ba72377fae57a799ed1672c87af1a8e5c2fa0fa23a4c410ccfb57f2fa9036c5f"),
  "checkout-co-sem-089-seeded-shipping-dialog": (
    "81ebe0013c9777ee9ca3af33a1a87e6e19939ed4dbfaea76382aa2b0c14c9c5e"),
  "checkout-co-sem-102-clean-shipping": (
    "3ddf4a240e41fe7e8ef0ef47787da874ac02cbb832ebbbcfe3c2af143dccef0c"),
  "checkout-co-sem-102-seeded-returns": (
    "7b1f0cace4b575cd568c82843318e6429c990eb27b124b8d065c57b3ed42c6ee"),
  "checkout-co-sem-103-clean-payment": (
    "3e1cf2e0fc964eece2c43aa0e4512c1b8bd7685ae8b8556fd25f6638ea2c3e92"),
  "checkout-co-sem-103-seeded-cart": (
    "6b0a341edc83e7ad1cd65b2da591acdd83682569e518efa21b4b4a9627874c76"),
  "checkout-co-sem-104-clean-desk-increment": (
    "e292039d8d2a5b1232c2f98e40c2384fe7fdcbc0f81e4f723eac2281e99a949e"),
  "checkout-co-sem-104-seeded-notebook-increment": (
    "1b52a7b3280f3cee3016c137210837a6823f28ceea0554925e21fe92bc7288ce"),
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _plan() -> dict:
  return _json(PLAN_PATH)


def _validate_approval_binding(
  case_id: str, review: dict | None = None, manifest: dict | None = None,
) -> None:
  review_path = PACKAGE / f"checkout-{case_id}-review.json"
  manifest_path = PACKAGE / f"checkout-{case_id}-reviewed-proposal-manifest.json"
  review = _json(review_path) if review is None else review
  manifest = _json(manifest_path) if manifest is None else manifest

  assert review["schema_version"] == "artifact-contract-review-v1"
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert review["manifest"] == manifest_path.name
  assert len(manifest["cases"]) == 1
  entry = manifest["cases"][0]
  assert entry["case_id"] == case_id
  contract_path = PACKAGE / entry["contract"]
  assert review["reviewed_contracts"] == [{
    "case_id": case_id,
    "sha256": _sha(contract_path),
  }]
  assert _json(contract_path)["case_id"] == case_id

  evidence = review["evidence_binding"]
  mapping_path = ROOT / evidence["mapping_path"]
  assert evidence["mapping_sha256"] == _sha(mapping_path)
  mapping = _json(mapping_path)
  assert mapping["status"] == "inactive"
  assert {run["role"] for run in mapping["runs"]} == {"clean", "seeded"}
  assert {run["case_id"] for run in mapping["runs"]} == {case_id}


def test_exact_partial_cohort_activation_membership() -> None:
  plan = _plan()
  assert tuple(plan["active_manifests"][121:141]) == MANIFESTS
  assert len(plan["active_manifests"]) == len(set(plan["active_manifests"]))
  assert "checkout-co-sem-092-reviewed-proposal-manifest.json" not in (
    plan["active_manifests"])

  manifest = current_policy.build_combined_manifest(plan)
  active_ids = [item["case_id"] for item in manifest["cases"]]
  assert len(active_ids) == len(set(active_ids))
  assert set(CASES) <= set(active_ids)
  assert "co-sem-092" not in active_ids


@pytest.mark.parametrize("case_id", CASES)
def test_new_selection_has_authoritative_review_binding(case_id: str) -> None:
  _validate_approval_binding(case_id)


def test_unapproved_co_sem_092_cannot_be_selected() -> None:
  assert not (PACKAGE / "checkout-co-sem-092-review.json").exists()
  assert not (
    PACKAGE / "checkout-co-sem-092-reviewed-proposal-manifest.json").exists()
  plan = _plan()
  plan["active_manifests"].append(
    "checkout-co-sem-092-reviewed-proposal-manifest.json")
  with pytest.raises(ManifestIntegrityError, match="invalid current-policy input"):
    current_policy.build_combined_manifest(plan)


def test_missing_or_incorrect_review_binding_is_rejected() -> None:
  case_id = CASES[0]
  review = _json(PACKAGE / f"checkout-{case_id}-review.json")
  missing = deepcopy(review)
  missing["verdict"] = "PENDING"
  with pytest.raises(AssertionError):
    _validate_approval_binding(case_id, review=missing)

  incorrect = deepcopy(review)
  incorrect["reviewed_contracts"][0]["sha256"] = "0" * 64
  with pytest.raises(AssertionError):
    _validate_approval_binding(case_id, review=incorrect)


def test_duplicate_manifest_membership_is_rejected() -> None:
  plan = _plan()
  plan["active_manifests"].append(MANIFESTS[0])
  with pytest.raises(ManifestIntegrityError, match="duplicate active case"):
    current_policy.build_combined_manifest(plan)


def test_checkout_graph_requirements_and_reference_ownership() -> None:
  requirements = current_policy.load_graph_validation_requirements()
  assert len(requirements) == 35
  assert GRAPH_CASES <= requirements.keys()
  assert all(
    requirements[case_id]["strategy"] == "paired_transition_invariants"
    for case_id in GRAPH_CASES)

  plan = _plan()
  source = plan["reference_sources"][-1]
  assert source["artifact_root"] == (
    "extension/artifact_validation/reference-archives/"
    "checkout-batch4-four-graph-reference-binding-v1")
  assert source["recipe_file"] == (
    "extension/artifact_validation/checkout-batch4-four-graph-reference-recipes.json")
  assert source["references"] == REFERENCE_PINS
  assert sum(len(item["references"]) for item in plan["reference_sources"]) == 54

  recipes = load_graph_reference_recipes(ROOT / source["recipe_file"])
  assert set(recipes) == set(REFERENCE_PINS)
  assert {item["case_id"] for item in recipes.values()} == REFERENCE_CASES
  for reference_id, recipe in recipes.items():
    side = "clean" if "-clean-" in reference_id else "seeded"
    assert recipe["contract_invariant"] == side


def test_reference_bundle_resolves_all_54_pins(tmp_path: Path) -> None:
  plan = _plan()
  manifest = current_policy.build_combined_manifest(plan)
  bundle, recipes = current_policy.prepare_reference_bundle(
    plan, manifest, tmp_path)
  assert recipes.is_file()
  assert len([item for item in bundle.iterdir() if item.is_dir()]) == 54


def test_missing_checkout_reference_source_is_rejected(tmp_path: Path) -> None:
  plan = _plan()
  plan["reference_sources"] = plan["reference_sources"][:-1]
  manifest = current_policy.build_combined_manifest(plan)
  with pytest.raises(
    ManifestIntegrityError, match="reference catalog contradicts.*missing=",
  ):
    current_policy.prepare_reference_bundle(plan, manifest, tmp_path)


def test_incorrect_checkout_reference_pin_is_rejected(tmp_path: Path) -> None:
  plan = _plan()
  plan["reference_sources"][-1]["references"][next(iter(REFERENCE_PINS))] = (
    "0" * 64)
  manifest = current_policy.build_combined_manifest(plan)
  with pytest.raises(ManifestIntegrityError, match="reference source digest changed"):
    current_policy.prepare_reference_bundle(plan, manifest, tmp_path)


def test_post_activation_record_binds_completed_253_case_run() -> None:
  record = _json(ACTIVATION_RESULTS)
  validation = record["post_activation_validation"]
  cohort = validation["cohort_result"]

  assert _sha(ACTIVATION_RESULTS) == ACTIVATION_RESULTS_SHA256
  current = _json(CURRENT_286_RESULTS)
  assert _sha(CURRENT_286_RESULTS) == CURRENT_286_RESULTS_SHA256
  assert current["prior_result_bindings"][
    "historical_253_case_record_sha256"] == ACTIVATION_RESULTS_SHA256
  assert current["prior_result_bindings"][
    "historical_253_case_record_unchanged"] is True
  assert record["active_policy_binding"]["current_policy_plan"]["sha256"] == (
    HISTORICAL_253_PLAN_SHA256)
  assert record["schema_version"] == "artifact-policy-case-activation-results-v1"
  assert record["review_status"] == "implementation-pending-independent-review"
  assert record["activation"] == {
    "status": "active-and-post-activation-validated",
    "commit": "9eed198053a6ee95f9b0a344b4445bc987f71083",
    "tree": "effa4bb7710c6f0ed34484101f159ed03089de1b",
    "parent_commit": "198d492bfc60cbc4ec61d183347399a1869ee935",
    "patch_sha256": (
      "d9a0c7ae5468c44971a9efcd1af3e63557fef3d5d8365e8c9627a09c97d4b637"),
    "accepted_current_policy_membership": 253,
    "validated_branch": "feature/checkout-batch4-graph",
    "local_main_at_validation": "0ff5eccb5f0561512d9fa616cfa4438dd59f1124",
  }
  assert record["active_policy_binding"]["active_manifest_count"] == 141
  assert record["active_policy_binding"]["configured_reference_count"] == 54
  assert record["active_policy_binding"]["graph_requirement_case_count"] == 35
  assert record["active_policy_binding"]["checkout_approval_count"] == 103
  assert cohort["case_count"] == cohort["unique_case_count"] == 253
  assert cohort["report_count"] == 253
  assert cohort["executed_case_count"] == 252
  assert cohort["preclassified_case_count"] == 1
  assert cohort["status_counts"] == {
    "PASS": 251, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2,
    "NOT_APPLICABLE": 0,
  }


def test_post_activation_record_preserves_outcomes_and_preclassification() -> None:
  record = _json(ACTIVATION_RESULTS)
  historical = _json(HISTORICAL_233_RESULTS)
  validation = record["post_activation_validation"]
  outcomes = validation["all_case_outcomes"]
  historical_outcomes = historical["post_activation_validation"][
    "all_case_outcomes"]

  assert len(outcomes) == len(set(outcomes)) == 253
  assert list(outcomes.values()).count("PASS") == 251
  assert list(outcomes.values()).count("FAIL") == 0
  assert list(outcomes.values()).count("INSUFFICIENT_EVIDENCE") == 2
  assert {case_id for case_id, outcome in outcomes.items()
          if outcome == "INSUFFICIENT_EVIDENCE"} == {
            "fp-sem-029", "fp-sem-063"}
  assert all(outcomes[case_id] == "PASS" for case_id in CASES)
  assert {case_id: outcomes[case_id] for case_id in historical_outcomes} == (
    historical_outcomes)
  assert _sha(HISTORICAL_233_RESULTS) == HISTORICAL_233_RESULTS_SHA256
  assert validation["preclassified_result"]["case_id"] == "fp-sem-029"
  assert validation["preclassified_result"]["executed_by_validator"] is False
  assert validation["preclassified_result"]["reported_by_cli"] is True


@pytest.mark.parametrize("case_id", CASES)
def test_post_activation_record_binds_each_batch4_approval(case_id: str) -> None:
  record = _json(ACTIVATION_RESULTS)
  approval = record["formal_approvals"][case_id]
  result = record["activated_cases"][case_id]
  approval_path = ROOT / approval["path"]
  approval_source = _json(approval_path)

  assert _sha(approval_path) == approval["sha256"]
  assert approval["verdict"] == "PASS"
  assert approval["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert approval_source["reviewed_contracts"] == [{
    "case_id": case_id,
    "sha256": approval["reviewed_contract"]["sha256"],
  }]
  assert approval["provenance"] == {
    "seeded_artifact_consulted": True,
    "clean_first_provenance_claimed": False,
    "llm_judgment_performed": False,
  }
  assert result["status"] == "PASS"
  assert len(result["report_sha256"]) == 64


def test_post_activation_packages_graph_results_and_boundaries_are_truthful() -> None:
  record = _json(ACTIVATION_RESULTS)
  post = record["post_activation_validation"]
  prior = record["prior_result_bindings"]["prospective_package"]
  checkout = record["checkout_batch4_validation"]
  content = (PACKAGE / "README.md").read_text(encoding="utf-8")

  assert prior["classification"] == "prospective-production-validation"
  assert prior["manifest_sha256"] == (
    "60650e4879a04b396ff33d0354a6a33f61812677d849ecba2dcbd406a67a32ce")
  assert prior["results_sha256"] == (
    "2fd2a8fb83e6ac83037a9511d1658eba887fad7413240ebe79994dfc6b0acdaf")
  assert post["package"]["manifest_sha256"] == (
    "a481c6f9733602bc3a11136474fc7e8ca44035cd9d4fce6de1827ed18b8b0bbe")
  assert post["package"]["results_sha256"] == (
    "f46e201fd9a1fd84be8c72a98d47f90a98dd1467ad9c78def6ae3e1580baa136")
  assert post["attempts"][0]["classification"] == (
    "PRE_EXECUTION_SETUP_ERROR")
  assert post["attempts"][0]["exit_code"] == 2
  assert post["attempts"][0]["validation_started"] is False
  assert post["attempts"][1]["exit_code"] == 0
  assert record["comparisons"]["prospective"][
    "normalized_report_difference_count"] == 0
  assert record["comparisons"]["prospective"][
    "raw_report_differences_are_runtime_path_only"] is True
  assert checkout["activation_scope"] == "partial-20-of-original-21"
  assert checkout["deferred_case"]["case_id"] == "co-sem-092"
  assert checkout["deferred_case"]["semantic_judgment"] == (
    "INSUFFICIENT_EVIDENCE")
  assert checkout["deferred_case"]["active_policy_selected"] is False
  assert checkout["required_graph_not_applicable_count"] == 0
  for case_id in GRAPH_CASES:
    item = checkout["cases"][case_id]
    assert item["transition_status"] == "PASS"
    assert item["destination_isolation_status"] == "PASS"
  assert record["boundaries"]["modifies_active_policy"] is False
  assert record["boundaries"]["claims_independent_review_of_this_record"] is False
  assert "252 cases" in content
  assert "All 20 approved Checkout Batch 4 additions passed" in content
  assert {byte for byte in (PACKAGE / "README.md").read_bytes()
          if byte < 32 and byte not in {9, 10, 13}} == set()
