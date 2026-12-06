from __future__ import annotations

import copy
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import (
  Status,
  _resolve_authoritative_mutation,
  contract_from_dict,
  validate_case,
)
from extension.tools.transformed_references import tree_sha256


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension/artifact_validation"
CHECKPOINT = PACKAGE / "review-evidence/booking-14-contract-recovery/batch-c"
CONTRACTS = CHECKPOINT / "contracts"
INDEX = CHECKPOINT / "checkpoint-index.json"
PLAN = PACKAGE / "current-policy-validation-plan.json"
REQUIREMENTS = PACKAGE / "graph-validation-requirements.json"
BATCH_C = ("bs-sem-115", "bs-sem-124")
EXPECTED = {
  "bs-sem-115": {
    "candidate": "cand_45c7c1baf58a",
    "element": "e_08b65949",
    "target": "change-appointment",
    "clean_route": "/schedule",
    "clean_canonical": "BS-S002",
    "seeded_route": "/services",
    "seeded_canonical": "BS-S001",
    "trigger": "change-appointment",
    "clean_heading": "Schedule appointment",
    "seeded_heading": "Select service",
  },
  "bs-sem-124": {
    "candidate": "cand_d09e1c6c32d1",
    "element": "e_c41e419f",
    "target": "confirm-booking",
    "clean_route": "/confirmation",
    "clean_canonical": None,
    "seeded_route": "/details",
    "seeded_canonical": "BS-S003",
    "trigger": "confirm-booking",
    "clean_heading": "Booking confirmed",
    "seeded_heading": "Booking details",
  },
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _contract(case_id: str) -> dict:
  return _json(CONTRACTS / f"{case_id}.json")


def _run(contract: dict, role: str) -> Path:
  return Path(contract["draft_review"]["derived_from"][f"{role}_run"])


def _summary(contract: dict, role: str) -> tuple[Path, dict]:
  case_id = contract["case_id"]
  path = (
    _run(contract, role) / "evaluation/seeded_recovery" /
    f"{case_id}-{role}/seeded_recovery_summary.json")
  return path, _json(path)


def _validate(contract: dict, clean: Path | None = None,
              seeded: Path | None = None) -> dict:
  return validate_case(
    clean or _run(contract, "clean"), seeded or _run(contract, "seeded"),
    contract_from_dict(contract))


def _copy_run(tmp_path: Path, contract: dict, role: str) -> Path:
  destination = tmp_path / role
  shutil.copytree(_run(contract, role), destination)
  return destination


def test_checkpoint_has_exact_membership_and_contract_digests() -> None:
  index = _json(INDEX)
  assert tuple(index["case_ids"]) == BATCH_C
  assert tuple(sorted(path.stem for path in CONTRACTS.glob("*.json"))) == BATCH_C
  for case_id in BATCH_C:
    entry = index["cases"][case_id]["contract"]
    path = CONTRACTS / f"{case_id}.json"
    assert entry["path"] == str(path.relative_to(ROOT)).replace("\\", "/")
    assert entry["sha256"] == _sha(path)


def test_fixed_cohort_retains_exact_batch_c_membership() -> None:
  spec = _json(PACKAGE / "batch-specs/booking-14-contract-recovery-v1.json")
  assert tuple(spec["batches"]["C"]) == BATCH_C
  assert spec["case_count"] == 14


@pytest.mark.parametrize("case_id", BATCH_C)
def test_source_provenance_and_retained_run_bindings(case_id: str) -> None:
  contract = _contract(case_id)
  review = contract["draft_review"]
  assert contract["mutation_targets"] == [EXPECTED[case_id]["target"]]
  assert review["source_binding"]["booking_git_tree"] == (
    "517a65aadffcd65ae9a2f4e2197d657a3368db5c")
  assert review["current_validation_binding"]["booking_git_tree"] == (
    "d32dc6ecf3465abee7353c8834b556033d0d71df")
  assert review["current_validation_binding"]["runtime_mutation_changed"] is False
  assert review["current_validation_binding"]["historical_evidence_relabelled"] is False
  assert tree_sha256(_run(contract, "clean")) == review["retained_evidence"][
    "clean_run_tree_sha256"]
  assert tree_sha256(_run(contract, "seeded")) == review["retained_evidence"][
    "seeded_run_tree_sha256"]
  authoritative = _resolve_authoritative_mutation(
    contract["application"], contract["profile"], ROOT)
  assert authoritative.targets == (EXPECTED[case_id]["target"],)
  assert [(item.seed_id, item.subject_id, item.property, item.value)
          for item in authoritative.effects] == [
    (item["seed_id"], item["subject_id"], item["property"], item["value"])
    for item in contract["effects"]]


@pytest.mark.parametrize("case_id", BATCH_C)
def test_source_states_and_actions_are_equivalent_and_owned(case_id: str) -> None:
  contract = _contract(case_id)
  source = contract["draft_review"]["source_state_binding"]
  assert source["route"] == "/review"
  assert source["canonical_state"] == "BS-S004"
  assert source["clean_dom_sha256"] == source["seeded_dom_sha256"]
  assert source["clean_ax_sha256"] == source["seeded_ax_sha256"]
  for role in ("clean", "seeded"):
    graph = _json(_run(contract, role) / "graph.json")
    assert len(graph["edges"]) == 1
    edge = graph["edges"][0]
    assert (edge["from"], edge["to"]) == ("state_0000", "state_0001")
    assert edge["action"]["primary_trigger"]["data_testid"] == (
      EXPECTED[case_id]["trigger"])
    assert edge["action"]["primary_trigger"]["accessible_name"] in (
      "Change appointment", "Confirm booking")


@pytest.mark.parametrize("case_id", BATCH_C)
def test_production_validation_executes_transitions_and_destination_invariants(
    case_id: str,
) -> None:
  contract = _contract(case_id)
  report = _validate(contract)
  recorded = contract["draft_review"]["preparation_validation"]
  assert report["overall_status"] == recorded["status"] == (
    Status.INSUFFICIENT_EVIDENCE.value)
  assert report["provenance"]["status"] == Status.PASS.value
  assert report["dom_isolation_result"]["status"] == Status.PASS.value
  assert report["ax_isolation_result"]["status"] == Status.PASS.value
  assert report["transition"]["status"] == Status.PASS.value
  assert report["transition"]["clean"]["status"] == Status.PASS.value
  assert report["transition"]["seeded"]["status"] == Status.PASS.value
  assert report["destination_isolation"]["clean"]["status"] == Status.PASS.value
  assert report["destination_isolation"]["seeded"]["status"] == Status.PASS.value
  assert report["destination_isolation"]["reference_comparison"]["status"] == (
    Status.INSUFFICIENT_EVIDENCE.value)
  assert report["destination_isolation"]["status"] == (
    Status.INSUFFICIENT_EVIDENCE.value)
  assert report["unexpected_differences"] == []
  assert len(report["missing_evidence"]) == 1


@pytest.mark.parametrize("case_id", BATCH_C)
def test_observed_destinations_and_artifact_digests_are_exact(case_id: str) -> None:
  contract = _contract(case_id)
  expected = EXPECTED[case_id]
  evidence = contract["draft_review"]["destination_evidence"]
  for role in ("clean", "seeded"):
    side = contract["transition"][role]
    state = _run(contract, role) / "states" / side["destination_state"]
    metadata = _json(state / "metadata.json")
    assert metadata["route"] == expected[f"{role}_route"]
    observed_canonical = metadata["focused_acquisition"]["benchmark_state_id"] or None
    assert observed_canonical == expected[f"{role}_canonical"]
    assert evidence[role]["dom_sha256"] == _sha(state / "dom.html")
    assert evidence[role]["ax_sha256"] == _sha(state / "aria_snapshot.json")
    assert evidence[role]["screenshot_sha256"] == _sha(state / "screenshot.png")
    dom = (state / "dom.html").read_text(encoding="utf-8")
    ax = _json(state / "aria_snapshot.json")["raw"]
    assert expected[f"{role}_heading"] in dom
    assert expected[f"{role}_heading"] in ax


@pytest.mark.parametrize("case_id", BATCH_C)
def test_candidate_recovery_is_case_run_and_state_bound(case_id: str) -> None:
  contract = _contract(case_id)
  binding = contract["draft_review"]["candidate_binding"]
  clean_path, clean = _summary(contract, "clean")
  seeded_path, seeded = _summary(contract, "seeded")
  assert _sha(clean_path) == binding["clean_summary_sha256"]
  assert _sha(seeded_path) == binding["seeded_summary_sha256"]
  assert clean["score_run_id"] == binding["clean_score_run_id"]
  assert seeded["score_run_id"] == binding["seeded_score_run_id"]
  assert clean["counts"]["candidate_recovered"] == 0
  assert seeded["counts"]["candidate_recovered"] == 1
  matched = seeded["results"][0]["matched_candidates"]
  assert [item["candidate_id"] for item in matched] == [EXPECTED[case_id]["candidate"]]
  assert [item["element_id"] for item in matched] == [EXPECTED[case_id]["element"]]
  state = seeded["results"][0]["matched_states"]
  assert [(item["route"], item["benchmark_state_id"]) for item in state] == [
    ("/review", "BS-S004")]


def test_bs_sem_124_represents_missing_clean_canonical_identity_as_null() -> None:
  contract = _contract("bs-sem-124")
  assert contract["transition"]["clean"]["expected_canonical_state"] is None
  metadata = _json(_run(contract, "clean") / "states/state_0001/metadata.json")
  assert metadata["focused_acquisition"]["benchmark_state_id"] == ""


@pytest.mark.parametrize("case_id", BATCH_C)
def test_missing_independent_destination_references_are_not_treated_as_pass(
    case_id: str,
) -> None:
  contract = _contract(case_id)
  requirement = contract["draft_review"]["required_graph_validation"]
  assert requirement["independent_clean_destination_references_required"] is True
  report = _validate(contract)
  comparisons = report["destination_isolation"]["reference_comparison"]
  assert comparisons["clean"]["status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert comparisons["seeded"]["status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert report["overall_status"] != Status.PASS.value


@pytest.mark.parametrize("case_id", BATCH_C)
def test_wrong_triggering_element_is_rejected(case_id: str) -> None:
  contract = copy.deepcopy(_contract(case_id))
  contract["transition"]["seeded"]["trigger"]["data_testid"] = "wrong-control"
  report = _validate(contract)
  assert report["transition"]["seeded"]["status"] == Status.FAIL.value
  assert report["overall_status"] == Status.FAIL.value


@pytest.mark.parametrize("case_id", BATCH_C)
def test_clean_and_seeded_transition_evidence_cannot_be_swapped(case_id: str) -> None:
  contract = _contract(case_id)
  report = _validate(
    contract, clean=_run(contract, "seeded"), seeded=_run(contract, "clean"))
  assert report["transition"]["status"] == Status.FAIL.value
  assert report["overall_status"] == Status.FAIL.value


def test_unrelated_source_run_is_rejected() -> None:
  contract = _contract("bs-sem-115")
  unrelated = Path(
    r"D:\Thesis\checkpoint-reviews\accessgraph-booking-50-preparation-ce5a0a10-v1"
    r"\work\test_bs_sem_123_details_submit0\clean")
  report = _validate(contract, clean=unrelated)
  assert report["states_compared"][0]["dom"]["status"] == Status.FAIL.value
  assert report["transition"]["clean"]["status"] != Status.PASS.value
  assert report["overall_status"] == Status.FAIL.value


@pytest.mark.parametrize(
  ("case_id", "role", "wrong_route"),
  (("bs-sem-115", "clean", "/help"),
   ("bs-sem-115", "seeded", "/help"),
   ("bs-sem-124", "clean", "/help"),
   ("bs-sem-124", "seeded", "/help")),
)
def test_incorrect_destination_route_is_rejected(
    case_id: str, role: str, wrong_route: str,
) -> None:
  contract = copy.deepcopy(_contract(case_id))
  contract["transition"][role]["expected_route"] = wrong_route
  report = _validate(contract)
  assert report["transition"][role]["status"] == Status.FAIL.value
  assert report["overall_status"] == Status.FAIL.value


def test_missing_required_transition_is_insufficient(tmp_path: Path) -> None:
  contract = _contract("bs-sem-115")
  clean = _copy_run(tmp_path, contract, "clean")
  graph_path = clean / "graph.json"
  graph = _json(graph_path)
  graph["edges"] = []
  graph_path.write_text(json.dumps(graph), encoding="utf-8")
  report = _validate(contract, clean=clean)
  assert report["transition"]["clean"]["status"] == (
    Status.INSUFFICIENT_EVIDENCE.value)
  assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value


def test_destination_from_different_action_is_rejected(tmp_path: Path) -> None:
  contract = _contract("bs-sem-124")
  seeded = _copy_run(tmp_path, contract, "seeded")
  graph_path = seeded / "graph.json"
  graph = _json(graph_path)
  graph["edges"][0]["action"]["primary_trigger"]["data_testid"] = "edit-details"
  graph_path.write_text(json.dumps(graph), encoding="utf-8")
  report = _validate(contract, seeded=seeded)
  assert report["transition"]["seeded"]["status"] == Status.FAIL.value
  assert report["overall_status"] == Status.FAIL.value


def test_invented_confirmation_canonical_state_is_rejected() -> None:
  contract = copy.deepcopy(_contract("bs-sem-124"))
  contract["transition"]["clean"]["expected_canonical_state"] = "BS-S005"
  report = _validate(contract)
  assert report["transition"]["clean"]["status"] == Status.FAIL.value
  assert report["overall_status"] == Status.FAIL.value


def test_missing_destination_artifact_is_not_treated_as_pass(tmp_path: Path) -> None:
  contract = _contract("bs-sem-124")
  seeded = _copy_run(tmp_path, contract, "seeded")
  (seeded / "states/state_0001/dom.html").unlink()
  report = _validate(contract, seeded=seeded)
  assert report["transition"]["seeded"]["status"] == Status.PASS.value
  assert report["destination_isolation"]["seeded"]["status"] == (
    Status.INSUFFICIENT_EVIDENCE.value)
  assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value


def test_batch_c_remains_inactive_unapproved_and_unregistered() -> None:
  plan = PLAN.read_text(encoding="utf-8")
  requirements = _json(REQUIREMENTS)
  active_graph_cases = {item["case_id"] for item in requirements["cases"]}
  for case_id in BATCH_C:
    contract = _contract(case_id)
    review = contract["draft_review"]
    assert case_id not in plan
    assert case_id not in active_graph_cases
    assert review["formal_semantic_assessment_performed"] is False
    assert review["formal_approval_created"] is False
    assert review["active_policy_selection_created"] is False
    assert not list(PACKAGE.glob(f"*{case_id}*artifact-contract-review.json"))
