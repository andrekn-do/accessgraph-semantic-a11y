from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from extension.tools import graph_references
from extension.tools.artifact_isolation import Status, contract_from_dict
from extension.tools.graph_references import (
  GraphReferenceError,
  _booking_reference_package,
  _validate_reference_provenance,
  load_graph_reference_recipes,
  validate_graph_reference,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
CHECKPOINT_ROOT = (
  REPOSITORY_ROOT
  / "extension/artifact_validation/review-evidence/booking-14-contract-recovery"
  / "batch-c/reference-binding-recovery"
)
LOADER_CHECKPOINT = (
  REPOSITORY_ROOT
  / "extension/artifact_validation/review-evidence/booking-14-contract-recovery"
  / "batch-c/reference-context-reacquisition-v2/loader-compatibility"
)
EXTERNAL_PACKAGE = Path(
  r"D:\Thesis\accessgraph-acquisition-workspace-v2"
  r"\accessgraph-booking-batch-c-matching-context-historical-v2"
)
REFERENCE_IDS = (
  "booking-bs-sem-115-clean-schedule-historical-v2",
  "booking-bs-sem-115-clean-services-historical-v2",
  "booking-bs-sem-124-clean-confirmation-historical-v2",
  "booking-bs-sem-124-clean-details-historical-v2",
)
EXPECTED = {
  REFERENCE_IDS[0]: {
    "case_id": "bs-sem-115", "side": "clean",
    "source": ("/review", "BS-S004"),
    "trigger": "change-appointment",
    "destination": ("/schedule", "BS-S002"),
  },
  REFERENCE_IDS[1]: {
    "case_id": "bs-sem-115", "side": "seeded",
    "source": ("/review", "BS-S004"),
    "trigger": "change-service",
    "destination": ("/services", "BS-S001"),
  },
  REFERENCE_IDS[2]: {
    "case_id": "bs-sem-124", "side": "clean",
    "source": ("/review", "BS-S004"),
    "trigger": "confirm-booking",
    "destination": ("/confirmation", None),
  },
  REFERENCE_IDS[3]: {
    "case_id": "bs-sem-124", "side": "seeded",
    "source": ("/review", "BS-S004"),
    "trigger": "edit-details",
    "destination": ("/details", "BS-S003"),
  },
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, value: object) -> None:
  path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(package: Path = EXTERNAL_PACKAGE) -> dict[str, dict]:
  return load_graph_reference_recipes(
    package / "payload/acquisition-recipes.json",
    resolution_root=CHECKPOINT_ROOT,
  )


def _validate(
  package: Path, recipes: dict[str, dict], reference_id: str,
) -> dict:
  recipe = recipes[reference_id]
  contract_data = _json(recipe["_contract_path"])
  return validate_graph_reference(
    recipes,
    reference_id,
    package / "payload/references",
    contract_from_dict(contract_data),
    contract_data,
    require_contract_declaration=False,
  )


def _copy_package(tmp_path: Path) -> Path:
  destination = tmp_path / EXTERNAL_PACKAGE.name
  if os.name == "nt":
    destination = Path("\\\\?\\" + str(destination))
  shutil.copytree(EXTERNAL_PACKAGE, destination)
  return destination


def _public_recipes() -> list[dict]:
  return [
    {key: value for key, value in recipe.items() if not key.startswith("_")}
    for recipe in _load().values()
  ]


def test_all_four_authentic_historical_v2_references_pass_production_validation(
) -> None:
  recipes = _load()
  assert tuple(recipes) == REFERENCE_IDS
  for reference_id, expected in EXPECTED.items():
    recipe = recipes[reference_id]
    assert recipe["case_id"] == expected["case_id"]
    assert recipe["contract_invariant"] == expected["side"]
    assert (recipe["source"]["route"], recipe["source"]["canonical_state"]) == (
      expected["source"])
    assert recipe["trigger"]["data_testid"] == expected["trigger"]
    assert (
      recipe["destination"]["route"],
      recipe["destination"]["canonical_state"],
    ) == expected["destination"]

    result = _validate(EXTERNAL_PACKAGE, recipes, reference_id)
    assert result["status"] == Status.PASS.value, json.dumps(result, indent=2)
    for component in ("provenance", "source_identity", "transition", "invariant"):
      assert result[component]["status"] == Status.PASS.value


@pytest.mark.parametrize("tamper", ["manifest", "tree", "driver", "missing-driver"])
def test_v2_package_and_driver_identity_tampering_fails(
  tmp_path: Path, tamper: str,
) -> None:
  package = _copy_package(tmp_path)
  if tamper == "manifest":
    path = package / "package-manifest.json"
    path.write_bytes(path.read_bytes() + b"\n")
  elif tamper == "tree":
    path = package / "package-tree.txt"
    path.write_bytes(path.read_bytes() + b"\n")
  elif tamper == "driver":
    path = package / "payload/acquisition_driver.py"
    path.write_bytes(path.read_bytes() + b"# substitution\n")
  else:
    (package / "payload/acquisition_driver.py").unlink()

  recipes = _load(package)
  result = _validate(package, recipes, REFERENCE_IDS[0])
  assert result["status"] == Status.FAIL.value
  assert result["provenance"]["status"] == Status.FAIL.value


@pytest.mark.parametrize(
  ("record", "field"),
  [
    ("payload/source-provenance.json", "repository_commit"),
    ("payload/source-provenance.json", "repository_tree"),
    ("provenance/tooling-provenance.json", "repository_commit"),
    ("provenance/tooling-provenance.json", "repository_tree"),
  ],
)
def test_v2_historical_and_tooling_identity_tampering_fails(
  tmp_path: Path, record: str, field: str,
) -> None:
  package = _copy_package(tmp_path)
  path = package / record
  value = _json(path)
  if record.startswith("payload/"):
    value[field] = "0" * 40
  else:
    value["repository_tooling"][field] = "0" * 40
  _write_json(path, value)

  recipes = _load(package)
  result = _validate(package, recipes, REFERENCE_IDS[0])
  assert result["status"] == Status.FAIL.value
  assert result["provenance"]["status"] == Status.FAIL.value


@pytest.mark.parametrize(
  "source_script",
  [
    "extension/tools/booking_reference_acquisition.py",
    "extension/tools/capture_graph_references.py",
  ],
)
def test_v2_obsolete_or_generic_source_script_cannot_bypass_package_policy(
  tmp_path: Path, source_script: str,
) -> None:
  package = _copy_package(tmp_path)
  run = package / "payload/references" / REFERENCE_IDS[0]
  path = run / "run_metadata.json"
  value = _json(path)
  value["source_script"] = source_script
  _write_json(path, value)

  result = _validate_reference_provenance(run, _load(package)[REFERENCE_IDS[0]])
  assert result["status"] == Status.FAIL.value
  assert any("reviewed acquisition driver" in error for error in result["errors"])


def test_v2_wrong_reference_and_cross_case_substitution_fail_closed() -> None:
  recipes = _load()
  run = EXTERNAL_PACKAGE / "payload/references" / REFERENCE_IDS[0]

  wrong_id = copy.deepcopy(recipes[REFERENCE_IDS[0]])
  wrong_id["reference_id"] = "booking-unknown-historical-v2"
  result = _validate_reference_provenance(run, wrong_id)
  assert result["status"] == Status.FAIL.value
  assert any("not part of the reviewed package" in error for error in result["errors"])

  wrong_case = copy.deepcopy(recipes[REFERENCE_IDS[0]])
  wrong_case["case_id"] = "bs-sem-124"
  result = _validate_reference_provenance(run, wrong_case)
  assert result["status"] == Status.FAIL.value
  assert any("runtime recipe differs" in error for error in result["errors"])


def test_v2_cross_reference_substitution_fails_closed() -> None:
  recipes = _load()
  schedule_run = EXTERNAL_PACKAGE / "payload/references" / REFERENCE_IDS[0]
  result = _validate_reference_provenance(schedule_run, recipes[REFERENCE_IDS[1]])
  assert result["status"] == Status.FAIL.value
  assert any("reference run" in error for error in result["errors"])


@pytest.mark.parametrize("canonical", ["missing", "", "INVENTED"])
def test_v2_destination_canonical_identity_is_not_a_wildcard(
  tmp_path: Path, canonical: str,
) -> None:
  items = _public_recipes()
  destination = items[0]["destination"]
  if canonical == "missing":
    destination.pop("canonical_state")
  else:
    destination["canonical_state"] = canonical
  recipe_path = tmp_path / "recipes.json"
  _write_json(recipe_path, {"recipes": items})

  if canonical in {"missing", ""}:
    with pytest.raises(GraphReferenceError, match="canonical_state must be"):
      load_graph_reference_recipes(recipe_path, resolution_root=CHECKPOINT_ROOT)
  else:
    recipes = load_graph_reference_recipes(
      recipe_path, resolution_root=CHECKPOINT_ROOT)
    run = EXTERNAL_PACKAGE / "payload/references" / REFERENCE_IDS[0]
    result = _validate_reference_provenance(run, recipes[REFERENCE_IDS[0]])
    assert result["status"] == Status.FAIL.value


def test_v2_explicit_null_is_bound_only_to_confirmation() -> None:
  recipes = _load()
  confirmation = recipes[REFERENCE_IDS[2]]
  capture = _json(
    EXTERNAL_PACKAGE / "payload/references" / REFERENCE_IDS[2]
    / "reference_capture.json")
  metadata = _json(
    EXTERNAL_PACKAGE / "payload/references" / REFERENCE_IDS[2]
    / "run_metadata.json")
  assert "canonical_state" in confirmation["destination"]
  assert confirmation["destination"]["canonical_state"] is None
  assert "canonical_state" in capture["destination"]
  assert capture["destination"]["canonical_state"] is None
  assert metadata["states"][1]["benchmark_state_id"] == ""
  assert _validate(EXTERNAL_PACKAGE, recipes, REFERENCE_IDS[2])["status"] == (
    Status.PASS.value)

  schedule = copy.deepcopy(recipes[REFERENCE_IDS[0]])
  schedule["destination"]["canonical_state"] = None
  result = _validate_reference_provenance(
    EXTERNAL_PACKAGE / "payload/references" / REFERENCE_IDS[0], schedule)
  assert result["status"] == Status.FAIL.value


def test_v2_null_run_metadata_requires_the_normalized_field(
  tmp_path: Path,
) -> None:
  package = _copy_package(tmp_path)
  run = package / "payload/references" / REFERENCE_IDS[2]
  path = run / "run_metadata.json"
  value = _json(path)
  value["states"][1].pop("benchmark_state_id")
  _write_json(path, value)

  result = _validate_reference_provenance(run, _load(package)[REFERENCE_IDS[2]])
  assert result["status"] == Status.FAIL.value
  assert any("canonical state is missing" in error for error in result["errors"])


def test_v1_and_v2_reference_dispatch_remain_explicitly_distinct() -> None:
  v1_id = graph_references.BOOKING_BATCH_C_REFERENCE_PACKAGE["reference_ids"][0]
  assert _booking_reference_package(v1_id) is (
    graph_references.BOOKING_BATCH_C_REFERENCE_PACKAGE)
  assert _booking_reference_package(REFERENCE_IDS[0]) is (
    graph_references.BOOKING_BATCH_C_HISTORICAL_REFERENCE_PACKAGE_V2)
  assert _booking_reference_package("booking-unreviewed-reference") is None


def test_loader_checkpoint_digest_bindings_match_files() -> None:
  index = _json(LOADER_CHECKPOINT / "checkpoint-index.json")
  assert index["status"] == "TECHNICAL_VALIDATION_PASS_PENDING_INDEPENDENT_REVIEW"
  historical_commit = "5012f5037fa4d5042bd5925fe1d44011edfc5502"
  for record in index["implementation"]:
    data = subprocess.check_output(
      ["git", "show", f'{historical_commit}:{record["path"]}'],
      cwd=REPOSITORY_ROOT,
    )
    hashes = {hashlib.sha256(data).hexdigest()}
    # The checkpoint bound the Windows checkout bytes, not necessarily the LF blob.
    if b"\r" not in data:
      hashes.add(hashlib.sha256(data.replace(b"\n", b"\r\n")).hexdigest())
    assert record["sha256"] in hashes
  for record in index["checkpoint_files"]:
    path = REPOSITORY_ROOT / record["path"]
    assert path.is_file()
    assert _sha256(path) == record["sha256"]
