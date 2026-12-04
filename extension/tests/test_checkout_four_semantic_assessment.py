from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.transformed_references import tree_sha256


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension/artifact_validation"
CHECKPOINT = PACKAGE / "review-evidence/checkout-four-semantic-assessment"
TECHNICAL = PACKAGE / "review-evidence/checkout-four-contract-recovery"
CASE_IDS = ("co-sem-097", "co-sem-112", "co-sem-129", "co-sem-139")
INDEX_SHA256 = "a894874c391859af96a2fe6949b9eb75ffd783353f4c4d922fd6e89f7cb912d0"
README_SHA256 = "4fe5dfd6fc86bcd3c2185b3cbde65d209af00fe3e80d431ae08e6c5f165aee07"
TECHNICAL_INDEX_SHA256 = "dbab6150c91c7d73976b42b64fc1856295cbf689e491bf39d402a34ccaec6dbc"

EXPECTED = {
  "co-sem-097": {
    "taxonomy": "image-alt-not-descriptive",
    "contract": "bd1c2f4c15b844f89b2eb5d057975a66fdabbc8dc9958d285589532c390a48a5",
    "assessment": "f7489fd88ced8981d02453c05917e642de001b502ffc1da2c396b8b2a5612bd1",
    "clean_tree": "cc5552330c78417fecb2e45058a7493abdff0442ee336db3328e41552ec1d08d",
    "seeded_tree": "4c2863428095b07918e23df2052a130936276b1f71e5b16cb7e503c734ca7da3",
    "candidate_ids": ["cand_5bd5c9b01562", "cand_556f99f43c9a"],
    "element_ids": ["e_84ca65c6", "e_bc961bb3"],
    "seeded_count": 2,
    "confidence": "HIGH",
  },
  "co-sem-112": {
    "taxonomy": "widget-label-purpose-mismatch",
    "contract": "c521b5a916d2438f410078f0b2261df457bd8eba023dc4a4a7f362191a14efba",
    "assessment": "8cc4672c127708d69d1633238b189585378f53c219fa8fbd834113e9630abf82",
    "clean_tree": "68d1dc242fd7ac83b20d6b352515b93a2fda6c53974f3e20b46857afe8555a20",
    "seeded_tree": "a253e7f4fa7f36ae9ccd3de73f40d5e9213807f9ecbb4ec0ebc5b5308d5218e5",
    "candidate_ids": ["cand_ea1fa35aaed7", "cand_800c32d2bb81"],
    "element_ids": ["e_4ef8e9ad", "e_1b93087a"],
    "seeded_count": 2,
    "confidence": "HIGH",
  },
  "co-sem-129": {
    "taxonomy": "aria-state-mismatch",
    "contract": "ad617b9c35700200d7ff35518cee52e89637027aaedccc1109c67600f61d5401",
    "assessment": "33b467110430c70e2294c71a076404272cfd983df888bac70a83488367e63cf7",
    "clean_tree": "356781bfd3aba10b20f4f74b177c8ce3f15ef442de7dffaa4dd7a5c9c44e6417",
    "seeded_tree": "40a67b57d303c19f8bc174f766e19ec37390eb8a9e7eb654a5b15c4d3fb70fac",
    "candidate_ids": ["cand_7d7e8ddf4cd5"],
    "element_ids": ["e_6d616c0a"],
    "seeded_count": 1,
    "confidence": "HIGH",
  },
  "co-sem-139": {
    "taxonomy": "video-captions-inaccurate",
    "contract": "e3634c6629c0b100ebc2117ad447cf4a74668012c21444ea27d1b4149706e68d",
    "assessment": "86db35fbe646f446c536fa79ae55353c947ec04fecfa94fdf1300bd7f1db70e0",
    "clean_tree": "de527363e03ad13013b981665b776f872325ce7b253ea3b63357d2302d487ad3",
    "seeded_tree": "33c1c2ecee032adb9f52f4bc8229be6d741f773c3bb3d8883558b7afb1c168a8",
    "candidate_ids": ["cand_3002abff7684"],
    "element_ids": ["e_c9312d54", "e_9b2559d7"],
    "seeded_count": 1,
    "confidence": "MODERATE",
  },
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def test_membership_hashes_counts_and_boundaries() -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")
  assessments = sorted((CHECKPOINT / "assessments").glob("*.json"))
  assert _sha(CHECKPOINT / "checkpoint-index.json") == INDEX_SHA256
  assert _sha(CHECKPOINT / "README.md") == README_SHA256
  assert _sha(TECHNICAL / "checkpoint-index.json") == TECHNICAL_INDEX_SHA256
  assert [path.stem for path in assessments] == list(CASE_IDS)
  assert index["case_ids"] == list(CASE_IDS)
  assert index["case_count"] == len(CASE_IDS)
  assert index["judgment_counts"]["EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION"] == 4
  assert index["evidence_sufficiency_counts"] == {"SUFFICIENT": 4, "INSUFFICIENT": 0}
  assert index["confidence_counts"] == {"HIGH": 3, "MODERATE": 1, "LOW": 0}
  assert index["recommendation_counts"]["APPROVABLE_WITH_DOCUMENTED_LIMITATIONS"] == 4
  assert index["readme"]["sha256"] == README_SHA256
  assert index["boundaries"] == {
    "model_generated_evidence_review": True,
    "independent_human_confirmation": False,
    "llm_provider_confirmation": False,
    "independent_audio_verification": False,
    "authoritative_approvals_created": False,
    "active_policy_changed": False,
    "technical_evidence_duplicated": False,
  }


@pytest.mark.parametrize("case_id", CASE_IDS)
def test_case_contract_source_candidate_and_evidence_bindings(case_id: str) -> None:
  expected = EXPECTED[case_id]
  index = _json(CHECKPOINT / "checkpoint-index.json")
  assessment_path = CHECKPOINT / "assessments" / f"{case_id}.json"
  assessment = _json(assessment_path)
  technical = _json(TECHNICAL / "checkpoint-index.json")["cases"][case_id]

  assert _sha(assessment_path) == expected["assessment"]
  assert index["cases"][case_id]["assessment_sha256"] == expected["assessment"]
  assert index["contracts"][case_id] == expected["contract"]
  assert assessment["case_id"] == case_id
  assert assessment["taxonomy"] == technical["taxonomy"] == expected["taxonomy"]
  assert assessment["technical_status"] == "PASS"
  assert assessment["semantic_judgment"] == "EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION"
  assert assessment["evidence_sufficiency"] == "SUFFICIENT"
  assert assessment["confidence"] == expected["confidence"]
  assert assessment["approval_recommendation"] == "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS"
  assert assessment["scenario"] == {
    "source_state": "state_0000",
    "route": "/products",
    "canonical_state": "CO-S001",
    "graph_requirement": "not_required",
  }

  contract = ROOT / assessment["evidence"]["contract"]["path"]
  assert _sha(contract) == assessment["evidence"]["contract"]["sha256"] == expected["contract"]
  assert assessment["target"]["candidate_ids"] == technical["candidate"]["ids"] == expected["candidate_ids"]
  assert assessment["target"]["semantic_element_ids"] == expected["element_ids"]
  assert assessment["target"]["clean_expected_cardinality"] == 0
  assert assessment["target"]["clean_actual_cardinality"] == 0
  assert assessment["target"]["seeded_expected_cardinality"] == expected["seeded_count"]
  assert assessment["target"]["seeded_actual_cardinality"] == expected["seeded_count"]

  for role, expected_tree in (("clean", expected["clean_tree"]), ("seeded", expected["seeded_tree"])):
    run = assessment["evidence"][f"{role}_run"]
    assert run["tree_sha256"] == expected_tree
    assert tree_sha256(ROOT / run["root"]) == expected_tree
    for artifact in run["state_artifacts"]:
      assert (ROOT / run["root"] / "states/state_0000" / artifact).is_file()
    summary = assessment["evidence"]["candidate_recovery"][role]
    assert _sha(ROOT / summary["path"]) == summary["sha256"]

  for definition in assessment["authoritative_definition"].values():
    assert _sha(ROOT / definition["path"]) == definition["sha256"]
  assert assessment["strongest_alternative_interpretation"]
  assert assessment["alternative_resolution"]["ruled_out"] is True
  assert assessment["assessment_provenance"]["seeded_evidence_consulted"] is True
  assert assessment["assessment_provenance"]["clean_first_claimed"] is False
  assert assessment["approval_boundary"] == {
    "authoritative_approval_created": False,
    "active_policy_selected": False,
    "recommendation_is_approval": False,
  }


@pytest.mark.parametrize("case_id", ("co-sem-097", "co-sem-112"))
def test_reciprocal_cases_preserve_two_positive_candidate_findings(case_id: str) -> None:
  assessment = _json(CHECKPOINT / "assessments" / f"{case_id}.json")
  findings = assessment["candidate_findings"]
  assert [finding["candidate_id"] for finding in findings] == EXPECTED[case_id]["candidate_ids"]
  assert [finding["semantic_element_id"] for finding in findings] == EXPECTED[case_id]["element_ids"]
  assert [finding["judgment"] for finding in findings] == ["VIOLATION", "VIOLATION"]
  assert [finding["confidence"] for finding in findings] == ["HIGH", "HIGH"]


def test_caption_claim_is_limited_to_supplied_reference() -> None:
  assessment = _json(CHECKPOINT / "assessments/co-sem-139.json")
  media = assessment["evidence"]["media"]
  reference = assessment["evidence"]["narration_reference"]
  assert _sha(ROOT / media["path"]) == media["sha256"]
  assert _sha(ROOT / media["clean_track_path"]) == media["clean_track_sha256"]
  assert _sha(ROOT / media["seeded_track_path"]) == media["seeded_track_sha256"]
  assert _sha(ROOT / reference["transcript_path"]) == reference["transcript_sha256"]
  assert _sha(ROOT / reference["provenance_path"]) == reference["provenance_sha256"]
  assert _sha(ROOT / reference["configuration_path"]) == reference["configuration_sha256"]
  assert reference["source"] == "supervisor_provided"
  assert reference["transcript_sha256"] == (
    "a12323bdd8f620665a85b22436094c036e97c5971d84a36f9db3eb7b586bfc49")
  assert reference["independent_audio_transcription_performed"] is False
  assert reference["independent_audio_verification_claimed"] is False
  assert reference["timestamps_supplied"] is False
  assert reference["cue_timing_manually_aligned"] is True
  assert assessment["alternative_resolution"]["scope"] == "benchmark-reference assessment only"
  assert assessment["assessment_provenance"]["independent_audio_verification"] is False
  assert any("does not claim independent verification of spoken audio" in item
             for item in assessment["limitations"])


def test_policy_and_authoritative_approval_boundaries_remain_unchanged() -> None:
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  assert status["implemented_case_count"] == 253
  assert status["status_counts"] == {
    "PASS": 251, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0}
  assert status["checkout_batch4_20_activation"]["deferred_case_ids"] == ["co-sem-092"]

  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  assert len(plan["active_manifests"]) == 141
  active: set[str] = set()
  for relative in plan["active_manifests"]:
    active.update(case["case_id"] for case in _json(PACKAGE / relative)["cases"])
  assert len(active) == 253
  assert not active.intersection(CASE_IDS)
  assert "co-sem-092" not in active

  approved: set[str] = set()
  for path in PACKAGE.glob("*.json"):
    record = _json(path)
    if record.get("schema_version") != "artifact-contract-review-v1":
      continue
    approved.update(item["case_id"] for item in record.get("reviewed_contracts", []))
  assert not approved.intersection(CASE_IDS)
  assert "co-sem-092" not in approved


def test_json_control_bytes_and_ascii_checkpoint() -> None:
  paths = [CHECKPOINT / "README.md", CHECKPOINT / "checkpoint-index.json"]
  paths.extend(sorted((CHECKPOINT / "assessments").glob("*.json")))
  for path in paths:
    data = path.read_bytes()
    assert not any(byte < 32 and byte not in {9, 10, 13} for byte in data), path
    data.decode("ascii")
    if path.suffix == ".json":
      json.loads(data.decode("utf-8"))
