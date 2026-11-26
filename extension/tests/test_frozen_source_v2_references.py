from __future__ import annotations

import copy
import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from extension.tools import current_policy_validation
from extension.tools.artifact_isolation import Status, contract_from_dict
from extension.tools.graph_references import (
  _application_source_revision,
  load_graph_reference_recipes,
  validate_graph_reference,
)
from extension.tools.transformed_references import tree_sha256
from extension.tools.validate_frozen_source_technical_approvals import (
  TechnicalApprovalValidationError,
  load_technical_approval_validator,
  validate_technical_approval,
)


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
SCHEMA = PACKAGE / "frozen-source-reference-technical-approval.schema.json"
SCHEMA_VALIDATOR = load_technical_approval_validator(SCHEMA)
EVIDENCE_COMMIT = "50200f0552f7f29af48f5a75be7dfc83fbb77a9f"
EVIDENCE_TREE = "641afa8f4ea0a8f2a52b58bfdeabe90cfee5315d"
FROZEN_BASELINE_COMMIT = "5de33b9820616884f77c1fe31fc630918e850b24"
FROZEN_BASELINE_TREE = "2ecc5371ed539673dc993315ca8711adf2295407"
ACTIVATION_COMMIT = "9f38a071c8ccfb5e8ce6f7db6274e012716ad7ef"
ACTIVATION_TREE = "c28476dd66ce846cd7e53e2818fc3d350a67c6ad"
PENDING_COURSE_FINANCE_CASES = {
  "cp-sem-010", "cp-sem-077", "fp-sem-024", "fp-sem-033",
  "fp-sem-036", "fp-sem-039", "fp-sem-065", "fp-sem-069",
}
ACTIVATION_RESULTS = {
  "cp-sem-066": {
    "file": "cp-sem-066-frozen-source-reference-activation-results-v2.json",
    "sha256": "9a5fdb69d72894a82290e0d49a15bcb0133ad5e11b28be475df82f9781c57e81",
  },
  "fp-sem-061": {
    "file": "fp-sem-061-frozen-source-reference-activation-results-v2.json",
    "sha256": "3c37d16ad6bc4ec61628ec8cdc1182208db786aabd546bdfe2fe166ce2312fe5",
  },
}

CASES = (
  {
    "case_id": "cp-sem-066",
    "application": "course-portal",
    "approval": "cp-sem-066-frozen-source-reference-technical-approval-v2.json",
    "technical_approval_sha256": "420afe8f6c8c370ece620c868dfbe7efa495ec018b8f9646d055ff079965c423",
    "authorization": "cp-sem-066-frozen-source-reference-human-approval-v2.json",
    "authorization_id": "accessgraph-extension-cp-sem-066-frozen-source-v2-reference-2026-11-25",
    "record": "cp-sem-066-frozen-source-reference-review-pending-v2.json",
    "recipe": "cp-sem-066-initialized-reference-recipes-v2.json",
    "historical_recipe": "cp-sem-066-initialized-reference-recipes.json",
    "root": "review-evidence/cp-sem-066/clean-references-v2",
    "contract": "contracts/batch-c-group-4-review-pending/cp-sem-066.json",
    "source_sha256": "cef10c92ffc3a28c1166c1ee7afb2b767ed9fcb2a68a50c3268b0515a3a59559",
    "technical_record_sha256": "9eee1daf9d77ac38ceaf5cf2a141159c68ee33fa922b25ccbec9d42e39fecf96",
    "recipe_sha256": "470c1fed5fd50e3d809bbe17a81d515a0ab7bb232b92122e626b991cfa5caf93",
    "reference_set_id": "course-cp-sem-066-frozen-5de33b98-v2",
    "clean_profile": "course-portal-clean",
    "seeded_profile": "course-portal-cp-sem-066",
    "initialized_id": "course-cp-sem-066-initialized-step1-saved",
    "initial_state": {"route": "/enroll", "enroll": {"detailsSaved": True}},
    "initializer_sha256": "4f5425ae44669f859ba6111ffe34c30171b0ff6691c4a288cbe78036f2c91c35",
    "effect": {"property": "advances", "seeded_value": False, "clean_default": True},
    "approved_scope": [
      "The reviewed /enroll workflow.",
      "The CP-S010 transition.",
      "The verified natural and initialized states.",
      "The tested DOM, accessibility, transition, and recovery behavior.",
    ],
    "limitations": [
      "Incomplete historical source reconstruction.",
      "Unknown historical browser and dependency environment.",
      "Three localized screenshot differences below 0.014 percent.",
      "Natural capture source provenance is supported by the authenticated capture packet rather than an embedded source revision.",
      "No claim of application-wide Course compatibility.",
      "No claim of historical source-byte equivalence.",
    ],
  },
  {
    "case_id": "fp-sem-061",
    "application": "finance-portal",
    "approval": "fp-sem-061-frozen-source-reference-technical-approval-v2.json",
    "technical_approval_sha256": "2c03c49df5cc8261e79dc7171454c1cbdbc3655ecdc2bacd2fd3c08b85cf71cd",
    "authorization": "fp-sem-061-frozen-source-reference-human-approval-v2.json",
    "authorization_id": "accessgraph-extension-fp-sem-061-frozen-source-v2-reference-2026-11-25",
    "record": "fp-sem-061-frozen-source-reference-review-pending-v2.json",
    "recipe": "fp-sem-061-initialized-reference-recipes-v2.json",
    "historical_recipe": "fp-sem-061-initialized-reference-recipes.json",
    "root": "review-evidence/fp-sem-061/clean-references-v2",
    "contract": "contracts/batch-c-group-5-review-pending/fp-sem-061.json",
    "source_sha256": "118051b323e2959aa42f0e5cc1b1f0aa54be74534f2e728b617801f6d2c2fbb2",
    "technical_record_sha256": "36f68db0fa370caeaddbe3e4a18704b722fac09d58ba0e776ca91b69a1a016d1",
    "recipe_sha256": "71b4c5b496d4cb319cf6fb944d4abbba05902cccc6be49729d4269c1f8209ccb",
    "reference_set_id": "finance-fp-sem-061-frozen-5de33b98-v2",
    "clean_profile": "finance-portal-clean",
    "seeded_profile": "finance-portal-fp-sem-061",
    "initialized_id": "finance-fp-sem-061-initialized-older-only",
    "initial_state": {"route": "/statements", "statements": {"savingsView": "older-only"}},
    "initializer_sha256": "a4da90b78eab5c9faec1c8a6d01bfa06650271cae0133b587bc43622749d8306",
    "effect": {"property": "loadMode", "seeded_value": "replace", "clean_default": "append"},
    "approved_scope": [
      "The reviewed /statements workflow.",
      "The FP-S006 transition.",
      "The verified natural and initialized states.",
      "The tested DOM, accessibility, transitions, screenshots, recovery, and counterfactual behavior.",
    ],
    "limitations": [
      "Incomplete historical source reconstruction.",
      "Unknown historical browser and dependency environment.",
      "Natural capture source provenance relies on the authenticated capture packet.",
      "No claim of application-wide Finance compatibility.",
      "No claim of historical source-byte equivalence.",
    ],
  },
)


def _read_json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args: str) -> str:
  result = subprocess.run(
    ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True)
  return result.stdout.strip()


def _git_blob_sha256(commit: str, path: str) -> str:
  result = subprocess.run(
    ["git", "show", f"{commit}:{path}"], cwd=ROOT, check=True,
    capture_output=True)
  return hashlib.sha256(result.stdout).hexdigest()


def _git_json(commit: str, path: str) -> dict:
  result = subprocess.run(
    ["git", "show", f"{commit}:{path}"], cwd=ROOT, check=True,
    capture_output=True)
  return json.loads(result.stdout)


def _active_case_ids() -> set[str]:
  plan = _read_json(PACKAGE / "current-policy-validation-plan.json")
  return {
    entry["case_id"]
    for manifest in plan["active_manifests"]
    for entry in _read_json(PACKAGE / manifest)["cases"]
  }


def _prospective_v2_policy() -> tuple[dict, dict[str, dict]]:
  plan = _read_json(PACKAGE / "current-policy-validation-plan.json")
  requirements_data = _read_json(PACKAGE / "graph-validation-requirements.json")
  requirements = {
    item["case_id"]: item for item in requirements_data["cases"]}

  for case in CASES:
    authorization_path = PACKAGE / case["authorization"]
    authorization = _read_json(authorization_path)
    source = next(
      item for item in plan["reference_sources"]
      if item["recipe_file"].endswith(case["recipe"]))
    assert source["artifact_root"] == (
      f"extension/artifact_validation/{case['root']}")
    assert source["authorization"] == {
      "record": f"extension/artifact_validation/{case['authorization']}",
      "sha256": _sha256(authorization_path),
    }
    assert source["references"] == {
      item["reference_id"]: item["tree_sha256"]
      for item in authorization["references"]
    }
    assert requirements[case["case_id"]]["reference_approval"] == {
      "approval_id": authorization["approval_id"],
      "approval_record_sha256": _sha256(authorization_path),
    }

  return plan, requirements


def _assert_reference_set_bound(approval: dict, record: dict) -> None:
  references = approval["references"]
  reference_ids = [item["reference_id"] for item in references]
  roles = [item["role"] for item in references]
  expected = {
    item["reference_id"]: {
      "role": item["role"],
      "path": f"{record['proposed_repository_root']}/{item['reference_id']}",
      "tree_sha256": item["tree_sha256"],
    }
    for item in record["references"]
  }
  actual = {
    item["reference_id"]: {
      "role": item["role"],
      "path": item["path"],
      "tree_sha256": item["tree_sha256"],
    }
    for item in references
  }

  assert len(reference_ids) == len(set(reference_ids))
  assert roles.count("clean-destination") == 1
  assert roles.count("seeded-destination") == 1
  assert set(reference_ids) == set(expected)
  assert actual == expected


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
def test_frozen_source_v2_human_authorization_is_bound(case: dict) -> None:
  authorization = _read_json(PACKAGE / case["authorization"])
  technical_approval_path = PACKAGE / case["approval"]
  technical_approval = _read_json(technical_approval_path)
  predecessor = _read_json(PACKAGE / case["record"])["historical_predecessor"]
  historical_authorization = _read_json(ROOT / predecessor["approval_record"])

  assert set(historical_authorization) <= set(authorization)
  assert authorization["schema_version"] == (
    "initialized-clean-reference-human-authorization-v1")
  assert authorization["approval_id"] == case["authorization_id"]
  assert authorization["decision_date"] == "2026-11-25"
  assert authorization["decision_source"] == (
    "explicit-user-case-specific-authorization-in-this-conversation")
  assert authorization["explicit_decision"] == "approve"
  assert authorization["review_status"] == "human-approved"
  assert "does not claim a cryptographic signature" in (
    authorization["authentication_statement"])
  assert authorization["reference_set"] == technical_approval["reference_set"]
  assert authorization["immutable_evidence"] == {
    "evidence_commit": EVIDENCE_COMMIT,
    "evidence_tree": EVIDENCE_TREE,
  }
  assert authorization["frozen_source"] == technical_approval["frozen_source"]

  technical_review = authorization["technical_review"]
  assert technical_review["evidence_packet"] == (
    f"extension/artifact_validation/{case['approval']}")
  assert technical_review["evidence_packet_sha256"] == (
    case["technical_approval_sha256"])
  assert _sha256(technical_approval_path) == case["technical_approval_sha256"]
  assert technical_review["independent_review_marker"] == (
    technical_approval["technical_approval_id"])
  assert technical_review["independent_review_verdict"] == (
    "APPROVED_WITH_DOCUMENTED_LIMITATIONS")

  decision = authorization["decision"]
  assert decision["case_id"] == case["case_id"]
  assert decision["application"] == case["application"]
  assert decision["decision"] == "approved"
  assert decision["profile"] == case["clean_profile"]
  assert decision["initializer"] == {
    "normalized": case["initial_state"],
    "sha256": case["initializer_sha256"],
  }
  assert authorization["recipe"] == {
    "path": f"extension/artifact_validation/{case['recipe']}",
    "sha256": case["recipe_sha256"],
  }

  reference_keys = {
    "reference_id", "role", "path", "tree_sha256", "profile",
    "seeded_mutations_activated",
  }
  assert [
    {key: reference[key] for key in reference_keys}
    for reference in authorization["references"]
  ] == [
    {key: reference[key] for key in reference_keys}
    for reference in technical_approval["references"]
  ]
  for reference in authorization["references"]:
    assert tree_sha256(ROOT / reference["path"]) == reference["tree_sha256"]
    assert reference["seeded_mutations_activated"] is False

  assert authorization["reviewed_behavior"] == technical_approval["semantics"]
  assert authorization["approved_scope"] == case["approved_scope"]
  assert authorization["limitations"] == case["limitations"]
  boundaries = authorization["boundaries"]
  assert boundaries["establishes_case_specific_human_authorization"] is True
  false_boundaries = set(boundaries) - {
    "establishes_case_specific_human_authorization",
    "accepted_current_policy_membership",
  }
  assert all(boundaries[key] is False for key in false_boundaries)
  assert boundaries["accepted_current_policy_membership"] == 121


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["case_id"])
def test_frozen_source_v2_technical_approval_is_bound(case: dict) -> None:
  approval = _read_json(PACKAGE / case["approval"])
  record_path = PACKAGE / case["record"]
  expected_record_path = f"extension/artifact_validation/{case['record']}"
  record = _git_json(EVIDENCE_COMMIT, expected_record_path)
  recipe_path = PACKAGE / case["recipe"]

  validate_technical_approval(
    approval, SCHEMA_VALIDATOR, source=case["approval"])
  assert approval["technical_approval_id"] == (
    f"accessgraph-extension-{case['case_id']}-frozen-source-reference-"
    "technical-approval-2026-11-25-v2")
  assert approval["case_id"] == case["case_id"]
  assert approval["application"] == case["application"]
  assert approval["decision"] == "approved-with-documented-limitations"
  assert approval["decision_date"] == "2026-11-25"
  assert approval["decision_source"] == (
    "explicit-user-technical-approval-decision-in-this-conversation")
  assert "does not claim a cryptographic signature" in (
    approval["authentication_statement"])
  assert approval["reference_set"]["id"] == case["reference_set_id"]

  immutable = approval["immutable_evidence"]
  assert immutable["evidence_commit"] == EVIDENCE_COMMIT
  assert immutable["evidence_tree"] == EVIDENCE_TREE
  assert _git("rev-parse", f"{EVIDENCE_COMMIT}^{{tree}}") == EVIDENCE_TREE
  assert immutable["frozen_baseline_commit"] == FROZEN_BASELINE_COMMIT
  assert immutable["frozen_baseline_tree"] == FROZEN_BASELINE_TREE
  assert _git("rev-parse", f"{FROZEN_BASELINE_COMMIT}^{{tree}}") == FROZEN_BASELINE_TREE
  assert record["frozen_baseline"]["repository_head"] == FROZEN_BASELINE_COMMIT
  assert record["frozen_baseline"]["repository_tree"] == FROZEN_BASELINE_TREE
  assert immutable["checkpoint_14"] == {
    "patch_sha256": "92d7a7302593b9118c4cef95599c80fde3f639bff2f22748cabe36b42665ed31",
    "manifest_sha256": "7421d55e61a8e99241654433505246d5a2ef51123824a487504bd0ac22373514",
    "package_digest": "def27f04b63d5d8e9e6bcf22a73b4797f234752e4c0431cc8ed493a0cec3c85e",
  }

  assert approval["technical_record"] == {
    "record_id": record["record_id"],
    "path": expected_record_path,
    "sha256": case["technical_record_sha256"],
  }
  assert _sha256(record_path) == case["technical_record_sha256"]
  assert _git_blob_sha256(EVIDENCE_COMMIT, expected_record_path) == (
    case["technical_record_sha256"])

  expected_recipe_path = f"extension/artifact_validation/{case['recipe']}"
  assert approval["recipe"] == {
    "schema_version": record["recipe"]["schema_version"],
    "path": expected_recipe_path,
    "sha256": case["recipe_sha256"],
    "reference_ids": record["recipe"]["reference_ids"],
  }
  assert _sha256(recipe_path) == case["recipe_sha256"]
  assert _git_blob_sha256(EVIDENCE_COMMIT, expected_recipe_path) == (
    case["recipe_sha256"])

  source = _application_source_revision(case["application"])
  assert approval["frozen_source"] == {
    "root": record["frozen_baseline"]["source_root"],
    "file_count": record["frozen_baseline"]["file_count"],
    "sha256": case["source_sha256"],
  }
  assert source["source_root"] == approval["frozen_source"]["root"]
  assert source["file_count"] == approval["frozen_source"]["file_count"]
  assert source["sha256"] == approval["frozen_source"]["sha256"]

  _assert_reference_set_bound(approval, record)
  record_references = {
    item["reference_id"]: item for item in record["references"]}
  for reference in approval["references"]:
    reference_id = reference["reference_id"]
    expected = record_references[reference_id]
    assert reference["role"] == expected["role"]
    assert reference["tree_sha256"] == expected["tree_sha256"]
    reference_path = ROOT / reference["path"]
    assert tree_sha256(reference_path) == reference["tree_sha256"]
    capture = _read_json(reference_path / "reference_capture.json")
    assert capture["profile"] == reference["profile"]
    assert capture["seeded_mutations_activated"] is False

  initialized = next(
    item for item in approval["references"]
    if item["reference_id"] == case["initialized_id"])
  capture = _read_json(ROOT / initialized["path"] / "reference_capture.json")
  initialization = capture["clean_state_initialization"]
  assert approval["initializer"] == {
    "reference_id": case["initialized_id"],
    "normalized": initialization["normalized"],
    "sha256": case["initializer_sha256"],
    "applied_route": initialization["applied_route"],
    "applied_canonical_state": initialization["applied_canonical_state"],
  }
  assert initialization["application_source_revision"]["sha256"] == (
    case["source_sha256"])

  semantics = record["authoritative_semantics"]
  assert approval["profiles"] == {
    "clean": case["clean_profile"], "seeded": case["seeded_profile"]}
  assert approval["semantics"] == {
    "subject": semantics["subject"],
    "route": semantics["route"],
    "canonical_state": semantics["canonical_state"],
    "effect": case["effect"],
  }

  packet = record["capture_packet"]
  assert approval["compatibility_evidence"]["packet"] == {
    key: packet[key] for key in (
      "manifest_sha256", "path_and_content_sha256",
      "current_capture_manifest_sha256", "environment_record_sha256")
  }
  compatibility_summary = dict(record["compatibility_evidence"])
  verdict = compatibility_summary.pop("independent_verdict")
  assert approval["compatibility_evidence"]["independent_verdict"] == verdict
  assert approval["compatibility_evidence"]["summary"] == compatibility_summary
  assert approval["approved_scope"] == case["approved_scope"]
  assert approval["limitations"] == case["limitations"]

  boundaries = approval["boundaries"]
  false_boundaries = set(boundaries) - {
    "accepted_current_policy_membership", "reserved_human_authorization_path"}
  assert all(boundaries[key] is False for key in false_boundaries)
  assert boundaries["accepted_current_policy_membership"] == 121
  assert boundaries["reserved_human_authorization_path"] == (
    f"extension/artifact_validation/{case['case_id']}-frozen-source-reference-"
    "human-approval-v2.json")


def test_frozen_source_v2_technical_approvals_are_separate_decisions() -> None:
  approvals = [_read_json(PACKAGE / case["approval"]) for case in CASES]

  assert len({item["technical_approval_id"] for item in approvals}) == 2
  assert {item["case_id"] for item in approvals} == {case["case_id"] for case in CASES}
  assert {item["reference_set"]["id"] for item in approvals} == {
    case["reference_set_id"] for case in CASES}


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["case_id"])
def test_technical_approval_schema_rejects_duplicate_initialized_reference(
  case: dict,
) -> None:
  approval = _read_json(PACKAGE / case["approval"])
  initialized = next(
    item for item in approval["references"]
    if item["role"] == "seeded-destination")
  approval["references"] = [copy.deepcopy(initialized), copy.deepcopy(initialized)]

  with pytest.raises(TechnicalApprovalValidationError):
    validate_technical_approval(approval, SCHEMA_VALIDATOR)


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["case_id"])
def test_technical_approval_schema_rejects_missing_clean_reference(
  case: dict,
) -> None:
  approval = _read_json(PACKAGE / case["approval"])
  clean = next(
    item for item in approval["references"]
    if item["role"] == "clean-destination")
  clean["role"] = "seeded-destination"

  with pytest.raises(TechnicalApprovalValidationError):
    validate_technical_approval(approval, SCHEMA_VALIDATOR)


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["case_id"])
def test_technical_approval_binding_rejects_duplicate_reference_id(
  case: dict,
) -> None:
  approval = _read_json(PACKAGE / case["approval"])
  approval["references"][0]["reference_id"] = (
    approval["references"][1]["reference_id"])
  record = _git_json(
    EVIDENCE_COMMIT, f"extension/artifact_validation/{case['record']}")

  with pytest.raises(AssertionError):
    _assert_reference_set_bound(approval, record)


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["case_id"])
def test_technical_approval_binding_rejects_substituted_reference_id(
  case: dict,
) -> None:
  approval = _read_json(PACKAGE / case["approval"])
  approval["references"][0]["reference_id"] = "substituted-reference-id"
  record = _git_json(
    EVIDENCE_COMMIT, f"extension/artifact_validation/{case['record']}")

  with pytest.raises(AssertionError):
    _assert_reference_set_bound(approval, record)


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["case_id"])
def test_technical_approval_binding_rejects_incorrect_reference_path(
  case: dict,
) -> None:
  approval = _read_json(PACKAGE / case["approval"])
  approval["references"][0]["path"] += "-incorrect"
  record = _git_json(
    EVIDENCE_COMMIT, f"extension/artifact_validation/{case['record']}")

  with pytest.raises(AssertionError):
    _assert_reference_set_bound(approval, record)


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


def test_active_v2_authorizations_pass_production_loader(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
  plan, requirements = _prospective_v2_policy()
  manifest = current_policy_validation.build_combined_manifest(plan)
  monkeypatch.setattr(
    current_policy_validation, "load_graph_validation_requirements",
    lambda: requirements)

  reference_root, recipe_path = current_policy_validation.prepare_reference_bundle(
    plan, manifest, tmp_path / "active-v2")

  assert reference_root.is_dir()
  assert recipe_path.is_file()
  for case in CASES:
    authorization = _read_json(PACKAGE / case["authorization"])
    for reference in authorization["references"]:
      assert (reference_root / reference["reference_id"]).is_dir()


@pytest.mark.parametrize(
  ("failure", "message"),
  (
    ("authorization-digest", "authorization digest changed"),
    ("technical-approval-digest", "technical review packet changed"),
    ("incomplete-reference-map", "authorization set is inconsistent"),
  ),
)
def test_production_loader_rejects_invalid_v2_authorization(
  failure: str,
  message: str,
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  plan, requirements = _prospective_v2_policy()
  manifest = current_policy_validation.build_combined_manifest(plan)
  case = CASES[0]
  authorization_path = (PACKAGE / case["authorization"]).resolve()
  source = next(
    item for item in plan["reference_sources"]
    if item["recipe_file"].endswith(case["recipe"]))

  if failure == "authorization-digest":
    source["authorization"]["sha256"] = "0" * 64
  else:
    original_read_json = current_policy_validation._read_json

    def altered_read_json(path: Path) -> dict:
      value = original_read_json(path)
      if path.resolve() != authorization_path:
        return value
      value = copy.deepcopy(value)
      if failure == "technical-approval-digest":
        value["technical_review"]["evidence_packet_sha256"] = "0" * 64
      else:
        value["references"].pop()
      return value

    monkeypatch.setattr(
      current_policy_validation, "_read_json", altered_read_json)

  monkeypatch.setattr(
    current_policy_validation, "load_graph_validation_requirements",
    lambda: requirements)
  with pytest.raises(current_policy_validation.ManifestIntegrityError, match=message):
    current_policy_validation.prepare_reference_bundle(
      plan, manifest, tmp_path / failure)


def test_frozen_source_v2_references_are_active_without_changing_membership() -> None:
  plan_path = PACKAGE / "current-policy-validation-plan.json"
  plan = plan_path.read_text(encoding="utf-8")
  plan_data = _read_json(plan_path)
  requirements = _read_json(PACKAGE / "graph-validation-requirements.json")
  requirements_by_case = {
    item["case_id"]: item for item in requirements["cases"]}
  status = _read_json(PACKAGE / "implemented-current-policy-status.json")
  active_case_ids = _active_case_ids()

  for case in CASES:
    authorization_path = PACKAGE / case["authorization"]
    authorization = _read_json(authorization_path)
    assert f"extension/artifact_validation/{case['root']}" in plan
    assert f"extension/artifact_validation/{case['recipe']}" in plan
    assert f"extension/artifact_validation/{case['authorization']}" in plan
    predecessor = _read_json(PACKAGE / case["record"])["historical_predecessor"]
    assert predecessor["reference_root"] not in plan
    assert f"extension/artifact_validation/{case['historical_recipe']}" not in plan
    assert requirements_by_case[case["case_id"]]["reference_approval"] == {
      "approval_id": authorization["approval_id"],
      "approval_record_sha256": _sha256(authorization_path),
    }
  assert status["implemented_case_count"] == 121
  assert len(active_case_ids) == 121
  assert PENDING_COURSE_FINANCE_CASES.isdisjoint(active_case_ids)
  assert {
    path.name for path in PACKAGE.glob(
      "*-frozen-source-reference-technical-approval-v2.json")
  } == {case["approval"] for case in CASES}
  assert {
    path.name for path in PACKAGE.glob(
      "*-frozen-source-reference-human-approval-v2.json")
  } == {case["authorization"] for case in CASES}
  assert {
    path.name for path in PACKAGE.glob(
      "*-frozen-source-reference-activation-results-v2.json")
  } == {item["file"] for item in ACTIVATION_RESULTS.values()}
  for case_id, expected in ACTIVATION_RESULTS.items():
    result_path = PACKAGE / expected["file"]
    result = _read_json(result_path)
    assert _sha256(result_path) == expected["sha256"]
    assert result["case_id"] == case_id
    assert result["activation"] == {
      **result["activation"],
      "commit": ACTIVATION_COMMIT,
      "tree": ACTIVATION_TREE,
    }
    assert result["activated_case"]["status"] == "PASS"
    assert result["post_activation_validation"]["cohort_result"]["status_counts"] == {
      "PASS": 119, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "NOT_APPLICABLE": 0,
    }
    assert result["post_activation_validation"]["cohort_result"][
      "insufficient_evidence_cases"] == ["fp-sem-029", "fp-sem-063"]
  assert {
    "pilot-manifest-v2.json",
    "batch-c-group-4-manifest-v2.json",
    "batch-c-group-5-manifest-v2.json",
  }.issubset(plan_data["active_manifests"])
  assert {
    "pilot-manifest.json",
    "batch-c-group-4-manifest.json",
    "batch-c-group-5-manifest.json",
  }.isdisjoint(plan_data["active_manifests"])
  assert status["status_count_basis"] == (
    "post-activation-frozen-source-v2-validation")
  assert status["status_counts"] == {
    "PASS": 119, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0,
  }
  assert status["insufficient_evidence"] == ["fp-sem-029", "fp-sem-063"]
  initialized_status = status["initialized_reference_review"]
  assert initialized_status["review_status"] == (
    "v2-active-validation-complete-with-documented-limitations")
  assert initialized_status["last_validated_reference_version"] == "frozen-source-v2"
  assert initialized_status["active_reference_version"] == "frozen-source-v2"
  assert initialized_status["post_activation_validation_status"] == (
    "complete-with-documented-limitations")
  assert initialized_status["validated_active_cases"] == [
    "cp-sem-066", "fp-sem-061",
  ]
  assert initialized_status["prospectively_validated_active_cases"] == []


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
