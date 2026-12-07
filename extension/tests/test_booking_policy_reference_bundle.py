import hashlib
import json

import pytest

from extension.tools import current_policy_validation as policy
from extension.tools import graph_references as graph
from extension.tools.transformed_references import tree_sha256


def _write(root, name, data):
  path = root / name
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_bytes(data)
  return hashlib.sha256(data).hexdigest()


def _seal(root, name, key, pins):
  inventory = [{"path": path, "sha256": digest} for path, digest in sorted(pins.items())]
  return _write(root, name, json.dumps({key: inventory}).encode())


@pytest.fixture
def booking_archives(tmp_path, monkeypatch):
  repo = tmp_path / "repo"
  archive = tmp_path / "archive"
  monkeypatch.setattr(policy, "REPOSITORY_ROOT", repo)
  monkeypatch.setattr(graph, "REPOSITORY_ROOT", repo)
  packages = {}
  sources = []
  cases = []
  for case, package, output, recipe_file, recipe_root in (
    ("bs-sem-115", "current", "runs/current-ref", "acquisition-recipes.json", "."),
    ("bs-sem-124", "historical", "historical-ref",
     "payload/acquisition-recipes.json", "historical-contracts"),
  ):
    ref = package + "-ref"
    package_root = archive / package
    invariant = {"dom_facts": [{"path": "testid:heading"}], "ax_fragments": ["heading"]}
    recipe = {
      "reference_id": ref, "case_id": case, "application": "booking-scheduler",
      "clean_profile": "booking-clean", "contract": case + ".json", "output_subdir": output,
      "contract_invariant": "clean", "trigger": {"data_testid": "change-service",
        "text": "Change service", "action_text": "Change service"},
      "source": {"runner_state": "review", "focused_state": "review", "route": "/review",
                 "h1": "Review", "canonical_state": "BS-S004"},
      "destination": {"focused_state": "services", "route": "/services",
                      "h1": "Services", "canonical_state": "BS-S001"},
      "source_invariant": invariant, "reference_invariant": invariant,
      "contract_binding": {"dom_fact_paths": ["testid:heading"], "ax_fragments": ["heading"]},
    }
    _write(repo / recipe_root, case + ".json", b"{}")
    recipe_pin = _write(package_root, recipe_file, json.dumps({"recipes": [recipe]}).encode())
    archived_output = ("payload/references/" + output if package == "historical" else output)
    run_pin = _write(package_root, archived_output + "/dom.html", b"<h1>Services</h1>")
    packages[ref] = {
      "package_id": package,
      "format": "current-source-v1" if case == "bs-sem-115" else "historical-v2",
      "manifest_sha256": _seal(package_root, "package-manifest.json", "files",
                               {recipe_file: recipe_pin, archived_output + "/dom.html": run_pin}),
      "package_tree_sha256": _write(package_root, "package-tree.txt", b"test seal"),
      "required_files": {recipe_file: recipe_pin},
    }
    sources.append({"booking_package": package, "recipe_root": recipe_root,
                    "references": {ref: tree_sha256(package_root / archived_output)}})
    cases.append({"case_id": case, "destination_references": {"clean": ref}})
  stage_a = archive / "stage-a"
  build_pin = _write(stage_a, "build/index.html", b"frozen build")
  packages["current-ref"]["benchmark_package_id"] = "stage-a"
  packages["current-ref"]["source"] = {
    "stage_a_acquisition_manifest_sha256": _seal(
      stage_a, "acquisition-manifest.json", "artifact_inventory", {"build/index.html": build_pin}),
  }
  monkeypatch.setattr(policy, "_booking_reference_package", packages.get)
  monkeypatch.setattr(graph, "_booking_reference_package", packages.get)
  return archive, {"reference_sources": sources}, {"cases": cases}


def test_policy_keeps_both_booking_layouts_and_exact_recipes(tmp_path, booking_archives):
  archive, plan, manifest = booking_archives
  root, merged = policy.prepare_reference_bundle(
    plan, manifest, tmp_path / "bundle", booking_archive_root=archive)
  recipes = graph.load_graph_reference_recipes(merged)
  for package, ref, recipe_file in (
    ("current", "current-ref", "acquisition-recipes.json"),
    ("historical", "historical-ref", "payload/acquisition-recipes.json"),
  ):
    recipe = recipes[ref]
    original = json.loads((archive / package / recipe_file).read_bytes())["recipes"][0]
    assert graph._public_recipe(recipe) == original
    archived_root = root / package
    if package == "historical":
      archived_root = archived_root / "payload" / "references"
    assert graph._reference_run_path(root, recipe, booking_bundle=True) == (
      archived_root / original["output_subdir"])
    assert tree_sha256(root / package) == tree_sha256(archive / package)
  assert not (root / "current-ref").exists()
  assert tree_sha256(root / "stage-a") == tree_sha256(archive / "stage-a")


def test_booking_bundle_rejects_changed_stage_a_bytes(tmp_path, booking_archives):
  archive, plan, manifest = booking_archives
  _write(archive / "stage-a", "build/index.html", b"changed build")
  with pytest.raises(policy.ManifestIntegrityError, match="provenance digest differs"):
    policy.prepare_reference_bundle(plan, manifest, tmp_path / "bundle",
                                    booking_archive_root=archive)


def test_booking_bundle_requires_explicit_archive(tmp_path, booking_archives):
  _, plan, manifest = booking_archives
  with pytest.raises(policy.ManifestIntegrityError, match="archive root is missing"):
    policy.prepare_reference_bundle(plan, manifest, tmp_path / "bundle")
