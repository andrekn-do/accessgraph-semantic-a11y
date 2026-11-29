from __future__ import annotations

import json
from pathlib import Path

import pytest

from extension.tools.current_policy_validation import build_combined_manifest
from extension.tools import prepare_booking_batch as preparation_module
from extension.tools.prepare_booking_batch import CASE_IDS, EXISTING_CONTRACTS
from extension.tools.scaled_batch import _replay_script, validate_spec


REPOSITORY = Path(__file__).resolve().parents[2]
SPEC = REPOSITORY / "extension/artifact_validation/batch-specs/booking-50-scaled-v1.json"
QUARANTINED = {
  "bs-sem-115", "bs-sem-116", "bs-sem-118", "bs-sem-119", "bs-sem-124",
  "bs-sem-128", "bs-sem-129", "bs-sem-130", "bs-sem-133", "bs-sem-134",
  "bs-sem-138", "bs-sem-139", "bs-sem-140", "bs-sem-159", "bs-sem-160",
  "bs-sem-161", "bs-sem-162",
}


def test_booking_batch_has_exact_explicit_membership_and_contract_boundaries() -> None:
  spec = validate_spec(SPEC, REPOSITORY)
  cases = {item["case_id"]: item for item in spec["cases"]}

  assert tuple(cases) == CASE_IDS
  assert len(cases) == 50
  assert spec["smoke_cases"] == ["bs-sem-112", "bs-sem-123"]
  assert {case_id for case_id, case in cases.items() if "quarantine" in case} == QUARANTINED
  assert sum(case["graph_evidence"]["required"] for case in cases.values()) == 4
  assert {
    case_id for case_id, case in cases.items()
    if case["graph_evidence"]["required"] and "quarantine" not in case
  } == {"bs-sem-123", "bs-sem-125"}

  for case_id, case in cases.items():
    contract_path = REPOSITORY / case["contract"]["path"]
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    assert contract["case_id"] == case_id
    assert contract["profile"] == f"booking-{case_id}"
    assert contract["draft_review"]["status"] == "review-pending"
    assert contract.get("formal_approval_created") is not True
    if case_id in EXISTING_CONTRACTS:
      assert "booking-review-pending" in case["contract"]["path"]
    else:
      assert "booking-scaled-batch-review-pending" in case["contract"]["path"]
      assert contract["draft_review"]["formal_approval_created"] is False


def test_booking_batch_is_inactive_and_replay_is_application_neutral() -> None:
  spec = validate_spec(SPEC, REPOSITORY)
  active_plan = json.loads((
    REPOSITORY / "extension/artifact_validation/current-policy-validation-plan.json"
  ).read_text(encoding="utf-8"))
  active = {item["case_id"] for item in build_combined_manifest(active_plan)["cases"]}

  assert active.isdisjoint(CASE_IDS)
  script = _replay_script(spec)
  assert "benchmarks\\local-spas\\booking-scheduler" in script
  assert 'Join-Path $PackageRoot "repository-inputs"' in script
  assert "extension\\apps\\task-manager" not in script


def test_generated_booking_contracts_are_executable_or_explicitly_unresolved() -> None:
  spec = validate_spec(SPEC, REPOSITORY)
  for case in spec["cases"]:
    contract = json.loads((REPOSITORY / case["contract"]["path"]).read_text(
      encoding="utf-8"))
    review = contract["draft_review"]
    if "quarantine" in case:
      assert case["quarantine"]["reason"]
      assert (
        review.get("unresolved_expectations")
        or review.get("preparation_validation", {}).get("status") != "PASS"
      )
    elif case["case_id"] not in EXISTING_CONTRACTS:
      assert review["preparation_validation"] == {"status": "PASS"}
      assert review["unresolved_expectations"] == []
      assert review["seeded_artifact_consulted"] is True
      assert review["clean_first_provenance_claimed"] is False


def _synthetic_control_summary(recovered: int, matched: int) -> dict:
  return {
    "counts": {
      "recovered_seeds": recovered,
      "matched_candidates": matched,
    },
  }


def _prepare_synthetic_control_case(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
  *,
  declared: dict[str, dict[str, int]],
  observed: dict[str, tuple[int, int]],
) -> tuple[dict, dict]:
  case_id = "bs-sem-999"
  repository = tmp_path / "repository"
  preparation_root = tmp_path / "preparation"
  evidence_root = preparation_root / "synthetic-case"
  for path in (
    repository / "benchmarks/local-spas/booking-scheduler",
    evidence_root / "clean",
    evidence_root / "seeded",
  ):
    path.mkdir(parents=True, exist_ok=True)
  for relative in (
    "requirements.txt",
    "requirements-dev.txt",
    "benchmarks/local-spas/booking-scheduler/package-lock.json",
  ):
    path = repository / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("synthetic\n", encoding="utf-8")

  contract = {
    "schema_version": "artifact-isolation-contract-v1",
    "case_id": case_id,
    "application": "booking-scheduler",
    "profile": f"booking-{case_id}",
    "effects": [],
    "mutation_targets": [],
    "states": [{
      "label": "synthetic",
      "clean_state": "state_0000",
      "seeded_state": "state_0000",
      "expected_route": "/synthetic",
      "expected_canonical_state": "BS-S999",
      "dom_differences": [],
      "ax_replacements": [],
    }],
    "transition": None,
    "draft_review": {
      "status": "review-pending",
      "unresolved_expectations": [],
      "seeded_artifact_consulted": True,
      "clean_first_provenance_claimed": False,
      "formal_approval_created": False,
    },
  }
  variant = {
    "variant_id": case_id,
    "profile": f"booking-{case_id}",
    "candidate_type": "synthetic-candidate",
    "graph_context_needed": "not_required",
    "workflow_state": "synthetic state",
    "expected_state": {
      "routes": ["/synthetic"],
      "benchmark_state_ids": ["BS-S999"],
    },
  }
  summaries = {
    "clean": _synthetic_control_summary(0, 0),
    "seeded": _synthetic_control_summary(1, 1),
    **{
      label: _synthetic_control_summary(recovered, matched)
      for label, (recovered, matched) in observed.items()
    },
  }

  monkeypatch.setattr(preparation_module, "CASE_IDS", (case_id,))
  monkeypatch.setattr(preparation_module, "EXISTING_CONTRACTS", frozenset())
  monkeypatch.setattr(
    preparation_module, "CONTROL_EXPECTATIONS", {case_id: declared})
  monkeypatch.setattr(
    preparation_module, "_tracker_inventory",
    lambda _repository: {case_id: {"notes": "synthetic"}},
  )
  monkeypatch.setattr(
    preparation_module, "_test_nodes",
    lambda _repository: {case_id: "tests/synthetic.py::test_synthetic"},
  )
  monkeypatch.setattr(
    preparation_module, "load_benchmark_registry",
    lambda _path: {"variants": [variant]},
  )
  monkeypatch.setattr(
    preparation_module, "find_case_evidence_root",
    lambda _root, _case_id: evidence_root,
  )
  monkeypatch.setattr(
    preparation_module, "draft_observed_contract",
    lambda *_args, **_kwargs: contract,
  )
  monkeypatch.setattr(
    preparation_module, "validate_case",
    lambda *_args, **_kwargs: {"overall_status": "PASS"},
  )
  monkeypatch.setattr(
    preparation_module, "_score_summaries",
    lambda _root, _case_id: summaries,
  )
  monkeypatch.setattr(
    preparation_module, "_git", lambda _repository, *_args: "a" * 40)
  monkeypatch.setattr(
    preparation_module, "tracked_tree_sha256",
    lambda *_args: (1, "b" * 64),
  )

  spec_path = tmp_path / "spec.json"
  summary_path = tmp_path / "summary.json"
  preparation_module.prepare(
    repository, preparation_root, spec_path, summary_path)
  return (
    json.loads(spec_path.read_text(encoding="utf-8")),
    json.loads(summary_path.read_text(encoding="utf-8")),
  )


@pytest.mark.parametrize(
  ("declared", "observed", "status", "quarantined", "overrides"),
  [
    ({"negative": {"recovered": 0, "matched": 0}}, {"negative": (0, 0)},
     "PASS", False, None),
    ({"negative": {"recovered": 0, "matched": 0}}, {"negative": (1, 1)},
     "FAIL", True, None),
    ({}, {"undeclared": (1, 1)}, "NOT_CONFIGURED", True, None),
    ({"missing": {"recovered": 0, "matched": 0}}, {},
     "NOT_RUN", True, None),
    ({"positive": {"recovered": 1, "matched": 1}}, {"positive": (1, 1)},
     "PASS", False, {"positive": {"recovered": 1, "matched": 1}}),
    ({}, {}, "NOT_CONFIGURED", False, None),
  ],
)
def test_booking_preparation_uses_only_declared_control_expectations(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
  declared: dict[str, dict[str, int]],
  observed: dict[str, tuple[int, int]],
  status: str,
  quarantined: bool,
  overrides: dict | None,
) -> None:
  spec, summary = _prepare_synthetic_control_case(
    tmp_path, monkeypatch, declared=declared, observed=observed)
  case = spec["cases"][0]
  validation = summary["cases"][0]["control_validation"]

  assert validation["status"] == status
  assert ("quarantine" in case) is quarantined
  assert case.get("control_overrides") == overrides
  if status == "FAIL":
    assert validation["checks"][0]["expected"] == {
      "recovered": 0, "matched": 0,
    }
    assert validation["checks"][0]["observed"] == {
      "recovered": 1, "matched": 1,
    }


def test_booking_spec_has_no_observed_control_overrides() -> None:
  spec = json.loads(SPEC.read_text(encoding="utf-8"))

  assert all("control_overrides" not in case for case in spec["cases"])
  assert {
    case["case_id"]: case["controls"]
    for case in spec["cases"]
    if case["controls"]
  } == {
    "bs-sem-113": ["june-16-control"],
    "bs-sem-115": ["source-only"],
    "bs-sem-137": ["cross-bs-sem-136"],
    "bs-sem-151": ["as-152-seeded"],
    "bs-sem-152": ["as-151-seeded"],
  }
