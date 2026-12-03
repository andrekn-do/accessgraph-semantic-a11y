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
  assert len(plan["active_manifests"]) == 141
  assert tuple(plan["active_manifests"][-len(MANIFESTS):]) == MANIFESTS
  assert len(plan["active_manifests"]) == len(set(plan["active_manifests"]))
  assert "checkout-co-sem-092-reviewed-proposal-manifest.json" not in (
    plan["active_manifests"])

  manifest = current_policy.build_combined_manifest(plan)
  active_ids = [item["case_id"] for item in manifest["cases"]]
  assert len(active_ids) == 253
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
