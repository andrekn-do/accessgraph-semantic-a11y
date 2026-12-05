from __future__ import annotations

import copy
import hashlib
import json
import shutil
import subprocess
from pathlib import Path, PurePosixPath

import pytest

from extension.tools.current_policy_validation import build_combined_manifest
from extension.tools import prepare_booking_batch as preparation_module
from extension.tools.artifact_isolation import _resolve_authoritative_mutation
from extension.tools.prepare_booking_batch import CASE_IDS, EXISTING_CONTRACTS
from extension.tools.scaled_batch import BatchSpecError, _replay_script, validate_spec


REPOSITORY = Path(__file__).resolve().parents[2]
SPEC = REPOSITORY / "extension/artifact_validation/batch-specs/booking-50-scaled-v1.json"
APP_ROOT = "benchmarks/local-spas/booking-scheduler"
EFFECTS = f"{APP_ROOT}/src/benchmark/effects.js"
HISTORICAL_SPEC_SHA256 = "4c9f1145718caddba076ed544f46564329e1b4fc7e4066dc34c7e12ed551bf48"
HISTORICAL_SOURCE_COMMIT = "ce5a0a10a221a57d6103241a1137f28445239f32"
HISTORICAL_SOURCE_TREE = "efd73a9830c46631ba7657664767d54032a94099"
HISTORICAL_BOOKING_TREE = "517a65aadffcd65ae9a2f4e2197d657a3368db5c"
CURRENT_BOOKING_TREE = "d32dc6ecf3465abee7353c8834b556033d0d71df"
BATCH_B_TARGETS = {
  "bs-sem-118": "id:review-service-heading>#text[0]",
  "bs-sem-133": "id:review-heading>#text[0]",
  "bs-sem-134": "id:directions>h2[0]>#text[0]",
  "bs-sem-159": "document>html[0]",
  "bs-sem-161": "document>html[0]",
  "bs-sem-162": "document>html[0]",
}
QUARANTINED = {
  "bs-sem-115", "bs-sem-116", "bs-sem-118", "bs-sem-119", "bs-sem-124",
  "bs-sem-128", "bs-sem-129", "bs-sem-130", "bs-sem-133", "bs-sem-134",
  "bs-sem-138", "bs-sem-139", "bs-sem-140", "bs-sem-159", "bs-sem-160",
  "bs-sem-161", "bs-sem-162",
}


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args: str, repository: Path = REPOSITORY) -> str:
  return subprocess.run(
    ["git", "-C", str(repository), *args], check=True,
    capture_output=True, text=True,
  ).stdout.strip()


def _git_bytes(*args: str, repository: Path = REPOSITORY) -> bytes:
  return subprocess.run(
    ["git", "-C", str(repository), *args], check=True,
    capture_output=True,
  ).stdout


def _historical_spec() -> dict:
  assert _sha256(SPEC) == HISTORICAL_SPEC_SHA256
  spec = json.loads(SPEC.read_text(encoding="utf-8"))
  assert spec["source"] == {
    "commit": HISTORICAL_SOURCE_COMMIT,
    "tree": HISTORICAL_SOURCE_TREE,
  }
  assert spec["application"]["source_root"] == APP_ROOT
  assert spec["application"]["git_tree"] == HISTORICAL_BOOKING_TREE
  return spec


def _copy_historical_validation_repository(root: Path) -> Path:
  spec = _historical_spec()
  repository = root / "historical-booking-source"
  subprocess.run(
    ["git", "clone", "--quiet", "--shared", "--no-checkout",
     str(REPOSITORY), str(repository)],
    check=True,
  )
  subprocess.run(
    ["git", "-C", str(repository), "sparse-checkout", "init", "--no-cone"],
    check=True,
  )
  subprocess.run(
    ["git", "-C", str(repository), "sparse-checkout", "set", "--no-cone",
     f"/{APP_ROOT}/", "/requirements.txt", "/requirements-dev.txt"],
    check=True,
  )
  subprocess.run(
    ["git", "-C", str(repository), "checkout", "--quiet", "--detach",
     HISTORICAL_SOURCE_COMMIT],
    check=True,
  )

  required = {
    SPEC.relative_to(REPOSITORY),
    Path(*PurePosixPath(spec["selection"]["tracker"]).parts),
  }
  for case in spec["cases"]:
    required.add(Path(*PurePosixPath(case["contract"]["path"]).parts))
    module, _ = case["focused_test_node"].split("::")
    required.add(Path(*PurePosixPath(module).parts))
  for relative in required:
    target = repository / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPOSITORY / relative, target)
  registry = Path(*PurePosixPath(spec["application"]["registry"]).parts)
  shutil.copytree(
    (REPOSITORY / registry).parent,
    (repository / registry).parent,
    dirs_exist_ok=True,
  )
  return repository


@pytest.fixture(scope="module")
def historical_booking_repository(tmp_path_factory: pytest.TempPathFactory) -> Path:
  return _copy_historical_validation_repository(
    tmp_path_factory.mktemp("booking-historical-source"))


@pytest.fixture(scope="module")
def historical_booking_spec(historical_booking_repository: Path) -> dict:
  return validate_spec(
    historical_booking_repository / SPEC.relative_to(REPOSITORY),
    historical_booking_repository,
  )


def _without_authorized_metadata(source: str) -> str:
  assert source.count("validationTargetDomPathOverride:") == len(BATCH_B_TARGETS)
  for target in set(BATCH_B_TARGETS.values()):
    line = f'    validationTargetDomPathOverride: "{target}",\n'
    assert source.count(line) == tuple(BATCH_B_TARGETS.values()).count(target)
    source = source.replace(line, "")
  return source


def _assert_current_source(
  expected_tree: str = CURRENT_BOOKING_TREE,
  current_effects: str | None = None,
) -> str:
  assert _git("status", "--porcelain=v1", "--", APP_ROOT) == ""
  assert _git("rev-parse", f"HEAD:{APP_ROOT}") == expected_tree
  current = current_effects
  if current is None:
    current = _git_bytes("show", f"HEAD:{EFFECTS}").decode("utf-8")
  historical = _git_bytes(
    "show", f"{HISTORICAL_BOOKING_TREE}:src/benchmark/effects.js").decode("utf-8")
  assert _without_authorized_metadata(current) == historical
  return current


def test_booking_batch_has_exact_explicit_membership_and_contract_boundaries(
  historical_booking_spec: dict,
) -> None:
  spec = historical_booking_spec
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


def test_historical_spec_cannot_be_selected_for_current_source() -> None:
  with pytest.raises(BatchSpecError, match="application Git tree identity mismatch"):
    validate_spec(SPEC, REPOSITORY)


def test_current_booking_source_is_exact_metadata_only_revision() -> None:
  _assert_current_source()
  cases = {item["case_id"]: item for item in _historical_spec()["cases"]}
  for case_id, target in BATCH_B_TARGETS.items():
    case = cases[case_id]
    mutation = _resolve_authoritative_mutation(
      "booking-scheduler", case["seeded_profile"], REPOSITORY)
    assert mutation.targets == (target,)
    contract = json.loads((
      REPOSITORY / Path(*PurePosixPath(case["contract"]["path"]).parts)
    ).read_text(encoding="utf-8"))
    expected = contract["effects"][0]
    observed = mutation.effects[0]
    assert observed.seed_id == expected["seed_id"]
    assert observed.subject_id == expected["subject_id"]
    assert observed.property == expected["property"]
    assert observed.value == expected["value"]


def test_current_source_validation_rejects_incorrect_tree() -> None:
  with pytest.raises(AssertionError):
    _assert_current_source(HISTORICAL_BOOKING_TREE)


@pytest.mark.parametrize(
  "corruption",
  ("seventh-override", "incorrect-target", "changed-payload", "unrelated-source"),
)
def test_current_source_validation_rejects_unapproved_changes(corruption: str) -> None:
  current = _git_bytes("show", f"HEAD:{EFFECTS}").decode("utf-8")
  if corruption == "seventh-override":
    current += 'validationTargetDomPathOverride: "document>body[0]",\n'
  elif corruption == "incorrect-target":
    current = current.replace(
      'validationTargetDomPathOverride: "id:review-heading>#text[0]"',
      'validationTargetDomPathOverride: "id:review-heading>span[0]>#text[0]"',
      1,
    )
  elif corruption == "changed-payload":
    current = current.replace('value: "Date and time"', 'value: "Changed payload"', 1)
  else:
    current += "// unrelated source modification\n"
  with pytest.raises(AssertionError):
    _assert_current_source(current_effects=current)


def test_historical_evidence_cannot_be_attributed_to_current_tree(
  historical_booking_repository: Path,
  tmp_path: Path,
) -> None:
  spec = copy.deepcopy(_historical_spec())
  spec["application"]["git_tree"] = CURRENT_BOOKING_TREE
  path = tmp_path / "misattributed-spec.json"
  path.write_text(json.dumps(spec), encoding="utf-8")
  with pytest.raises(BatchSpecError, match="application Git tree identity mismatch"):
    validate_spec(path, historical_booking_repository)


def test_historical_validation_rejects_incorrect_case_membership(
  historical_booking_repository: Path,
  tmp_path: Path,
) -> None:
  spec = copy.deepcopy(_historical_spec())
  spec["cases"] = spec["cases"][:-1]
  path = tmp_path / "incomplete-spec.json"
  path.write_text(json.dumps(spec), encoding="utf-8")
  with pytest.raises(BatchSpecError, match="batch membership mismatch"):
    validate_spec(path, historical_booking_repository)


def test_booking_batch_policy_membership_and_replay_is_application_neutral(
  historical_booking_spec: dict,
) -> None:
  spec = historical_booking_spec
  active_plan = json.loads((
    REPOSITORY / "extension/artifact_validation/current-policy-validation-plan.json"
  ).read_text(encoding="utf-8"))
  active = {item["case_id"] for item in build_combined_manifest(active_plan)["cases"]}

  assert active & set(CASE_IDS) == set(CASE_IDS) - QUARANTINED
  assert active.isdisjoint(QUARANTINED)
  script = _replay_script(spec)
  assert "benchmarks\\local-spas\\booking-scheduler" in script
  assert 'Join-Path $PackageRoot "repository-inputs"' in script
  assert "extension\\apps\\task-manager" not in script


def test_generated_booking_contracts_are_executable_or_explicitly_unresolved(
  historical_booking_spec: dict,
) -> None:
  spec = historical_booking_spec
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
