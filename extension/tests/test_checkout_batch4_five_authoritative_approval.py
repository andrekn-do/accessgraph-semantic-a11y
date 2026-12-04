from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
CHECKPOINT = PACKAGE / (
    "review-evidence/checkout-batch4-five-authoritative-approval/"
    "checkpoint-index.json")
README = CHECKPOINT.parent / "README.md"
PREPARATION = PACKAGE / (
    "review-evidence/checkout-batch4-five-approval-preparation/"
    "checkpoint-index.json")
GRAPH_REQUIREMENTS = PACKAGE / "graph-validation-requirements.json"
PLAN = PACKAGE / "current-policy-validation-plan.json"
STATUS = PACKAGE / "implemented-current-policy-status.json"

CASES = ["co-sem-027", "co-sem-089", "co-sem-102", "co-sem-103", "co-sem-104"]
EXPECTED = {
    "co-sem-027": {
        "taxonomy": "link-text-mismatch",
        "candidate": "cand_25d9625c1eed",
        "element": "e_bd63f685",
        "contract": "8de438b6cac5f10ba1653bba735b375d020459a2ac9796d17f1f94de8f34bc0f",
        "proposal": "b3f8ec2a73dbcb11cbf1211735db6d1ec0be9975d60ed0bbab03b734f435858f",
        "assessment": "82133c52c93393fe2965ee8c5147ce4ebcf0f28b5b890f2c7b2c576e1b3dcca3",
        "review": "1f106127ca8b1c1e13fa4862589761ab323ffd71adde6f574eeea1bf5425d8cc",
        "confidence": "HIGH",
    },
    "co-sem-089": {
        "taxonomy": "button-label-mismatch",
        "candidate": "cand_fe645c58a91c",
        "element": "e_42938aaf",
        "contract": "5f03d2f41efcbe2b28035b8b612e631770fdd04a8011b2f2d7636b9460891296",
        "proposal": "4f543119f872ae9bf898cc073bab88cb5a32e4867e3f2eff4d6fa8abe9f751d4",
        "assessment": "c47a25a8f1680c2f935c3c4988d2e1f869441c5f80f01b78dabc167c4b78334c",
        "review": "6f4bda3ed38806b3d89d4dccf5d80c13e24072e4c0d2d1117a8d30b16f2dbecf",
        "confidence": "MODERATE",
    },
    "co-sem-102": {
        "taxonomy": "link-text-mismatch",
        "candidate": "cand_7dda73bffe32",
        "element": "e_ba5b7c56",
        "contract": "740a9a218f27addda6aa9b46567fa527ebc8c4281363b89a1d0b32c9c7db506c",
        "proposal": "f29e00973dd51ca66d066cb496ccb849b00fb461b26dcb1f1180d34dfa49c6ac",
        "assessment": "177895be11c92a04be24adc1adccc6c2a2f62f7cab970e63f0fbaac874458ae9",
        "review": "88b026067bbe8bdc7cae24cfd085e9bcd8c3a2b0c0853a29ac85f30fe988af1c",
        "confidence": "HIGH",
    },
    "co-sem-103": {
        "taxonomy": "button-label-mismatch",
        "candidate": "cand_113eac03307e",
        "element": "e_8079e32f",
        "contract": "158a6a334c588825a0f38ac39309d19984817cd56194a9f981b531c8c3dac5c9",
        "proposal": "1de5e9b29761428497858678f4e8488912bef42245f11f102f03bcb13eec4d8c",
        "assessment": "d42cb09fb7e68b5a8772a1b0f218777d555f87d078ae12104a0064e6b16c791b",
        "review": "ec113a738c2748a6e5402642eea12cf075bcdcd9831217a794903032e3ef5608",
        "confidence": "HIGH",
    },
    "co-sem-104": {
        "taxonomy": "button-label-mismatch",
        "candidate": "cand_6424c2229c4d",
        "element": "e_12d0953f",
        "contract": "cf50345b05b8e92cc53f3b6d87eed98a5d0f09e8fa19e4adb2962d2a297a9c7e",
        "proposal": "1e18890ec3d1cbfd583fb25117a1cd70faa59340d6eed8e9cca4430f12bcc064",
        "assessment": "9d8a981f045e898161602939dab78dda4b64df10d24f153ba47434f53d91ea50",
        "review": "d596d71a20b66a0bb47a2d2ab4954d973d45ff0953bece823ec271bd3d6bbd99",
        "confidence": "HIGH",
    },
}
PREDECESSOR_INVENTORY_SHA256 = (
    "f4897a5e7f7587549862081ed07d3ce0646de4147421ef15460ea09a568b49fa")
GRAPH_REQUIREMENTS_SHA256 = (
    "68c27a97fa1a60f5ef68f0895f420287e0765395c19c659deca5ac3e3e1c64c9")


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _case_id(path: Path) -> str:
    return path.stem.removeprefix("checkout-").removesuffix("-review")


def _reviews() -> list[dict]:
    return [_json(PACKAGE / f"checkout-{case_id}-review.json") for case_id in CASES]


def _validate_review(case_id: str, review: dict) -> None:
    checkpoint = _json(CHECKPOINT)
    preparation = _json(PREPARATION)
    item = checkpoint["cases"][case_id]
    expected = EXPECTED[case_id]
    source = review["source_binding"]
    evidence = review["evidence_binding"]
    assessment = evidence["semantic_assessment"]
    graph = evidence["graph_binding"]

    assert review["schema_version"] == "artifact-contract-review-v1"
    assert review["cohort"] == f"checkout-{case_id}-reviewed"
    assert review["verdict"] == "PASS"
    assert review["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
    assert review["semantic_justification"] == item["semantic_justification"]
    assert review["reviewed_contracts"] == [{
        "case_id": case_id, "sha256": expected["contract"]}]
    assert source["candidate_id"] == expected["candidate"]
    assert source["candidate_ids"] == [expected["candidate"]]
    assert source["semantic_element_id"] == expected["element"]
    assert source["candidate_identity_scope"] == "case-and-run-local"
    assert source["application_tree"] == (
        checkpoint["frozen_application_source"]["git_tree"])
    assert source["review_checkpoint_commit"] == (
        checkpoint["source_approval_preparation"]["commit"])
    assert source["review_checkpoint_tree"] == (
        checkpoint["source_approval_preparation"]["tree"])
    assert source["review_checkpoint_index_sha256"] == (
        checkpoint["source_approval_preparation"]["index_sha256"])
    assert evidence["proposal_sha256"] == expected["proposal"]
    assert evidence["semantic_assessment_sha256"] == expected["assessment"]
    assert evidence["mapping_sha256"] == preparation["cases"][case_id][
        "mapping"]["sha256"]
    assert evidence["taxonomy"] == expected["taxonomy"]
    assert evidence["semantic_element_id"] == expected["element"]
    assert evidence["clean_recovery"] == "0/1"
    assert evidence["seeded_recovery"] == "1/1"
    assert evidence["candidate_cardinality"] == 1
    assert evidence["contract_validation"] == "PASS"
    assert evidence["mutation_isolation"] == "PASS"
    assert evidence["dom_isolation"] == evidence["ax_isolation"] == "PASS"
    assert evidence["transition_validation"] == "PASS"
    assert evidence["destination_validation"] == "PASS"
    assert evidence["required_graph_check_not_applicable"] is False
    assert assessment["semantic_judgment"] == "EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION"
    assert assessment["evidence_sufficiency"] == "SUFFICIENT"
    assert assessment["confidence"] == expected["confidence"]
    assert assessment["approval_recommendation"] == (
        "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS")
    assert review["formal_assessment_provenance"] == {
        "kind": "model-generated-evidence-review",
        "path": item["semantic_assessment"]["path"],
        "sha256": expected["assessment"],
        "agent_label": "Codex",
        "independent_human_confirmation": False,
        "llm_provider_confirmation": False,
        "seeded_evidence_consulted": True,
        "clean_first_claimed": False,
        "confidence": expected["confidence"],
    }
    graph_requirement = evidence["graph_requirement_binding"]
    assert graph_requirement["case_id"] == case_id
    assert graph_requirement["requirements_sha256"] == GRAPH_REQUIREMENTS_SHA256
    assert graph_requirement["requirement_count"] == 35
    assert graph_requirement["strategy"] == "paired_transition_invariants"
    assert graph_requirement["production_manifest_compatibility"] == "PASS"
    assert graph["required"] is True
    assert graph["technical_status"] == "PASS"
    assert graph["required_check_not_applicable"] is False
    assert graph["source"] == preparation["cases"][case_id]["graph_binding"][
        "source"]
    assert graph["destination_references"] == item["graph_binding"][
        "destination_references"]
    assert review["approval_boundary"] == {
        "active_policy_selected": False,
        "activation_authorized": False,
        "accepted_current_policy_membership": 233,
    }
    assert "reviewer_identity" not in review
    assert "signature" not in review
    findings = "\n".join(review["findings"])
    for text in (
        "Seeded evidence was consulted",
        "no clean-first",
        "not LLM confirmation",
        "No independent human accessibility-expert",
        expected["candidate"],
        expected["element"],
    ):
        assert text in findings


def _validate_review_set(reviews: list[dict]) -> None:
    identities = [review["reviewed_contracts"][0]["case_id"] for review in reviews]
    assert identities == CASES
    assert len(identities) == len(set(identities)) == 5
    for case_id, review in zip(CASES, reviews, strict=True):
        _validate_review(case_id, review)


def test_exact_membership_schema_and_record_identities() -> None:
    checkpoint = _json(CHECKPOINT)
    assert checkpoint["schema_version"] == (
        "checkout-batch4-five-authoritative-approval-v1")
    assert checkpoint["case_ids"] == CASES
    assert checkpoint["case_count"] == 5
    assert checkpoint["status"] == (
        "prospective-authoritative-pass-pending-independent-review")
    for case_id in CASES:
        review_path = PACKAGE / f"checkout-{case_id}-review.json"
        assert _sha(review_path) == EXPECTED[case_id]["review"]
        assert checkpoint["cases"][case_id]["review"]["sha256"] == (
            EXPECTED[case_id]["review"])
    _validate_review_set(_reviews())


def test_graph_requirements_and_eight_reference_bindings() -> None:
    checkpoint = _json(CHECKPOINT)
    requirements = _json(GRAPH_REQUIREMENTS)
    assert _sha(GRAPH_REQUIREMENTS) == GRAPH_REQUIREMENTS_SHA256
    assert len(requirements["cases"]) == 35
    by_case = {item["case_id"]: item for item in requirements["cases"]}
    assert set(CASES) <= set(by_case)
    refs: set[str] = set()
    for case_id in CASES:
        review = _json(PACKAGE / f"checkout-{case_id}-review.json")
        graph = review["evidence_binding"]["graph_binding"]
        requirement = by_case[case_id]
        if case_id == "co-sem-027":
            assert graph["destination_references"] is None
            assert requirement["destination_relation"] == "equivalent"
            assert graph["production_manifest_compatibility"] == (
                "PASS_WITH_COMMITTED_AUTHORITATIVE_REQUIREMENT")
        else:
            assert graph["destination_references"] == requirement[
                "destination_references"]
            current = set(graph["destination_references"].values())
            assert len(current) == 2 and refs.isdisjoint(current)
            refs.update(current)
    assert len(refs) == 8
    assert checkpoint["graph_summary"] == {
        "authoritative_requirement_count": 35,
        "prepared_case_requirement_count": 5,
        "equivalent_destination_cases": ["co-sem-027"],
        "independent_destination_reference_cases": [
            "co-sem-089", "co-sem-102", "co-sem-103", "co-sem-104"],
        "independent_destination_reference_count": 8,
        "required_check_not_applicable_count": 0,
    }


def test_case_specific_reasoning_and_moderate_confidence_are_preserved() -> None:
    checkpoint = _json(CHECKPOINT)
    for case_id in CASES:
        item = checkpoint["cases"][case_id]
        assert item["semantic_reasoning"]
        assert item["strongest_alternative_interpretation"]
        assert item["alternative_resolution"]["ruled_out"] is True
    moderate = _json(PACKAGE / "checkout-co-sem-089-review.json")
    findings = "\n".join(moderate["findings"])
    assert moderate["evidence_binding"]["semantic_assessment"]["confidence"] == (
        "MODERATE")
    assert "shipping and delivery are related concepts" in findings
    assert "no estimate or range" in findings


def test_predecessor_and_prospective_approval_inventory() -> None:
    checkpoint = _json(CHECKPOINT)
    current_prospective = {"co-sem-097", "co-sem-112", "co-sem-129", "co-sem-139"}
    approvals = sorted((path for path in PACKAGE.glob("checkout-co-sem-*-review.json")
                        if _case_id(path) not in current_prospective), key=lambda p: p.name)
    prospective = [path for path in approvals if _case_id(path) in CASES]
    predecessor = [path for path in approvals if _case_id(path) not in CASES]
    assert len(approvals) == 103
    assert len(prospective) == 5
    assert len(predecessor) == 98
    inventory = "".join(
        f"{path.name}\t{_sha(path)}\n" for path in predecessor).encode("utf-8")
    assert hashlib.sha256(inventory).hexdigest() == PREDECESSOR_INVENTORY_SHA256
    assert checkpoint["predecessor_approval_inventory"][
        "committed_checkout_approval_count"] == 98
    assert checkpoint["prospective_inventory"] == {
        "checkout_authoritative_approvals": 103,
        "batch4_authoritative_approvals": 20,
        "unresolved_batch4_cases": ["co-sem-092"],
        "committed_before_separate_authorization": False,
    }
    assert not (PACKAGE / "checkout-co-sem-092-review.json").exists()


@pytest.mark.parametrize(
    "mutation",
    [
        "wrong-case", "wrong-taxonomy", "wrong-candidate", "wrong-element",
        "wrong-contract", "wrong-assessment", "duplicate", "co-sem-092",
        "invalid-graph-membership", "wrong-reference-owner", "missing-provenance",
    ],
)
def test_invalid_authoritative_review_bindings_are_rejected(mutation: str) -> None:
    reviews = copy.deepcopy(_reviews())
    if mutation == "wrong-case":
        reviews[0]["reviewed_contracts"][0]["case_id"] = "co-sem-999"
    elif mutation == "wrong-taxonomy":
        reviews[0]["evidence_binding"]["taxonomy"] = "button-label-mismatch"
    elif mutation == "wrong-candidate":
        reviews[0]["source_binding"]["candidate_id"] = "cand_wrong"
    elif mutation == "wrong-element":
        reviews[0]["source_binding"]["semantic_element_id"] = "e_wrong"
    elif mutation == "wrong-contract":
        reviews[0]["reviewed_contracts"][0]["sha256"] = "0" * 64
    elif mutation == "wrong-assessment":
        reviews[0]["evidence_binding"]["semantic_assessment_sha256"] = "0" * 64
    elif mutation == "duplicate":
        reviews[-1] = copy.deepcopy(reviews[0])
    elif mutation == "co-sem-092":
        reviews[-1]["reviewed_contracts"][0]["case_id"] = "co-sem-092"
    elif mutation == "invalid-graph-membership":
        reviews[0]["evidence_binding"]["graph_requirement_binding"]["case_id"] = (
            "co-sem-092")
    elif mutation == "wrong-reference-owner":
        reviews[1]["evidence_binding"]["graph_binding"][
            "destination_references"]["clean"] = (
                "checkout-co-sem-102-clean-shipping")
    else:
        reviews[0]["formal_assessment_provenance"] = {}
    with pytest.raises(AssertionError):
        _validate_review_set(reviews)


def test_policy_selection_and_historical_boundaries_are_preserved() -> None:
    checkpoint = _json(CHECKPOINT)
    preparation = _json(PREPARATION)
    plan = _json(PLAN)
    status = _json(STATUS)
    assert len(plan["active_manifests"]) == 141
    assert status["implemented_case_count"] == 253
    assert status["status_counts"] == {
        "PASS": 251, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2,
        "UNCONTRACTED": 0,
    }
    for case_id in CASES:
        manifest = Path(preparation["cases"][case_id]["manifest"]["path"])
        assert manifest.name in plan["active_manifests"]
        assert checkpoint["cases"][case_id]["active_policy_selected"] is False
    assert "checkout-co-sem-092-reviewed-proposal-manifest.json" not in (
        plan["active_manifests"])


def test_checkpoint_documentation_and_json_are_clean() -> None:
    checkpoint = _json(CHECKPOINT)
    content = README.read_text(encoding="utf-8")
    assert checkpoint["readme"]["sha256"] == _sha(README)
    assert "prospective inventory of 103" in content
    assert "MODERATE confidence" in content
    assert "co-sem-027" in content and "co-sem-092" in content
    assert "do not activate" in content.lower()
    for path in [CHECKPOINT, README, *(
            PACKAGE / f"checkout-{case_id}-review.json" for case_id in CASES)]:
        assert {byte for byte in path.read_bytes()
                if byte < 32 and byte not in {9, 10, 13}} == set()
