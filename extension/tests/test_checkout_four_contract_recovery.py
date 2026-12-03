from __future__ import annotations

import copy
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.transformed_references import tree_sha256


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension/artifact_validation"
CHECKPOINT = PACKAGE / "review-evidence/checkout-four-contract-recovery"
CONTRACTS = PACKAGE / "contracts/checkout-four-contract-recovery-review-pending"
CASE_IDS = ("co-sem-097", "co-sem-112", "co-sem-129", "co-sem-139")


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> tuple[int, int, str]:
  files = sorted(path for path in root.rglob("*") if path.is_file())
  return len(files), sum(path.stat().st_size for path in files), tree_sha256(root)


def _case(case_id: str) -> tuple[dict, dict, Path, Path]:
  item = _json(CHECKPOINT / "checkpoint-index.json")["cases"][case_id]
  contract = _json(ROOT / item["contract"]["path"])
  runs = CHECKPOINT / "observed-runs-v1" / case_id
  return item, contract, runs / "clean", runs / "seeded"


def _matched_candidates(summary: dict) -> list[dict]:
  assert len(summary["results"]) == 1
  return summary["results"][0]["matched_candidates"]


def _media_binding_errors(
  contract: dict, clean_context: dict, seeded_context: dict,
) -> list[str]:
  binding = contract["draft_review"]["media_evidence_binding"]
  errors: list[str] = []
  clean_video = clean_context["videos"][0]
  seeded_video = seeded_context["videos"][0]
  clean_track = clean_video["tracks"][0]
  seeded_track = seeded_video["tracks"][0]
  if clean_video["source_src"] != binding["media_source"]:
    errors.append("clean media source")
  if seeded_video["source_src"] != binding["media_source"]:
    errors.append("seeded media source")
  if (clean_track["cue_count"], seeded_track["cue_count"]) != (
      binding["cue_count"], binding["cue_count"]):
    errors.append("cue count")
  clean_cue = clean_track["cues"][binding["cue_index"]]
  seeded_cue = seeded_track["cues"][binding["cue_index"]]
  expected_common = (binding["cue_index"], binding["start_time"], binding["end_time"])
  if (clean_cue["index"], clean_cue["start_time"], clean_cue["end_time"]) != expected_common:
    errors.append("clean cue timing")
  if (seeded_cue["index"], seeded_cue["start_time"], seeded_cue["end_time"]) != expected_common:
    errors.append("seeded cue timing")
  if clean_cue["text"] != binding["clean_text"]:
    errors.append("clean cue text")
  if seeded_cue["text"] != binding["seeded_text"]:
    errors.append("seeded cue text")
  files = {
    "media": ROOT / "benchmarks/local-spas/checkout-flow/public/media/brightlane-checkout-walkthrough.mp4",
    "clean track": ROOT / "benchmarks/local-spas/checkout-flow/public/media/brightlane-checkout-walkthrough.en.vtt",
    "seeded track": ROOT / "benchmarks/local-spas/checkout-flow/public/media/brightlane-checkout-walkthrough.co-sem-139.en.vtt",
    "reference transcript": ROOT / binding["reference_transcript_path"],
    "reference provenance": ROOT / binding["reference_provenance_path"],
    "reference configuration": ROOT / binding["reference_configuration_path"],
  }
  digests = {
    "media": binding["media_sha256"],
    "clean track": binding["clean_track_sha256"],
    "seeded track": binding["seeded_track_sha256"],
    "reference transcript": binding["reference_transcript_sha256"],
    "reference provenance": binding["reference_provenance_sha256"],
    "reference configuration": binding["reference_configuration_sha256"],
  }
  for label, path in files.items():
    if _sha(path) != digests[label]:
      errors.append(f"{label} digest")
  return errors


def test_checkpoint_membership_boundaries_and_pending_review_status() -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")
  assert index["case_ids"] == list(CASE_IDS)
  assert index["case_count"] == 4
  assert index["status"] == "pending-independent-technical-review"
  assert index["readme_sha256"] == _sha(CHECKPOINT / "README.md")
  assert index["review_proposal"] == {
    "kind": "technical-contract-review",
    "status": "pending-contract-review",
    "requested_scope": "technical-contract-validity-only",
    "semantic_assessment_performed": False,
    "authoritative_approval_created": False,
    "active_policy_selection_created": False,
  }
  assert index["boundaries"]["seeded_evidence_consulted"] is True
  for key in (
      "clean_first_provenance_claimed", "browser_acquisition_performed",
      "candidate_generation_performed", "production_scoring_performed",
      "llm_judgment_performed", "formal_semantic_assessment_performed",
      "formal_approval_created", "active_policy_modified",
      "production_validator_modified", "graph_requirement_created"):
    assert index["boundaries"][key] is False


@pytest.mark.parametrize("case_id", CASE_IDS)
def test_contract_identity_evidence_integrity_and_positive_validation(case_id: str) -> None:
  item, contract, clean, seeded = _case(case_id)
  assert _sha(ROOT / item["contract"]["path"]) == item["contract"]["sha256"]
  assert contract["schema_version"] == "artifact-isolation-contract-v1"
  assert contract["case_id"] == case_id
  assert contract["application"] == "checkout-flow"
  assert contract["profile"] == item["authoritative_source"]["profile"]
  assert contract["draft_review"]["status"] == "review-pending"
  assert contract["draft_review"]["formal_approval_created"] is False
  assert contract["draft_review"]["unresolved_expectations"] == []
  derived = contract["draft_review"]["derived_from"]
  assert derived["clean_profile"] == item["authoritative_source"]["clean_profile"]
  assert derived["seeded_profile"] == item["authoritative_source"]["profile"]
  assert contract["transition"] is None
  for role, run in (("clean", clean), ("seeded", seeded)):
    retained = item["retained_runs"][role]
    assert _inventory(run) == (
      retained["file_count"], retained["size_bytes"], retained["tree_sha256"])
  report = validate_case(clean, seeded, contract_from_dict(contract))
  assert report["overall_status"] == Status.PASS.value, report
  assert report["provenance"]["status"] == Status.PASS.value
  assert report["dom_isolation_result"]["status"] == Status.PASS.value
  assert report["ax_isolation_result"]["status"] == Status.PASS.value
  assert report["transition"]["status"] == Status.NOT_APPLICABLE.value
  assert report["destination_isolation"]["status"] == Status.NOT_APPLICABLE.value
  assert report["unexpected_differences"] == []
  assert report["missing_evidence"] == []


@pytest.mark.parametrize("case_id", CASE_IDS)
def test_candidate_recovery_identity_and_exact_cardinality(case_id: str) -> None:
  item, contract, _, _ = _case(case_id)
  candidate = item["candidate"]
  clean_path = CHECKPOINT / candidate["clean_summary_path"]
  seeded_path = CHECKPOINT / candidate["seeded_summary_path"]
  assert _sha(clean_path) == candidate["clean_summary_sha256"]
  assert _sha(seeded_path) == candidate["seeded_summary_sha256"]
  clean = _json(clean_path)
  seeded = _json(seeded_path)
  assert clean["counts"]["matched_candidates"] == candidate["clean_actual_cardinality"] == 0
  assert seeded["counts"]["matched_candidates"] == candidate["seeded_actual_cardinality"]
  assert candidate["clean_expected_cardinality"] == 0
  assert candidate["seeded_expected_cardinality"] == len(candidate["ids"])
  matched = _matched_candidates(seeded)
  assert [entry["candidate_id"] for entry in matched] == candidate["ids"]
  assert [entry["element_id"] for entry in matched] == candidate["semantic_element_ids"][:len(matched)]
  binding = contract["draft_review"]["candidate_binding"]
  assert binding["candidate_ids"] == candidate["ids"]
  assert binding["expected_clean_cardinality"] == candidate["clean_expected_cardinality"]
  assert binding["expected_seeded_cardinality"] == candidate["seeded_expected_cardinality"]


def test_coordinated_contracts_bind_both_targets_and_reciprocal_values() -> None:
  _, images, _, _ = _case("co-sem-097")
  assert images["mutation_targets"] == [
    "product-image-prod-desk-lamp", "product-image-prod-notebook-set"]
  image_diffs = images["states"][0]["dom_differences"]
  assert len(image_diffs) == 2
  assert image_diffs[0]["clean"] == image_diffs[1]["seeded"]
  assert image_diffs[0]["seeded"] == image_diffs[1]["clean"]

  _, tabs, _, _ = _case("co-sem-112")
  assert tabs["mutation_targets"] == [
    "product-category-tab-desk-accessories",
    "product-category-tab-office-supplies"]
  tab_diffs = tabs["states"][0]["dom_differences"]
  assert len(tab_diffs) == 2
  assert tab_diffs[0]["clean"] == tab_diffs[1]["seeded"]
  assert tab_diffs[0]["seeded"] == tab_diffs[1]["clean"]


def test_locale_state_remains_english_while_pressed_states_swap() -> None:
  item, contract, clean, seeded = _case("co-sem-129")
  assert item["state"]["document_language"] == "en"
  diffs = contract["states"][0]["dom_differences"]
  assert [(diff["field"], diff["clean"], diff["seeded"]) for diff in diffs] == [
    ("aria-pressed", "true", "false"),
    ("aria-pressed", "false", "true"),
  ]
  for run in (clean, seeded):
    context = _json(run / "states/state_0000/accessibility_context.json")
    assert context["page"]["document_lang"] == "en"
    assert context["page"]["html_lang"] == "en"
    assert context["page"]["title"] == "Products | Brightlane Checkout"


def test_caption_timing_structure_and_authoritative_reference_binding() -> None:
  item, contract, clean, seeded = _case("co-sem-139")
  clean_context = _json(clean / "states/state_0000/accessibility_context.json")
  seeded_context = _json(seeded / "states/state_0000/accessibility_context.json")
  assert _media_binding_errors(contract, clean_context, seeded_context) == []
  assert contract["draft_review"]["media_evidence_binding"]["reference_source"] == (
    "supervisor_provided")
  assert item["media_binding"]["reference_kind"] == "narration_transcript"


def _copied_runs(tmp_path: Path, case_id: str) -> tuple[dict, Path, Path]:
  _, contract, clean_source, seeded_source = _case(case_id)
  clean = tmp_path / "clean"
  seeded = tmp_path / "seeded"
  shutil.copytree(clean_source, clean)
  shutil.copytree(seeded_source, seeded)
  return contract, clean, seeded


def test_image_contract_rejects_one_sided_swap(tmp_path: Path) -> None:
  contract, clean, seeded = _copied_runs(tmp_path, "co-sem-097")
  dom = seeded / "states/state_0000/dom.html"
  content = dom.read_text(encoding="utf-8")
  old = (
    '<img class="product-image" alt="Desk lamp with adjustable brass shade" '
    'width="72" height="72" data-testid="product-image-prod-notebook-set" '
    'src="/notebook-set.svg">')
  new = (
    '<img class="product-image" '
    'alt="Three notebooks with blue, teal, and coral covers" width="72" '
    'height="72" data-testid="product-image-prod-notebook-set" '
    'src="/notebook-set.svg">')
  assert old in content
  dom.write_text(content.replace(old, new, 1), encoding="utf-8")
  report = validate_case(clean, seeded, contract_from_dict(contract))
  assert report["overall_status"] == Status.FAIL.value


def test_tab_contract_rejects_changed_panel_relationship(tmp_path: Path) -> None:
  contract, clean, seeded = _copied_runs(tmp_path, "co-sem-112")
  dom = seeded / "states/state_0000/dom.html"
  content = dom.read_text(encoding="utf-8")
  old = 'aria-controls="office-supplies-panel"'
  assert old in content
  dom.write_text(content.replace(old, 'aria-controls="desk-accessories-panel"', 1), encoding="utf-8")
  report = validate_case(clean, seeded, contract_from_dict(contract))
  assert report["overall_status"] == Status.FAIL.value


def test_locale_contract_rejects_spanish_page_context(tmp_path: Path) -> None:
  contract, clean, seeded = _copied_runs(tmp_path, "co-sem-129")
  dom = seeded / "states/state_0000/dom.html"
  content = dom.read_text(encoding="utf-8")
  assert '<html lang="en">' in content
  dom.write_text(content.replace('<html lang="en">', '<html lang="es">', 1), encoding="utf-8")
  report = validate_case(clean, seeded, contract_from_dict(contract))
  assert report["overall_status"] == Status.FAIL.value


def test_caption_binding_rejects_changed_cue_timing() -> None:
  _, contract, clean, seeded = _case("co-sem-139")
  clean_context = _json(clean / "states/state_0000/accessibility_context.json")
  seeded_context = copy.deepcopy(
    _json(seeded / "states/state_0000/accessibility_context.json"))
  seeded_context["videos"][0]["tracks"][0]["cues"][4]["start_time"] = 13.5
  assert "seeded cue timing" in _media_binding_errors(
    contract, clean_context, seeded_context)


def test_json_control_bytes_whitespace_scope_and_active_policy_exclusion() -> None:
  paths = [CHECKPOINT / "README.md", CHECKPOINT / "checkpoint-index.json"]
  paths.extend(CONTRACTS.glob("*.json"))
  paths.extend(CHECKPOINT.rglob("*.json"))
  for path in paths:
    data = path.read_bytes()
    assert not any(byte < 32 and byte not in {9, 10, 13} for byte in data), path
    if path.suffix == ".json":
      json.loads(data.decode("utf-8"))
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
