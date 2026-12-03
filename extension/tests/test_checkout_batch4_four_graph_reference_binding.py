from __future__ import annotations

import hashlib
import json
import shutil
from copy import deepcopy
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict
from extension.tools.graph_references import (
  GraphReferenceError,
  load_graph_reference_recipes,
  validate_graph_reference,
)
from extension.tools.validate_artifact_contracts import (
  ManifestIntegrityError,
  load_expected_case_ids,
  load_graph_validation_requirements,
  validate_manifest,
)
from extension.tools.transformed_references import tree_sha256


ROOT = Path(__file__).resolve().parents[1]
VALIDATION = ROOT / "artifact_validation"
MANIFEST = VALIDATION / "checkout-batch4-four-graph-reference-binding-manifest.json"
COHORT = VALIDATION / "checkout-batch4-four-graph-reference-binding-cohort.json"
RECIPES = VALIDATION / "checkout-batch4-four-graph-reference-recipes.json"
REQUIREMENTS = VALIDATION / "graph-validation-requirements.json"
OBSERVED = (
  VALIDATION / "review-evidence" / "checkout-batch4-five-graph-provisional"
  / "observed-runs-v1"
)
REFERENCES = (
  VALIDATION / "reference-archives"
  / "checkout-batch4-four-graph-reference-binding-v1"
)
CHECKPOINT = (
  VALIDATION / "review-evidence" / "checkout-batch4-four-graph-reference-binding"
  / "checkpoint-index.json"
)
CASE_IDS = ("co-sem-102", "co-sem-089", "co-sem-104", "co-sem-103")
REFERENCE_IDS = {
  "co-sem-102": {
    "clean": "checkout-co-sem-102-clean-shipping",
    "seeded": "checkout-co-sem-102-seeded-returns",
  },
  "co-sem-089": {
    "clean": "checkout-co-sem-089-clean-delivery-estimate",
    "seeded": "checkout-co-sem-089-seeded-shipping-dialog",
  },
  "co-sem-104": {
    "clean": "checkout-co-sem-104-clean-desk-increment",
    "seeded": "checkout-co-sem-104-seeded-notebook-increment",
  },
  "co-sem-103": {
    "clean": "checkout-co-sem-103-clean-payment",
    "seeded": "checkout-co-sem-103-seeded-cart",
  },
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, value: dict) -> Path:
  path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
  return path


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _validate(requirements: Path = REQUIREMENTS, recipes: Path = RECIPES) -> dict:
  return validate_manifest(
    MANIFEST,
    OBSERVED,
    load_expected_case_ids(COHORT),
    graph_reference_root=REFERENCES,
    graph_recipes_path=recipes,
    graph_requirements_path=requirements,
  )


def test_four_case_binding_passes_production_validation() -> None:
  summary = _validate()

  assert summary["case_count"] == 4
  assert summary["status_counts"] == {
    "PASS": 4,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 0,
    "NOT_APPLICABLE": 0,
  }
  assert summary["cases"] == {case_id: "PASS" for case_id in CASE_IDS}
  for case_id, sides in summary["destination_graph_references"].items():
    assert set(sides) == {"clean", "seeded"}
    for side_name, result in sides.items():
      assert result["reference_id"] == REFERENCE_IDS[case_id][side_name]
      assert result["status"] == Status.PASS.value
      assert result["provenance"]["status"] == Status.PASS.value
      assert result["transition"]["status"] == Status.PASS.value
      assert result["invariant"]["status"] == Status.PASS.value


def test_requirements_preserve_the_four_reference_bound_checkout_cases() -> None:
  requirements = load_graph_validation_requirements(REQUIREMENTS)
  checkout = {
    case_id: item for case_id, item in requirements.items()
    if item["application"] == "checkout-flow"
  }
  historical = _json(CHECKPOINT)["binding_files"]["graph_requirements"]

  assert historical["previous_count"] == 30
  assert historical["current_count"] == 34
  assert len(requirements) == 35
  assert set(checkout) == {*CASE_IDS, "co-sem-027"}
  for case_id in CASE_IDS:
    requirement = checkout[case_id]
    assert requirement["strategy"] == "paired_transition_invariants"
    assert requirement["destination_references"] == REFERENCE_IDS[case_id]
  assert "destination_references" not in checkout["co-sem-027"]


def test_reference_recipes_preserve_case_specific_independent_actions() -> None:
  recipes = load_graph_reference_recipes(RECIPES)

  assert set(recipes) == {
    reference_id for sides in REFERENCE_IDS.values() for reference_id in sides.values()
  }
  assert recipes[REFERENCE_IDS["co-sem-102"]["clean"]]["trigger"]["data_testid"] == (
    "support-shipping")
  assert recipes[REFERENCE_IDS["co-sem-102"]["seeded"]]["trigger"]["data_testid"] == (
    "support-returns")
  assert recipes[REFERENCE_IDS["co-sem-089"]["clean"]]["trigger"]["data_testid"] == (
    "delivery-estimate-trigger")
  assert recipes[REFERENCE_IDS["co-sem-089"]["seeded"]]["trigger"]["data_testid"] == (
    "shipping-information-trigger")
  assert recipes[REFERENCE_IDS["co-sem-104"]["clean"]]["trigger"]["data_testid"] == (
    "cart-increment-prod-desk-lamp")
  assert recipes[REFERENCE_IDS["co-sem-104"]["seeded"]]["trigger"]["data_testid"] == (
    "cart-increment-prod-notebook-set")
  assert recipes[REFERENCE_IDS["co-sem-103"]["clean"]]["source"]["runner_state"] == (
    "address-valid")
  assert recipes[REFERENCE_IDS["co-sem-103"]["seeded"]]["trigger"]["data_testid"] == (
    "nav-cart")


@pytest.mark.parametrize("mutation", ["missing", "swapped"])
def test_manifest_rejects_missing_or_swapped_binding(
  tmp_path: Path, mutation: str,
) -> None:
  manifest = _json(MANIFEST)
  references = manifest["cases"][0]["destination_references"]
  if mutation == "missing":
    references.pop("seeded")
  else:
    references["clean"], references["seeded"] = references["seeded"], references["clean"]
  for item in manifest["cases"]:
    item["contract"] = str((VALIDATION / item["contract"]).resolve())
  path = _write_json(tmp_path / "manifest.json", manifest)

  with pytest.raises(ManifestIntegrityError, match="destination_references.*contradict"):
    validate_manifest(
      path,
      OBSERVED,
      load_expected_case_ids(COHORT),
      graph_reference_root=REFERENCES,
      graph_recipes_path=RECIPES,
    )


@pytest.mark.parametrize("mutation", ["case", "side", "application"])
def test_recipe_rejects_wrong_case_side_or_application(
  tmp_path: Path, mutation: str,
) -> None:
  data = _json(RECIPES)
  recipe = data["recipes"][0]
  if mutation == "case":
    recipe["case_id"] = "co-sem-027"
  elif mutation == "side":
    recipe["contract_invariant"] = "seeded"
  else:
    recipe["application"] = "checkout"
  path = _write_json(tmp_path / "recipes.json", data)

  with pytest.raises((GraphReferenceError, ManifestIntegrityError)):
    validate_manifest(
      MANIFEST,
      OBSERVED,
      load_expected_case_ids(COHORT),
      graph_reference_root=REFERENCES,
      graph_recipes_path=path,
      graph_recipe_root=VALIDATION,
    )


@pytest.mark.parametrize("mutation", ["route", "content", "missing_evidence", "provenance"])
def test_reference_rejects_route_content_missing_evidence_or_provenance_tampering(
  tmp_path: Path, mutation: str,
) -> None:
  reference_id = REFERENCE_IDS["co-sem-089"]["clean"]
  reference_root = tmp_path / "references"
  shutil.copytree(REFERENCES / reference_id, reference_root / reference_id)
  run = reference_root / reference_id
  if mutation == "route":
    metadata_path = run / "states" / "state_0001" / "metadata.json"
    metadata = _json(metadata_path)
    metadata["route"] = "/wrong-route"
    _write_json(metadata_path, metadata)
  elif mutation == "content":
    dom_path = run / "states" / "state_0001" / "dom.html"
    content = dom_path.read_text(encoding="utf-8")
    expected = "Standard delivery usually arrives in 3-5 business days after dispatch."
    assert expected in content
    dom_path.write_text(
      content.replace(expected, "Unexpected destination content."), encoding="utf-8")
  elif mutation == "missing_evidence":
    (run / "states" / "state_0001" / "aria_snapshot.json").unlink()
  else:
    capture_path = run / "reference_capture.json"
    capture = _json(capture_path)
    capture["checkout_reference_acquisition"]["source_and_tooling"]["tooling"][
      "runner_path"] = "scripts/benchmarks/checkout/not-the-runner.py"
    _write_json(capture_path, capture)

  recipes = load_graph_reference_recipes(RECIPES)
  contract_data = _json(
    VALIDATION / "contracts" / "checkout-scaled-batch-review-pending" / "co-sem-089.json")
  result = validate_graph_reference(
    recipes,
    reference_id,
    reference_root,
    contract_from_dict(contract_data),
    contract_data,
    require_contract_declaration=False,
  )

  assert result["status"] != Status.PASS.value


@pytest.mark.parametrize("mutation", ["trigger", "state"])
def test_requirement_rejects_wrong_contract_trigger_or_state(
  tmp_path: Path, mutation: str,
) -> None:
  data = _json(REQUIREMENTS)
  requirement = next(item for item in data["cases"] if item["case_id"] == "co-sem-102")
  if mutation == "trigger":
    requirement["seeded_destination"]["trigger"]["data_testid"] = "support-returns"
  else:
    requirement["seeded_destination"]["state"] = "state_0001"
  path = _write_json(tmp_path / "requirements.json", data)

  with pytest.raises(ManifestIntegrityError, match="seeded destination contradicts"):
    _validate(requirements=path)


def test_combined_requirements_reject_missing_extension_case(tmp_path: Path) -> None:
  data = _json(REQUIREMENTS)
  data["cases"] = [item for item in data["cases"] if item["case_id"] != "cp-sem-014"]

  with pytest.raises(ManifestIntegrityError, match="do not match authoritative tracker"):
    load_graph_validation_requirements(_write_json(tmp_path / "requirements.json", data))


def test_binding_remains_outside_current_policy() -> None:
  plan = _json(VALIDATION / "current-policy-validation-plan.json")

  assert MANIFEST.name not in plan["active_manifests"]


def test_checkpoint_binds_immutable_reference_and_validation_identities() -> None:
  index = _json(CHECKPOINT)

  assert index["status"] == "implementation-pending-independent-review"
  assert index["reference_archive"]["file_count"] == 112
  assert index["reference_archive"]["tree_sha256"] == tree_sha256(REFERENCES)
  file_manifest = CHECKPOINT.parent / "reference-files.sha256"
  assert _sha256(file_manifest) == index["reference_archive"]["file_manifest"]["sha256"]
  expected_file_lines = []
  for path in sorted(
    (path for path in REFERENCES.rglob("*") if path.is_file()),
    key=lambda path: path.relative_to(REFERENCES).as_posix(),
  ):
    expected_file_lines.append(
      f"{_sha256(path)}  {path.relative_to(REFERENCES).as_posix()}")
  assert file_manifest.read_text(encoding="utf-8").splitlines() == expected_file_lines
  for reference_id, digest in index["reference_archive"]["references"].items():
    assert tree_sha256(REFERENCES / reference_id) == digest
    capture = _json(REFERENCES / reference_id / "reference_capture.json")
    assert capture["checkout_reference_acquisition"]["source_and_tooling"]["tooling"][
      "runner_path"] == "scripts\\benchmarks\\checkout\\runner.py"
  for name, metadata in index["binding_files"].items():
    if name == "graph_requirements":
      assert metadata["sha256"] == (
        "fd5e15dd65b4cab2cdf9d15c831d7c883d9deb4f87f44a7a7a6be4107a66e41f")
      continue
    elif name == "cohort":
      path = COHORT
    elif name == "manifest":
      path = MANIFEST
    else:
      path = RECIPES
    assert _sha256(path) == metadata["sha256"]
  reports = CHECKPOINT.parent / "production-validation" / "reports"
  for case_id, digest in index["production_validation"]["reports"].items():
    report = reports / f"{case_id}.json"
    assert _sha256(report) == digest
    assert _json(report)["batch_status"] == Status.PASS.value
