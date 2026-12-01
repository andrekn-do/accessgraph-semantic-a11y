from __future__ import annotations

import copy
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.current_policy_validation import (
  CURRENT_POLICY_APPLICATIONS,
  build_combined_manifest,
)
from extension.tools.validate_artifact_contracts import (
  ManifestIntegrityError,
  _load_manifest_entries,
)


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
CASE_ID = "bs-sem-125"
SOURCE_CONTRACT = (
  PACKAGE / "contracts" / "booking-bs-sem-125-graph-v2-review-pending"
  / f"{CASE_ID}.json")
REVIEWED_CONTRACT = (
  PACKAGE / "contracts" / "booking-bs-sem-125-graph-v2-reviewed"
  / f"{CASE_ID}.json")
REVIEWED_COHORT = (
  PACKAGE / "cohorts" / "booking-bs-sem-125-graph-v2-reviewed.json")
REVIEWED_MANIFEST = (
  PACKAGE / "booking-bs-sem-125-graph-v2-reviewed-manifest.json")
V2_PROPOSAL = (
  PACKAGE / "review-evidence" / CASE_ID / "review-inputs"
  / "bs-sem-125-graph-v2-contract-revision-proposal.json")
V2_REVIEW = PACKAGE / "bs-sem-125-graph-v2-artifact-contract-review.json"
HISTORICAL_CONTRACT = (
  PACKAGE / "contracts" / "booking-bs-sem-125-reviewed" / f"{CASE_ID}.json")
HISTORICAL_PROPOSAL = (
  PACKAGE / "review-evidence" / CASE_ID / "review-inputs"
  / "bs-sem-125-formal-review-proposal.json")
HISTORICAL_MAPPING = PACKAGE / "bs-sem-125-observed-runs-v1.json"
RUNS = PACKAGE / "review-evidence" / CASE_ID / "observed-runs-v1"
V2_CONTRACT_SHA256 = (
  "c944a152a38ed5658a6caf8f2656aba9e4d1784aaaf176be9c9335088b0bf5f6")
V2_PROPOSAL_SHA256 = (
  "9c540f5872fa1d424fa8b52969b37f67d74ea0b8071caf7a04ce4561717e2c54")
V1_CONTRACT_SHA256 = (
  "c278d91c3d77f4c88a497422f7521c51987a2eec4dc76590b32ccf916c10d724")
V1_PROPOSAL_SHA256 = (
  "c433a81776d32e7bf1cd5436195a99a4bed8ea487eaec79e1828b9a6902aad9c")
V1_MAPPING_SHA256 = (
  "9301229afea73c99082c0c61d607406a2cb619899a5c8c82bf5f907cb2bd1608")
APPROVAL_SHA256 = {'112': 'fafa089557816bf06eb9daa26536c07ffa2a9099e00894e9242c5ea0d50da5cc', '113': 'cd5d025d564cb6378d8c8c13bd43b193c613393645083a85c338b7adaec4c128', '114': '42f755e125a10e89604712ed6d9070ef382d6b0009ed472234c78b38b2c2487d', '117': 'd9b5c677cd409b67bb5c4990d39ff78b66c3b31c0638a52e01f8b5089942c6ca', '120': 'f8a52df8f7beee746d85563e6b81738be1c751b1935ace4fdf685317febc33e9', '121': '8f3115b295d92abb064cf0d07a8c3791f58609359cf9ee80eddcd6dd171373b0', '122': '1cebb6d1a20f3ccc266075858347d731bfc1327bf45976b83aa2a812a1029f82', '123': '8f18d3e3ac53d792ff58ca0e765f9087a496befcb0b745143aee20a23f7371f8', '126': '3c70848daa50eb238f8632f0edc62a97aac5790656a252e3b78c2a3dda1538ff', '127': 'b1b694e568524d8c553275481b48c6630355fdea332d8c5539e8cb1b26fe88c8', '131': 'a79fdaa59190bd42b7c4b9c253bae5ce4b2c352a80eef83435f26d4171152647', '132': '7faf70095c6dd6cd742f098ede984c3eda2a92cf49878c024d7d8f8e90c93f2b', '135': '227966bbe147fd545d0c234c05ac178ea2aa54accdf0822be4e624643368245e', '136': '969bc6b964bc4dda58519151eff77fd6156e26b499105a949704124ba2af77fc', '137': '3aa3f8585752eff26bcbc03d0bdc8fe23545b93c621e8dac6ed6079070b4708e', '141': 'a7a6fdd36da69308572d9db07f0ec4d21a0913ca9586d7ba440e38e8a28742ba', '142': '3ceaaaac6408746f34e621064f2acfeef9eef310780cb345b24a9db45e3a24f9', '143': '0e632f24043f89201bbfddb17ede7dd035a589dfcd3ac2e519b5aacc800e703c', '144': '1bef945fccd81d69408459c7f324de00d383d5f47352266b3fd9fdd7ba5cd4c0', '145': '7f734ba9033741796434fae796092d1d1a6f479bf0b4e17dcdce4e44c59c16f3', '147': '1ba8d52a27b87e0efdc8d370dfb357efb9096f7b0debf86e1182a5f3fd65005b', '148': 'c2c0eb519465679010f55b247f0e4bc9cd90062bc35e3bb15283e5dfcfe9a89d', '149': '5d04dc0ee412636c34b5b5b2f4a27cba47d04de727c58684dbe1b348a1e1bb36', '150': '83c07f2c63087115117c4a135a070f56bedad4505fe345d29ba19d32e23c7e65', '151': '372c3b7814e9b36f40465187e8df16464f14a747426469273230bfd764032be1', '152': '04b774ff1fc8bc281db74336644c185c13bd9142b3b4dc18fea284a5a7438093', '153': '4c82819d12c15bd3846c7e8352aed65bccb6b1fbb7e80b4ea2ac0b2d92841940', '154': 'a6e7d0c044fb0fc558a3e4e563b2d2fd092f77125a644360f7366a3581a2aae0', '155': '283da1a517700352c1ac4c3ed5a965ae0859b357ff5f8cd10a98bf35c034e463', '156': '37c77944a0c437844654907a583a71f71acf42fb954eb9c956bbf92fc5f3d459', '157': '5d4519cd6cf0f904d8175560366204337a77dbb4a21fffe23f2e15b9f930bbde', '158': 'd7b4a3759102ac8330c338439836a56f240d2173ec3609d47cf6ab6218731590'}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _requirement() -> dict:
  common = {
    "type": "click",
    "selector": '[data-testid="book-another-appointment"]',
    "data_testid": "book-another-appointment",
    "dom_path": "div#root>div>main>div:nth-of-type(2)>section>button",
    "button_type": "button",
    "tag_name": "button",
  }
  return {
    "case_id": CASE_ID,
    "application": "booking-scheduler",
    "destination_relation": "equivalent",
    "strategy": "paired_transition_invariants",
    "source": {
      "clean_state": "state_0000",
      "seeded_state": "state_0000",
      "route": "/confirmation",
      "canonical_state": None,
    },
    "clean_destination": {
      "state": "state_0001", "route": "/services",
      "canonical_state": "BS-S001", "url": "/services",
      "trigger": {
        **common, "text": "Book another appointment",
        "accessible_name": "Book another appointment",
      },
    },
    "seeded_destination": {
      "state": "state_0001", "route": "/services",
      "canonical_state": "BS-S001", "url": "/services",
      "trigger": {
        **common, "text": "View appointment",
        "accessible_name": "View appointment",
      },
    },
    "inventory_membership": "contracted",
  }


def test_reviewed_v2_contract_is_byte_identical_and_authoritatively_bound() -> None:
  assert SOURCE_CONTRACT.read_bytes() == REVIEWED_CONTRACT.read_bytes()
  assert _sha256(REVIEWED_CONTRACT) == V2_CONTRACT_SHA256
  assert _sha256(V2_PROPOSAL) == V2_PROPOSAL_SHA256
  cohort = _json(REVIEWED_COHORT)
  manifest = _json(REVIEWED_MANIFEST)
  review = _json(V2_REVIEW)
  assert cohort["case_ids"] == [CASE_ID]
  assert [item["case_id"] for item in manifest["cases"]] == [CASE_ID]
  assert manifest["cases"][0]["contract"].endswith(
    "booking-bs-sem-125-graph-v2-reviewed/bs-sem-125.json")
  assert review["schema_version"] == "artifact-contract-review-v1"
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert review["reviewed_contracts"] == [{
    "case_id": CASE_ID, "sha256": V2_CONTRACT_SHA256}]
  assert review["revision"]["proposal"]["sha256"] == V2_PROPOSAL_SHA256
  assert review["revision"]["reviewed_contract"][
    "byte_identical_to_approved_source"] is True
  assert review["revision"]["revision_checkpoint"]["commit"] == (
    "0374afcb692698dbb05473f5c4dae0d52c0b152d")


def test_v2_approval_binds_source_candidate_evidence_and_graph() -> None:
  review = _json(V2_REVIEW)
  assert review["source_binding"] == {
    "application_root": "extension/apps/booking-scheduler",
    "application_tree": "517a65aadffcd65ae9a2f4e2197d657a3368db5c",
    "application_sha256": (
      "c3162c2095bede551dfd79eb81496ebbf8f20f0dd892f9ac98ba9c73ddbbb541"),
    "lockfile_sha256": (
      "8f06a3c291293d2162fa6a1b0a2c7474110958fb507bc0868ad9743b43333f06"),
    "candidate_id": "cand_8d9ecf43c5b9",
    "capture_baseline_commit": "ce5a0a10a221a57d6103241a1137f28445239f32",
    "capture_baseline_tree": "efd73a9830c46631ba7657664767d54032a94099",
  }
  assert review["evidence_binding"]["clean_retained_tree_sha256"] == (
    "ec3e7c53630cbd5acb6a844c6bbca44d189c903c2d22674c938971a9db0d62f1")
  assert review["evidence_binding"]["seeded_retained_tree_sha256"] == (
    "a54caf1c523a8293de56473e7bbae8f0ee5b2ca4a52f3fc3c3ebcc69915148ba")
  assert review["evidence_binding"]["package_level_control_status"] == (
    "NOT_CONFIGURED")
  assert review["evidence_binding"]["seeded_artifact_consulted"] is True
  assert review["evidence_binding"]["clean_first_provenance_claimed"] is False
  assert review["evidence_binding"]["llm_judgment_performed"] is False
  assert review["graph_binding"] == {
    "source_clean_state": "state_0000",
    "source_seeded_state": "state_0000",
    "source_route": "/confirmation",
    "source_canonical_state": None,
    "destination_clean_state": "state_0001",
    "destination_seeded_state": "state_0001",
    "trigger_testid": "book-another-appointment",
    "clean_text": "Book another appointment",
    "clean_accessible_name": "Book another appointment",
    "seeded_text": "View appointment",
    "seeded_accessible_name": "View appointment",
    "destination_route": "/services",
    "destination_canonical_state": "BS-S001",
    "destination_relation": "equivalent",
    "destination_comparison_label": "observed-destination",
  }


def test_reviewed_v2_graph_semantics_remain_enforced(tmp_path: Path) -> None:
  contract_data = _json(REVIEWED_CONTRACT)
  result = validate_case(
    RUNS / "clean", RUNS / "seeded", contract_from_dict(contract_data))
  assert result["overall_status"] == Status.PASS.value
  assert result["transition"]["status"] == Status.PASS.value
  assert result["destination_isolation"]["status"] == Status.PASS.value
  assert result["transition"]["status"] != Status.NOT_APPLICABLE.value
  assert result["destination_isolation"]["status"] != Status.NOT_APPLICABLE.value

  wrong_trigger = copy.deepcopy(contract_data)
  wrong_trigger["transition"]["clean"]["trigger"]["data_testid"] = "wrong"
  trigger_result = validate_case(
    RUNS / "clean", RUNS / "seeded", contract_from_dict(wrong_trigger))
  assert trigger_result["overall_status"] != Status.PASS.value

  wrong_destination = copy.deepcopy(contract_data)
  wrong_destination["transition"]["clean"]["destination_state"] = "missing"
  destination_result = validate_case(
    RUNS / "clean", RUNS / "seeded", contract_from_dict(wrong_destination))
  assert destination_result["overall_status"] != Status.PASS.value

  missing_transition = copy.deepcopy(contract_data)
  missing_transition["transition"] = None
  path = tmp_path / "bs-sem-125.json"
  path.write_text(json.dumps(missing_transition), encoding="utf-8")
  manifest = _json(REVIEWED_MANIFEST)
  manifest["cases"][0]["contract"] = str(path)
  manifest_path = tmp_path / "manifest.json"
  manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
  with pytest.raises(
    ManifestIntegrityError,
    match="requires source, transition, and destination validation",
  ):
    _load_manifest_entries(manifest_path, {CASE_ID}, {CASE_ID: _requirement()})


def test_broken_graph_reference_is_rejected(tmp_path: Path) -> None:
  clean = tmp_path / "clean"
  seeded = tmp_path / "seeded"
  shutil.copytree(RUNS / "clean", clean)
  shutil.copytree(RUNS / "seeded", seeded)
  graph_path = clean / "graph.json"
  graph = _json(graph_path)
  graph["edges"] = []
  graph_path.write_text(json.dumps(graph), encoding="utf-8")
  result = validate_case(
    clean, seeded, contract_from_dict(_json(REVIEWED_CONTRACT)))
  assert result["overall_status"] != Status.PASS.value
  assert result["transition"]["status"] == Status.INSUFFICIENT_EVIDENCE.value


def test_reviewed_v2_matches_authoritative_requirement_shape() -> None:
  entries = _load_manifest_entries(
    REVIEWED_MANIFEST, {CASE_ID}, {CASE_ID: _requirement()})
  assert [entry["case_id"] for entry in entries] == [CASE_ID]


def test_v1_history_and_v2_approval_scope_are_separate() -> None:
  assert _sha256(HISTORICAL_CONTRACT) == V1_CONTRACT_SHA256
  assert _sha256(HISTORICAL_PROPOSAL) == V1_PROPOSAL_SHA256
  assert _sha256(HISTORICAL_MAPPING) == V1_MAPPING_SHA256
  review = _json(V2_REVIEW)
  predecessor = review["revision"]["historical_predecessor"]
  assert predecessor["contract_sha256"] == V1_CONTRACT_SHA256
  assert predecessor["proposal_sha256"] == V1_PROPOSAL_SHA256
  assert predecessor["mapping_sha256"] == V1_MAPPING_SHA256
  assert predecessor["authoritative_approval_exists"] is False
  assert predecessor["approval_inherited"] is False
  assert review["approval_boundary"] == {
    "version": "graph-v2-only",
    "historical_v1_approval_exists": False,
    "historical_v1_approval_inherited": False,
    "active_policy_selected": False,
    "activation_authorized": False,
    "current_policy_application_compatibility_deferred": True,
    "graph_requirement_compatibility_deferred": True,
  }
  assert "reviewer_identity" not in review
  assert "signature" not in review


def test_v2_is_active_and_dual_selection_is_rejected() -> None:
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  assert REVIEWED_MANIFEST.name in plan["active_manifests"]
  assert "booking-bs-sem-125-reviewed-proposal-manifest.json" not in (
    plan["active_manifests"])
  assert CURRENT_POLICY_APPLICATIONS == frozenset({
    "booking-scheduler", "checkout-flow", "course-portal", "finance-portal",
    "task-manager",
  })
  dual_plan = {
    "schema_version": "artifact-current-policy-validation-plan-v1",
    "active_manifests": [
      "booking-bs-sem-125-reviewed-proposal-manifest.json",
      REVIEWED_MANIFEST.name,
    ],
  }
  with pytest.raises(
    ManifestIntegrityError,
    match="duplicate active case across manifests: bs-sem-125",
  ):
    build_combined_manifest(dual_plan)


@pytest.mark.parametrize("suffix, expected_sha256", sorted(APPROVAL_SHA256.items()))
def test_other_32_booking_approvals_remain_unchanged(
  suffix: str, expected_sha256: str,
) -> None:
  path = PACKAGE / f"booking-bs-sem-{suffix}-review.json"
  assert _sha256(path) == expected_sha256


def test_active_policy_selects_all_approved_booking_cases() -> None:
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  combined = build_combined_manifest(plan)
  active_booking = {
    item["case_id"] for item in combined["cases"]
    if item["case_id"].startswith("bs-sem-")
  }
  assert len(combined["cases"]) == 179
  assert len(active_booking) == 33
  assert CASE_ID in active_booking
  assert REVIEWED_MANIFEST.name in plan["active_manifests"]
  assert "booking-bs-sem-125-reviewed-proposal-manifest.json" not in (
    plan["active_manifests"])
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  assert status["implemented_case_count"] == 179
  assert status["status_counts"] == {
    "PASS": 177, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0,
  }
