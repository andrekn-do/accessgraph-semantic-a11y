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
CHECKPOINT = PACKAGE / "review-evidence/booking-14-contract-recovery/batch-b"
CONTRACTS = CHECKPOINT / "contracts"
INDEX = CHECKPOINT / "checkpoint-index.json"
PLAN = PACKAGE / "current-policy-validation-plan.json"
BATCH_B = (
  "bs-sem-118", "bs-sem-133", "bs-sem-134",
  "bs-sem-159", "bs-sem-161", "bs-sem-162",
)
TARGETS = {
  "bs-sem-118": "id:review-service-heading>#text[0]",
  "bs-sem-133": "id:review-heading>#text[0]",
  "bs-sem-134": "id:directions>h2[0]>#text[0]",
  "bs-sem-159": "document>html[0]",
  "bs-sem-161": "document>html[0]",
  "bs-sem-162": "document>html[0]",
}
ROUTES = {
  "bs-sem-118": ("/review", "BS-S004"),
  "bs-sem-133": ("/review", "BS-S004"),
  "bs-sem-134": ("/help", None),
  "bs-sem-159": ("/help", None),
  "bs-sem-161": ("/details", "BS-S003"),
  "bs-sem-162": ("/review", "BS-S004"),
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _contract(case_id: str) -> dict:
  return _json(CONTRACTS / f"{case_id}.json")


def _run(contract: dict, role: str) -> Path:
  return Path(contract["draft_review"]["derived_from"][f"{role}_run"])


def _summary_path(contract: dict, role: str) -> Path:
  case_id = contract["case_id"]
  return (
    _run(contract, role) / "evaluation/seeded_recovery" /
    f"{case_id}-{role}/seeded_recovery_summary.json")


def _validate(contract: dict, clean: Path | None = None,
              seeded: Path | None = None) -> dict:
  return validate_case(
    clean or _run(contract, "clean"), seeded or _run(contract, "seeded"),
    contract_from_dict(contract))


def _candidate_binding_errors(contract: dict) -> list[str]:
  errors: list[str] = []
  binding = contract["draft_review"]["candidate_binding"]
  for role in ("clean", "seeded"):
    summary = _json(_summary_path(contract, role))
    result = summary["results"][0]
    matched = result["matched_candidates"]
    states = result["matched_states"]
    expected_count = binding[f"observed_{role}_candidate_count"]
    if summary["counts"]["candidate_recovered"] != expected_count:
      errors.append(f"{role} count")
    if summary["score_run_id"] != binding[f"{role}_score_run_id"]:
      errors.append(f"{role} score run")
    if role == "seeded":
      if {item["candidate_id"] for item in matched} != {binding["candidate_id"]}:
        errors.append("candidate id")
      if [item["element_id"] for item in matched] != binding["semantic_element_ids"]:
        errors.append("element id")
      if len(matched) != binding["observed_seeded_linked_element_count"]:
        errors.append("linked count")
      if len(states) != 1 or states[0]["route"] != binding["route"]:
        errors.append("route")
      observed_canonical = states[0]["benchmark_state_id"] or None if states else None
      if observed_canonical != binding["canonical_state"]:
        errors.append("canonical state")
  return errors


def test_checkpoint_has_exact_six_case_membership_and_contract_digests() -> None:
  index = _json(INDEX)
  assert tuple(index["case_ids"]) == BATCH_B
  assert tuple(sorted(path.stem for path in CONTRACTS.glob("*.json"))) == tuple(
    sorted(BATCH_B))
  for case_id in BATCH_B:
    entry = index["cases"][case_id]["contract"]
    assert entry["path"] == str(
      (CONTRACTS / f"{case_id}.json").relative_to(ROOT)).replace("\\", "/")
    assert entry["sha256"] == _sha(CONTRACTS / f"{case_id}.json")


@pytest.mark.parametrize("case_id", BATCH_B)
def test_source_evidence_target_and_route_bindings(case_id: str) -> None:
  contract = _contract(case_id)
  review = contract["draft_review"]
  state = contract["states"][0]
  route, canonical = ROUTES[case_id]
  assert contract["mutation_targets"] == [TARGETS[case_id]]
  assert state["expected_route"] == route
  assert state["expected_canonical_state"] == canonical
  assert review["source_binding"]["booking_git_tree"] == (
    "517a65aadffcd65ae9a2f4e2197d657a3368db5c")
  assert review["current_validation_binding"]["booking_git_tree"] == (
    "d32dc6ecf3465abee7353c8834b556033d0d71df")
  assert review["current_validation_binding"]["target"] == TARGETS[case_id]
  assert review["current_validation_binding"]["runtime_mutation_changed"] is False
  assert review["current_validation_binding"]["historical_evidence_relabelled"] is False
  assert tree_sha256(_run(contract, "clean")) == review["retained_evidence"][
    "clean_run_tree_sha256"]
  assert tree_sha256(_run(contract, "seeded")) == review["retained_evidence"][
    "seeded_run_tree_sha256"]
  authoritative = _resolve_authoritative_mutation(
    contract["application"], contract["profile"], ROOT)
  assert authoritative.targets == (TARGETS[case_id],)
  expected = contract["effects"][0]
  actual = authoritative.effects[0]
  assert (actual.seed_id, actual.subject_id, actual.property, actual.value) == (
    expected["seed_id"], expected["subject_id"], expected["property"],
    expected["value"])


@pytest.mark.parametrize("case_id", BATCH_B)
def test_production_validation_passes_exact_mutation(case_id: str) -> None:
  contract = _contract(case_id)
  report = _validate(contract)
  recorded = contract["draft_review"]["preparation_validation"]
  assert report["overall_status"] == recorded["status"] == Status.PASS.value
  assert report["provenance"]["status"] == Status.PASS.value
  assert report["dom_isolation_result"]["status"] == Status.PASS.value
  assert report["ax_isolation_result"]["status"] == Status.PASS.value
  assert report["transition"]["status"] == Status.NOT_APPLICABLE.value
  assert report["destination_isolation"]["status"] == Status.NOT_APPLICABLE.value
  assert report["unexpected_differences"] == []
  assert report["missing_evidence"] == []
  assert report["states_compared"][0]["dom"]["accounted_targets"] == [
    TARGETS[case_id]]


@pytest.mark.parametrize("case_id", BATCH_B)
def test_candidate_recovery_is_bound_to_case_run_route_and_state(case_id: str) -> None:
  contract = _contract(case_id)
  binding = contract["draft_review"]["candidate_binding"]
  assert _sha(_summary_path(contract, "clean")) == binding["clean_summary_sha256"]
  assert _sha(_summary_path(contract, "seeded")) == binding["seeded_summary_sha256"]
  assert _candidate_binding_errors(contract) == []


@pytest.mark.parametrize("case_id", BATCH_B[:3])
def test_heading_owner_and_preserved_context(case_id: str) -> None:
  contract = _contract(case_id)
  clean = (_run(contract, "clean") / "states/state_0000/dom.html").read_text(
    encoding="utf-8")
  seeded = (_run(contract, "seeded") / "states/state_0000/dom.html").read_text(
    encoding="utf-8")
  if case_id == "bs-sem-118":
    assert '<h3 id="review-service-heading">Service</h3>' in clean
    assert '<h3 id="review-service-heading">Date and time</h3>' in seeded
    assert '<h3 id="review-schedule-heading">Date and time</h3>' in clean
    assert 'data-testid="review-service-name">Consultation<' in clean
    assert 'data-testid="review-service-duration">30 minutes<' in seeded
  elif case_id == "bs-sem-133":
    assert '<h2 id="review-heading">Review appointment details</h2>' in clean
    assert '<h2 id="review-heading">Your appointment is confirmed</h2>' in seeded
    notice = "Review only. No appointment has been confirmed yet."
    assert notice in clean and notice in seeded
    assert 'data-testid="booking-progress-confirmation"' in seeded
    assert '<span class="progress-state">Not available</span>' in seeded
  else:
    assert '<section class="help-section" id="directions"><h2>Directions</h2>' in clean
    assert '<section class="help-section" id="directions"><h2>Email and phone</h2>' in seeded
    contact = '<section class="help-section" id="contact"><h2>Contact</h2>'
    assert contact in clean and contact in seeded
    assert "appointments@harborpoint.example" in clean
    assert "555-0168" in seeded


@pytest.mark.parametrize("case_id", BATCH_B[3:])
def test_language_owner_is_route_specific_and_content_remains_english(
    case_id: str,
) -> None:
  contract = _contract(case_id)
  clean = (_run(contract, "clean") / "states/state_0000/dom.html").read_text(
    encoding="utf-8")
  seeded = (_run(contract, "seeded") / "states/state_0000/dom.html").read_text(
    encoding="utf-8")
  assert '<html lang="en">' in clean
  assert f'<html lang="{contract["effects"][0]["value"]}">' in seeded
  route = contract["states"][0]["expected_route"].removeprefix("/")
  assert f'data-testid="route-{route}"' in clean
  assert "Booking Scheduler" in clean and "Booking Scheduler" in seeded


@pytest.mark.parametrize(
  ("case_id", "wrong_target"),
  (("bs-sem-118", "id:review-schedule-heading>#text[0]"),
   ("bs-sem-134", "id:contact>h2[0]>#text[0]")),
)
def test_wrong_heading_or_contact_target_is_rejected(
    case_id: str,
    wrong_target: str,
) -> None:
  contract = _contract(case_id)
  contract["mutation_targets"] = [wrong_target]
  contract["states"][0]["dom_differences"][0]["path"] = wrong_target
  report = _validate(contract)
  assert report["overall_status"] != Status.PASS.value
  assert report["provenance"]["status"] == Status.FAIL.value


def test_review_heading_cannot_be_rebound_to_confirmation_state() -> None:
  contract = _contract("bs-sem-133")
  contract["states"][0]["expected_route"] = "/confirmation"
  contract["states"][0]["expected_canonical_state"] = "BS-S005"
  report = _validate(contract)
  assert report["overall_status"] != Status.PASS.value
  errors = report["states_compared"][0]["dom"]["identity_errors"]
  assert "clean route '/review' != '/confirmation'" in errors
  assert "seeded canonical state 'BS-S004' != 'BS-S005'" in errors


def test_language_contract_cannot_use_another_routes_runs() -> None:
  contract = _contract("bs-sem-159")
  other = _contract("bs-sem-161")
  report = _validate(contract, _run(other, "clean"), _run(other, "seeded"))
  assert report["overall_status"] != Status.PASS.value
  errors = report["states_compared"][0]["dom"]["identity_errors"]
  assert "clean route '/details' != '/help'" in errors
  assert "seeded route '/details' != '/help'" in errors


def test_repeated_language_candidate_id_does_not_replace_run_ownership() -> None:
  contract = _contract("bs-sem-159")
  contract["draft_review"]["candidate_binding"]["seeded_score_run_id"] = (
    "bs-sem-161-seeded")
  assert _candidate_binding_errors(contract) == ["seeded score run"]


def test_html_root_target_does_not_authorize_unrelated_attribute(
    tmp_path: Path,
) -> None:
  contract = _contract("bs-sem-159")
  seeded = tmp_path / "seeded"
  shutil.copytree(_run(contract, "seeded"), seeded)
  dom = seeded / "states/state_0000/dom.html"
  value = dom.read_text(encoding="utf-8")
  assert value.count('<html lang="de">') == 1
  dom.write_text(
    value.replace('<html lang="de">', '<html lang="de" data-unrelated="true">'),
    encoding="utf-8")
  report = _validate(contract, seeded=seeded)
  assert report["overall_status"] != Status.PASS.value
  assert report["unexpected_differences"]


@pytest.mark.parametrize("case_id", BATCH_B[3:])
def test_incorrect_language_value_is_rejected(case_id: str) -> None:
  contract = copy.deepcopy(_contract(case_id))
  contract["effects"][0]["value"] = "es"
  contract["states"][0]["dom_differences"][0]["seeded"] = "es"
  report = _validate(contract)
  assert report["overall_status"] != Status.PASS.value
  assert report["provenance"]["status"] == Status.FAIL.value


def test_batch_b_remains_inactive_unapproved_and_state_local() -> None:
  plan = PLAN.read_text(encoding="utf-8")
  for case_id in BATCH_B:
    contract = _contract(case_id)
    review = contract["draft_review"]
    assert case_id not in plan
    assert review["formal_semantic_assessment_performed"] is False
    assert review["formal_approval_created"] is False
    assert review["active_policy_selection_created"] is False
    assert contract["transition"] is None
    assert not list(PACKAGE.glob(f"*{case_id}*artifact-contract-review.json"))
