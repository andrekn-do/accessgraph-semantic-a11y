from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
CHECKPOINT = PACKAGE / "review-evidence/checkout-four-authoritative-approval/checkpoint-index.json"
README = CHECKPOINT.with_name("README.md")
PLAN = PACKAGE / "current-policy-validation-plan.json"
STATUS = PACKAGE / "implemented-current-policy-status.json"
GRAPH_REQUIREMENTS = PACKAGE / "graph-validation-requirements.json"
CASES = ['co-sem-097', 'co-sem-112', 'co-sem-129', 'co-sem-139']
EXPECTED = {'co-sem-097': {'taxonomy': 'image-alt-not-descriptive',
                'contract': 'bd1c2f4c15b844f89b2eb5d057975a66fdabbc8dc9958d285589532c390a48a5',
                'proposal': '5f3da334e6181878a471c6c7f6fd716bd50ea0d41185e216acf1355187ff7431',
                'assessment': 'f7489fd88ced8981d02453c05917e642de001b502ffc1da2c396b8b2a5612bd1',
                'review': '6f22c9cf9e78158e82fd61e1d0a49c06ee31fb39609138cbbe97f253c9116d80',
                'confidence': 'HIGH',
                'candidate_ids': ['cand_5bd5c9b01562', 'cand_556f99f43c9a'],
                'element_ids': ['e_84ca65c6', 'e_bc961bb3']},
 'co-sem-112': {'taxonomy': 'widget-label-purpose-mismatch',
                'contract': 'c521b5a916d2438f410078f0b2261df457bd8eba023dc4a4a7f362191a14efba',
                'proposal': '0563392cc142dd9be3df802490c918683318aae39ff4f30b8639fd64e536a58a',
                'assessment': '8cc4672c127708d69d1633238b189585378f53c219fa8fbd834113e9630abf82',
                'review': '41b55f4fbad0af6e306885f3e06d13dd86dbbebfb8cc1f28caa119be7322cb74',
                'confidence': 'HIGH',
                'candidate_ids': ['cand_ea1fa35aaed7', 'cand_800c32d2bb81'],
                'element_ids': ['e_4ef8e9ad', 'e_1b93087a']},
 'co-sem-129': {'taxonomy': 'aria-state-mismatch',
                'contract': 'ad617b9c35700200d7ff35518cee52e89637027aaedccc1109c67600f61d5401',
                'proposal': '131a607625bf09003904e236add590c842492e86058444d285e7f413ae493879',
                'assessment': '33b467110430c70e2294c71a076404272cfd983df888bac70a83488367e63cf7',
                'review': '95da3e00f901fd5fa325c60624d959a732aed6ec974c872b93ff6dc24619f645',
                'confidence': 'HIGH',
                'candidate_ids': ['cand_7d7e8ddf4cd5'],
                'element_ids': ['e_6d616c0a']},
 'co-sem-139': {'taxonomy': 'video-captions-inaccurate',
                'contract': 'e3634c6629c0b100ebc2117ad447cf4a74668012c21444ea27d1b4149706e68d',
                'proposal': 'e4bc98744d2435c81986e801c41d95f4dce2a2f96aa0b544fb95170cf8886123',
                'assessment': '86db35fbe646f446c536fa79ae55353c947ec04fecfa94fdf1300bd7f1db70e0',
                'review': 'a53b9422a17ff3034e644f82c599b0ec8af1e91d9907069de6f676dd15da283c',
                'confidence': 'MODERATE',
                'candidate_ids': ['cand_3002abff7684'],
                'element_ids': ['e_c9312d54', 'e_9b2559d7']}}
PREDECESSOR_INVENTORY_SHA256 = "6825d8532eceee8f207cb8dd3be25fa59f3f6a4fe3d46970e71b0c18eb01ac9f"


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _case_id(path: Path) -> str:
    return path.stem.removeprefix("checkout-").removesuffix("-review")


def _records() -> list[dict]:
    return [_json(PACKAGE / f"checkout-{case_id}-review.json") for case_id in CASES]


def _validate_record(case_id: str, review: dict) -> None:
    index = _json(CHECKPOINT)
    item = index["cases"][case_id]
    expected = EXPECTED[case_id]
    source = review["source_binding"]
    evidence = review["evidence_binding"]
    semantic = evidence["semantic_assessment"]
    graph = evidence["graph_binding"]
    assert review["schema_version"] == "artifact-contract-review-v1"
    assert review["cohort"] == f"checkout-{case_id}-reviewed"
    assert review["verdict"] == "PASS"
    assert review["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
    assert review["reviewed_contracts"] == [{"case_id": case_id, "sha256": expected["contract"]}]
    assert source["candidate_ids"] == expected["candidate_ids"]
    assert source["semantic_element_ids"] == expected["element_ids"]
    assert source["application_tree"] == "cd3a2dcc9c15912a3bb6c654f83a1cfa0376f4ad"
    assert source["review_checkpoint_commit"] == "f2ba3b6eb0bdc126ebfc053e4bccd1ccc0ec49e1"
    assert source["review_checkpoint_tree"] == "e9caef9c6e5b8081bfe4d7ce244254d542e915e7"
    assert source["review_checkpoint_index_sha256"] == "0a8a7f864ce852ccb52aa270a8ce436ba217afd5d95df6450517f1b86aff5e72"
    assert evidence["proposal_sha256"] == expected["proposal"]
    assert evidence["semantic_assessment_sha256"] == expected["assessment"]
    assert evidence["taxonomy"] == expected["taxonomy"]
    assert evidence["candidate_bindings"] == item["candidate_bindings"]
    assert evidence["clean_recovery"] == item["evidence"]["clean_recovery"]
    assert evidence["seeded_recovery"] == item["evidence"]["seeded_recovery"]
    assert evidence["clean_state"] == evidence["seeded_state"] == "state_0000"
    assert evidence["route"] == "/products" and evidence["canonical_state"] == "CO-S001"
    assert evidence["transition_validation"] == "NOT_APPLICABLE"
    assert evidence["destination_validation"] == "NOT_APPLICABLE"
    assert evidence["required_graph_check_not_applicable"] is True
    assert graph == {
        "required": False,
        "technical_status": "NOT_REQUIRED",
        "source": {"state": "state_0000", "route": "/products", "canonical_state": "CO-S001"},
        "clean_transition": None,
        "seeded_transition": None,
        "destination_references": None,
        "transition_validation": "NOT_APPLICABLE",
        "destination_validation": "NOT_APPLICABLE",
        "required_check_not_applicable": True,
        "mode": "state-local",
    }
    assert semantic["semantic_judgment"] == "EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION"
    assert semantic["evidence_sufficiency"] == "SUFFICIENT"
    assert semantic["confidence"] == expected["confidence"]
    assert semantic["approval_recommendation"] == "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS"
    provenance = review["formal_assessment_provenance"]
    assert provenance["sha256"] == expected["assessment"]
    assert provenance["independent_human_confirmation"] is False
    assert provenance["llm_provider_confirmation"] is False
    assert provenance["seeded_evidence_consulted"] is True
    assert provenance["clean_first_claimed"] is False
    assert provenance["confidence"] == expected["confidence"]
    assert review["approval_boundary"] == {
        "active_policy_selected": False,
        "activation_authorized": False,
        "accepted_current_policy_membership": 253,
    }
    assert "reviewer_identity" not in review and "signature" not in review
    if case_id == "co-sem-097":
        assert len(evidence["candidate_bindings"]) == 2
    elif case_id == "co-sem-112":
        assert [item["controlled_panel"] for item in evidence["candidate_bindings"]] == [
            "desk-accessories-panel", "office-supplies-panel"]
    elif case_id == "co-sem-129":
        locale = evidence["case_specific_evidence"]
        assert locale["clean_behavior"]["english_aria_pressed"] == "true"
        assert locale["clean_behavior"]["spanish_aria_pressed"] == "false"
        assert locale["seeded_behavior"]["english_aria_pressed"] == "false"
        assert locale["seeded_behavior"]["spanish_aria_pressed"] == "true"
        assert locale["seeded_behavior"]["document_language"] == "en"
    else:
        media = evidence["media_binding"]
        assert media["cue_index"] == 4
        assert media["clean_text"].endswith("Review.")
        assert media["seeded_text"].endswith("Cart.")
        assert media["reference_source"] == "supervisor_provided"
        assert provenance["independent_audio_verification"] is False


def _validate_set(records: list[dict]) -> None:
    assert len(records) == len(CASES)
    owners = [record["reviewed_contracts"][0]["case_id"] for record in records]
    assert owners == CASES
    assert len(set(owners)) == len(CASES)
    assert "co-sem-092" not in owners
    for case_id, record in zip(CASES, records, strict=True):
        _validate_record(case_id, record)


@pytest.mark.parametrize("case_id", CASES)
def test_review_identity_and_proposal_projection(case_id: str) -> None:
    path = PACKAGE / f"checkout-{case_id}-review.json"
    assert _sha(path) == EXPECTED[case_id]["review"]
    _validate_record(case_id, _json(path))


@pytest.mark.parametrize("case_id", CASES)
def test_candidate_and_element_bindings_are_complete(case_id: str) -> None:
    record = _json(PACKAGE / f"checkout-{case_id}-review.json")
    evidence = record["evidence_binding"]
    assert [item["candidate_id"] for item in evidence["candidate_bindings"]] == EXPECTED[case_id]["candidate_ids"]
    bound_elements = [element for item in evidence["candidate_bindings"] for element in item["semantic_element_ids"]]
    assert bound_elements == EXPECTED[case_id]["element_ids"]
    if case_id in {"co-sem-097", "co-sem-112"}:
        assert evidence["candidate_cardinality"] == 2
        assert evidence["coordinated_requirements"]["all_required"] is True


def test_case_specific_semantics_and_qualifications() -> None:
    image = _json(PACKAGE / "checkout-co-sem-097-review.json")["evidence_binding"]
    assert image["target_testids"] == ["product-image-prod-desk-lamp", "product-image-prod-notebook-set"]
    tabs = _json(PACKAGE / "checkout-co-sem-112-review.json")["evidence_binding"]
    assert [item["controlled_panel"] for item in tabs["candidate_bindings"]] == ["desk-accessories-panel", "office-supplies-panel"]
    locale = _json(PACKAGE / "checkout-co-sem-129-review.json")["evidence_binding"]["case_specific_evidence"]
    assert locale["clean_behavior"]["english_aria_pressed"] == "true"
    assert locale["clean_behavior"]["spanish_aria_pressed"] == "false"
    assert locale["seeded_behavior"]["english_aria_pressed"] == "false"
    assert locale["seeded_behavior"]["spanish_aria_pressed"] == "true"
    assert locale["seeded_behavior"]["document_language"] == "en"
    media_record = _json(PACKAGE / "checkout-co-sem-139-review.json")
    media = media_record["evidence_binding"]["media_binding"]
    assert media["video_element_id"] == "e_c9312d54" and media["track_element_id"] == "e_9b2559d7"
    assert (media["cue_index"], media["start_time"], media["end_time"], media["cue_count"]) == (4, 13.4, 16.8, 9)
    assert media["clean_text"].endswith("Review.") and media["seeded_text"].endswith("Cart.")
    assert media["reference_source"] == "supervisor_provided"
    assert media_record["formal_assessment_provenance"]["confidence"] == "MODERATE"
    assert media_record["formal_assessment_provenance"]["independent_audio_verification"] is False


@pytest.mark.parametrize("mutation", [
    "missing-reciprocal-candidate", "wrong-element", "wrong-contract", "wrong-assessment",
    "missing-locale-peer", "caption-confidence-and-provenance", "duplicate-owner", "co-sem-092",
])
def test_invalid_authoritative_bindings_are_rejected(mutation: str) -> None:
    records = copy.deepcopy(_records())
    if mutation == "missing-reciprocal-candidate":
        records[0]["source_binding"]["candidate_ids"].pop()
    elif mutation == "wrong-element":
        records[1]["evidence_binding"]["candidate_bindings"][0]["semantic_element_ids"] = ["e_wrong"]
    elif mutation == "wrong-contract":
        records[2]["reviewed_contracts"][0]["sha256"] = "0" * 64
    elif mutation == "wrong-assessment":
        records[3]["evidence_binding"]["semantic_assessment_sha256"] = "0" * 64
    elif mutation == "missing-locale-peer":
        records[2]["evidence_binding"]["case_specific_evidence"]["seeded_behavior"].pop("english_aria_pressed")
    elif mutation == "caption-confidence-and-provenance":
        lost_confidence = copy.deepcopy(records)
        lost_confidence[3]["formal_assessment_provenance"]["confidence"] = "HIGH"
        false_audio_claim = copy.deepcopy(records)
        false_audio_claim[3]["formal_assessment_provenance"]["independent_audio_verification"] = True
        missing_transcript = copy.deepcopy(records)
        missing_transcript[3]["evidence_binding"]["media_binding"].pop("reference_source")
        for invalid in (lost_confidence, false_audio_claim, missing_transcript):
            with pytest.raises((AssertionError, KeyError)):
                _validate_set(invalid)
        return
    elif mutation == "duplicate-owner":
        records[-1] = copy.deepcopy(records[0])
    else:
        records[-1]["reviewed_contracts"][0]["case_id"] = "co-sem-092"
    with pytest.raises((AssertionError, KeyError)):
        _validate_set(records)


def test_predecessor_and_prospective_inventories() -> None:
    index = _json(CHECKPOINT)
    approvals = sorted(PACKAGE.glob("checkout-co-sem-*-review.json"), key=lambda path: path.name)
    prospective = [path for path in approvals if _case_id(path) in CASES]
    predecessor = [path for path in approvals if _case_id(path) not in CASES]
    assert len(approvals) == 107 and len(prospective) == 4 and len(predecessor) == 103
    inventory = "".join(f"{path.name}\t{_sha(path)}\n" for path in predecessor).encode("utf-8")
    assert hashlib.sha256(inventory).hexdigest() == PREDECESSOR_INVENTORY_SHA256
    assert index["predecessor_approval_inventory"]["committed_checkout_approval_count"] == 103
    assert index["prospective_inventory"] == {
        "checkout_authoritative_approvals": 107,
        "approved_inactive_checkout_cases": 33,
        "active_cases": 253,
        "selected_manifests": 141,
        "configured_references": 54,
        "graph_requirements": 35,
        "committed_before_separate_authorization": False,
    }
    assert not (PACKAGE / "checkout-co-sem-092-review.json").exists()


def test_policy_and_historical_boundaries_are_preserved() -> None:
    plan = _json(PLAN)
    status = _json(STATUS)
    requirements = _json(GRAPH_REQUIREMENTS)
    assert len(plan["active_manifests"]) == 141
    assert status["implemented_case_count"] == 253
    assert status["status_counts"] == {"PASS": 251, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0}
    assert len(requirements["cases"]) == 35
    for case_id in CASES:
        assert f"checkout-{case_id}-reviewed-proposal-manifest.json" not in plan["active_manifests"]
    assert "checkout-co-sem-092-reviewed-proposal-manifest.json" not in plan["active_manifests"]


def test_checkpoint_documentation_json_and_control_bytes() -> None:
    index = _json(CHECKPOINT)
    content = README.read_text(encoding="utf-8")
    assert index["readme"]["sha256"] == _sha(README)
    assert "prospective inventory of 107" in content
    assert "MODERATE-confidence" in content
    assert "no independent audio transcription" in content
    assert "co-sem-092" in content and "Do not activate" in content
    paths = [CHECKPOINT, README, *(PACKAGE / f"checkout-{case_id}-review.json" for case_id in CASES)]
    for path in paths:
        assert {byte for byte in path.read_bytes() if byte < 32 and byte not in {9, 10, 13}} == set()
