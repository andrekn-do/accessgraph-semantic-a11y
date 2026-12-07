from __future__ import annotations

import copy
import json
import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from extension.tools import graph_references as loader
from extension.tools.artifact_isolation import (
  DestinationInvariant,
  DestinationReference,
  DomFact,
  IsolationContract,
  TransitionContract,
  TransitionSide,
  _compare_destination_to_reference,
)


ROOT = Path(__file__).resolve().parents[2]
CHECKPOINTS = ROOT.parent / "checkpoint-reviews"
PACKAGE = CHECKPOINTS / "booking-bs-sem-115-change-service-matching-context-v1"
BENCHMARK = CHECKPOINTS / "accessgraph-booking-bs-sem-115-change-service-schedule-v1"
SERVICES = "booking-bs-sem-115-clean-services-change-service-v1"
SCHEDULE = "booking-bs-sem-115-clean-schedule-change-service-v1"
EXPECTED = {
  SERVICES: ("clean", "change-service", "/services", "BS-S001"),
  SCHEDULE: ("seeded", "change-appointment", "/schedule", "BS-S002"),
}


def _recipes(package: Path = PACKAGE) -> dict:
  return loader.load_graph_reference_recipes(
    package / "acquisition-recipes.json", resolution_root=ROOT)


def _reference_check_contract(recipes: dict) -> IsolationContract:
  # In-memory reference-validation input only; no revised contract is created.
  sides = {}
  invariants = {}
  for recipe in recipes.values():
    side, dest = recipe["contract_invariant"], recipe["destination"]
    sides[side] = TransitionSide(
      dest["focused_state"], dest["route"], dest["canonical_state"],
      {"data_testid": "change-service"}, dest["url"])
    inv = recipe["reference_invariant"]
    invariants[side] = DestinationInvariant(
      dest["focused_state"], tuple(DomFact(**fact) for fact in inv["dom_facts"]),
      tuple(inv["ax_fragments"]))
  return IsolationContract(
    "bs-sem-115", "booking-scheduler", "booking-bs-sem-115", (), (), (),
    TransitionContract(
      "review", "review", sides["clean"], sides["seeded"], False,
      clean_invariant=invariants["clean"], seeded_invariant=invariants["seeded"]))


def _provenance(package: Path, reference_id: str, recipe: dict) -> dict:
  return loader._validate_reference_provenance(package / "runs" / reference_id, recipe)


@pytest.mark.parametrize("reference_id", EXPECTED)
def test_exact_current_reference_passes_production_validation(reference_id: str) -> None:
  recipes = _recipes()
  desc = loader._booking_reference_package(reference_id)
  assert desc is loader.BOOKING_BS_SEM_115_CURRENT_REFERENCE_PACKAGE
  side, action, route, canonical = EXPECTED[reference_id]
  recipe = recipes[reference_id]
  assert recipe["case_id"] == "bs-sem-115"
  assert recipe["contract_invariant"] == side
  assert recipe["trigger"]["data_testid"] == action
  contract = _reference_check_contract(recipes)
  assert getattr(contract.transition, side).trigger["data_testid"] == "change-service"
  result = loader.validate_graph_reference(recipes, reference_id, PACKAGE, contract, {})
  assert result["status"] == "PASS", json.dumps(result, indent=2)
  for part in ("provenance", "source_identity", "source_invariant", "transition", "invariant"):
    assert result[part]["status"] == "PASS"
  assert result["source_identity"]["canonical_state"] == "BS-S004"
  assert (result["transition"]["route"], result["transition"]["canonical_state"]) == (
    route, canonical)
  assert result["transition"]["trigger"]["data_testid"] == action
  provenance = result["provenance"]["booking_package"]
  assert provenance["manifest_sha256"] == (
    "9b5d49a1735301d6b80475608a752fab49e3d588dc9a08315120e89d1ec6efe3")
  assert provenance["package_tree_sha256"] == (
    "7fe29d0d94890bb0eb39d1f5e56dc2ffa5f32e17cb4d3afd3f2902d8bc44aa0a")
  assert provenance["current_source"]["stage_a_source_identity_sha256"] == (
    "e8c41c827cfc36d508c9a7b2b6e68a7da9376298269543c79b6d1772afeb9d9e")
  assert len(provenance["current_source"]["build_output_sha256"]) == 3


@pytest.mark.parametrize(("which", "relative", "error"), [
  ("reference", "package-manifest.json", "manifest identity"),
  ("reference", "package-tree.txt", "tree identity"),
  ("reference", "provenance/source-and-tooling.json", "file identity differs"),
  ("benchmark", "provenance/source-identity.json", "digest differs: provenance/source-identity.json"),
  ("benchmark", "provenance/effects.js", "digest differs: provenance/effects.js"),
  ("benchmark", "build/index.html", "digest differs: build/index.html"),
])
def test_current_reference_rejects_changed_seals_and_inputs(
  tmp_path: Path, which: str, relative: str, error: str,
) -> None:
  package = tmp_path / PACKAGE.name
  benchmark = tmp_path / BENCHMARK.name
  shutil.copytree(PACKAGE, package)
  shutil.copytree(BENCHMARK, benchmark)
  path = (package if which == "reference" else benchmark) / relative
  path.write_bytes(path.read_bytes() + b"\n")
  result = _provenance(package, SERVICES, _recipes()[SERVICES])
  assert result["status"] == "FAIL"
  assert any(error in item for item in result["errors"]), result


@pytest.mark.parametrize(("path", "replacement"), [
  (("case_id",), "bs-sem-124"),
  (("contract_invariant",), "clean"),
  (("trigger", "data_testid"), "change-service"),
  (("source", "canonical_state"), ""),
  (("destination", "canonical_state"), "BS-S001"),
])
def test_current_reference_rejects_recipe_substitution(
  path: tuple[str, ...], replacement: str,
) -> None:
  recipe = copy.deepcopy(_recipes()[SCHEDULE])
  target = recipe if len(path) == 1 else recipe[path[0]]
  target[path[-1]] = replacement
  result = _provenance(PACKAGE, SCHEDULE, recipe)
  assert result["status"] == "FAIL"
  assert any("runtime recipe differs" in item for item in result["errors"])


def test_current_reference_rejects_missing_canonical_identity(tmp_path: Path) -> None:
  payload = json.loads((PACKAGE / "acquisition-recipes.json").read_bytes())
  recipe = next(row for row in payload["recipes"] if row["reference_id"] == SCHEDULE)
  assert recipe["destination"].pop("canonical_state") == "BS-S002"
  fixture = tmp_path / "acquisition-recipes.json"
  fixture.write_text(json.dumps(payload), encoding="utf-8")
  with pytest.raises(loader.GraphReferenceError, match=r"destination\.canonical_state must be present"):
    loader.load_graph_reference_recipes(fixture, resolution_root=ROOT)
  result = _provenance(PACKAGE, SCHEDULE, recipe)
  assert result["status"] == "FAIL"
  assert any("runtime recipe differs" in item for item in result["errors"])


def test_current_reference_checks_and_comparison_use_verified_bytes(monkeypatch) -> None:
  recipes = _recipes()
  contract = _reference_check_contract(recipes)
  assert contract.transition is not None
  run = PACKAGE / "runs" / SCHEDULE
  benchmark_run = BENCHMARK / "runs" / "bs-sem-115-change-service-schedule-v1-seeded"
  reads: dict[Path, int] = {}
  sealed = False
  original_open = Path.open
  verify_package = loader._booking_reference_package_errors

  def count_package_reads(path, *args, **kwargs):
    if path.is_relative_to(PACKAGE):
      assert not sealed, f"validation reopened a sealed artifact: {path.name}"
      reads[path] = reads.get(path, 0) + 1
    return original_open(path, *args, **kwargs)

  def close_package_reads(*args, **kwargs):
    nonlocal sealed
    result = verify_package(*args, **kwargs)
    assert not result[0]
    sealed = True
    return result

  monkeypatch.setattr(Path, "open", count_package_reads)
  monkeypatch.setattr(loader, "_booking_reference_package_errors", close_package_reads)
  verified = {}
  result = loader.validate_graph_reference(
    recipes, SCHEDULE, PACKAGE, contract, {}, verified_artifacts_out=verified)
  assert result["status"] == "PASS", result
  assert sealed and reads and all(count == 1 for count in reads.values())
  assert run / "states/state_0001/dom.html" in verified
  assert run / "states/state_0001/aria_snapshot.json" in verified
  comparison = _compare_destination_to_reference(
    benchmark_run, "seeded",
    replace(contract.transition.seeded, destination_state="state_0001"),
    {"status": "PASS", "destination": "state_0001"},
    DestinationReference(run, result["destination_state"], verified),
  )
  assert comparison["status"] == "PASS", comparison


def test_current_reference_rejects_cross_run_and_unknown_identity() -> None:
  recipes = _recipes()
  cross_run = _provenance(PACKAGE, SERVICES, recipes[SCHEDULE])
  assert cross_run["status"] == "FAIL"
  assert any("Booking reference run" in item for item in cross_run["errors"])
  unknown = dict(recipes[SCHEDULE], reference_id=SCHEDULE + "-unknown")
  result = _provenance(PACKAGE, SCHEDULE, unknown)
  assert result["status"] == "FAIL"
  assert "Booking reference id is not part of the reviewed package" in result["errors"]


def test_current_reference_rejects_case_action_and_reference_id_substitution() -> None:
  recipes = _recipes()
  contract = _reference_check_contract(recipes)
  with pytest.raises(loader.GraphReferenceError, match="belongs to"):
    loader.validate_graph_reference(
      recipes, SERVICES, PACKAGE, replace(contract, case_id="bs-sem-124"), {})
  with pytest.raises(loader.GraphReferenceError, match="requested reference"):
    loader.validate_graph_reference(
      {SERVICES: recipes[SCHEDULE]}, SERVICES, PACKAGE, contract, {})
  transition = replace(
    contract.transition,
    seeded=replace(contract.transition.seeded, trigger={"data_testid": "change-appointment"}))
  with pytest.raises(loader.GraphReferenceError, match="reviewed benchmark action"):
    loader.validate_graph_reference(
      recipes, SCHEDULE, PACKAGE, replace(contract, transition=transition), {})


def test_current_reference_dispatch_does_not_replace_existing_booking_packages() -> None:
  for old in (loader.BOOKING_BATCH_C_REFERENCE_PACKAGE,
              loader.BOOKING_BATCH_C_HISTORICAL_REFERENCE_PACKAGE_V2):
    for reference_id in old["reference_ids"]:
      assert loader._booking_reference_package(reference_id) is old
      assert reference_id not in EXPECTED
