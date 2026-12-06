from __future__ import annotations

import asyncio
import copy
import hashlib
import json
from contextlib import asynccontextmanager
from pathlib import Path

import pytest

from extension.tools import graph_references
from extension.tools.artifact_isolation import (
  Status,
  TransitionSide,
  validate_destination_reference,
)
from extension.tools.graph_references import (
  BOOKING_CLEAN_PROFILE,
  GraphReferenceError,
  _application_source_revision,
  _open_clean_run,
  _validate_reference_provenance,
  load_graph_reference_recipes,
)
from scripts.benchmarks.booking import runner as booking_runner


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
PACKAGE_ID = graph_references.BOOKING_BATCH_C_REFERENCE_PACKAGE["package_id"]
REFERENCE_IDS = (
  "booking-bs-sem-115-clean-schedule",
  "booking-bs-sem-115-clean-services",
  "booking-bs-sem-124-clean-confirmation",
  "booking-bs-sem-124-clean-details",
)


def _recipe(
  reference_id: str = REFERENCE_IDS[0],
  *,
  case_id: str = "bs-sem-115",
  side: str = "clean",
  source_state: str = "services",
  source_route: str = "/services",
  source_canonical: str | None = "BS-S001",
  destination_route: str = "/schedule",
  destination_canonical: str | None = "BS-S002",
) -> dict:
  return {
    "reference_id": reference_id,
    "case_id": case_id,
    "application": "booking-scheduler",
    "clean_profile": BOOKING_CLEAN_PROFILE,
    "contract": "contract.json",
    "contract_invariant": side,
    "requires_contract_declaration": False,
    "output_subdir": reference_id,
    "source": {
      "runner_state": source_state,
      "focused_state": f"{source_state}-source",
      "route": source_route,
      "canonical_state": source_canonical,
      "h1": "Source",
    },
    "destination": {
      "focused_state": "destination",
      "route": destination_route,
      "canonical_state": destination_canonical,
      "url": destination_route,
      "h1": "Destination",
    },
    "trigger": {
      "data_testid": "continue",
      "text": "Continue",
      "action_text": "Continue",
    },
    "source_invariant": {
      "dom_facts": [{"path": "testid:source", "field": "text", "value": "Source"}],
      "ax_fragments": ['  - heading "Source" [level=1]'],
    },
    "reference_invariant": {
      "dom_facts": [{
        "path": "testid:destination", "field": "text", "value": "Destination",
      }],
      "ax_fragments": ['  - heading "Destination" [level=1]'],
    },
    "contract_binding": {
      "dom_fact_paths": ["testid:destination"],
      "ax_fragments": ['  - heading "Destination" [level=1]'],
    },
    "independent_workflow": ["establish source", "activate Continue"],
  }


def _write_recipes(tmp_path: Path, recipes: list[dict]) -> Path:
  tmp_path.mkdir(parents=True, exist_ok=True)
  (tmp_path / "contract.json").write_text("{}\n", encoding="utf-8")
  path = tmp_path / "recipes.json"
  path.write_text(json.dumps({"recipes": recipes}) + "\n", encoding="utf-8")
  return path


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value: object) -> None:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def _trusted_package(tmp_path: Path, monkeypatch) -> tuple[Path, dict]:
  recipe = _recipe()
  package_root = tmp_path / PACKAGE_ID
  run = package_root / "payload" / "references" / recipe["reference_id"]
  run.mkdir(parents=True)
  current_source = _application_source_revision("booking-scheduler")
  source_provenance = {
    "repository_root": "D:/historical/repository",
    "repository_commit": "a" * 40,
    "repository_tree": "b" * 40,
    "application_source_root": current_source["source_root"],
    "tracked_file_count": current_source["file_count"],
    "canonical_content_sha256": current_source["sha256"],
  }
  tooling = copy.deepcopy(
    graph_references.BOOKING_BATCH_C_REFERENCE_PACKAGE["tooling"])
  capture = {
    "schema_version": "clean-graph-reference-capture-v1",
    "reference_id": recipe["reference_id"],
    "case_id": recipe["case_id"],
    "application": recipe["application"],
    "profile": recipe["clean_profile"],
    "source": {
      "focused_state": recipe["source"]["focused_state"],
      "route": recipe["source"]["route"],
      "canonical_state": recipe["source"]["canonical_state"],
    },
    "destination": {
      "focused_state": recipe["destination"]["focused_state"],
      "route": recipe["destination"]["route"],
      "canonical_state": recipe["destination"]["canonical_state"],
      "url": recipe["destination"]["url"],
    },
    "trigger": recipe["trigger"],
    "seeded_mutations_activated": False,
    "contract_invariant": recipe["contract_invariant"],
    "booking_reference_acquisition": {
      "application_profile": BOOKING_CLEAN_PROFILE,
      "source_runner_state": recipe["source"]["runner_state"],
      "independent_workflow": recipe["independent_workflow"],
      "reached_source_route": recipe["source"]["route"],
      "observed_destination_route": recipe["destination"]["route"],
      "verified_preview_origin": "http://127.0.0.1:4123",
      "actual_source_url": "http://127.0.0.1:4123/services",
      "actual_destination_url": "http://127.0.0.1:4123/schedule",
      "separate_from_case_validation_runs": True,
      "case_artifacts_copied": False,
      "source_and_tooling": {"application_source": source_provenance, **tooling},
    },
  }
  metadata = {
    "schema_version": "1",
    "run_id": recipe["reference_id"],
    "generator": "focused_scripted_state_normalizer",
    "acquisition_method": "focused_scripted",
    "app_name": recipe["application"],
    "benchmark_name": f"clean-reference-{recipe['reference_id']}",
    "source_script": "payload/acquisition_driver.py",
    "source_assertion_run_dir": None,
    "ordinary_crawler_policy_changed": False,
    "semantic_judgments_included": False,
    "state_count": 2,
    "transition_count": 1,
    "states": [
      {
        "state_id": "state_0000",
        "benchmark_state_id": recipe["source"]["canonical_state"],
        "focused_state_name": recipe["source"]["focused_state"],
        "route": recipe["source"]["route"],
        "parent_state_id": None,
      },
      {
        "state_id": "state_0001",
        "benchmark_state_id": recipe["destination"]["canonical_state"],
        "focused_state_name": recipe["destination"]["focused_state"],
        "route": recipe["destination"]["route"],
        "parent_state_id": "state_0000",
      },
    ],
  }
  _write_json(run / "reference_capture.json", capture)
  _write_json(run / "run_metadata.json", metadata)
  _write_json(run / "graph.json", {"edges": []})
  _write_json(run / "transitions.json", {"transitions": []})
  _write_json(package_root / "payload" / "acquisition-recipes.json", {
    "recipes": [recipe],
  })
  (package_root / "payload" / "acquisition_driver.py").write_text(
    "# reviewed acquisition driver\n", encoding="utf-8")
  _write_json(package_root / "payload" / "source-provenance.json", source_provenance)
  _write_json(package_root / "payload" / "technical-check-results.json", {"status": "PASS"})

  payload_files = sorted(
    (path for path in package_root.rglob("*") if path.is_file()),
    key=lambda path: path.relative_to(package_root).as_posix(),
  )
  entries = [{
    "path": path.relative_to(package_root).as_posix(),
    "sha256": _sha256(path),
    "size": path.stat().st_size,
  } for path in payload_files]
  canonical_tree = "".join(
    f"{entry['path']}\t{entry['sha256']}\t{entry['size']}\n" for entry in entries)
  tree_sha256 = hashlib.sha256(canonical_tree.encode("utf-8")).hexdigest()
  (package_root / "package-tree.txt").write_bytes(canonical_tree.encode("utf-8"))

  identity = copy.deepcopy(graph_references.BOOKING_BATCH_C_REFERENCE_PACKAGE)
  identity.update({
    "file_count": len(entries),
    "reference_ids": (recipe["reference_id"],),
    "package_tree_sha256": tree_sha256,
    "required_files": {
      path: next(entry["sha256"] for entry in entries if entry["path"] == path)
      for path in identity["required_files"]
    },
  })
  manifest = {
    "schema_version": "test-booking-reference-package-v1",
    "package_id": identity["package_id"],
    "repository_commit": identity["repository_commit"],
    "repository_tree": identity["repository_tree"],
    "reference_count": 1,
    "file_count": len(entries),
    "package_tree_sha256": tree_sha256,
    "files": entries,
  }
  _write_json(package_root / "package-manifest.json", manifest)
  identity["manifest_sha256"] = _sha256(package_root / "package-manifest.json")
  monkeypatch.setattr(
    graph_references, "BOOKING_BATCH_C_REFERENCE_PACKAGE", identity)
  return run, recipe


def test_booking_profile_source_root_and_four_recipe_ids(tmp_path: Path) -> None:
  recipes = [
    _recipe(),
    _recipe(
      REFERENCE_IDS[1], side="seeded", source_state="confirmation",
      source_route="/confirmation", source_canonical=None,
      destination_route="/services", destination_canonical="BS-S001"),
    _recipe(
      REFERENCE_IDS[2], case_id="bs-sem-124", source_state="review",
      source_route="/review", source_canonical="BS-S004",
      destination_route="/confirmation", destination_canonical=None),
    _recipe(
      REFERENCE_IDS[3], case_id="bs-sem-124", side="seeded",
      source_state="schedule", source_route="/schedule", source_canonical="BS-S002",
      destination_route="/details", destination_canonical="BS-S003"),
  ]
  loaded = load_graph_reference_recipes(_write_recipes(tmp_path, recipes))

  assert tuple(loaded) == REFERENCE_IDS
  assert loaded[REFERENCE_IDS[1]]["source"]["canonical_state"] is None
  assert _application_source_revision("booking-scheduler") == {
    "repository_head": graph_references._application_source_revision(
      "booking-scheduler")["repository_head"],
    "source_root": "benchmarks/local-spas/booking-scheduler",
    "file_count": 29,
    "sha256": "32f6e82ee51d4935a7a1916bbd66b8677b6e721e13982a21757e4d7947e1da71",
  }


@pytest.mark.parametrize("canonical", ["missing", ""])
def test_booking_source_canonical_identity_must_be_explicit(
  tmp_path: Path, canonical: str,
) -> None:
  recipe = _recipe()
  if canonical == "missing":
    recipe["source"].pop("canonical_state")
  else:
    recipe["source"]["canonical_state"] = canonical

  with pytest.raises(GraphReferenceError, match="canonical_state must be"):
    load_graph_reference_recipes(_write_recipes(tmp_path, [recipe]))


def test_booking_rejects_wrong_profile_state_and_source_root(
  tmp_path: Path, monkeypatch,
) -> None:
  wrong_profile = _recipe()
  wrong_profile["clean_profile"] = "booking-seeded"
  with pytest.raises(GraphReferenceError, match="must use clean profile"):
    load_graph_reference_recipes(_write_recipes(tmp_path / "profile", [wrong_profile]))

  wrong_state = _recipe()
  wrong_state["source"]["runner_state"] = "invented"
  with pytest.raises(GraphReferenceError, match="not a supported Booking"):
    load_graph_reference_recipes(_write_recipes(tmp_path / "state", [wrong_state]))

  monkeypatch.setitem(
    graph_references.APPLICATION_SOURCE_ROOTS,
    "booking-scheduler",
    Path("benchmarks/local-spas/missing-booking-source"),
  )
  with pytest.raises(GraphReferenceError, match="does not exist"):
    _application_source_revision("booking-scheduler")


def test_booking_dispatch_uses_existing_runner(monkeypatch) -> None:
  sentinel = object()
  observed = {}

  @asynccontextmanager
  async def fake_open_booking_run(browser, **kwargs):
    observed.update({"browser": browser, **kwargs})
    yield sentinel

  monkeypatch.setattr(booking_runner, "open_booking_run", fake_open_booking_run)

  async def exercise() -> object:
    async with _open_clean_run("browser", "http://booking", _recipe()) as run:
      return run

  assert asyncio.run(exercise()) is sentinel
  assert observed == {
    "browser": "browser",
    "base_url": "http://booking",
    "profile": BOOKING_CLEAN_PROFILE,
    "target_state": "services",
  }


def test_booking_external_package_provenance_is_strict(
  tmp_path: Path, monkeypatch,
) -> None:
  run, recipe = _trusted_package(tmp_path, monkeypatch)

  result = _validate_reference_provenance(run, recipe)

  assert result["status"] == Status.PASS.value, json.dumps(result, indent=2)
  assert result["booking_package"]["package_id"] == PACKAGE_ID


def test_booking_package_reference_cannot_select_generic_provenance(
  tmp_path: Path, monkeypatch,
) -> None:
  run, recipe = _trusted_package(tmp_path, monkeypatch)
  path = run / "run_metadata.json"
  metadata = json.loads(path.read_text(encoding="utf-8"))
  metadata["source_script"] = "extension/tools/capture_graph_references.py"
  _write_json(path, metadata)

  result = _validate_reference_provenance(run, recipe)

  assert result["status"] == Status.FAIL.value
  assert any(
    "source script is not the reviewed acquisition driver" in error
    for error in result["errors"])
  assert result["booking_package"]["package_id"] == PACKAGE_ID
  assert result["booking_package"]["manifest_sha256"]


@pytest.mark.parametrize(
  ("field", "value", "message"),
  [
    ("reference_id", "booking-unknown-reference", "not part of the reviewed package"),
    ("application", "checkout-flow", "application is not booking-scheduler"),
    ("clean_profile", "booking-seeded", "profile is not booking-clean"),
  ],
)
def test_booking_package_policy_fails_closed_for_identity_mismatch(
  tmp_path: Path, monkeypatch, field: str, value: str, message: str,
) -> None:
  run, recipe = _trusted_package(tmp_path, monkeypatch)
  recipe[field] = value

  result = _validate_reference_provenance(run, recipe)

  assert result["status"] == Status.FAIL.value
  assert any(message in error for error in result["errors"]), result
  assert "booking_package" in result


@pytest.mark.parametrize(
  ("tamper", "message"),
  [
    ("manifest", "manifest identity is incorrect"),
    ("driver", "file identity differs: payload/acquisition_driver.py"),
    ("script", "source script is not the reviewed acquisition driver"),
    ("source", "application source differs from the package record"),
    ("traversal", "package path is invalid"),
    ("missing", "fields are incomplete or unexpected"),
    ("ownership", "run metadata run_id does not identify"),
  ],
)
def test_booking_external_package_rejects_provenance_tampering(
  tmp_path: Path, monkeypatch, tamper: str, message: str,
) -> None:
  run, recipe = _trusted_package(tmp_path, monkeypatch)
  package_root = run.parents[2]
  if tamper == "manifest":
    path = package_root / "package-manifest.json"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
  elif tamper == "driver":
    (package_root / "payload" / "acquisition_driver.py").write_text(
      "# substituted driver\n", encoding="utf-8")
  elif tamper == "script":
    path = run / "run_metadata.json"
    value = json.loads(path.read_text(encoding="utf-8"))
    value["source_script"] = "payload/other.py"
    _write_json(path, value)
  elif tamper == "source":
    path = run / "reference_capture.json"
    value = json.loads(path.read_text(encoding="utf-8"))
    value["booking_reference_acquisition"]["source_and_tooling"][
      "application_source"]["application_source_root"] = "wrong/source"
    _write_json(path, value)
  elif tamper == "traversal":
    path = package_root / "package-manifest.json"
    value = json.loads(path.read_text(encoding="utf-8"))
    value["files"][0]["path"] = "../outside"
    _write_json(path, value)
  elif tamper == "missing":
    path = run / "reference_capture.json"
    value = json.loads(path.read_text(encoding="utf-8"))
    value["booking_reference_acquisition"].pop("case_artifacts_copied")
    _write_json(path, value)
  else:
    path = run / "run_metadata.json"
    value = json.loads(path.read_text(encoding="utf-8"))
    value["run_id"] = "other-reference"
    _write_json(path, value)

  result = _validate_reference_provenance(run, recipe)

  assert result["status"] == Status.FAIL.value
  assert any(message in error for error in result["errors"]), result


def _identity_run(tmp_path: Path, source_canonical: object) -> Path:
  run = tmp_path / "run"
  metadata = {
    "states": [
      {
        "state_id": "state_0000", "focused_state_name": "source",
        "route": "/confirmation", **(
          {} if source_canonical == "missing"
          else {"benchmark_state_id": source_canonical}),
      },
      {
        "state_id": "state_0001", "focused_state_name": "destination",
        "route": "/services", "benchmark_state_id": "BS-S001",
      },
    ],
  }
  _write_json(run / "run_metadata.json", metadata)
  for state, route, canonical in (
    ("state_0000", "/confirmation", source_canonical),
    ("state_0001", "/services", "BS-S001"),
  ):
    focused = {} if canonical == "missing" else {"benchmark_state_id": canonical}
    _write_json(run / "states" / state / "metadata.json", {
      "route": route,
      "url": f"http://127.0.0.1:4123{route}",
      "focused_acquisition": focused,
    })
  _write_json(run / "graph.json", {"edges": [{
    "from": "state_0000",
    "to": "state_0001",
    "action": {"primary_trigger": {"text": "Continue", "data_testid": "continue"}},
  }]})
  return run


@pytest.mark.parametrize(
  ("source_canonical", "source_route", "trigger", "destination", "expected"),
  [
    ("", "/confirmation", "Continue", "/services", Status.PASS.value),
    ("missing", "/confirmation", "Continue", "/services",
     Status.INSUFFICIENT_EVIDENCE.value),
    ("INVENTED", "/confirmation", "Continue", "/services", Status.FAIL.value),
    ("", "/wrong", "Continue", "/services", Status.FAIL.value),
    ("", "/confirmation", "Wrong", "/services", Status.FAIL.value),
    ("", "/confirmation", "Continue", "/wrong", Status.FAIL.value),
  ],
)
def test_explicit_null_does_not_weaken_route_transition_or_destination(
  tmp_path: Path,
  source_canonical: object,
  source_route: str,
  trigger: str,
  destination: str,
  expected: str,
) -> None:
  run = _identity_run(tmp_path, source_canonical)
  result = validate_destination_reference(
    run,
    "source",
    TransitionSide(
      destination_state="destination",
      expected_route=destination,
      expected_canonical_state="BS-S001",
      trigger={"text": trigger, "data_testid": "continue"},
      expected_url=destination,
    ),
    None,
    source_expected_route=source_route,
    source_expected_canonical_state=None,
  )

  if expected == Status.PASS.value:
    assert result["source_identity"]["status"] == Status.PASS.value
    assert result["transition"]["status"] == Status.PASS.value
  elif result["source_identity"]["status"] != Status.PASS.value:
    assert result["source_identity"]["status"] == expected
  else:
    assert result["transition"]["status"] == expected


def test_booking_references_remain_unapproved_and_unconfigured() -> None:
  plan = json.loads((
    REPOSITORY_ROOT / "extension" / "artifact_validation"
    / "current-policy-validation-plan.json").read_text(encoding="utf-8"))
  serialized_plan = json.dumps(plan, sort_keys=True)

  for reference_id in REFERENCE_IDS:
    assert reference_id not in serialized_plan
  validation_root = REPOSITORY_ROOT / "extension" / "artifact_validation"
  for case_id in ("bs-sem-115", "bs-sem-124"):
    assert not list(validation_root.glob(
      f"booking-{case_id}-artifact-contract-review*.json"))
