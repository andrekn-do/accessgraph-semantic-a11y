from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.materialize_observed_evidence import materialize_observed_evidence
from extension.tools.validate_artifact_contracts import ManifestIntegrityError, validate_manifest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
INDEX = PACKAGE / "review-evidence/checkout-batch4-five-approval-preparation/checkpoint-index.json"
SEMANTIC_INDEX = PACKAGE / "review-evidence/checkout-batch4-six-semantic-assessment/checkpoint-index.json"
GRAPH_REQUIREMENTS = PACKAGE / "graph-validation-requirements.json"
CASES = ["co-sem-027", "co-sem-089", "co-sem-102", "co-sem-103", "co-sem-104"]
EXPECTED = {
    "co-sem-027": ("link-text-mismatch", "cand_25d9625c1eed", "e_bd63f685", "HIGH"),
    "co-sem-089": ("button-label-mismatch", "cand_fe645c58a91c", "e_42938aaf", "MODERATE"),
    "co-sem-102": ("link-text-mismatch", "cand_7dda73bffe32", "e_ba5b7c56", "HIGH"),
    "co-sem-103": ("button-label-mismatch", "cand_113eac03307e", "e_8079e32f", "HIGH"),
    "co-sem-104": ("button-label-mismatch", "cand_6424c2229c4d", "e_12d0953f", "HIGH"),
}
ASSESSMENTS = {
    "co-sem-027": "82133c52c93393fe2965ee8c5147ce4ebcf0f28b5b890f2c7b2c576e1b3dcca3",
    "co-sem-089": "c47a25a8f1680c2f935c3c4988d2e1f869441c5f80f01b78dabc167c4b78334c",
    "co-sem-102": "177895be11c92a04be24adc1adccc6c2a2f62f7cab970e63f0fbaac874458ae9",
    "co-sem-103": "d42cb09fb7e68b5a8772a1b0f218777d555f87d078ae12104a0064e6b16c791b",
    "co-sem-104": "9d8a981f045e898161602939dab78dda4b64df10d24f153ba47434f53d91ea50",
}
REPORTS = {
    "co-sem-089": "49fde91ff5c43f5ab46bfab24dcefe485bfb30e20d47d3ccef3ba2f3854fc3ab",
    "co-sem-102": "7d8021b3d809d9196367f79e606b546205741a0601ab45099e34c0062e17bccd",
    "co-sem-103": "8696b463fc8993e541462f241a590a5bd67c85dfb9b5fca4193551038162ad10",
    "co-sem-104": "8a6130e2ba30ddf0dff5737910ed6eb3f5f9a5b28a7b211eade09a1b059b4753",
}


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value: dict) -> Path:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    return path


def _index() -> dict:
    return _json(INDEX)


def _documents(case_id: str) -> tuple[dict, dict, dict, dict, Path]:
    index = _index()
    item = index["cases"][case_id]
    proposal = _json(ROOT / item["proposal"]["path"])
    mapping = _json(ROOT / item["mapping"]["path"])
    manifest = _json(ROOT / item["manifest"]["path"])
    reviewed = ROOT / item["contract"]["reviewed_path"]
    return index, proposal, mapping, manifest, reviewed


def _validate_binding(case_id: str, index: dict, proposal: dict, mapping: dict,
                      manifest: dict, reviewed: Path) -> None:
    taxonomy, candidate, element, confidence = EXPECTED[case_id]
    item = index["cases"][case_id]
    assert index["case_ids"] == CASES
    assert len(index["case_ids"]) == len(set(index["case_ids"])) == 5
    assert case_id != "co-sem-092"
    assert item["taxonomy"] == proposal["taxonomy"] == taxonomy
    assert item["candidate_id"] == candidate
    assert item["semantic_element_id"] == element
    assert reviewed.is_file()
    assert _sha(reviewed) == item["contract"]["sha256"]
    assert reviewed.read_bytes() == (ROOT / item["contract"]["pending_path"]).read_bytes()
    assert proposal["case_id"] == case_id
    assert proposal["record_status"] == "pending-formal-decision"
    assert proposal["formal_semantic_assessment"]["sha256"] == ASSESSMENTS[case_id]
    assert proposal["formal_semantic_assessment"]["semantic_judgment"] == "EVIDENCE_SUPPORTS_ASSIGNED_VIOLATION"
    assert proposal["formal_semantic_assessment"]["confidence"] == confidence
    assert proposal["formal_semantic_assessment"]["approval_recommendation"] == "APPROVABLE_WITH_DOCUMENTED_LIMITATIONS"
    assert proposal["evidence_results"]["retained_candidate_id"] == candidate
    assert proposal["evidence_results"]["semantic_element_id"] == element
    assert proposal["evidence_results"]["required_graph_check_not_applicable"] is False
    assert mapping["status"] == "inactive"
    assert mapping["accepted_current_policy_membership"] == 233
    assert mapping["case_evidence"]["retained_candidate_id"] == candidate
    assert mapping["case_evidence"]["semantic_element_id"] == element
    assert mapping["graph_binding"]["required_check_not_applicable"] is False
    assert mapping["graph_binding"]["destination_references"] == item["graph_binding"]["destination_references"]
    assert manifest["cases"][0]["case_id"] == case_id
    assert manifest["cases"][0]["contract"] == item["contract"]["reviewed_path"].removeprefix("extension/artifact_validation/")
    assert not proposal["affirmative_formal_review_decision_recorded"]
    assert not proposal["active_policy_acceptance_performed"]


def test_exact_membership_boundaries_and_co_sem_092_exclusion() -> None:
    index = _index()
    assert index["case_ids"] == CASES
    assert index["case_count"] == 5
    assert index["approval_counts"] == {"authoritative_pass": 0, "pending_formal_decision": 5}
    assert index["excluded_cases"]["co-sem-092"] == {
        "semantic_judgment": "INSUFFICIENT_EVIDENCE",
        "raw_evidence_completeness": "SUFFICIENT",
        "semantic_evidence_sufficiency": "INSUFFICIENT",
        "confidence": "LOW",
        "approval_recommendation": "NEEDS_ADDITIONAL_EVIDENCE",
        "reason": "A reasonable general-topic heading interpretation remains unresolved.",
    }
    assert index["predecessor_approval_inventory"]["committed_checkout_approval_count"] == 98
    assert index["predecessor_approval_inventory"]["batch4_approved_inactive_count"] == 15
    assert index["policy_snapshot"] == {
        "active_cases": 233, "selected_manifests": 121, "pass": 231,
        "fail": 0, "insufficient_evidence": 2, "prepared_cases_active": 0,
    }
    assert not (PACKAGE / "checkout-co-sem-092-review.json").exists()


@pytest.mark.parametrize("case_id", CASES)
def test_pending_approval_preparation_is_digest_bound_and_inactive(case_id: str) -> None:
    index, proposal, mapping, manifest, reviewed = _documents(case_id)
    item = index["cases"][case_id]
    for key in ("proposal", "cohort", "manifest", "mapping"):
        assert _sha(ROOT / item[key]["path"]) == item[key]["sha256"]
    _validate_binding(case_id, index, proposal, mapping, manifest, reviewed)
    assert proposal["formal_contract_review"] == {
        "status": "pending-separate-authorization-and-decision",
        "decision": None,
        "reviewer_identity": None,
        "signature": None,
        "review_completed_on": None,
    }
    assert _json(ROOT / item["cohort"]["path"])["case_ids"] == [case_id]


@pytest.mark.parametrize("case_id", CASES)
def test_focused_materialization_and_contract_validation(case_id: str, tmp_path: Path) -> None:
    item = _index()["cases"][case_id]
    artifact_root = tmp_path / case_id
    artifact_root.mkdir()
    result = materialize_observed_evidence(ROOT / item["mapping"]["path"], artifact_root)
    assert result["status"] == "PASS"
    assert len(result["runs"]) == 2
    output_dir = tmp_path / "reports"
    summary = validate_manifest(
        ROOT / item["manifest"]["path"], artifact_root, {case_id},
        output_dir=output_dir,
        graph_reference_root=PACKAGE / "reference-archives/checkout-batch4-four-graph-reference-binding-v1",
        graph_recipes_path=PACKAGE / "checkout-batch4-four-graph-reference-recipes.json",
        graph_requirements_path=GRAPH_REQUIREMENTS,
    )
    assert summary["case_count"] == 1
    assert summary["cases"] == {case_id: "PASS"}
    assert summary["status_counts"] == {
        "PASS": 1, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 0,
        "NOT_APPLICABLE": 0,
    }
    report = _json(output_dir / f"{case_id}.json")
    assert report["batch_status"] == "PASS"
    assert report["transition"]["status"] == "PASS"
    assert report["destination_isolation"]["status"] == "PASS"
    if case_id == "co-sem-027":
        assert case_id not in summary["destination_graph_references"]
        assert report["destination_graph_references"] is None
        assert item["graph_binding"]["production_manifest_compatibility"] == "REQUIRES_AUTHORITATIVE_GRAPH_REQUIREMENT_BEFORE_ACTIVATION"
    else:
        assert set(summary["destination_graph_references"][case_id]) == {"clean", "seeded"}
        assert all(result["status"] == "PASS" for result in summary["destination_graph_references"][case_id].values())


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        ("missing", "declares a graph transition absent from authoritative requirements"),
        ("trigger", "clean destination contradicts authoritative requirements"),
        ("source", "source states contradict authoritative requirements"),
        ("route", "clean destination contradicts authoritative requirements"),
        ("canonical", "clean destination contradicts authoritative requirements"),
        ("relation", "destination relation contradicts authoritative requirements"),
    ],
)
def test_co_sem_027_manifest_rejects_invalid_requirement(
    tmp_path: Path, mutation: str, message: str,
) -> None:
    requirements = _json(GRAPH_REQUIREMENTS)
    requirement = next(
        item for item in requirements["cases"] if item["case_id"] == "co-sem-027")
    if mutation == "missing":
        requirements["cases"].remove(requirement)
    elif mutation == "trigger":
        requirement["clean_destination"]["trigger"]["data_testid"] = "wrong-trigger"
    elif mutation == "source":
        requirement["source"]["clean_state"] = "state_9999"
    elif mutation == "route":
        requirement["clean_destination"]["route"] = "/shipping-information.html"
    elif mutation == "canonical":
        requirement["clean_destination"]["canonical_state"] = "CO-S999"
    else:
        requirement["destination_relation"] = "different"
    requirement_path = _write_json(tmp_path / "requirements.json", requirements)

    with pytest.raises(ManifestIntegrityError, match=message):
        validate_manifest(
            ROOT / _index()["cases"]["co-sem-027"]["manifest"]["path"],
            tmp_path / "unused-artifacts", {"co-sem-027"},
            graph_requirements_path=requirement_path,
        )


def test_committed_semantic_assessments_and_case_specific_reasoning() -> None:
    semantic = _json(SEMANTIC_INDEX)
    for case_id in CASES:
        item = _index()["cases"][case_id]
        path = ROOT / item["semantic_assessment"]["path"]
        assert _sha(path) == ASSESSMENTS[case_id]
        assert semantic["cases"][case_id]["assessment_sha256"] == ASSESSMENTS[case_id]
        assert item["semantic_reasoning"]
        assert item["strongest_alternative_interpretation"]
        assert item["alternative_resolution"]["ruled_out"] is True
    moderate = _index()["cases"]["co-sem-089"]
    assert moderate["semantic_assessment"]["confidence"] == "MODERATE"
    assert "related" in moderate["strongest_alternative_interpretation"].lower()


def test_graph_reference_ownership_and_production_reports() -> None:
    requirements = {item["case_id"]: item for item in _json(GRAPH_REQUIREMENTS)["cases"]}
    index = _index()
    assert index["cases"]["co-sem-027"]["graph_binding"]["mode"] == "equivalent-captured-destination"
    assert index["cases"]["co-sem-027"]["graph_binding"]["destination_references"] is None
    seen: set[str] = set()
    for case_id, report_sha in REPORTS.items():
        binding = index["cases"][case_id]["graph_binding"]
        assert binding["requirement_strategy"] == "paired_transition_invariants"
        assert binding["destination_references"] == requirements[case_id]["destination_references"]
        refs = set(binding["destination_references"].values())
        assert len(refs) == 2 and not seen.intersection(refs)
        seen.update(refs)
        report_path = ROOT / binding["production_report_path"]
        report = _json(report_path)
        assert _sha(report_path) == report_sha == binding["production_report_sha256"]
        assert report["case_id"] == case_id
        assert report["overall_status"] == "PASS"
        assert report["transition"]["status"] == "PASS"
        assert report["destination_isolation"]["status"] == "PASS"
        assert all(value["status"] == "PASS" for value in report["destination_graph_references"].values())
    assert len(seen) == 8


@pytest.mark.parametrize(
    "mutation",
    ["wrong-case", "wrong-taxonomy", "wrong-candidate", "wrong-element",
     "wrong-assessment", "wrong-contract", "duplicate", "co-sem-092",
     "wrong-reference-owner", "premature-active"],
)
def test_invalid_preparation_bindings_are_rejected(mutation: str, tmp_path: Path) -> None:
    case_id = "co-sem-089"
    index, proposal, mapping, manifest, reviewed = _documents(case_id)
    index, proposal, mapping, manifest = map(copy.deepcopy, (index, proposal, mapping, manifest))
    if mutation == "wrong-case":
        proposal["case_id"] = "co-sem-999"
    elif mutation == "wrong-taxonomy":
        proposal["taxonomy"] = "link-text-mismatch"
    elif mutation == "wrong-candidate":
        proposal["evidence_results"]["retained_candidate_id"] = "cand_wrong"
    elif mutation == "wrong-element":
        proposal["evidence_results"]["semantic_element_id"] = "e_wrong"
    elif mutation == "wrong-assessment":
        proposal["formal_semantic_assessment"]["sha256"] = "0" * 64
    elif mutation == "wrong-contract":
        index["cases"][case_id]["contract"]["sha256"] = "0" * 64
    elif mutation == "duplicate":
        index["case_ids"].append(case_id)
    elif mutation == "co-sem-092":
        index["case_ids"][-1] = "co-sem-092"
    elif mutation == "wrong-reference-owner":
        mapping["graph_binding"]["destination_references"]["clean"] = "checkout-co-sem-102-clean-shipping"
    elif mutation == "premature-active":
        mapping["status"] = "active"
    with pytest.raises((AssertionError, FileNotFoundError)):
        _validate_binding(case_id, index, proposal, mapping, manifest, reviewed)


def test_current_policy_selection_and_approval_inventory_are_preserved() -> None:
    plan = _json(PACKAGE / "current-policy-validation-plan.json")
    status = _json(PACKAGE / "implemented-current-policy-status.json")
    index = _index()
    assert len(plan["active_manifests"]) == 174
    assert status["implemented_case_count"] == 286
    assert status["status_counts"] == {
        "PASS": 284, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0,
    }
    current_prospective = {"co-sem-097", "co-sem-112", "co-sem-129", "co-sem-139"}
    approvals = sorted((path for path in PACKAGE.glob("checkout-co-sem-*-review.json")
                        if path.stem.removeprefix("checkout-").removesuffix("-review")
                        not in current_prospective), key=lambda p: p.name)
    assert len(approvals) == 103
    predecessor = [path for path in approvals if path.stem.removeprefix(
        "checkout-").removesuffix("-review") not in CASES]
    assert len(predecessor) == 98
    inventory = "".join(
        f"{path.name}\t{_sha(path)}\n" for path in predecessor).encode("utf-8")
    assert hashlib.sha256(inventory).hexdigest() == index["predecessor_approval_inventory"]["inventory_sha256"]
    for case_id in CASES:
        item = index["cases"][case_id]
        assert (PACKAGE / f"checkout-{case_id}-review.json").is_file()
        assert Path(item["manifest"]["path"]).name in plan["active_manifests"]
    assert "checkout-co-sem-092-reviewed-proposal-manifest.json" not in plan["active_manifests"]
