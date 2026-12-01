from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path, PurePosixPath

import pytest

from extension.tools import current_policy_validation
from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.materialize_observed_evidence import (
  ObservedEvidenceError,
  materialize_observed_evidence,
)
from extension.tools.scaled_batch import _verify_graph_evidence
from extension.tools.transformed_references import tree_sha256


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
INDEX_PATH = (
  PACKAGE / "review-evidence" / "task-manager-17-formal-review"
  / "checkpoint-index.json"
)
README_PATH = INDEX_PATH.with_name("README.md")
EXPECTED_CASES = [
  "tm-sem-004", "tm-sem-005", "tm-sem-006", "tm-sem-010", "tm-sem-014",
  "tm-sem-015", "tm-sem-101", "tm-sem-102", "tm-sem-103", "tm-sem-104",
  "tm-sem-107", "tm-sem-109", "tm-sem-110", "tm-sem-111", "tm-sem-112",
  "tm-sem-113", "tm-sem-114",
]
PACKAGE_IDENTITIES = {
  "package_manifest_sha256": (
    "ac10c2be35dc67aa5cd0bae939ac54a5d1f8d644fb0508ff1437746d63c47b4e"),
  "package_tree_sha256": (
    "fb2dbaa4521e66392c53a3f57bd78bc45ee098e579fbf0079e341d8d394aa787"),
  "batch_summary_sha256": (
    "de1b0ed8f9cae4779e1ca57df00b298abe0e369173b6f3052973caf9efad31b8"),
  "batch_spec_sha256": (
    "0edbb29ced60e88a30f700f33c4d142a733afe969ab12f5e3a979a069dfd8460"),
}
ACTIVE_IDENTITIES = {
  "current-policy-validation-plan.json": (
    "0d7784a602990f6983e37e4f43aa108348eac3d811e9f1e0143eac00ae6b3228"),
  "implemented-current-policy-status.json": (
    "1a88d7d9e17349b019b4321421f447e729075b6aaac4981c56ba021d8e34dfe2"),
  "graph-validation-requirements.json": (
    "5b463965f4ae81ce2a152ee682839e83b312fc9e80336b0e56f2342a7ef259a1"),
}
CURRENT_GRAPH_REQUIREMENTS_SHA = (
  "8120743a95a9910ac22d4def974e3c7fd1df538d2c775dfeb29deadb5b12584e")
TASK_MANAGER_ACTIVATION_PLAN_SHA = (
  "0f1b7f12403c88a2ed754b0e2fdf0c559f011fc78ca25011ca9c2054e6f48b6f")
HISTORICAL_README_SHA256 = (
  "063202b89b5cf3bb14dfcea4d12cc90a9331c9f823c90bbcec264ac19a590480")
FROZEN_APPLICATION_TREE = "6b23cad87d5cf34e307fe07ec359cae17709f91c"
FROZEN_APPLICATION_SHA256 = (
  "db31e0572141c092ade1d403499bf0d9c6c82f7e92744f0f65740618b455c439")
CAPTURE_BASELINE_COMMIT = "b9e3e20786581d15d3db73007fcd5b10770084cc"
CAPTURE_BASELINE_TREE = "b54be9232d32c2311cff4873e7f8ac6a93171ee7"
ACTIVATION_COMMIT = "25ab6458bc81f54b69a9009302d172a60016062d"
ACTIVATION_TREE = "36ab4a622409bc4197ffc590fe0de5341952872f"
ACTIVATION_RESULTS = PACKAGE / "task-manager-17-artifact-policy-activation-results.json"
ACTIVATION_RESULTS_SHA = (
  "4ccf16f6ee2c17bf9df6cd32292d3e53624cf111f2c992962b607fda712ecaa6")
PREPARATION_COMMIT = "e61e03c7d4fe17f9f434ecad3e42b148ffaa50b1"
PREPARATION_TREE = "91945cf6137a43ab3909baec6c5f315dcecebeff"
INACTIVE_CHECKPOINT_COMMIT = "ca492d960ecdf38025edaf1c6cccb2023566f67b"
INACTIVE_CHECKPOINT_TREE = "b38154567c3bd089482024be492a50f9df12b495"
COMMON_APPROVAL_FINDINGS = (
  "no clean-first acquisition provenance is claimed",
  "Historical absolute acquisition paths",
  "mixed-EOL source-pin portability",
  "eight advisories: 2 low, 1 moderate, and 5 high",
  "external digest-bound package",
  "not LLM-confirmed semantic judgment",
  "separate from active-policy selection",
)
CASE_APPROVAL_FINDINGS = {
  "tm-sem-004": (
    "Completed tasks while the visible page remains All tasks",
    "Byte-identical clean and seeded screenshots and accessibility snapshots",
  ),
  "tm-sem-005": (
    "No active tasks instead of No completed tasks",
    "completed-empty destination heading",
  ),
  "tm-sem-006": (
    "stale deletion title instead of Completed tasks",
    "Byte-identical clean and seeded screenshots and accessibility snapshots",
  ),
  "tm-sem-010": (
    "No active tasks illustration",
    "deletion workflow is established by focused browser checks",
    "One positive serialized-identity-removal control",
  ),
  "tm-sem-014": (
    "Task filters navigation landmark is incorrectly named Completed tasks",
    "landmark's accessible purpose",
  ),
  "tm-sem-015": (
    "Save changes instead of Delete",
    "source state_0000, destination state_0001",
    "trigger delete-task-dialog-confirm",
    "destination /tasks/completed",
  ),
  "tm-sem-101": (
    "visible Save button has the conflicting accessible name Delete task",
    "visible-label and computed-name relationship",
  ),
  "tm-sem-102": (
    "Active filter link is incorrectly named Completed tasks",
    "href and actual destination remain the Active tasks view",
  ),
  "tm-sem-103": (
    "inserts a Shopping cart image alternative",
    "Three positive serialization-removal controls",
  ),
  "tm-sem-104": (
    "incorrectly headed Create task instead of Edit Review consent wording",
    "underlying edit workflow",
  ),
  "tm-sem-107": (
    "incorrectly declared lang=fr instead of lang=en",
    "bounded to the captured English interface",
  ),
  "tm-sem-109": (
    "removing its aria-labelledby relationship",
    "coordinated relationship and replacement-label mutation",
  ),
  "tm-sem-110": (
    "aria-current=page is incorrectly moved",
    "accessibility serializer omits aria-current",
    "DOM and neutral ARIA-state evidence",
  ),
  "tm-sem-111": (
    "read-only Task title field is incorrectly labeled New task title",
    "existing-task workflow",
  ),
  "tm-sem-112": (
    "Enter a valid email address instead of Enter a task title",
    "associated validation message",
  ),
  "tm-sem-113": (
    "incorrectly named Delete Prepare slide outline",
    "actual completion purpose",
  ),
  "tm-sem-114": (
    "incorrectly assigned role=search",
    "no search facility",
    "not by a production absence predicate",
  ),
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> tuple[int, int, str]:
  files = [path for path in root.rglob("*") if path.is_file()]
  return len(files), sum(path.stat().st_size for path in files), tree_sha256(root)


def _tree_bytes(root: Path) -> dict[str, bytes]:
  return {
    path.relative_to(root).as_posix(): path.read_bytes()
    for path in root.rglob("*") if path.is_file()
  }


def _index() -> dict:
  return _json(INDEX_PATH)


def test_shared_index_binds_verified_batch_and_complete_membership() -> None:
  index = _index()
  assert index["schema_version"] == "task-manager-17-inactive-checkpoint-index-v1"
  assert index["status"] == "implementation-pending-independent-review"
  assert index["case_ids"] == EXPECTED_CASES
  assert index["case_count"] == len(set(index["case_ids"])) == 17
  assert set(index["cases"]) == set(EXPECTED_CASES)
  assert index["external_package"]["file_count"] == 5269
  assert index["external_package"]["disposition_counts"] == {
    "BLOCKED": 0,
    "FAILED": 0,
    "INSUFFICIENT_EVIDENCE": 0,
    "READY_FOR_REVIEW": 17,
  }
  for key, value in PACKAGE_IDENTITIES.items():
    assert index["external_package"][key] == value
  assert index["control_totals"] == {
    "negative_rejected": 166,
    "positive_recovered": 5,
  }
  assert index["retained_evidence"] == {
    "file_count": 404,
    "size_bytes": 10836408,
  }
  assert index["readme_sha256"] == HISTORICAL_README_SHA256
  assert index["boundaries"] == {
    "formal_approvals_created": False,
    "active_policy_modified": False,
    "llm_judgment_performed": False,
    "source_or_validator_modified": False,
  }


@pytest.mark.parametrize("case_id", EXPECTED_CASES)
def test_contract_copy_and_inactive_review_metadata(case_id: str) -> None:
  item = _index()["cases"][case_id]
  pending = ROOT / item["contract"]["pending_path"]
  reviewed = ROOT / item["contract"]["reviewed_path"]
  proposal_path = ROOT / item["proposal"]["path"]
  cohort_path = ROOT / item["cohort"]["path"]
  manifest_path = ROOT / item["manifest"]["path"]
  mapping_path = ROOT / item["mapping"]["path"]

  assert pending.read_bytes() == reviewed.read_bytes()
  assert _sha(pending) == _sha(reviewed) == item["contract"]["sha256"]
  assert _json(reviewed)["draft_review"]["status"] == "review-pending"
  for path, key in (
    (proposal_path, "proposal"),
    (cohort_path, "cohort"),
    (manifest_path, "manifest"),
    (mapping_path, "mapping"),
  ):
    assert _sha(path) == item[key]["sha256"]

  proposal = _json(proposal_path)
  cohort = _json(cohort_path)
  manifest = _json(manifest_path)
  mapping = _json(mapping_path)
  assert proposal["case_id"] == case_id
  assert proposal["record_status"] == "pending-formal-decision"
  assert proposal["affirmative_formal_review_decision_recorded"] is False
  assert proposal["active_policy_acceptance_performed"] is False
  formal_review = proposal["formal_contract_review"]
  assert formal_review["status"] == "pending-separate-authorization-and-decision"
  assert formal_review["decision"] is None
  assert formal_review["decision_timestamp"] is None
  assert formal_review["reviewer_identity"] is None
  assert formal_review["signature"] is None
  assert "separate explicit authorization" in formal_review["required_next_action"]
  assert proposal["contract"]["sha256"] == item["contract"]["sha256"]
  assert proposal["technical_evidence_review"]["verdict"] == (
    "PASS_WITH_DOCUMENTED_LIMITATIONS")
  assert proposal["technical_evidence_review"][
    "does_not_constitute_formal_contract_approval"] is True
  assert proposal["evidence_results"]["clean_recovery"] == "0/1"
  assert proposal["evidence_results"]["seeded_recovery"] == "1/1"
  assert proposal["evidence_results"]["retained_candidate_id"] == (
    item["candidate_id"])
  assert proposal["evidence_results"]["negative_control_count"] == (
    item["negative_control_count"])
  assert proposal["evidence_results"]["positive_control_count"] == (
    item["positive_control_count"])
  assert proposal["evidence_results"]["graph_validation"] == item["graph_status"]
  assert proposal["evidence_results"]["llm_judgment_performed"] is False
  assert proposal["policy_boundary"] == {
    "accepted_unique_cases": 129,
    "recorded_validation": {
      "PASS": 127,
      "FAIL": 0,
      "INSUFFICIENT_EVIDENCE": 2,
    },
    "case_included": False,
    "active_manifest_change_authorized": False,
    "status_change_authorized": False,
  }
  assert cohort["case_ids"] == [case_id]
  assert [case["case_id"] for case in manifest["cases"]] == [case_id]
  assert mapping["status"] == "inactive"
  assert mapping["accepted_current_policy_membership"] == 129
  assert {(run["case_id"], run["role"]) for run in mapping["runs"]} == {
    (case_id, "clean"), (case_id, "seeded")}


@pytest.mark.parametrize("case_id", EXPECTED_CASES)
def test_retained_evidence_inventory_matches_digest_index(case_id: str) -> None:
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
    indexed = {entry["path"]: entry["sha256"] for entry in expected["files"]}
    assert observed == indexed
    assert (
      run["file_count"], run["size_bytes"], run["tree_sha256"]
    ) == (
      expected["file_count"], expected["size_bytes"], expected["tree_sha256"])
    assert run["original_complete_run"] == {
      "external_path": f"cases/{case_id}/evidence/{role}",
      **item["complete_external_runs"][role],
    }


@pytest.mark.parametrize("case_id", EXPECTED_CASES)
def test_materialization_is_exact_idempotent_and_contract_valid(
  case_id: str,
  tmp_path: Path,
) -> None:
  item = _index()["cases"][case_id]
  mapping_path = ROOT / item["mapping"]["path"]
  mapping = _json(mapping_path)
  artifact_root = tmp_path / case_id
  artifact_root.mkdir()
  first = materialize_observed_evidence(mapping_path, artifact_root)
  second = materialize_observed_evidence(mapping_path, artifact_root)
  assert {run["action"] for run in first["runs"]} == {"materialize"}
  assert {run["action"] for run in second["runs"]} == {"verified-existing"}
  for run in mapping["runs"]:
    assert _tree_bytes(artifact_root / run["runtime_path"]) == (
      _tree_bytes(ROOT / run["source_path"]))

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


def test_tm_sem_015_retains_and_revalidates_exact_graph_transition() -> None:
  case_id = "tm-sem-015"
  item = _index()["cases"][case_id]
  proposal = _json(ROOT / item["proposal"]["path"])
  mapping = _json(ROOT / item["mapping"]["path"])
  seeded = next(run for run in mapping["runs"] if run["role"] == "seeded")
  assert proposal["scenario"]["graph_context_needed"] == "required"
  result = _verify_graph_evidence(
    ROOT / seeded["source_path"],
    {"required": True, "transition": proposal["scenario"]["graph_transition"]},
  )
  assert result["status"] == "PASS"
  assert result["matching_transition_count"] == 1
  assert result["expected"] == proposal["scenario"]["graph_transition"]


def test_readme_distinguishes_completed_approval_from_pending_activation() -> None:
  content = README_PATH.read_text(encoding="utf-8")
  normalized = " ".join(content.split())
  assert "authoritative `PASS` review records" in normalized
  assert "Formal contract approval is complete" in normalized
  assert "policy activation is not" in normalized
  assert "active 129-case" in normalized
  assert "no clean-first acquisition claim is made" in normalized
  assert "not LLM-confirmed judgment" in normalized
  unexpected_controls = {
    byte for byte in README_PATH.read_bytes()
    if byte < 32 and byte not in {9, 10, 13}
  }
  assert unexpected_controls == set()


@pytest.mark.parametrize("case_id", EXPECTED_CASES)
def test_authoritative_reviews_bind_each_case_and_required_limitations(
  case_id: str,
) -> None:
  index = _index()
  item = index["cases"][case_id]
  proposal = _json(ROOT / item["proposal"]["path"])
  review_path = PACKAGE / f"task-manager-{case_id}-review.json"
  review = _json(review_path)
  findings = " ".join(review["findings"])

  assert review["schema_version"] == "artifact-contract-review-v1"
  assert review["cohort"] == f"task-manager-{case_id}-reviewed"
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert review["contract_count"] == 1
  assert review["contract_directory"] == (
    f"contracts/task-manager-{case_id}-reviewed")
  assert review["manifest"] == (
    f"task-manager-{case_id}-reviewed-proposal-manifest.json")
  assert review["expected_cohort"] == (
    f"cohorts/task-manager-{case_id}-reviewed-proposal.json")
  assert review["clean_first_provenance"] == item["proposal"]["path"].removeprefix(
    "extension/artifact_validation/")
  assert review["review_completed_on"] == "2026-11-29"
  assert review["completion_marker"] == (
    f"ACCESSGRAPH_EXTENSION_{case_id.replace('-', '_').upper()}_FORMAL_REVIEW_READY")
  assert review["reviewed_contracts"] == [{
    "case_id": case_id,
    "sha256": item["contract"]["sha256"],
  }]

  for fragment in (*COMMON_APPROVAL_FINDINGS, *CASE_APPROVAL_FINDINGS[case_id]):
    assert fragment in findings
  for identity in (
    item["proposal"]["sha256"],
    item["external_dossier_sha256"],
    proposal["evidence_package"]["case_retained_external_evidence_tree_sha256"],
    item["retained_runs"]["clean"]["tree_sha256"],
    item["retained_runs"]["seeded"]["tree_sha256"],
    item["complete_external_runs"]["clean"]["tree_sha256"],
    item["complete_external_runs"]["seeded"]["tree_sha256"],
    FROZEN_APPLICATION_TREE, FROZEN_APPLICATION_SHA256,
    CAPTURE_BASELINE_COMMIT, CAPTURE_BASELINE_TREE,
    PREPARATION_COMMIT, PREPARATION_TREE,
    INACTIVE_CHECKPOINT_COMMIT, INACTIVE_CHECKPOINT_TREE,
    *PACKAGE_IDENTITIES.values(),
  ):
    assert identity in findings
  assert set(re.findall(r"cand_[0-9a-f]{12}", findings)) == {
    item["candidate_id"]}

  for other_case in EXPECTED_CASES:
    if other_case == case_id:
      continue
    other = index["cases"][other_case]
    for identity in (
      other["contract"]["sha256"], other["proposal"]["sha256"],
      other["external_dossier_sha256"],
    ):
      assert identity not in findings


def test_exact_authoritative_review_inventory() -> None:
  expected = {
    f"task-manager-{case_id}-review.json" for case_id in EXPECTED_CASES}
  actual = {
    path.name for path in PACKAGE.glob("task-manager-tm-sem-*-review.json")}
  assert actual == expected


def test_materializer_rejects_unsafe_and_conflicting_destinations(
  tmp_path: Path,
) -> None:
  item = _index()["cases"]["tm-sem-004"]
  path = ROOT / item["mapping"]["path"]
  mapping = _json(path)
  unsafe = json.loads(json.dumps(mapping))
  unsafe["runs"][0]["runtime_path"] = "../escape"
  unsafe_path = tmp_path / "unsafe.json"
  unsafe_path.write_text(json.dumps(unsafe), encoding="utf-8")
  unsafe_root = tmp_path / "unsafe-root"
  unsafe_root.mkdir()
  with pytest.raises(ObservedEvidenceError, match="relative|traversal|confined"):
    materialize_observed_evidence(unsafe_path, unsafe_root)

  conflict_root = tmp_path / "conflict"
  conflict_root.mkdir()
  materialize_observed_evidence(path, conflict_root)
  seeded = next(run for run in mapping["runs"] if run["role"] == "seeded")
  dom = conflict_root / seeded["runtime_path"] / "states" / "state_0000" / "dom.html"
  dom.write_bytes(dom.read_bytes() + b"modified")
  with pytest.raises(ObservedEvidenceError, match="identity mismatch"):
    materialize_observed_evidence(path, conflict_root)


def test_destinations_are_unique_relative_and_non_overlapping() -> None:
  index = _index()
  paths = [
    PurePosixPath(run["runtime_path"])
    for case_id in EXPECTED_CASES
    for run in _json(ROOT / index["cases"][case_id]["mapping"]["path"])["runs"]
  ]
  assert len(paths) == len(set(paths)) == 34
  assert all(not path.is_absolute() and ".." not in path.parts for path in paths)
  for position, left in enumerate(paths):
    for right in paths[position + 1:]:
      assert left not in right.parents and right not in left.parents


def test_active_policy_selects_authoritatively_reviewed_task_manager_cases() -> None:
  for name, expected in ACTIVE_IDENTITIES.items():
    if name == "graph-validation-requirements.json":
      continue
    assert _sha(PACKAGE / name) == expected
  assert _sha(PACKAGE / "graph-validation-requirements.json") == (
    CURRENT_GRAPH_REQUIREMENTS_SHA)
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  accepted = [
    case["case_id"]
    for case in current_policy_validation.build_combined_manifest(plan)["cases"]
  ]
  assert len(accepted) == len(set(accepted)) == 206
  assert set(EXPECTED_CASES).issubset(accepted)
  selected = {
    f"task-manager-{case_id}-reviewed-proposal-manifest.json"
    for case_id in EXPECTED_CASES if case_id != "tm-sem-015"
  } | {"task-manager-tm-sem-015-graph-v2-reviewed-manifest.json"}
  assert selected.issubset(plan["active_manifests"])
  assert "task-manager-tm-sem-015-reviewed-proposal-manifest.json" not in (
    plan["active_manifests"])
  assert status["implemented_case_count"] == 206
  assert status["status_counts"] == {
    "PASS": 204,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 2,
    "UNCONTRACTED": 0,
  }
  assert status["status_count_basis"] == (
    "post-activation-checkout-batch2-27-206-case-validation")
  expected_reviews = {
    case_id: (
      "tm-sem-015-graph-v2-artifact-contract-review.json"
      if case_id == "tm-sem-015"
      else f"task-manager-{case_id}-review.json"
    )
    for case_id in EXPECTED_CASES
  }
  assert status["task_manager_17_activation"] == {
    "review_status": "active-validation-complete-with-documented-limitations",
    "case_ids": EXPECTED_CASES,
    "formal_reviews": expected_reviews,
    "activation_results": ACTIVATION_RESULTS.name,
    "activation_commit": ACTIVATION_COMMIT,
    "activation_tree": ACTIVATION_TREE,
    "post_activation_validation_status": "complete-with-documented-limitations",
    "executed_case_count": 145,
    "preclassified_case_ids": ["fp-sem-029"],
    "actual_case_statuses": {case_id: "PASS" for case_id in EXPECTED_CASES},
  }
  for case_id in EXPECTED_CASES:
    assert (PACKAGE / f"task-manager-{case_id}-review.json").is_file()
    mapping = _json(PACKAGE / f"{case_id}-observed-runs-v1.json")
    proposal = _json(
      PACKAGE / "review-evidence" / case_id / "review-inputs"
      / f"{case_id}-formal-review-proposal.json")
    assert mapping["status"] == "inactive"
    assert proposal["record_status"] == "pending-formal-decision"
    assert proposal["active_policy_acceptance_performed"] is False


def test_post_activation_result_binds_complete_committed_run() -> None:
  assert _sha(ACTIVATION_RESULTS) == ACTIVATION_RESULTS_SHA
  result = _json(ACTIVATION_RESULTS)
  assert result["schema_version"] == "artifact-policy-case-activation-results-v1"
  assert result["review_status"] == "implementation-pending-independent-review"
  assert result["case_ids"] == EXPECTED_CASES
  assert result["activation"] == {
    "status": "active-and-post-activation-validated",
    "commit": ACTIVATION_COMMIT,
    "tree": ACTIVATION_TREE,
    "parent_commit": "67373ca2c47d2fede53647923e4b95d66957d313",
    "patch_sha256": (
      "7b58e3908e14c8209d1646a0cda10d0c2ad660460b74970d5b941ed7b98181c2"),
    "accepted_current_policy_membership": 146,
    "validated_branch": "feature/scaled-batch-pilot",
    "local_main_at_validation": CAPTURE_BASELINE_COMMIT,
  }
  binding = result["active_policy_binding"]
  assert binding["current_policy_plan"]["sha256"] == (
    TASK_MANAGER_ACTIVATION_PLAN_SHA)
  assert binding["graph_validation_requirements"]["sha256"] == (
    ACTIVE_IDENTITIES["graph-validation-requirements.json"])
  assert binding["active_manifest_count"] == 34
  assert binding["unique_reference_id_count"] == 46
  assert binding["graph_requirement_case_count"] == 28
  assert binding["only_cases_added_to_prior_policy"] == EXPECTED_CASES
  assert binding["all_prior_case_configurations_unchanged"] is True

  validation = result["post_activation_validation"]
  package = validation["package"]
  assert package["package_manifest"]["sha256"] == (
    "b8d2f8d57042e12db72ba2bb4903947c51f9536b25a223e73dc3b471fda0387c")
  assert package["package_tree_sha256"] == (
    "084ba1c68e3aa3449e1840710e5baf546b6261fdc5499670c94afb375cb3dc15")
  assert package["payload_manifest"]["sha256"] == (
    "6043dfeaedd2ef96ab4c83b00226f2c9c12afe3f8cdcac72a9fdb4652d3dff2d")
  assert package["results"]["sha256"] == (
    "7f9887258bf9daf3751d649639f2aacbc83d9df5d15c64f3d725c83383fedb21")
  assert validation["execution"]["exit_code"] == 0
  assert validation["execution"]["repository_commit"] == ACTIVATION_COMMIT
  assert validation["execution"]["repository_tree"] == ACTIVATION_TREE
  assert validation["execution"]["classification"] == (
    "post-activation-validation-of-committed-feature-branch")

  cohort = validation["cohort_result"]
  assert cohort["case_count"] == cohort["unique_case_count"] == 146
  assert cohort["report_count"] == 146
  assert cohort["executed_case_count"] == 145
  assert cohort["preclassified_case_count"] == 1
  assert cohort["status_counts"] == {
    "PASS": 144,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 2,
    "NOT_APPLICABLE": 0,
  }
  assert cohort["insufficient_evidence_cases"] == ["fp-sem-029", "fp-sem-063"]
  assert cohort["prospective_status_map_identical"] is True
  assert cohort["prior_129_statuses_unchanged"] is True

  outcomes = validation["all_case_outcomes"]
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  selected = {
    item["case_id"]
    for item in current_policy_validation.build_combined_manifest(plan)["cases"]
  }
  assert set(outcomes) == {
    case_id for case_id in selected
    if not case_id.startswith(("bs-sem-", "co-sem-"))
  }
  assert Counter(outcomes.values()) == Counter({
    "PASS": 144,
    "INSUFFICIENT_EVIDENCE": 2,
  })
  assert {case_id for case_id, status in outcomes.items()
          if status == "INSUFFICIENT_EVIDENCE"} == {"fp-sem-029", "fp-sem-063"}
  assert all(outcomes[case_id] == "PASS" for case_id in EXPECTED_CASES)


def test_preclassification_and_tm015_graph_result_are_explicit() -> None:
  result = _json(ACTIVATION_RESULTS)
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  manifest = current_policy_validation.build_combined_manifest(plan)
  authorized = current_policy_validation.load_preclassified_insufficient_evidence(
    plan, manifest)
  preclassified = result["post_activation_validation"]["preclassified_result"]
  assert set(authorized) == {"fp-sem-029"}
  assert preclassified["case_id"] == "fp-sem-029"
  assert preclassified["status"] == "INSUFFICIENT_EVIDENCE"
  assert preclassified["executed_by_validator"] is False
  assert preclassified["reported_by_cli"] is True
  assert preclassified["reason"] == authorized["fp-sem-029"]["reason"]
  assert preclassified["established_policy_semantics"] is True

  graph = result["tm_sem_015_graph_validation"]
  assert graph["status"] == "PASS"
  assert graph["contract"]["sha256"] == (
    "f85a0800eda62ba6a532b708a18101d03ac87f86924208b090d0a0595236baa7")
  assert graph["approval"]["sha256"] == (
    "d51dd5837a2b4e2748f7dd60275c49ac38c0aac08f1ddd5cfc68fc5601be8b8a")
  assert graph["selected_manifest"] == (
    "task-manager-tm-sem-015-graph-v2-reviewed-manifest.json")
  assert graph["historical_v1_selected"] is False
  assert graph["transition_status"] == "PASS"
  assert graph["destination_isolation_status"] == "PASS"
  assert graph["required_graph_not_applicable_count"] == 0
  assert (graph["source_state"], graph["destination_state"]) == (
    "state_0000", "state_0001")
  assert graph["trigger_testid"] == "delete-task-dialog-confirm"
  assert (graph["destination_route"], graph["destination_canonical_state"]) == (
    "/tasks/completed", "TM-S13")
  assert graph["missing_evidence"] == graph["unexpected_differences"] == []


def test_post_activation_result_preserves_historical_records_and_boundaries() -> None:
  result = _json(ACTIVATION_RESULTS)
  historical = result["prior_result_bindings"]
  expected = {
    "historical_129_case_record": (
      "four-case-artifact-policy-activation-results.json",
      "9c3d50a5554a6abdbc6450285ceaf6d75a9828eb1bfdbafe882c63e2e64f6a95"),
    "historical_125_case_record": (
      "finance-three-case-artifact-policy-activation-results.json",
      "4e9aaa3059654d2b4bd948e592ddfd08f9ba3956d11c0b87b9e493e358e80106"),
    "historical_122_case_record": (
      "fp-sem-069-artifact-policy-activation-results.json",
      "6773e8c0ab6ccf62501b42707104c5d778bc0cab8a4fcac03990bba9e4ddf32f"),
  }
  for key, (name, digest) in expected.items():
    assert historical[key] == name
    assert historical[f"{key}_sha256"] == digest
    assert historical[f"{key}_unchanged"] is True
    assert _sha(PACKAGE / name) == digest
  assert result["package_verification"]["packaged_verifier"]["status"] == "PASS"
  assert result["package_verification"]["independent_reverification"][
    "status"] == "PASS"
  assert result["boundaries"]["modifies_active_policy"] is False
  assert result["boundaries"]["modifies_graph_requirements"] is False
  assert result["boundaries"]["claims_main_branch_validation"] is False
  assert result["boundaries"]["claims_146_pass_results"] is False
  assert result["verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
