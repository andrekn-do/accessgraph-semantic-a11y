from __future__ import annotations

import hashlib
import json
from pathlib import Path

from extension.tools.artifact_isolation import Status, contract_from_dict
from extension.tools.graph_references import (
  load_graph_reference_recipes,
  validate_graph_reference,
)


ROOT = Path(__file__).resolve().parents[2]
VALIDATION = ROOT / "extension/artifact_validation"
CHECKPOINT = (
  VALIDATION / "review-evidence/booking-14-contract-recovery/batch-c")
PREPARATION = CHECKPOINT / "reference-approval-preparation"
PACKAGE = Path(
  r"D:\Thesis\checkpoint-reviews\accessgraph-booking-batch-c-four-"
  r"destination-references-4c1559c2-v1")
REFERENCE_IDS = (
  "booking-bs-sem-115-clean-schedule",
  "booking-bs-sem-115-clean-services",
  "booking-bs-sem-124-clean-confirmation",
  "booking-bs-sem-124-clean-details",
)
EXPECTED = {
  REFERENCE_IDS[0]: {
    "case": "bs-sem-115", "side": "clean",
    "source": ("/services", "BS-S001"),
    "trigger": "continue-to-schedule",
    "destination": ("/schedule", "BS-S002"),
  },
  REFERENCE_IDS[1]: {
    "case": "bs-sem-115", "side": "seeded",
    "source": ("/confirmation", None),
    "trigger": "book-another-appointment",
    "destination": ("/services", "BS-S001"),
  },
  REFERENCE_IDS[2]: {
    "case": "bs-sem-124", "side": "clean",
    "source": ("/review", "BS-S004"),
    "trigger": "confirm-booking",
    "destination": ("/confirmation", None),
  },
  REFERENCE_IDS[3]: {
    "case": "bs-sem-124", "side": "seeded",
    "source": ("/schedule", "BS-S002"),
    "trigger": "continue-to-details",
    "destination": ("/details", "BS-S003"),
  },
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _proposal(reference_id: str) -> dict:
  return _json(PREPARATION / f"{reference_id}-approval-proposal.json")


def test_external_package_manifest_and_all_62_files_are_exact() -> None:
  manifest_path = PACKAGE / "package-manifest.json"
  manifest = _json(manifest_path)
  assert _sha(manifest_path) == (
    "88e43e2e7bb1eb7c8b6e02cde69b4f9b014dd5147f20457445c1a3f0fda8bea1")
  assert manifest["file_count"] == len(manifest["files"]) == 62
  declared = {item["path"] for item in manifest["files"]}
  actual = {
    path.relative_to(PACKAGE).as_posix()
    for path in PACKAGE.rglob("*") if path.is_file()
  } - {"package-manifest.json", "package-tree.txt"}
  assert actual == declared
  for item in manifest["files"]:
    path = PACKAGE / item["path"]
    assert path.stat().st_size == item["size"]
    assert _sha(path) == item["sha256"]
  tree = "".join(
    f"{item['path']}\t{item['sha256']}\t{item['size']}\n"
    for item in manifest["files"]
  ).encode("utf-8")
  assert hashlib.sha256(tree).hexdigest() == manifest["package_tree_sha256"]
  assert (PACKAGE / "package-tree.txt").read_bytes() == tree


def test_exact_individual_proposal_ownership_and_pending_boundary() -> None:
  paths = sorted(PREPARATION.glob("*-approval-proposal.json"))
  assert tuple(path.name.removesuffix("-approval-proposal.json")
               for path in paths) == REFERENCE_IDS
  proposals = [_json(path) for path in paths]
  assert len({item["reference_id"] for item in proposals}) == 4
  assert len({item["proposal_id"] for item in proposals}) == 4
  for proposal in proposals:
    reference_id = proposal["reference_id"]
    expected = EXPECTED[reference_id]
    assert proposal["schema_version"] == (
      "booking-clean-graph-reference-approval-proposal-v1")
    assert proposal["case_id"] == expected["case"]
    assert proposal["contract_invariant"] == expected["side"]
    assert proposal["application"] == "booking-scheduler"
    assert proposal["profile"] == "booking-clean"
    assert proposal["status"] == {
      "evidence_acquisition": "ACQUIRED",
      "technical_validation": "TECHNICALLY_CHECKED",
      "independent_review": "PASS_WITH_LIMITATIONS",
      "approval_recommendation": "READY_FOR_APPROVAL",
      "authoritative_decision": "PENDING_INDEPENDENT_AUTHORITATIVE_DECISION",
      "active_configuration": "UNCONFIGURED",
    }
    boundary = proposal["approval_boundary"]
    assert boundary["recommendation_is_approval"] is False
    assert boundary["authoritative_approval_created"] is False
    assert boundary["authoritative_approval_id"] is None
    assert boundary["active_reference_registry_modified"] is False
    assert boundary["graph_requirement_activated"] is False
    assert boundary["case_activated"] is False


def test_proposals_bind_package_transitions_and_every_evidence_digest() -> None:
  manifest = _json(PACKAGE / "package-manifest.json")
  digests = {item["path"]: item["sha256"] for item in manifest["files"]}
  for reference_id, expected in EXPECTED.items():
    proposal = _proposal(reference_id)
    run = PACKAGE / proposal["acquisition"]["package_relative_run"]
    base = proposal["acquisition"]["package_relative_run"]
    capture = _json(run / "reference_capture.json")
    metadata = _json(run / "run_metadata.json")
    transition = _json(run / "transitions.json")[0]
    assert metadata["run_id"] == proposal["acquisition"]["run_id"] == reference_id
    assert proposal["transition"]["source"] == {
      "route": expected["source"][0], "canonical_state": expected["source"][1]}
    assert proposal["transition"]["destination"] == {
      "route": expected["destination"][0],
      "canonical_state": expected["destination"][1]}
    assert proposal["transition"]["trigger"]["data_testid"] == expected["trigger"]
    assert (transition["from"], transition["to"]) == ("state_0000", "state_0001")
    assert transition["action"]["primary_trigger"]["data_testid"] == expected["trigger"]
    assert capture["source"]["canonical_state"] == expected["source"][1]
    assert capture["destination"]["canonical_state"] == expected["destination"][1]
    evidence = proposal["evidence"]
    assert evidence["reference_capture_sha256"] == digests[f"{base}/reference_capture.json"]
    assert evidence["run_metadata_sha256"] == digests[f"{base}/run_metadata.json"]
    assert evidence["graph_sha256"] == digests[f"{base}/graph.json"]
    assert evidence["transitions_sha256"] == digests[f"{base}/transitions.json"]
    for state, side in (("state_0000", "source"), ("state_0001", "destination")):
      assert evidence[side]["dom_sha256"] == digests[f"{base}/states/{state}/dom.html"]
      assert evidence[side]["ax_sha256"] == digests[
        f"{base}/states/{state}/aria_snapshot.json"]
      assert evidence[side]["screenshot_sha256"] == digests[
        f"{base}/states/{state}/screenshot.png"]
      assert evidence[side]["metadata_sha256"] == digests[
        f"{base}/states/{state}/metadata.json"]


def test_production_loader_validates_all_four_references() -> None:
  recipes = load_graph_reference_recipes(
    PACKAGE / "payload/acquisition-recipes.json",
    resolution_root=CHECKPOINT / "reference-review",
  )
  assert tuple(recipes) == REFERENCE_IDS
  for reference_id in REFERENCE_IDS:
    contract_data = _json(Path(recipes[reference_id]["_contract_path"]))
    result = validate_graph_reference(
      recipes,
      reference_id,
      PACKAGE / "payload/references",
      contract_from_dict(contract_data),
      contract_data,
      require_contract_declaration=False,
    )
    assert result["status"] == Status.PASS.value, json.dumps(result, indent=2)
    assert result["provenance"]["status"] == Status.PASS.value
    assert result["source_identity"]["status"] == Status.PASS.value
    assert result["transition"]["status"] == Status.PASS.value
    assert result["invariant"]["status"] == Status.PASS.value


def test_confirmation_content_overlap_preserves_distinct_run_ownership() -> None:
  services = _proposal(REFERENCE_IDS[1])
  confirmation = _proposal(REFERENCE_IDS[2])
  for artifact in ("dom_sha256", "ax_sha256", "screenshot_sha256"):
    assert services["evidence"]["source"][artifact] == (
      confirmation["evidence"]["destination"][artifact])
  assert services["acquisition"]["run_tree_sha256"] != (
    confirmation["acquisition"]["run_tree_sha256"])
  assert services["evidence"]["run_metadata_sha256"] != (
    confirmation["evidence"]["run_metadata_sha256"])
  assert services["evidence"]["graph_sha256"] != (
    confirmation["evidence"]["graph_sha256"])


def test_index_digests_json_control_bytes_and_policy_preservation() -> None:
  index = _json(PREPARATION / "checkpoint-index.json")
  assert tuple(index["reference_ids"]) == REFERENCE_IDS
  for reference_id in REFERENCE_IDS:
    entry = index["references"][reference_id]
    assert _sha(ROOT / entry["proposal"]["path"]) == entry["proposal"]["sha256"]
  for item in index["checkpoint_files"]:
    assert _sha(ROOT / item["path"]) == item["sha256"]
  for path in PREPARATION.iterdir():
    if path.is_file():
      data = path.read_bytes()
      assert not any(byte < 32 and byte not in {9, 10, 13} for byte in data)
      if path.suffix == ".json":
        json.loads(data.decode("utf-8"))

  plan = _json(VALIDATION / "current-policy-validation-plan.json")
  status = _json(VALIDATION / "implemented-current-policy-status.json")
  requirements = _json(VALIDATION / "graph-validation-requirements.json")
  assert len(plan["active_manifests"]) == 174
  assert sum(len(item["references"]) for item in plan["reference_sources"]) == 54
  assert len(requirements["cases"]) == 35
  assert status["implemented_case_count"] == 286
  assert status["status_counts"] == {
    "PASS": 284, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0}
  serialized_plan = json.dumps(plan, sort_keys=True)
  serialized_requirements = json.dumps(requirements, sort_keys=True)
  for reference_id in REFERENCE_IDS:
    assert reference_id not in serialized_plan
    assert reference_id not in serialized_requirements
  for case_id in ("bs-sem-115", "bs-sem-124"):
    contract = _json(CHECKPOINT / f"contracts/{case_id}.json")
    review = contract["draft_review"]
    assert review["preparation_validation"]["status"] == (
      Status.INSUFFICIENT_EVIDENCE.value)
    assert review["formal_approval_created"] is False
    assert review["active_policy_selection_created"] is False
