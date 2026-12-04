from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.materialize_observed_evidence import materialize_observed_evidence
from extension.tools.validate_artifact_contracts import validate_manifest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
INDEX = PACKAGE / "review-evidence/checkout-four-approval-preparation/checkpoint-index.json"
TECHNICAL_INDEX = PACKAGE / "review-evidence/checkout-four-contract-recovery/checkpoint-index.json"
SEMANTIC_INDEX = PACKAGE / "review-evidence/checkout-four-semantic-assessment/checkpoint-index.json"
GRAPH_REQUIREMENTS = PACKAGE / "graph-validation-requirements.json"
CASES = ["co-sem-097", "co-sem-112", "co-sem-129", "co-sem-139"]
EXPECTED = {
    "co-sem-097": {
        "taxonomy": "image-alt-not-descriptive",
        "contract": "bd1c2f4c15b844f89b2eb5d057975a66fdabbc8dc9958d285589532c390a48a5",
        "assessment": "f7489fd88ced8981d02453c05917e642de001b502ffc1da2c396b8b2a5612bd1",
        "candidates": ["cand_5bd5c9b01562", "cand_556f99f43c9a"],
        "elements": ["e_84ca65c6", "e_bc961bb3"], "cardinality": 2, "confidence": "HIGH",
    },
    "co-sem-112": {
        "taxonomy": "widget-label-purpose-mismatch",
        "contract": "c521b5a916d2438f410078f0b2261df457bd8eba023dc4a4a7f362191a14efba",
        "assessment": "8cc4672c127708d69d1633238b189585378f53c219fa8fbd834113e9630abf82",
        "candidates": ["cand_ea1fa35aaed7", "cand_800c32d2bb81"],
        "elements": ["e_4ef8e9ad", "e_1b93087a"], "cardinality": 2, "confidence": "HIGH",
    },
    "co-sem-129": {
        "taxonomy": "aria-state-mismatch",
        "contract": "ad617b9c35700200d7ff35518cee52e89637027aaedccc1109c67600f61d5401",
        "assessment": "33b467110430c70e2294c71a076404272cfd983df888bac70a83488367e63cf7",
        "candidates": ["cand_7d7e8ddf4cd5"], "elements": ["e_6d616c0a"],
        "cardinality": 1, "confidence": "HIGH",
    },
    "co-sem-139": {
        "taxonomy": "video-captions-inaccurate",
        "contract": "e3634c6629c0b100ebc2117ad447cf4a74668012c21444ea27d1b4149706e68d",
        "assessment": "86db35fbe646f446c536fa79ae55353c947ec04fecfa94fdf1300bd7f1db70e0",
        "candidates": ["cand_3002abff7684"], "elements": ["e_c9312d54", "e_9b2559d7"],
        "cardinality": 1, "confidence": "MODERATE",
    },
}


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _documents(case_id: str) -> tuple[dict, dict, dict, dict, dict, Path, dict]:
    index = _json(INDEX)
    item = index["cases"][case_id]
    proposal = _json(ROOT / item["proposal"]["path"])
    mapping = _json(ROOT / item["mapping"]["path"])
    manifest = _json(ROOT / item["manifest"]["path"])
    cohort = _json(ROOT / item["cohort"]["path"])
    reviewed = ROOT / item["contract"]["reviewed_path"]
    assessment = _json(ROOT / item["semantic_assessment"]["path"])
    return index, proposal, mapping, manifest, cohort, reviewed, assessment


def _validate_case(case_id: str, index: dict, proposal: dict, mapping: dict,
                   manifest: dict, cohort: dict, reviewed: Path,
                   assessment: dict) -> None:
    expected = EXPECTED[case_id]
    item = index["cases"][case_id]
    assert index["case_ids"] == CASES
    assert item["taxonomy"] == proposal["taxonomy"] == expected["taxonomy"]
    assert item["contract"]["sha256"] == proposal["contract"]["sha256"] == expected["contract"]
    assert _sha(reviewed) == expected["contract"]
    assert reviewed.read_bytes() == (ROOT / item["contract"]["pending_path"]).read_bytes()
    assert item["semantic_assessment"]["sha256"] == expected["assessment"] == _sha(
        ROOT / item["semantic_assessment"]["path"])
    assert proposal["formal_semantic_assessment"]["sha256"] == expected["assessment"]
    assert proposal["formal_semantic_assessment"]["semantic_judgment"] == "EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION"
    assert proposal["formal_semantic_assessment"]["confidence"] == expected["confidence"]
    assert proposal["formal_semantic_assessment"]["approval_recommendation"] == "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS"
    assert proposal["formal_semantic_assessment"]["provenance"] == assessment["assessment_provenance"]
    assert proposal["case_specific_evidence"]["clean_behavior"] == assessment["clean_behavior"]
    assert proposal["case_specific_evidence"]["seeded_behavior"] == assessment["seeded_behavior"]
    evidence = proposal["evidence_results"]
    assert evidence["retained_candidate_ids"] == item["candidate_ids"] == expected["candidates"]
    assert evidence["semantic_element_ids"] == item["semantic_element_ids"] == expected["elements"]
    assert evidence["candidate_cardinality"] == expected["cardinality"]
    assert evidence["expected_clean_cardinality"] == evidence["actual_clean_cardinality"] == 0
    assert evidence["expected_seeded_cardinality"] == evidence["actual_seeded_cardinality"] == expected["cardinality"]
    assert evidence["clean_recovery"] == "0/0"
    assert evidence["seeded_recovery"] == f"{expected['cardinality']}/{expected['cardinality']}"
    assert evidence["graph_requirement"] == "not_required"
    assert evidence["transition_validation"] == "NOT_APPLICABLE"
    assert evidence["destination_isolation"] == "NOT_APPLICABLE"
    assert proposal["scenario"]["graph_transition"] is None
    assert mapping["status"] == "inactive"
    assert mapping["accepted_current_policy_membership"] == 253
    assert mapping["case_evidence"] == evidence
    assert manifest["cases"] == [{
        "case_id": case_id,
        "contract": item["contract"]["reviewed_path"].removeprefix("extension/artifact_validation/"),
        "clean_run": f"versioned-observed-runs/checkout-four-approval-v1/{case_id}/clean",
        "seeded_run": f"versioned-observed-runs/checkout-four-approval-v1/{case_id}/seeded",
    }]
    assert cohort["case_ids"] == [case_id]
    assert proposal["record_status"] == "pending-formal-decision"
    assert not proposal["affirmative_formal_review_decision_recorded"]
    assert not proposal["active_policy_acceptance_performed"]
    assert proposal["formal_contract_review"] == {
        "status": "pending-separate-authorization-and-decision", "decision": None,
        "reviewer_identity": None, "signature": None, "review_completed_on": None,
    }
    if case_id == "co-sem-139":
        assert proposal["provenance_limitations"]["supervisor_transcript_reference_only"] is True
        assert proposal["provenance_limitations"]["independent_audio_transcription_performed"] is False
        assert proposal["provenance_limitations"]["independent_audio_verification_claimed"] is False
        assert proposal["provenance_limitations"]["reference_claim_scope"] == (
            "Contradiction with the supplied benchmark narration transcript, "
            "not independently verified spoken audio."
        )


def test_exact_membership_and_artifact_digests() -> None:
    index = _json(INDEX)
    assert index["case_ids"] == CASES
    assert index["case_count"] == 4
    assert index["approval_counts"] == {"authoritative_pass": 0, "pending_formal_decision": 4}
    for case_id in CASES:
        item = index["cases"][case_id]
        for key in ("proposal", "cohort", "manifest", "mapping"):
            assert _sha(ROOT / item[key]["path"]) == item[key]["sha256"]
        documents = _documents(case_id)
        _validate_case(case_id, *documents)


@pytest.mark.parametrize("case_id", CASES)
def test_focused_materialization_and_production_contract_validation(case_id: str, tmp_path: Path) -> None:
    item = _json(INDEX)["cases"][case_id]
    artifact_root = tmp_path / "artifacts"
    artifact_root.mkdir()
    result = materialize_observed_evidence(ROOT / item["mapping"]["path"], artifact_root)
    assert result["status"] == "PASS"
    assert len(result["runs"]) == 2
    output = tmp_path / "reports"
    summary = validate_manifest(
        ROOT / item["manifest"]["path"], artifact_root, {case_id},
        output_dir=output, graph_requirements_path=GRAPH_REQUIREMENTS,
    )
    assert summary["case_count"] == 1
    assert summary["cases"] == {case_id: "PASS"}
    report = _json(output / f"{case_id}.json")
    assert report["batch_status"] == "PASS"
    assert report["transition"]["status"] == "NOT_APPLICABLE"
    assert report["destination_isolation"]["status"] == "NOT_APPLICABLE"


@pytest.mark.parametrize("case_id", ["co-sem-097", "co-sem-112"])
def test_reciprocal_proposals_reject_candidate_omission(case_id: str) -> None:
    index, proposal, mapping, manifest, cohort, reviewed, assessment = _documents(case_id)
    proposal = copy.deepcopy(proposal)
    proposal["evidence_results"]["retained_candidate_ids"].pop()
    with pytest.raises(AssertionError):
        _validate_case(case_id, index, proposal, mapping, manifest, cohort, reviewed, assessment)


def test_tab_proposal_rejects_wrong_controlled_panel() -> None:
    case_id = "co-sem-112"
    index, proposal, mapping, manifest, cohort, reviewed, assessment = _documents(case_id)
    proposal = copy.deepcopy(proposal)
    proposal["case_specific_evidence"]["seeded_behavior"]["desk_accessories_tab"]["aria_controls"] = "wrong-panel"
    with pytest.raises(AssertionError):
        _validate_case(case_id, index, proposal, mapping, manifest, cohort, reviewed, assessment)


def test_locale_proposal_rejects_lost_peer_state_contradiction() -> None:
    case_id = "co-sem-129"
    index, proposal, mapping, manifest, cohort, reviewed, assessment = _documents(case_id)
    proposal = copy.deepcopy(proposal)
    proposal["case_specific_evidence"]["seeded_behavior"]["spanish_aria_pressed"] = "false"
    with pytest.raises(AssertionError):
        _validate_case(case_id, index, proposal, mapping, manifest, cohort, reviewed, assessment)


@pytest.mark.parametrize("mutation", ["confidence", "audio-claim"])
def test_caption_proposal_rejects_overstated_provenance(mutation: str) -> None:
    case_id = "co-sem-139"
    index, proposal, mapping, manifest, cohort, reviewed, assessment = _documents(case_id)
    proposal = copy.deepcopy(proposal)
    if mutation == "confidence":
        proposal["formal_semantic_assessment"]["confidence"] = "HIGH"
    else:
        proposal["provenance_limitations"]["independent_audio_verification_claimed"] = True
    with pytest.raises(AssertionError):
        _validate_case(case_id, index, proposal, mapping, manifest, cohort, reviewed, assessment)


@pytest.mark.parametrize("mutation", ["contract", "assessment", "duplicate-candidate"])
def test_wrong_digest_and_duplicate_ownership_are_rejected(mutation: str) -> None:
    case_id = "co-sem-129"
    index, proposal, mapping, manifest, cohort, reviewed, assessment = _documents(case_id)
    index = copy.deepcopy(index)
    proposal = copy.deepcopy(proposal)
    if mutation == "contract":
        proposal["contract"]["sha256"] = "0" * 64
    elif mutation == "assessment":
        proposal["formal_semantic_assessment"]["sha256"] = "0" * 64
    else:
        proposal["evidence_results"]["retained_candidate_ids"] = ["cand_5bd5c9b01562"]
    with pytest.raises(AssertionError):
        _validate_case(case_id, index, proposal, mapping, manifest, cohort, reviewed, assessment)


def test_policy_approval_inventory_and_co_sem_092_are_preserved() -> None:
    index = _json(INDEX)
    plan = _json(PACKAGE / "current-policy-validation-plan.json")
    status = _json(PACKAGE / "implemented-current-policy-status.json")
    requirements = _json(GRAPH_REQUIREMENTS)
    all_approvals = sorted(PACKAGE.glob("checkout-co-sem-*-review.json"), key=lambda path: path.name)
    prospective = [path for path in all_approvals if path.stem.removeprefix("checkout-").removesuffix("-review") in CASES]
    approvals = [path for path in all_approvals if path not in prospective]
    assert len(plan["active_manifests"]) == 141
    assert status["implemented_case_count"] == 253
    assert status["status_counts"] == {
        "PASS": 251, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0,
    }
    assert len(requirements["cases"]) == 35
    assert len(all_approvals) == 107
    assert len(prospective) == 4
    assert len(approvals) == 103
    inventory = "".join(f"{path.name}\t{_sha(path)}\n" for path in approvals).encode()
    assert hashlib.sha256(inventory).hexdigest() == index["predecessor_approval_inventory"]["inventory_sha256"]
    for case_id in CASES:
        assert f"checkout-{case_id}-reviewed-proposal-manifest.json" not in plan["active_manifests"]
        assert (PACKAGE / f"checkout-{case_id}-review.json").is_file()
    assert "checkout-co-sem-092-reviewed-proposal-manifest.json" not in plan["active_manifests"]
    assert not (PACKAGE / "checkout-co-sem-092-review.json").exists()
    assert index["predecessor_approval_inventory"]["approved_inactive_checkout_count"] == 29
    assert index["prospective_inventory_if_all_pass"] == {
        "checkout_authoritative_approvals": 107,
        "approved_inactive_checkout_cases": 33,
        "active_cases": 253,
    }


def test_checkpoint_json_and_documentation_boundaries() -> None:
    index = _json(INDEX)
    readme = ROOT / index["readme"]["path"]
    test_module = ROOT / index["test_module"]["path"]
    assert _sha(readme) == index["readme"]["sha256"]
    assert test_module.is_file()
    text = readme.read_text(encoding="utf-8")
    assert "MODERATE confidence" in text
    assert "independent audio transcription" in text.lower()
    assert "pending-formal-decision" in text
    assert "preparation is not approval" in text
    for path in [INDEX, readme, test_module]:
        assert not any(byte < 32 and byte not in {9, 10, 13} for byte in path.read_bytes())
