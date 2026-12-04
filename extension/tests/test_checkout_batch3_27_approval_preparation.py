from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.materialize_observed_evidence import materialize_observed_evidence


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
INDEX = PACKAGE / "review-evidence/checkout-batch3-27-approval-preparation/checkpoint-index.json"
README = INDEX.with_name("README.md")
ARTIFACT_README = PACKAGE / "README.md"
ACTIVATION_RESULTS = (
  PACKAGE / "checkout-batch3-27-artifact-policy-activation-results.json")
HISTORICAL_206_RESULTS = (
  PACKAGE / "checkout-batch2-27-artifact-policy-activation-results.json")
ACTIVATION_RESULTS_SHA256 = (
  "e84cf539baf740ff45f8bca5db4e8a55b0717a6e30998539b2f13d4582d93ed1")
HISTORICAL_206_RESULTS_SHA256 = (
  "23d096da6d369331977245f7bc58af26285033c71e3e5b17ccccc3768692a38c")
CURRENT_PLAN_SHA256 = (
  "a55620e950462883cb6d3bfed9ef21eb18d5f136ee78d99e5a78c6ef17d9da19")
CURRENT_STATUS_SHA256 = (
  "5e7b48bde54dfd56d5a1aabd91dd7d63eaded1b209ff7e8fa51907db4af2808c")
LIVE_PLAN_SHA256 = (
  "db3d8476d80fd9f93418b527b1b4d754aa0adbfbb5e3a0515bdeaaace93b83d7")
LIVE_STATUS_SHA256 = (
  "b30f57aef0771831b24f1408bd88cea4139fb4d19e952cae81a70b67329e7b60")
POST_ACTIVATION_RESULTS_SHA256 = (
  "292751842ab31c133fe3919c3469bd90e658ed218a8a175acc307448c9ccb770")
HISTORICAL_README_LINES = (
  "- Execution: 232 executed cases plus the authorized `fp-sem-029` "
  "preclassification.",
  "- Added outcomes: All 27 newly selected Checkout Batch 3 cases passed.",
  f"- Results SHA-256: `{POST_ACTIVATION_RESULTS_SHA256}`.",
)
APPROVAL_COMPLETED_ON = "2026-12-01"
REVIEW_CHECKPOINT_COMMIT = "b22dc6acfa6e9a7f192537199a5b611631ae29e0"
REVIEW_CHECKPOINT_TREE = "951e09674670f935dfcc1bec3d154cfd2e0de302"
REVIEW_CHECKPOINT_INDEX_SHA256 = (
  "d3d044194472da1cd0d6d1c6f1f71aebd1376754fd5f7f5fa791f1eee623fb9f")
HISTORICAL_README_SHA256 = (
  "6012dd08b9b4c9cb2f8555b38164521f325b0891a06554be6bab1457b645bf66")
TRACKS = {
  "A": ["co-sem-064", "co-sem-065", "co-sem-074", "co-sem-075",
        "co-sem-093", "co-sem-110", "co-sem-120", "co-sem-121",
        "co-sem-122", "co-sem-123", "co-sem-124", "co-sem-125",
        "co-sem-126", "co-sem-131"],
  "B": ["co-sem-128", "co-sem-132"],
  "C": ["co-sem-076", "co-sem-077", "co-sem-078", "co-sem-079",
        "co-sem-080", "co-sem-081", "co-sem-086", "co-sem-111",
        "co-sem-134", "co-sem-135", "co-sem-136"],
}
ERROR_CASES = {"co-sem-076", "co-sem-077", "co-sem-078", "co-sem-079",
               "co-sem-080", "co-sem-081", "co-sem-134", "co-sem-135",
               "co-sem-136"}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _assert_batch3_readme_history(content: str) -> None:
  lines = set(content.splitlines())
  for expected in HISTORICAL_README_LINES:
    assert expected in lines


def _index() -> dict:
  return _json(INDEX)


def test_exact_membership_assessment_and_boundaries() -> None:
  index = _index()
  cases = TRACKS["A"] + TRACKS["B"] + TRACKS["C"]
  assert index["case_ids"] == cases
  assert len(cases) == len(set(cases)) == index["case_count"] == 27
  assert index["tracks"] == TRACKS
  assert index["assessment_counts"] == {
    "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS": 27,
    "NEEDS_ADDITIONAL_EVIDENCE": 0,
    "REJECT": 0,
    "BLOCKED": 0,
  }
  assert index["approval_counts"] == {
    "authoritative_pass": 0, "pending_formal_decision": 27}
  assert index["boundaries"] == {
    "authoritative_approval_created": False,
    "active_policy_changed": False,
    "evidence_duplicated": False,
    "llm_judgment_performed": False,
    "human_expert_confirmation_claimed": False,
  }


def test_source_checkpoint_identities_are_exact() -> None:
  index = _index()
  for source in index["source_checkpoints"].values():
    assert _sha(ROOT / source["index_path"]) == source["index_sha256"]
  targeted = index["track_c_targeted_validation"]
  assert _sha(ROOT / targeted["path"]) == targeted["sha256"]
  assert index["readme_sha256"] == HISTORICAL_README_SHA256


@pytest.mark.parametrize("case_id", _index()["case_ids"])
def test_approval_layer_is_digest_bound_pending_and_inactive(case_id: str) -> None:
  item = _index()["cases"][case_id]
  pending = ROOT / item["contract"]["pending_path"]
  reviewed = ROOT / item["contract"]["reviewed_path"]
  assert pending.read_bytes() == reviewed.read_bytes()
  assert _sha(pending) == _sha(reviewed) == item["contract"]["sha256"]
  for key in ("proposal", "cohort", "manifest", "mapping"):
    assert _sha(ROOT / item[key]["path"]) == item[key]["sha256"]
  proposal = _json(ROOT / item["proposal"]["path"])
  cohort = _json(ROOT / item["cohort"]["path"])
  manifest = _json(ROOT / item["manifest"]["path"])
  mapping = _json(ROOT / item["mapping"]["path"])
  assert proposal["record_status"] == "pending-formal-decision"
  assert proposal["formal_contract_review"]["decision"] is None
  assert not proposal["affirmative_formal_review_decision_recorded"]
  assert not proposal["active_policy_acceptance_performed"]
  assert not proposal["formal_semantic_assessment"]["authoritative_approval_created"]
  assert proposal["formal_semantic_assessment"]["provenance"] == {
    "kind": "prior-codex-read-only-report-in-task-context",
    "standalone_committed_artifact": None,
    "standalone_digest": None,
  }
  assert cohort["case_ids"] == [case_id]
  assert manifest["cases"][0]["case_id"] == case_id
  assert mapping["status"] == "inactive"
  assert mapping["accepted_current_policy_membership"] == 206
  assert item["formal_assessment_decision"] == (
    "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS")


@pytest.mark.parametrize("case_id", _index()["case_ids"])
def test_materialization_and_contract_validation(case_id: str, tmp_path: Path) -> None:
  item = _index()["cases"][case_id]
  root = tmp_path / case_id
  root.mkdir()
  report = materialize_observed_evidence(ROOT / item["mapping"]["path"], root)
  assert report["status"] == "PASS"
  assert len(report["runs"]) == 2
  manifest = _json(ROOT / item["manifest"]["path"])["cases"][0]
  result = validate_case(
    root / manifest["clean_run"],
    root / manifest["seeded_run"],
    contract_from_dict(_json(ROOT / item["contract"]["reviewed_path"])),
  )
  assert result["overall_status"] == Status.PASS.value, result
  assert result["unexpected_differences"] == []
  assert result["missing_evidence"] == []


@pytest.mark.parametrize("case_id", sorted(ERROR_CASES))
def test_error_cases_preserve_grouped_evidence_and_association(case_id: str) -> None:
  item = _index()["cases"][case_id]
  requirements = item["specialized_requirements"]
  assert len(requirements["mandatory_evidence_projections"]) == 2
  assert requirements["evidence_group_validation"] == "PASS"
  assert requirements["one_logical_candidate_after_grouping"] is True
  assert requirements["error_message_target"].startswith("id:")
  assert requirements["aria_describedby"] in requirements["error_message_target"]
  proposal = _json(ROOT / item["proposal"]["path"])
  results = proposal["evidence_results"]
  assert results["candidate_cardinality"] == 1
  assert results["raw_evidence_projection_cardinality"] == 2


def test_coordinated_cases_preserve_all_required_elements() -> None:
  index = _index()
  case_086 = index["cases"]["co-sem-086"]
  assert case_086["candidate_ids"] == [
    "cand_13c3c2136b52", "cand_fd2ab532e459"]
  assert case_086["candidate_id"] is None
  assert len(case_086["specialized_requirements"][
    "coordinated_requirements"]["required_mutation_targets"]) == 2
  for case_id in ("co-sem-128", "co-sem-132"):
    requirements = index["cases"][case_id]["specialized_requirements"]
    assert requirements["coordinated_requirements"]["all_required"] is True
    assert requirements["required_peer"]
    assert requirements["missing_peer_probe"] == "REJECTED"
    assert requirements["wrong_peer_probe"] == "REJECTED"


@pytest.mark.parametrize("case_id", ["co-sem-134", "co-sem-135", "co-sem-136"])
def test_stale_errors_preserve_empty_to_malformed_history(case_id: str) -> None:
  requirements = _index()["cases"][case_id]["specialized_requirements"]
  actions = [entry["action"] for entry in requirements["clean_interaction_history"]]
  assert requirements["empty_to_malformed_context_preserved"] is True
  assert any("empty" in action for action in actions)
  assert any("malformed" in action for action in actions)


@pytest.mark.parametrize("case_id", _index()["case_ids"])
def test_authoritative_reviews_bind_identity_evidence_and_limitations(
  case_id: str,
) -> None:
  index = _index()
  item = index["cases"][case_id]
  proposal = _json(ROOT / item["proposal"]["path"])
  review = _json(PACKAGE / f"checkout-{case_id}-review.json")
  findings = " ".join(review["findings"])
  source_checkpoint = index["source_checkpoints"][f"track_{item['track'].lower()}"]

  assert review["schema_version"] == "artifact-contract-review-v1"
  assert review["cohort"] == f"checkout-{case_id}-reviewed"
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert review["review_completed_on"] == APPROVAL_COMPLETED_ON
  assert review["reviewed_contracts"] == [{
    "case_id": case_id,
    "sha256": item["contract"]["sha256"],
  }]
  assert review["semantic_justification"] == item["semantic_justification"]
  assert item["semantic_justification"] in findings
  assert all(target in findings for target in proposal["scenario"]["mutation_targets"])
  assert "no clean-first provenance is claimed" in findings
  assert "NOT_CONFIGURED" in findings
  assert "not LLM confirmation" in findings
  assert "does not independently establish LLM detection correctness" in findings
  assert "remains inactive" in findings
  assert review["formal_assessment_provenance"] == (
    proposal["formal_semantic_assessment"]["provenance"])

  source = review["source_binding"]
  frozen = proposal["frozen_application_source"]
  assert source["application_tree"] == frozen["git_tree"]
  assert source["application_sha256"] == frozen["sha256"]
  assert source["lockfile_sha256"] == frozen["lockfile_sha256"]
  assert source["candidate_id"] == item["candidate_id"]
  assert source["candidate_ids"] == item["candidate_ids"]
  assert source["candidate_identity_scope"] == item["candidate_identity_scope"]
  assert source["review_checkpoint_commit"] == REVIEW_CHECKPOINT_COMMIT
  assert source["review_checkpoint_tree"] == REVIEW_CHECKPOINT_TREE
  assert source["review_checkpoint_index_sha256"] == (
    REVIEW_CHECKPOINT_INDEX_SHA256)
  assert source["source_checkpoint_commit"] == source_checkpoint["commit"]
  assert source["source_checkpoint_tree"] == source_checkpoint["tree"]
  assert source["source_checkpoint_index_path"] == source_checkpoint["index_path"]
  assert source["source_checkpoint_index_sha256"] == (
    source_checkpoint["index_sha256"])

  evidence = review["evidence_binding"]
  assert evidence["proposal_path"] == item["proposal"]["path"]
  assert evidence["proposal_sha256"] == item["proposal"]["sha256"]
  assert evidence["mapping_path"] == item["mapping"]["path"]
  assert evidence["mapping_sha256"] == item["mapping"]["sha256"]
  assert evidence["clean_retained_tree_sha256"] == (
    item["evidence"]["clean_tree_sha256"])
  assert evidence["seeded_retained_tree_sha256"] == (
    item["evidence"]["seeded_tree_sha256"])
  assert evidence["clean_recovery"] == item["evidence"]["clean_recovery"]
  assert evidence["seeded_recovery"] == item["evidence"]["seeded_recovery"]
  assert evidence["clean_state"] == item["state"]["clean"]
  assert evidence["seeded_state"] == item["state"]["seeded"]
  assert evidence["route"] == item["state"]["route"]
  assert evidence["canonical_state"] == item["state"]["canonical_state"]
  assert evidence["package_level_control_status"] == "NOT_CONFIGURED"
  assert evidence["configured_controls"] == []
  assert evidence["contract_validation"] == "PASS"
  assert evidence["mutation_isolation"] == "PASS"
  assert evidence["target_state_binding"] == "PASS"
  assert evidence["dom_isolation"] == "PASS"
  assert evidence["ax_isolation"] == "PASS"
  assert evidence["seeded_artifact_consulted"] is True
  assert evidence["clean_first_provenance_claimed"] is False
  assert evidence["llm_judgment_performed"] is False
  for key, value in item["specialized_requirements"].items():
    assert evidence[key] == value
  assert review["approval_boundary"] == {
    "active_policy_selected": False,
    "activation_authorized": False,
    "accepted_current_policy_membership": 206,
  }
  assert "reviewer_identity" not in review
  assert "signature" not in review


def test_exact_checkout_approval_inventory_includes_batch3() -> None:
  batch1 = _json(
    PACKAGE / "review-evidence/checkout-batch1-29-formal-review/checkpoint-index.json")
  batch2 = _json(
    PACKAGE / "review-evidence/checkout-batch2-27-approval-preparation/checkpoint-index.json")
  batch4_group1 = _json(
    PACKAGE / "review-evidence/checkout-batch4-group1-approval-preparation/checkpoint-index.json")
  batch4_group2 = _json(
    PACKAGE / "review-evidence/checkout-batch4-group2-approval-preparation/checkpoint-index.json")
  batch4_group3 = _json(
    PACKAGE / "review-evidence/checkout-batch4-group3-approval-preparation/checkpoint-index.json")
  prospective = _json(PACKAGE / (
    "review-evidence/checkout-batch4-five-authoritative-approval/"
    "checkpoint-index.json"))
  expected = {
    f"checkout-{case_id}-review.json"
    for case_id in (batch1["case_ids"] + batch2["case_ids"] +
                    _index()["case_ids"] + batch4_group1["case_ids"] +
                    batch4_group2["case_ids"] + batch4_group3["case_ids"])
  }
  current_prospective = {"co-sem-097", "co-sem-112", "co-sem-129", "co-sem-139"}
  actual = {path.name for path in PACKAGE.glob("checkout-co-sem-*-review.json")
            if path.stem.removeprefix("checkout-").removesuffix("-review")
            not in current_prospective}
  prospective_files = {
    f"checkout-{case_id}-review.json" for case_id in prospective["case_ids"]}
  assert actual == expected | prospective_files
  assert len(expected) == 98
  assert len(actual) == 103


def test_batch3_approvals_are_selected_without_rewriting_preparation_history() -> None:
  index = _index()
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  assert status["implemented_case_count"] == 286
  assert status["status_counts"] == {
    "PASS": 284, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0}
  for case_id in index["case_ids"]:
    assert f"checkout-{case_id}-reviewed-proposal-manifest.json" in (
      plan["active_manifests"])
    assert (PACKAGE / f"checkout-{case_id}-review.json").is_file()
  prospective = _json(PACKAGE / (
    "review-evidence/checkout-batch4-five-authoritative-approval/"
    "checkpoint-index.json"))
  current_prospective = {"co-sem-097", "co-sem-112", "co-sem-129", "co-sem-139"}
  reviews = [path for path in PACKAGE.glob("checkout-co-sem-*-review.json")
             if path.stem.removeprefix("checkout-").removesuffix("-review")
             not in current_prospective]
  historical = [path for path in reviews if path.stem.removeprefix(
    "checkout-").removesuffix("-review") not in prospective["case_ids"]]
  assert len(historical) == 98
  assert len(reviews) == 103
  content = README.read_text(encoding="utf-8")
  assert "authoritative `PASS` review record" in content
  assert "proposals remain `pending-formal-decision`" in content
  assert "No Batch 3 manifest is selected by the current 206-case policy" in content
  assert "no clean-first provenance is claimed" in content
  assert "not LLM confirmation" in content
  assert "neither establishes LLM detection correctness nor activates a case" in content
  assert {byte for byte in README.read_bytes()
          if byte < 32 and byte not in {9, 10, 13}} == set()


def test_post_activation_record_binds_completed_233_case_run() -> None:
  record = _json(ACTIVATION_RESULTS)
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  validation = record["post_activation_validation"]
  cohort = validation["cohort_result"]

  assert _sha(ACTIVATION_RESULTS) == ACTIVATION_RESULTS_SHA256
  assert _sha(PACKAGE / "current-policy-validation-plan.json") == (
    LIVE_PLAN_SHA256)
  assert _sha(PACKAGE / "implemented-current-policy-status.json") == (
    LIVE_STATUS_SHA256)
  assert record["schema_version"] == "artifact-policy-case-activation-results-v1"
  assert record["review_status"] == "implementation-pending-independent-review"
  assert record["activation"] == {
    "status": "active-and-post-activation-validated",
    "commit": "a6d9fae74c604074e5f456bcbadcb67090bb376f",
    "tree": "850c276813109cb3940963196ab56ee252cbc573",
    "parent_commit": "6bbe97ab48fadf144d70fa3662f0a5ec74b3fdb7",
    "patch_sha256": (
      "5cef083c0da487fa43d9cf07c2aadff47effd3126f2cf39967a303d721baada0"),
    "accepted_current_policy_membership": 233,
    "validated_branch": "feature/checkout-batch3-late",
    "local_main_at_validation": "1233e77d55d3d0e9d8f5624feb8e4b4da2d4cd72",
  }
  assert record["active_policy_binding"]["current_policy_plan"] == {
    "path": "extension/artifact_validation/current-policy-validation-plan.json",
    "sha256": CURRENT_PLAN_SHA256,
  }
  assert record["active_policy_binding"]["active_manifests"] == (
    plan["active_manifests"][:121])
  assert record["active_policy_binding"]["active_manifest_count"] == 121
  assert record["active_policy_binding"]["active_checkout_case_count"] == 54
  assert record["active_policy_binding"]["active_reference_id_count"] == 46
  assert record["active_policy_binding"]["graph_requirement_case_count"] == 30
  assert cohort == {
    "case_count": 233,
    "unique_case_count": 233,
    "report_count": 233,
    "executed_case_count": 232,
    "preclassified_case_count": 1,
    "status_counts": {
      "PASS": 231, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2,
      "NOT_APPLICABLE": 0,
    },
    "insufficient_evidence_cases": ["fp-sem-029", "fp-sem-063"],
    "missing_reports": [],
    "unexpected_reports": [],
    "duplicate_case_ids": [],
    "prospective_membership_identical": True,
    "prospective_status_map_identical": True,
    "prior_206_statuses_unchanged": True,
    "accepted_current_policy_membership": 233,
  }
  assert validation["production_output"]["results_sha256"] == (
    POST_ACTIVATION_RESULTS_SHA256)
  assert validation["execution"]["exit_code"] == 0
  assert status["status_count_basis"] == (
    "post-activation-checkout-33-286-case-validation")


def test_post_activation_record_preserves_all_outcomes_and_preclassification() -> None:
  record = _json(ACTIVATION_RESULTS)
  historical = _json(HISTORICAL_206_RESULTS)
  validation = record["post_activation_validation"]
  outcomes = validation["all_case_outcomes"]
  historical_outcomes = historical["post_activation_validation"][
    "all_case_outcomes"]

  assert len(outcomes) == len(set(outcomes)) == 233
  assert list(outcomes.values()).count("PASS") == 231
  assert list(outcomes.values()).count("FAIL") == 0
  assert list(outcomes.values()).count("INSUFFICIENT_EVIDENCE") == 2
  assert {case_id for case_id, outcome in outcomes.items()
          if outcome == "INSUFFICIENT_EVIDENCE"} == {
            "fp-sem-029", "fp-sem-063"}
  assert all(outcomes[case_id] == "PASS" for case_id in _index()["case_ids"])
  assert {case_id: outcomes[case_id] for case_id in historical_outcomes} == (
    historical_outcomes)
  assert _sha(HISTORICAL_206_RESULTS) == HISTORICAL_206_RESULTS_SHA256
  assert validation["preclassified_result"]["case_id"] == "fp-sem-029"
  assert validation["preclassified_result"]["executed_by_validator"] is False
  assert validation["preclassified_result"]["reported_by_cli"] is True
  assert record["prior_result_bindings"][
    "historical_206_case_record_sha256"] == HISTORICAL_206_RESULTS_SHA256
  assert record["prior_result_bindings"][
    "prospective_results_sha256"] == (
      "71c8435c9cc78e3ecd2d0ee5658646a0eee945a416063ad60de5b6d4c73676a6")


@pytest.mark.parametrize("case_id", _index()["case_ids"])
def test_post_activation_record_binds_each_batch3_approval(case_id: str) -> None:
  index_item = _index()["cases"][case_id]
  record = _json(ACTIVATION_RESULTS)
  approval = record["formal_approvals"][case_id]
  result = record["activated_cases"][case_id]

  approval_path = PACKAGE / f"checkout-{case_id}-review.json"
  approval_source = _json(approval_path)
  assert _sha(approval_path) == approval["sha256"]
  assert approval["verdict"] == "PASS"
  assert approval["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert approval["reviewed_contract"]["sha256"] == (
    index_item["contract"]["sha256"])
  assert approval["formal_review_proposal"] == index_item["proposal"]
  assert approval["observed_run_mapping"] == index_item["mapping"]
  assert approval["candidate_id"] == index_item["candidate_id"]
  assert approval["candidate_ids"] == index_item["candidate_ids"]
  assert approval_source["source_binding"]["candidate_ids"] == (
    approval["candidate_ids"])
  assert approval["retained_evidence"] == {
    "clean_tree_sha256": index_item["evidence"]["clean_tree_sha256"],
    "seeded_tree_sha256": index_item["evidence"]["seeded_tree_sha256"],
  }
  assert approval["provenance"] == {
    "seeded_artifact_consulted": True,
    "clean_first_provenance_claimed": False,
    "llm_judgment_performed": False,
  }
  assert result["status"] == "PASS"
  assert len(result["report_sha256"]) == 64


def test_post_activation_package_comparison_and_boundaries_are_truthful() -> None:
  record = _json(ACTIVATION_RESULTS)
  package = record["post_activation_validation"]["package"]
  correction = record["package_verification"][
    "resolved_integrity_manifest_correction"]
  content = ARTIFACT_README.read_text(encoding="utf-8")

  assert package == {
    "path": (
      "D:\\Thesis\\checkpoint-reviews\\"
      "accessgraph-checkout-batch3-27-233-post-activation-a6d9fae-v1"),
    "manifest_sha256": (
      "e22769efd2d05337d48985bc91c329b112359fed7d3282c73401d1ed2b0b1b37"),
    "package_tree_sha256": (
      "fec7d12375695f0485be8952cafe412c1bd2f30e399522a9aa0fdcd57e9e1511"),
    "payload_manifest_sha256": (
      "cab4d40da633485f002be2b47b974d83baecabac1553d0cc3d1f0e63a928211e"),
    "payload_file_count": 1036,
  }
  assert correction["initial_status"] == "FAIL"
  assert correction["case_level_results_modified"] is False
  assert correction["final_status"] == "PASS"
  assert record["comparisons"]["prospective"]["changed_verdicts"] == []
  assert record["comparisons"]["prospective"][
    "evidence_binding_difference_count"] == 0
  assert record["comparisons"]["historical_206"][
    "all_individual_outcomes_preserved"] is True
  assert record["boundaries"]["modifies_active_policy"] is False
  assert record["boundaries"]["claims_independent_review_of_this_record"] is False
  _assert_batch3_readme_history(content)
  assert "The CLI executed 285 cases and emitted 286 reports" in content
  assert "All 33 newly activated Checkout cases passed" in " ".join(content.split())
  assert "The historical 253-case post-activation run is retained" in content
  assert {byte for byte in ARTIFACT_README.read_bytes()
          if byte < 32 and byte not in {9, 10, 13}} == set()


@pytest.mark.parametrize(("original", "replacement"), (
  ("232 executed cases", "231 executed cases"),
  ("All 27 newly selected", "All 26 newly selected"),
  (POST_ACTIVATION_RESULTS_SHA256, "0" * 64),
))
def test_historical_readme_binding_rejects_changed_values(
  original: str, replacement: str,
) -> None:
  content = ARTIFACT_README.read_text(encoding="utf-8")
  altered = content.replace(original, replacement, 1)
  assert altered != content
  with pytest.raises(AssertionError):
    _assert_batch3_readme_history(altered)
