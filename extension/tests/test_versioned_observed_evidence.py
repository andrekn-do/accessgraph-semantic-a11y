from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

import extension.tools.materialize_observed_evidence as observed_evidence
from extension.tools import current_policy_validation
from extension.tools.artifact_isolation import (
  DestinationReference,
  Status,
  contract_from_dict,
  validate_case,
)
from extension.tools.materialize_observed_evidence import (
  ObservedEvidenceError,
  materialize_observed_evidence,
)
from extension.tools.transformed_references import tree_sha256


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
MAPPING_PATH = PACKAGE / "versioned-observed-runs-v2.json"
EXPECTED_RUNS = {
  ("cp-sem-066", "clean"): (
    33, 532261, "be961314ae71e046c1e91551ae88cabd48b60444f480d39317661293dd9d25d7"),
  ("cp-sem-066", "seeded"): (
    33, 627047, "c11989a0e7dbca1f206e86238d90098fbe84a2a9abac32ed99b9af9f9dc6b7fd"),
  ("fp-sem-061", "clean"): (
    33, 771370, "3faeb61da0ca21798f06429fcd26de3c2d2ec59e9a1e69cf31d7f6cc2ae7694b"),
  ("fp-sem-061", "seeded"): (
    33, 737107, "1a659fb723ddc3dbaf0bab2efcb85a6a663aba1967da13b81cd9777e36336fa8"),
  ("fp-sem-044", "clean"): (
    28, 367983, "cd83fffb04dd4d0e3fc1b342ec09fba135a9e4e80b924b42bc08d24ed01f36ac"),
  ("fp-sem-044", "seeded"): (
    31, 377054, "33b05c782b9ed28c267d41f87c8b890df1ac1a4588b617296c9d494448c30d01"),
}
MANIFEST_REPLACEMENTS = {
  "pilot-manifest.json": ("pilot-manifest-v2.json", "fp-sem-044"),
  "batch-c-group-4-manifest.json": ("batch-c-group-4-manifest-v2.json", "cp-sem-066"),
  "batch-c-group-5-manifest.json": ("batch-c-group-5-manifest-v2.json", "fp-sem-061"),
}


def _read_json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _inventory(root: Path) -> tuple[int, int, str]:
  files = [path for path in root.rglob("*") if path.is_file()]
  return len(files), sum(path.stat().st_size for path in files), tree_sha256(root)


def _tree_bytes(root: Path) -> dict[str, bytes]:
  return {
    path.relative_to(root).as_posix(): path.read_bytes()
    for path in root.rglob("*") if path.is_file()
  }


def _materialize(tmp_path: Path) -> Path:
  artifact_root = tmp_path / "artifacts"
  artifact_root.mkdir()
  result = materialize_observed_evidence(MAPPING_PATH, artifact_root)
  assert result["status"] == "PASS"
  assert len(result["runs"]) == 6
  return artifact_root


def test_mapping_pins_exactly_six_authenticated_source_trees() -> None:
  mapping = _read_json(MAPPING_PATH)
  assert mapping["schema_version"] == "versioned-observed-evidence-map-v2"
  assert mapping["status"] == "inactive"
  assert mapping["accepted_current_policy_membership"] == 121
  assert len(mapping["runs"]) == 6
  assert {(run["case_id"], run["role"]) for run in mapping["runs"]} == set(EXPECTED_RUNS)

  destinations = set()
  for run in mapping["runs"]:
    key = (run["case_id"], run["role"])
    expected = EXPECTED_RUNS[key]
    source = ROOT / run["source_path"]
    assert _inventory(source) == expected
    assert (run["file_count"], run["size_bytes"], run["tree_sha256"]) == expected
    assert run["runtime_path"] == (
      f"versioned-observed-runs/v2/{run['case_id']}/{run['role']}")
    destinations.add(run["runtime_path"])

  assert len(destinations) == 6
  assert sum(value[0] for value in EXPECTED_RUNS.values()) == 191
  assert sum(value[1] for value in EXPECTED_RUNS.values()) == 3412822


def test_v2_manifests_change_only_the_three_selected_run_pairs() -> None:
  for historical_name, (versioned_name, case_id) in MANIFEST_REPLACEMENTS.items():
    historical = _read_json(PACKAGE / historical_name)
    versioned = _read_json(PACKAGE / versioned_name)
    assert historical.keys() == versioned.keys()
    assert historical["schema_version"] == versioned["schema_version"]
    assert historical["description"] == versioned["description"]
    assert len(historical["cases"]) == len(versioned["cases"])

    historical_by_id = {item["case_id"]: item for item in historical["cases"]}
    versioned_by_id = {item["case_id"]: item for item in versioned["cases"]}
    assert historical_by_id.keys() == versioned_by_id.keys()
    for current_case_id in historical_by_id:
      if current_case_id != case_id:
        assert historical_by_id[current_case_id] == versioned_by_id[current_case_id]
        continue
      expected = copy.deepcopy(historical_by_id[current_case_id])
      expected["clean_run"] = f"versioned-observed-runs/v2/{case_id}/clean"
      expected["seeded_run"] = f"versioned-observed-runs/v2/{case_id}/seeded"
      assert versioned_by_id[current_case_id] == expected


def test_active_manifest_combination_uses_v2_with_expanded_membership() -> None:
  plan_path = PACKAGE / "current-policy-validation-plan.json"
  plan = _read_json(plan_path)
  active = set(plan["active_manifests"])
  versioned = {
    value[0] for value in MANIFEST_REPLACEMENTS.values()
  }
  historical = set(MANIFEST_REPLACEMENTS)

  combined = current_policy_validation.build_combined_manifest(plan)
  assert len(combined["cases"]) == 179
  assert len({item["case_id"] for item in combined["cases"]}) == 179
  assert {item["case_id"] for item in combined["cases"]} >= {
    "cp-sem-010", "cp-sem-077", "fp-sem-024", "fp-sem-033", "fp-sem-036",
    "fp-sem-039", "fp-sem-065", "fp-sem-069"}
  assert versioned.issubset(active)
  assert historical.isdisjoint(active)
  assert _read_json(plan_path) == plan


def test_materialization_is_exact_and_idempotent(tmp_path: Path) -> None:
  artifact_root = _materialize(tmp_path)
  mapping = _read_json(MAPPING_PATH)
  before: dict[str, dict[str, bytes]] = {}
  for run in mapping["runs"]:
    destination = artifact_root / run["runtime_path"]
    source = ROOT / run["source_path"]
    assert _inventory(destination) == EXPECTED_RUNS[(run["case_id"], run["role"])]
    assert _tree_bytes(destination) == _tree_bytes(source)
    before[run["runtime_path"]] = _tree_bytes(destination)

  repeated = materialize_observed_evidence(MAPPING_PATH, artifact_root)
  assert {item["action"] for item in repeated["runs"]} == {"verified-existing"}
  for relative, expected in before.items():
    assert _tree_bytes(artifact_root / relative) == expected


def test_mismatching_destination_is_rejected_without_overwrite(tmp_path: Path) -> None:
  artifact_root = _materialize(tmp_path)
  mapping = _read_json(MAPPING_PATH)
  first = mapping["runs"][0]
  changed = artifact_root / first["runtime_path"] / "run_metadata.json"
  changed.write_bytes(changed.read_bytes() + b"\n")
  before = {
    run["runtime_path"]: _tree_bytes(artifact_root / run["runtime_path"])
    for run in mapping["runs"]
  }

  with pytest.raises(ObservedEvidenceError, match="existing destination identity mismatch"):
    materialize_observed_evidence(MAPPING_PATH, artifact_root)

  for relative, expected in before.items():
    assert _tree_bytes(artifact_root / relative) == expected


@pytest.mark.parametrize("runtime_path", ["/absolute/run", "../escape", "C:/escape"])
def test_materializer_rejects_unsafe_destination_paths(
  tmp_path: Path, runtime_path: str,
) -> None:
  repository = tmp_path / "repository"
  source = repository / "evidence"
  artifact_root = tmp_path / "artifacts"
  source.mkdir(parents=True)
  artifact_root.mkdir()
  (source / "capture.txt").write_text("evidence\n", encoding="utf-8")
  mapping = {
    "schema_version": "versioned-observed-evidence-map-v2",
    "status": "inactive",
    "runs": [{
      "case_id": "sample-sem-001",
      "role": "clean",
      "source_path": "evidence",
      "runtime_path": runtime_path,
      "file_count": 1,
      "size_bytes": (source / "capture.txt").stat().st_size,
      "tree_sha256": tree_sha256(source),
    }],
  }
  mapping_path = repository / "mapping.json"
  mapping_path.write_text(json.dumps(mapping), encoding="utf-8")

  with pytest.raises(ObservedEvidenceError, match="confined relative path"):
    materialize_observed_evidence(
      mapping_path, artifact_root, repository_root=repository)
  assert list(artifact_root.iterdir()) == []


def test_materializer_rejects_duplicate_destinations_before_writing(tmp_path: Path) -> None:
  mapping = _read_json(MAPPING_PATH)
  mapping["runs"] = [copy.deepcopy(mapping["runs"][0]), copy.deepcopy(mapping["runs"][1])]
  mapping["runs"][1]["runtime_path"] = mapping["runs"][0]["runtime_path"]
  mapping_path = tmp_path / "duplicate.json"
  mapping_path.write_text(json.dumps(mapping), encoding="utf-8")
  artifact_root = tmp_path / "artifacts"
  artifact_root.mkdir()

  with pytest.raises(ObservedEvidenceError, match="duplicate destination mapping"):
    materialize_observed_evidence(mapping_path, artifact_root)
  assert list(artifact_root.iterdir()) == []


@pytest.mark.parametrize(
  "runtime_paths",
  (("runs/a", "runs/a/nested"), ("runs/a/nested", "runs/a")),
)
def test_materializer_rejects_overlapping_destinations_before_writing(
  tmp_path: Path, runtime_paths: tuple[str, str],
) -> None:
  mapping = _read_json(MAPPING_PATH)
  mapping["runs"] = [
    copy.deepcopy(mapping["runs"][0]),
    copy.deepcopy(mapping["runs"][1]),
  ]
  for run, runtime_path in zip(mapping["runs"], runtime_paths, strict=True):
    run["runtime_path"] = runtime_path
  mapping_path = tmp_path / "overlap.json"
  mapping_path.write_text(json.dumps(mapping), encoding="utf-8")
  artifact_root = tmp_path / "artifacts"
  artifact_root.mkdir()

  with pytest.raises(ObservedEvidenceError, match="conflicting destination mappings"):
    materialize_observed_evidence(mapping_path, artifact_root)
  assert list(artifact_root.iterdir()) == []


def test_materializer_rejects_nested_run_beneath_existing_parent(
  tmp_path: Path,
) -> None:
  mapping = _read_json(MAPPING_PATH)
  parent_run = copy.deepcopy(mapping["runs"][0])
  parent_run["runtime_path"] = "runs/a"
  parent_mapping = {**mapping, "runs": [parent_run]}
  parent_mapping_path = tmp_path / "parent.json"
  parent_mapping_path.write_text(json.dumps(parent_mapping), encoding="utf-8")
  artifact_root = tmp_path / "artifacts"
  artifact_root.mkdir()
  materialize_observed_evidence(parent_mapping_path, artifact_root)
  parent = artifact_root / "runs/a"
  before_bytes = _tree_bytes(parent)
  before_hash = tree_sha256(parent)

  nested_run = copy.deepcopy(mapping["runs"][1])
  nested_run["runtime_path"] = "runs/a/nested"
  conflict_mapping = {**mapping, "runs": [parent_run, nested_run]}
  conflict_mapping_path = tmp_path / "existing-parent-conflict.json"
  conflict_mapping_path.write_text(json.dumps(conflict_mapping), encoding="utf-8")

  with pytest.raises(ObservedEvidenceError, match="conflicting destination mappings"):
    materialize_observed_evidence(conflict_mapping_path, artifact_root)
  assert _tree_bytes(parent) == before_bytes
  assert tree_sha256(parent) == before_hash


def test_materializer_allows_nonoverlapping_sibling_names(tmp_path: Path) -> None:
  mapping = _read_json(MAPPING_PATH)
  mapping["runs"] = [
    copy.deepcopy(mapping["runs"][0]),
    copy.deepcopy(mapping["runs"][1]),
  ]
  mapping["runs"][0]["runtime_path"] = "runs/a"
  mapping["runs"][1]["runtime_path"] = "runs/abc"
  mapping_path = tmp_path / "siblings.json"
  mapping_path.write_text(json.dumps(mapping), encoding="utf-8")
  artifact_root = tmp_path / "artifacts"
  artifact_root.mkdir()

  result = materialize_observed_evidence(mapping_path, artifact_root)

  assert result["status"] == "PASS"
  assert (artifact_root / "runs/a").is_dir()
  assert (artifact_root / "runs/abc").is_dir()


def test_materializer_revalidates_every_final_destination(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
  mapping = _read_json(MAPPING_PATH)
  mapping["runs"] = [
    copy.deepcopy(mapping["runs"][0]),
    copy.deepcopy(mapping["runs"][1]),
  ]
  mapping_path = tmp_path / "final-verification.json"
  mapping_path.write_text(json.dumps(mapping), encoding="utf-8")
  artifact_root = tmp_path / "artifacts"
  artifact_root.mkdir()
  original_verify = observed_evidence._verify
  final_verifications: list[tuple[str, str]] = []

  def tracking_verify(plan, root: Path, label: str) -> None:
    original_verify(plan, root, label)
    if label == "final destination":
      final_verifications.append((plan.case_id, plan.role))

  monkeypatch.setattr(observed_evidence, "_verify", tracking_verify)
  result = materialize_observed_evidence(mapping_path, artifact_root)
  repeated = materialize_observed_evidence(mapping_path, artifact_root)

  assert result["status"] == "PASS"
  assert {item["action"] for item in repeated["runs"]} == {"verified-existing"}
  expected = [(run["case_id"], run["role"]) for run in mapping["runs"]]
  assert final_verifications == [*expected, *expected]


def test_materializer_rejects_reparse_source_content(tmp_path: Path) -> None:
  repository = tmp_path / "repository"
  source = repository / "evidence"
  outside = tmp_path / "outside"
  artifact_root = tmp_path / "artifacts"
  source.mkdir(parents=True)
  outside.mkdir()
  artifact_root.mkdir()
  (outside / "capture.txt").write_text("outside\n", encoding="utf-8")
  link = source / "linked"
  if os.name == "nt":
    created = subprocess.run(
      ["cmd", "/c", "mklink", "/J", str(link), str(outside)],
      check=False, capture_output=True, text=True,
    )
    if created.returncode:
      pytest.skip(f"junction creation is unavailable: {created.stderr}")
  else:
    try:
      link.symlink_to(outside, target_is_directory=True)
    except OSError as exc:
      pytest.skip(f"symlink creation is unavailable: {exc}")
  mapping = {
    "schema_version": "versioned-observed-evidence-map-v2",
    "status": "inactive",
    "runs": [{
      "case_id": "sample-sem-001",
      "role": "clean",
      "source_path": "evidence",
      "runtime_path": "versioned/sample",
      "file_count": 1,
      "size_bytes": (outside / "capture.txt").stat().st_size,
      "tree_sha256": "0" * 64,
    }],
  }
  mapping_path = repository / "mapping.json"
  mapping_path.write_text(json.dumps(mapping), encoding="utf-8")

  with pytest.raises(ObservedEvidenceError, match="symlink or junction"):
    materialize_observed_evidence(
      mapping_path, artifact_root, repository_root=repository)
  assert list(artifact_root.iterdir()) == []


@pytest.mark.parametrize(
  ("case_id", "contract_path", "references"),
  (
    (
      "cp-sem-066",
      "contracts/batch-c-group-4-review-pending/cp-sem-066.json",
      {
        "clean": (
          "review-evidence/cp-sem-066/clean-references-v2/"
          "course-cp-sem-066-natural-step2",
          "enroll-natural-step2",
        ),
        "seeded": (
          "review-evidence/cp-sem-066/clean-references-v2/"
          "course-cp-sem-066-initialized-step1-saved",
          "enroll-initialized-saved-details",
        ),
      },
    ),
    (
      "fp-sem-061",
      "contracts/batch-c-group-5-review-pending/fp-sem-061.json",
      {
        "clean": (
          "review-evidence/fp-sem-061/clean-references-v2/"
          "finance-fp-sem-061-natural-six",
          "statements-destination",
        ),
        "seeded": (
          "review-evidence/fp-sem-061/clean-references-v2/"
          "finance-fp-sem-061-initialized-older-only",
          "statements-destination",
        ),
      },
    ),
  ),
)
def test_materialized_transition_evidence_passes_production_comparison(
  tmp_path: Path,
  case_id: str,
  contract_path: str,
  references: dict[str, tuple[str, str]],
) -> None:
  artifact_root = _materialize(tmp_path)
  contract = contract_from_dict(_read_json(PACKAGE / contract_path))
  destination_references = {
    side: DestinationReference(PACKAGE / path, state)
    for side, (path, state) in references.items()
  }
  result = validate_case(
    artifact_root / f"versioned-observed-runs/v2/{case_id}/clean",
    artifact_root / f"versioned-observed-runs/v2/{case_id}/seeded",
    contract,
    destination_references,
  )
  assert result["overall_status"] == Status.PASS.value, result


def test_materialized_fp_sem_044_passes_corrected_production_contract(
  tmp_path: Path,
) -> None:
  artifact_root = _materialize(tmp_path)
  contract = contract_from_dict(_read_json(
    PACKAGE / "contracts/pilot-revision-reviewed/fp-sem-044.json"))
  result = validate_case(
    artifact_root / "versioned-observed-runs/v2/fp-sem-044/clean",
    artifact_root / "versioned-observed-runs/v2/fp-sem-044/seeded",
    contract,
  )
  assert result["overall_status"] == Status.PASS.value, result
