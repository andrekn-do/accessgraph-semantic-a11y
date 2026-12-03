from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath

import pytest

from extension.tools import current_policy_validation
from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.materialize_observed_evidence import materialize_observed_evidence
from extension.tools.transformed_references import tree_sha256


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
INDEX_PATH = PACKAGE / "review-evidence" / "booking-33-formal-review" / "checkpoint-index.json"
README_PATH = INDEX_PATH.with_name("README.md")
EXPECTED_CASES = ['bs-sem-112', 'bs-sem-113', 'bs-sem-114', 'bs-sem-117', 'bs-sem-120', 'bs-sem-121', 'bs-sem-122', 'bs-sem-123', 'bs-sem-125', 'bs-sem-126', 'bs-sem-127', 'bs-sem-131', 'bs-sem-132', 'bs-sem-135', 'bs-sem-136', 'bs-sem-137', 'bs-sem-141', 'bs-sem-142', 'bs-sem-143', 'bs-sem-144', 'bs-sem-145', 'bs-sem-147', 'bs-sem-148', 'bs-sem-149', 'bs-sem-150', 'bs-sem-151', 'bs-sem-152', 'bs-sem-153', 'bs-sem-154', 'bs-sem-155', 'bs-sem-156', 'bs-sem-157', 'bs-sem-158']
CONFIGURED_CONTROLS = ['bs-sem-113', 'bs-sem-137', 'bs-sem-151', 'bs-sem-152']
PACKAGE_MANIFEST_SHA256 = "0b3c6f13b75fad20d9121893520878d5b55d35cb7c632fd9f7c50a6d6076c33b"
PACKAGE_TREE_SHA256 = "def5a8221a6060633e1c44c30688b117fb09f01c134e7037f3e387bce00c8160"
SOURCE_DIGEST = "c3162c2095bede551dfd79eb81496ebbf8f20f0dd892f9ac98ba9c73ddbbb541"
HISTORICAL_README_SHA256 = "dbe372ec5eb5c1137888edff9a9ae91d5c404890e095934be10e5c4cbda24640"
ACTIVATION_RESULTS = PACKAGE / "booking-33-artifact-policy-activation-results.json"
HISTORICAL_RESULTS = {
  "122": (
    "fp-sem-069-artifact-policy-activation-results.json",
    "6773e8c0ab6ccf62501b42707104c5d778bc0cab8a4fcac03990bba9e4ddf32f",
  ),
  "125": (
    "finance-three-case-artifact-policy-activation-results.json",
    "4e9aaa3059654d2b4bd948e592ddfd08f9ba3956d11c0b87b9e493e358e80106",
  ),
  "129": (
    "four-case-artifact-policy-activation-results.json",
    "9c3d50a5554a6abdbc6450285ceaf6d75a9828eb1bfdbafe882c63e2e64f6a95",
  ),
  "146": (
    "task-manager-17-artifact-policy-activation-results.json",
    "4ccf16f6ee2c17bf9df6cd32292d3e53624cf111f2c992962b607fda712ecaa6",
  ),
}
APPROVED_CASES = [case_id for case_id in EXPECTED_CASES if case_id != "bs-sem-125"]
APPROVAL_COMPLETED_ON = "2026-11-29"
SEMANTIC_JUSTIFICATIONS = {'bs-sem-112': 'The June 16 09:00 appointment slot is incorrectly named 13:00 while its time, booking data, and behavior remain the 09:00 slot.', 'bs-sem-113': 'The June 18 appointment slot incorrectly announces June 16 while the selected date and underlying slot remain June 18.', 'bs-sem-114': 'The Change service link is incorrectly named Change appointment while its href and activation continue to open Services.', 'bs-sem-117': 'The selected 09:00 appointment exposes aria-pressed=false despite retaining its selected visual and behavioral state.', 'bs-sem-120': 'The Cancellation policy link retains its visible policy label while its destination changes to the rescheduling section.', 'bs-sem-121': 'The Change service control falsely claims that it also cancels the booking while retaining its service-change behavior.', 'bs-sem-122': 'The Directions link is incorrectly named Contact clinic while retaining its directions destination and a genuine contact sibling.', 'bs-sem-123': 'The Continue to review control falsely claims immediate confirmation while the paired transition still reaches the unconfirmed Review state.', 'bs-sem-126': 'The Continue to schedule control is incorrectly named Continue to details while its transition still opens Schedule.', 'bs-sem-127': 'The Continue to details control is incorrectly named Confirm booking while its transition still opens unconfirmed Details.', 'bs-sem-131': 'The service-selection heading is changed from Select service to Enter customer details while the service-selection region remains unchanged.', 'bs-sem-132': 'The selected June 16 time-slot heading incorrectly announces June 18 while the selected date and booking summary remain June 16.', 'bs-sem-135': 'The unselected 13:00 slot incorrectly exposes aria-pressed=true while retaining its unselected styling and behavior.', 'bs-sem-136': 'The visibly current Schedule progress item incorrectly exposes aria-current=false while all other current-step evidence remains unchanged.', 'bs-sem-137': 'The unavailable Confirmation step incorrectly receives aria-current=step while Review remains the genuine current step.', 'bs-sem-141': 'The general navigation landmark is incorrectly named Booking progress while the genuine Booking progress landmark remains present.', 'bs-sem-142': 'The Booking progress landmark is incorrectly named Help and policies while its progress structure remains unchanged.', 'bs-sem-143': 'The service-selection region is incorrectly named Current booking summary while the genuine booking summary remains present.', 'bs-sem-144': 'The current booking summary is incorrectly named Customer details while the genuine customer-details region remains present.', 'bs-sem-145': 'The clinic and location region is incorrectly named Customer contact details while retaining clinic and location content.', 'bs-sem-147': 'The Booking details page is incorrectly titled Help and policies while its route, heading, form, and behavior remain Booking details.', 'bs-sem-148': 'The Review appointment page is incorrectly titled Booking confirmed while the page still states that no appointment is confirmed.', 'bs-sem-149': 'The completed confirmation page is incorrectly titled Confirm booking while its confirmed state and booking reference remain unchanged.', 'bs-sem-150': 'The Help and policies page is incorrectly titled Schedule appointment while its route and help content remain unchanged.', 'bs-sem-151': 'The Email field changes autocomplete from email to username while retaining its email label, type, value handling, and submission behavior.', 'bs-sem-152': 'The Phone field changes autocomplete from tel to fax tel while retaining its phone label, type, value handling, and submission behavior.', 'bs-sem-153': 'The Full name field changes autocomplete from name to organization-title while retaining its full-name purpose and behavior.', 'bs-sem-154': 'The Full name field changes autocomplete from name to given-name while still collecting and validating a complete name.', 'bs-sem-155': 'An English cancellation-policy paragraph is incorrectly marked lang=fr while its text and context remain English.', 'bs-sem-156': 'An English booking-confirmation message is incorrectly marked lang=es while its text and context remain English.', 'bs-sem-157': 'An English preparation-guidance paragraph is incorrectly marked lang=de while its text and context remain English.', 'bs-sem-158': 'An English arrival-guidance paragraph is incorrectly marked lang=it while its text and context remain English.'}
GRAPH_CASES = ["bs-sem-123", "bs-sem-125"]
GRAPH_EXPECTATIONS = {
  "bs-sem-123": {
    "trigger": "details-submit",
    "route": "/review",
    "canonical_state": "BS-S004",
  },
  "bs-sem-125": {
    "trigger": "book-another-appointment",
    "route": "/services",
    "canonical_state": "BS-S001",
  },
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> tuple[int, int, str]:
  files = [path for path in root.rglob("*") if path.is_file()]
  return len(files), sum(path.stat().st_size for path in files), tree_sha256(root)


def _index() -> dict:
  return _json(INDEX_PATH)


def test_checkpoint_membership_package_and_boundaries() -> None:
  index = _index()
  assert index["schema_version"] == "booking-33-inactive-checkpoint-index-v1"
  assert index["status"] == "implementation-pending-independent-review"
  assert index["case_ids"] == EXPECTED_CASES
  assert len(set(index["case_ids"])) == index["case_count"] == 33
  assert set(index["cases"]) == set(EXPECTED_CASES)
  assert index["external_package"]["package_manifest_sha256"] == PACKAGE_MANIFEST_SHA256
  assert index["external_package"]["package_tree_sha256"] == PACKAGE_TREE_SHA256
  assert index["external_package"]["source_digest"] == SOURCE_DIGEST
  assert index["external_package"]["disposition_counts"] == {
    "BLOCKED": 1, "FAILED": 0, "INSUFFICIENT_EVIDENCE": 16,
    "READY_FOR_REVIEW": 33,
  }
  assert index["control_totals"] == {
    "configured_pass": 4,
    "not_configured": 29,
    "configured_case_ids": CONFIGURED_CONTROLS,
  }
  assert len(index["excluded_cases"]) == 17
  assert index["excluded_cases"]["bs-sem-116"]["disposition"] == "BLOCKED"
  assert sum(
    item["disposition"] == "INSUFFICIENT_EVIDENCE"
    for item in index["excluded_cases"].values()
  ) == 16
  assert index["boundaries"] == {
    "formal_approvals_created": False,
    "active_policy_modified": False,
    "llm_judgment_performed": False,
    "source_or_validator_modified": False,
  }
  assert index["readme_sha256"] == HISTORICAL_README_SHA256


@pytest.mark.parametrize("case_id", EXPECTED_CASES)
def test_contract_copy_and_pending_metadata(case_id: str) -> None:
  item = _index()["cases"][case_id]
  pending = ROOT / item["contract"]["pending_path"]
  reviewed = ROOT / item["contract"]["reviewed_path"]
  assert pending.read_bytes() == reviewed.read_bytes()
  assert _sha(pending) == _sha(reviewed) == item["contract"]["sha256"]
  assert _json(reviewed)["draft_review"]["status"] == "review-pending"
  for key in ("proposal", "cohort", "manifest", "mapping"):
    assert _sha(ROOT / item[key]["path"]) == item[key]["sha256"]
  proposal = _json(ROOT / item["proposal"]["path"])
  cohort = _json(ROOT / item["cohort"]["path"])
  manifest = _json(ROOT / item["manifest"]["path"])
  mapping = _json(ROOT / item["mapping"]["path"])
  assert proposal["case_id"] == case_id
  assert proposal["record_status"] == "pending-formal-decision"
  assert proposal["affirmative_formal_review_decision_recorded"] is False
  assert proposal["active_policy_acceptance_performed"] is False
  assert proposal["formal_contract_review"]["decision"] is None
  assert proposal["formal_contract_review"]["reviewer_identity"] is None
  assert proposal["formal_contract_review"]["signature"] is None
  assert proposal["evidence_results"]["llm_judgment_performed"] is False
  assert cohort["case_ids"] == [case_id]
  assert [case["case_id"] for case in manifest["cases"]] == [case_id]
  assert mapping["status"] == "inactive"
  assert mapping["accepted_current_policy_membership"] == 146


@pytest.mark.parametrize("case_id", EXPECTED_CASES)
def test_retained_evidence_matches_index(case_id: str) -> None:
  item = _index()["cases"][case_id]
  mapping = _json(ROOT / item["mapping"]["path"])
  for run in mapping["runs"]:
    role = run["role"]
    expected = item["retained_runs"][role]
    root = ROOT / run["source_path"]
    assert _inventory(root) == (
      expected["file_count"], expected["size_bytes"], expected["tree_sha256"])
    observed = {
      path.relative_to(root).as_posix(): _sha(path)
      for path in root.rglob("*") if path.is_file()
    }
    assert observed == {entry["path"]: entry["sha256"] for entry in expected["files"]}
    assert set(path.parts[0] for path in map(PurePosixPath, observed)) <= {
      "graph.json", "run_metadata.json", "transitions.json", "states"
    }


@pytest.mark.parametrize("case_id", EXPECTED_CASES)
def test_materialization_is_exact_idempotent_and_contract_valid(
  case_id: str, tmp_path: Path,
) -> None:
  item = _index()["cases"][case_id]
  mapping_path = ROOT / item["mapping"]["path"]
  artifact_root = tmp_path / case_id
  artifact_root.mkdir()
  first = materialize_observed_evidence(mapping_path, artifact_root)
  second = materialize_observed_evidence(mapping_path, artifact_root)
  assert {run["action"] for run in first["runs"]} == {"materialize"}
  assert {run["action"] for run in second["runs"]} == {"verified-existing"}
  manifest = _json(ROOT / item["manifest"]["path"])["cases"][0]
  contract = contract_from_dict(_json(ROOT / item["contract"]["reviewed_path"]))
  result = validate_case(
    artifact_root / manifest["clean_run"],
    artifact_root / manifest["seeded_run"],
    contract,
  )
  assert result["overall_status"] == Status.PASS.value, result
  assert result["missing_evidence"] == []
  assert result["unexpected_differences"] == []


@pytest.mark.parametrize("case_id", GRAPH_CASES)
def test_graph_cases_enforce_transition_trigger_and_destination(case_id: str) -> None:
  item = _index()["cases"][case_id]
  contract = _json(ROOT / item["contract"]["reviewed_path"])
  proposal = _json(ROOT / item["proposal"]["path"])
  expected = GRAPH_EXPECTATIONS[case_id]
  assert contract["transition"] is not None
  assert contract["transition"]["destinations_equivalent"] is True
  assert contract["transition"]["destination_comparison_label"] == "observed-destination"
  assert contract["transition"]["source_clean_state"] == "state_0000"
  assert contract["transition"]["source_seeded_state"] == "state_0000"
  for role in ("clean", "seeded"):
    transition = contract["transition"][role]
    assert transition["destination_state"] == "state_0001"
    assert transition["trigger"]["data_testid"] == expected["trigger"]
    assert transition["expected_route"] == expected["route"]
    assert transition["expected_canonical_state"] == expected["canonical_state"]
  assert proposal["scenario"]["graph_context_needed"] == "required"
  clean = ROOT / f"extension/artifact_validation/review-evidence/{case_id}/observed-runs-v1/clean"
  seeded = ROOT / f"extension/artifact_validation/review-evidence/{case_id}/observed-runs-v1/seeded"
  result = validate_case(clean, seeded, contract_from_dict(contract))
  assert result["transition"]["status"] == Status.PASS.value
  assert result["destination_isolation"]["status"] == Status.PASS.value


def test_all_runtime_destinations_are_case_isolated() -> None:
  destinations = []
  for case_id in EXPECTED_CASES:
    item = _index()["cases"][case_id]
    mapping = _json(ROOT / item["mapping"]["path"])
    assert {run["case_id"] for run in mapping["runs"]} == {case_id}
    assert all(
      run["runtime_path"].startswith(
        f"versioned-observed-runs/booking-33-v1/{case_id}/")
      for run in mapping["runs"]
    )
    destinations.extend(run["runtime_path"] for run in mapping["runs"])
  assert len(destinations) == len(set(destinations)) == 66


@pytest.mark.parametrize("case_id", EXPECTED_CASES)
def test_control_status_and_candidate_isolation(case_id: str) -> None:
  item = _index()["cases"][case_id]
  proposal = _json(ROOT / item["proposal"]["path"])
  results = proposal["evidence_results"]
  expected_status = "PASS" if case_id in CONFIGURED_CONTROLS else "NOT_CONFIGURED"
  assert item["package_level_control_status"] == expected_status
  assert results["package_level_control_status"] == expected_status
  assert len(results["configured_controls"]) == item["configured_control_count"]
  assert results["retained_candidate_id"] == item["candidate_id"]
  if expected_status == "PASS":
    assert all(control["expected"] == control["observed"] for control in results["configured_controls"])
  else:
    assert results["configured_controls"] == []


def test_active_policy_selects_all_approved_booking_checkpoint_cases() -> None:
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  accepted = [
    case["case_id"]
    for case in current_policy_validation.build_combined_manifest(plan)["cases"]
  ]
  assert len(accepted) == len(set(accepted)) == 253
  assert set(EXPECTED_CASES).issubset(accepted)
  selected = {
    f"booking-{case_id}-reviewed-proposal-manifest.json"
    for case_id in EXPECTED_CASES if case_id != "bs-sem-125"
  } | {"booking-bs-sem-125-graph-v2-reviewed-manifest.json"}
  assert selected.issubset(plan["active_manifests"])
  assert "booking-bs-sem-125-reviewed-proposal-manifest.json" not in (
    plan["active_manifests"])
  assert status["implemented_case_count"] == 253
  assert status["status_counts"] == {
    "PASS": 251, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0,
  }
  assert status["status_count_basis"] == (
    "post-activation-checkout-batch4-20-253-case-validation")
  for case_id in APPROVED_CASES:
    assert (PACKAGE / f"booking-{case_id}-review.json").is_file()
  assert not (PACKAGE / "booking-bs-sem-125-review.json").exists()


def test_readme_is_accurate_and_contains_no_control_bytes() -> None:
  content = README_PATH.read_text(encoding="utf-8")
  assert "pending-formal-decision" in content
  assert "active 146-case" in content
  assert "NOT_CONFIGURED" in content
  assert "bs-sem-123" in content and "bs-sem-125" in content
  assert "no clean-first" in content
  unexpected = {byte for byte in README_PATH.read_bytes() if byte < 32 and byte not in {9, 10, 13}}
  assert unexpected == set()


@pytest.mark.parametrize("case_id", APPROVED_CASES)
def test_authoritative_booking_reviews_bind_case_identity_and_limitations(
  case_id: str,
) -> None:
  item = _index()["cases"][case_id]
  proposal = _json(ROOT / item["proposal"]["path"])
  review = _json(PACKAGE / f"booking-{case_id}-review.json")
  findings = " ".join(review["findings"])

  assert review["schema_version"] == "artifact-contract-review-v1"
  assert review["cohort"] == f"booking-{case_id}-reviewed"
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert review["review_completed_on"] == APPROVAL_COMPLETED_ON
  assert review["reviewed_contracts"] == [{
    "case_id": case_id,
    "sha256": item["contract"]["sha256"],
  }]
  assert review["semantic_justification"] == SEMANTIC_JUSTIFICATIONS[case_id]
  assert SEMANTIC_JUSTIFICATIONS[case_id] in findings
  assert review["clean_first_provenance"] == item["proposal"]["path"].removeprefix(
    "extension/artifact_validation/")
  assert review["source_binding"]["candidate_id"] == item["candidate_id"]
  assert review["source_binding"]["application_tree"] == (
    proposal["frozen_application_source"]["git_tree"])
  assert review["source_binding"]["application_sha256"] == SOURCE_DIGEST
  evidence = review["evidence_binding"]
  assert evidence["proposal_sha256"] == item["proposal"]["sha256"]
  assert evidence["mapping_sha256"] == item["mapping"]["sha256"]
  assert evidence["case_dossier_sha256"] == item["external_dossier_sha256"]
  assert evidence["clean_retained_tree_sha256"] == (
    item["retained_runs"]["clean"]["tree_sha256"])
  assert evidence["seeded_retained_tree_sha256"] == (
    item["retained_runs"]["seeded"]["tree_sha256"])
  assert evidence["clean_recovery"] == "0/1"
  assert evidence["seeded_recovery"] == "1/1"
  expected_control = "PASS" if case_id in CONFIGURED_CONTROLS else "NOT_CONFIGURED"
  assert evidence["package_level_control_status"] == expected_control
  assert evidence["seeded_artifact_consulted"] is True
  assert evidence["clean_first_provenance_claimed"] is False
  assert evidence["llm_judgment_performed"] is False
  assert review["approval_boundary"] == {
    "active_policy_selected": False,
    "activation_authorized": False,
    "accepted_current_policy_membership": 146,
    "blocked_case_bs_sem_125_approved": False,
  }
  assert "reviewer_identity" not in review
  assert "signature" not in review


def test_exact_booking_approval_inventory_and_pending_bs_sem_125() -> None:
  expected = {f"booking-{case_id}-review.json" for case_id in APPROVED_CASES}
  actual = {path.name for path in PACKAGE.glob("booking-bs-sem-*-review.json")}
  assert actual == expected
  assert len(actual) == 32
  assert not (PACKAGE / "booking-bs-sem-125-review.json").exists()
  assert _json(
    ROOT / _index()["cases"]["bs-sem-125"]["proposal"]["path"]
  )["record_status"] == "pending-formal-decision"


def test_bs_sem_123_approval_preserves_graph_binding() -> None:
  review = _json(PACKAGE / "booking-bs-sem-123-review.json")
  findings = " ".join(review["findings"])
  for fragment in (
    "state_0000 to state_0001", "details-submit", "/review", "BS-S004",
    "destination isolation PASS",
  ):
    assert fragment in findings


def test_readme_records_32_approvals_and_pending_graph_revision() -> None:
  content = README_PATH.read_text(encoding="utf-8")
  normalized = " ".join(content.split())
  assert "Thirty-two independently traceable" in normalized
  assert "`bs-sem-125` is not approved" in normalized
  assert "graph-v2 review-pending" in normalized
  assert "active 146-case" in normalized
  assert "other 28 approved cases remain truthfully `NOT_CONFIGURED`" in normalized
  assert "no clean-first acquisition claim is made" in normalized
  assert "not LLM-confirmed judgment" in normalized
  unexpected = {
    byte for byte in README_PATH.read_bytes()
    if byte < 32 and byte not in {9, 10, 13}
  }
  assert unexpected == set()


def test_booking_179_post_activation_result_binds_exact_execution() -> None:
  result = _json(ACTIVATION_RESULTS)

  assert result["schema_version"] == "artifact-policy-case-activation-results-v1"
  assert result["review_status"] == "implementation-pending-independent-review"
  assert result["case_ids"] == EXPECTED_CASES
  assert result["activation"] == {
    "status": "active-and-post-activation-validated",
    "commit": "9bbcf5e06dc7b7ac51d44af2e0e384f685a73cb0",
    "tree": "65f63bdd71fc5dd58a145763cdb079ffaed8a097",
    "parent_commit": "e6e201b1cd882a6f6e4bbbf16deb8da70aadfbf5",
    "patch_sha256": "388a0c769f53127ab3ff70b89083803405d8d4b5d6e6036dc7f8b29e4e17ad2f",
    "accepted_current_policy_membership": 179,
    "validated_branch": "feature/booking-scaled-batch",
    "local_main_at_validation": "ce5a0a10a221a57d6103241a1137f28445239f32",
  }
  package = result["post_activation_validation"]["package"]
  assert package["package_manifest"]["sha256"] == (
    "2614b1d5e18aefb2e3dd767f8476552b2e1746fc1f5ef2f4dec83c11df52583a")
  assert package["package_tree_sha256"] == (
    "31ad4f8d39bbabf72657b234f1a27d8b02ef37c00e3b30c58820fa15f0c9441e")
  assert package["payload_manifest"]["sha256"] == (
    "b273790f20e63bb543baf22f9d6cf1cc03b7d112b21bbb95db6380c72cb8b1ac")
  assert package["results"]["sha256"] == (
    "63b96fcf0f0210a6eeb356ce1daa5a2c10280529df3571c5cf537a949c3774c1")
  assert result["post_activation_validation"]["production_output"]["tree_sha256"] == (
    "e6af584f897f615d7fbc16d8e322468da4ac4909db710f2adcb550e72875b5b3")
  assert result["post_activation_validation"]["execution"]["exit_code"] == 0


def test_booking_179_outcomes_preserve_prior_policy_and_execution_distinction() -> None:
  result = _json(ACTIVATION_RESULTS)
  validation = result["post_activation_validation"]
  cohort = validation["cohort_result"]
  outcomes = validation["all_case_outcomes"]

  assert len(outcomes) == len(set(outcomes)) == 179
  assert cohort["status_counts"] == {
    "PASS": 177,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 2,
    "NOT_APPLICABLE": 0,
  }
  assert cohort["executed_case_count"] == 178
  assert cohort["preclassified_case_count"] == 1
  assert cohort["insufficient_evidence_cases"] == ["fp-sem-029", "fp-sem-063"]
  assert validation["preclassified_result"]["case_id"] == "fp-sem-029"
  assert validation["preclassified_result"]["executed_by_validator"] is False
  assert validation["preclassified_result"]["reported_by_cli"] is True
  assert all(outcomes[case_id] == "PASS" for case_id in EXPECTED_CASES)

  previous = _json(PACKAGE / HISTORICAL_RESULTS["146"][0])
  previous_outcomes = previous["post_activation_validation"]["all_case_outcomes"]
  assert len(previous_outcomes) == 146
  assert {case_id: outcomes[case_id] for case_id in previous_outcomes} == (
    previous_outcomes)


def test_booking_graph_reports_and_graph_v2_selection_are_bound() -> None:
  result = _json(ACTIVATION_RESULTS)
  graph = result["booking_graph_validation"]
  expected_reports = {
    "bs-sem-123": "ff54ac78f9013794b9babb4ff86501c4c2506c568eef32961a3f051684c4d948",
    "bs-sem-125": "c0fb9f55098eafeeb009a7bf03f02d36bf999685af83ad8f45df92fb242d45cc",
  }

  assert graph["status"] == "PASS"
  assert graph["required_not_applicable_count"] == 0
  for case_id, report_sha256 in expected_reports.items():
    assert graph["cases"][case_id]["overall_status"] == "PASS"
    assert graph["cases"][case_id]["transition_status"] == "PASS"
    assert graph["cases"][case_id]["destination_isolation_status"] == "PASS"
    assert graph["cases"][case_id]["report_sha256"] == report_sha256
    assert result["activated_cases"][case_id]["report_sha256"] == report_sha256

  assert graph["bs_sem_125_selected_manifest"] == (
    "booking-bs-sem-125-graph-v2-reviewed-manifest.json")
  assert graph["bs_sem_125_historical_v1_selected"] is False
  assert graph["bs_sem_125_approved_contract_sha256"] == (
    "c944a152a38ed5658a6caf8f2656aba9e4d1784aaaf176be9c9335088b0bf5f6")


def test_booking_result_preserves_historical_records_and_status_inventory() -> None:
  result = _json(ACTIVATION_RESULTS)
  status = _json(PACKAGE / "implemented-current-policy-status.json")

  for count, (filename, sha256) in HISTORICAL_RESULTS.items():
    assert _sha(PACKAGE / filename) == sha256
    binding = result["prior_result_bindings"]
    assert binding[f"historical_{count}_case_record"] == filename
    assert binding[f"historical_{count}_case_record_sha256"] == sha256
    assert binding[f"historical_{count}_case_record_unchanged"] is True

  booking = status["booking_33_activation"]
  assert booking["activation_results"] == ACTIVATION_RESULTS.name
  assert booking["case_ids"] == EXPECTED_CASES
  assert booking["executed_case_count"] == 178
  assert booking["preclassified_case_ids"] == ["fp-sem-029"]
  assert booking["actual_case_statuses"] == {
    case_id: "PASS" for case_id in EXPECTED_CASES
  }
  assert set(result["formal_approvals"]) == set(EXPECTED_CASES)
