from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict
from extension.tools.graph_references import (
  _application_source_revision,
  load_graph_reference_recipes,
  validate_graph_reference,
)
from extension.tools.transformed_references import tree_sha256


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"

CASES = (
  {
    "case_id": "cp-sem-066",
    "application": "course-portal",
    "record": "cp-sem-066-frozen-source-reference-review-pending-v2.json",
    "recipe": "cp-sem-066-initialized-reference-recipes-v2.json",
    "historical_recipe": "cp-sem-066-initialized-reference-recipes.json",
    "root": "review-evidence/cp-sem-066/clean-references-v2",
    "contract": "contracts/batch-c-group-4-review-pending/cp-sem-066.json",
    "source_sha256": "cef10c92ffc3a28c1166c1ee7afb2b767ed9fcb2a68a50c3268b0515a3a59559",
    "initialized_id": "course-cp-sem-066-initialized-step1-saved",
    "initial_state": {"route": "/enroll", "enroll": {"detailsSaved": True}},
    "effect": {"property": "advances", "seeded_value": False, "clean_default": True},
  },
  {
    "case_id": "fp-sem-061",
    "application": "finance-portal",
    "record": "fp-sem-061-frozen-source-reference-review-pending-v2.json",
    "recipe": "fp-sem-061-initialized-reference-recipes-v2.json",
    "historical_recipe": "fp-sem-061-initialized-reference-recipes.json",
    "root": "review-evidence/fp-sem-061/clean-references-v2",
    "contract": "contracts/batch-c-group-5-review-pending/fp-sem-061.json",
    "source_sha256": "118051b323e2959aa42f0e5cc1b1f0aa54be74534f2e728b617801f6d2c2fbb2",
    "initialized_id": "finance-fp-sem-061-initialized-older-only",
    "initial_state": {"route": "/statements", "statements": {"savingsView": "older-only"}},
    "effect": {"property": "loadMode", "seeded_value": "replace", "clean_default": "append"},
  },
)


def _read_json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _artifact_path(reference: Path, key: str) -> Path:
  if key in {"reference_capture.json", "transitions.json"}:
    return reference / key
  state, kind = key.rsplit("_", 1)
  filenames = {
    "dom": "dom.html",
    "ax": "aria_snapshot.json",
    "screenshot": "screenshot.png",
  }
  return reference / "states" / state / filenames[kind]


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["case_id"])
def test_frozen_source_v2_reference_set_is_internally_valid(case: dict) -> None:
  record = _read_json(PACKAGE / case["record"])
  recipe_path = PACKAGE / case["recipe"]
  reference_root = PACKAGE / case["root"]

  assert record["review_status"] == "review-pending"
  assert record["approval_state"] == "not-approved"
  assert record["formal_authorization_established"] is False
  assert record["production_activation"] is False
  assert record["accepted_policy_change"] is False
  assert record["authoritative_semantics"]["effect"] == case["effect"]

  source = _application_source_revision(case["application"])
  assert source["source_root"] == record["frozen_baseline"]["source_root"]
  assert source["file_count"] == record["frozen_baseline"]["file_count"]
  assert source["sha256"] == case["source_sha256"]
  assert source["sha256"] == record["frozen_baseline"]["source_sha256"]

  assert recipe_path.read_bytes() == (PACKAGE / case["historical_recipe"]).read_bytes()
  assert _sha256(recipe_path) == record["recipe"]["sha256"]
  recipes = load_graph_reference_recipes(recipe_path)
  assert set(recipes) == set(record["recipe"]["reference_ids"])
  assert recipes[case["initialized_id"]]["initial_state"] == case["initial_state"]

  contract_data = _read_json(PACKAGE / case["contract"])
  contract = contract_from_dict(contract_data)
  for item in record["references"]:
    reference = reference_root / item["reference_id"]
    reference_files = [path for path in reference.rglob("*") if path.is_file()]
    assert len(reference_files) == item["file_count"]
    assert sum(path.stat().st_size for path in reference_files) == item["size_bytes"]
    assert tree_sha256(reference) == item["tree_sha256"]
    for key, expected in item["artifact_sha256"].items():
      assert _sha256(_artifact_path(reference, key)) == expected

    capture = _read_json(reference / "reference_capture.json")
    assert capture["reference_id"] == item["reference_id"]
    assert capture["case_id"] == case["case_id"]
    assert capture["application"] == case["application"]
    assert capture["seeded_mutations_activated"] is False
    if item["reference_id"] == case["initialized_id"]:
      initialization = capture["clean_state_initialization"]
      assert initialization["normalized"] == case["initial_state"]
      assert initialization["sha256"] == item["initializer"]["sha256"]
      assert initialization["application_source_revision"]["sha256"] == case["source_sha256"]

    result = validate_graph_reference(
      recipes,
      item["reference_id"],
      reference_root,
      contract,
      contract_data,
      require_contract_declaration=False,
    )
    assert result["status"] == Status.PASS.value, result


def test_frozen_source_v2_references_are_inactive() -> None:
  plan = (PACKAGE / "current-policy-validation-plan.json").read_text(encoding="utf-8")
  requirements = (PACKAGE / "graph-validation-requirements.json").read_text(
    encoding="utf-8")
  status = _read_json(PACKAGE / "implemented-current-policy-status.json")

  for case in CASES:
    assert case["root"] not in plan
    assert case["recipe"] not in plan
  assert "frozen-source-reference-review-pending-v2" not in requirements
  assert status["implemented_case_count"] == 121
  assert not list(PACKAGE.glob("*-frozen-source-reference-human-approval-v2.json"))
  assert not list(PACKAGE.glob("*-frozen-source-reference-activation-results-v2.json"))


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["case_id"])
def test_historical_v1_reference_records_remain_pinned(case: dict) -> None:
  predecessor = _read_json(PACKAGE / case["record"])["historical_predecessor"]

  assert _sha256(ROOT / predecessor["approval_record"]) == predecessor[
    "approval_record_sha256"]
  assert _sha256(ROOT / predecessor["technical_record"]) == predecessor[
    "technical_record_sha256"]
  historical_root = ROOT / predecessor["reference_root"]
  for reference_id, expected in predecessor["references"].items():
    assert tree_sha256(historical_root / reference_id) == expected
