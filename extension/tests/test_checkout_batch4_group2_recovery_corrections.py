from __future__ import annotations

import copy
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from extension.tools import artifact_isolation, prepare_checkout_batch
from src.analysis.evaluation import seeded_scorer


REPOSITORY = Path(__file__).resolve().parents[2]
SPEC = (
  REPOSITORY
  / "extension/artifact_validation/batch-specs/checkout-21-graph-preparation-v1.json"
)
REGISTRY = REPOSITORY / "benchmarks/registry/benchmark-case-registry.json"
ACQUISITION = Path(
  r"D:\Thesis\checkpoint-reviews\accessgraph-checkout-batch4-group2-cart-acquisition-02b792e-v1"
)
OFFLINE = Path(
  r"D:\Thesis\checkpoint-reviews\accessgraph-checkout-batch4-group2-cart-offline-02b792e-v1"
)
ACQUISITION_MANIFEST_SHA256 = (
  "30efdcbb1f8ff34ab72271c7e02bc64ef2dff363b05b70e5654e5162a6641417"
)
OFFLINE_MANIFEST_SHA256 = (
  "2da084d612df4a49553ebe59a303cc311cd6648143a43b59d8d68dcb29b33740"
)
DOM_PATHS_094 = {
  "testid:route-cart>div[0]>h1[0]>#text[0]",
  "testid:route-cart>div[0]>p[0]>#text[0]",
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8-sig"))


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _declarations(case_id: str) -> tuple[dict, dict]:
  planned = next(item for item in _json(SPEC)["cases"] if item["case_id"] == case_id)
  registry = artifact_isolation.load_benchmark_registry(REGISTRY)
  variant = next(
    item for item in registry["variants"] if item["variant_id"] == case_id)
  return planned, variant


def _candidate(case_id: str, candidate_id: str) -> dict:
  path = (
    OFFLINE / "payload/candidate-recovery" / case_id
    / "seeded-candidates/candidates.jsonl"
  )
  for line in path.read_text(encoding="utf-8").splitlines():
    value = json.loads(line)
    if value.get("candidate_id") == candidate_id:
      return value
  raise AssertionError(f"candidate {candidate_id} not found for {case_id}")


def _summaries(case_id: str) -> dict[str, dict]:
  root = OFFLINE / "payload/candidate-recovery" / case_id
  return {
    side: {
      "counts": _json(root / f"{side}-score/seeded_recovery_summary.json")["counts"],
      "path": str(root / f"{side}-score/seeded_recovery_summary.json"),
    }
    for side in ("clean", "seeded")
  }


def _require_external_packages() -> None:
  if not ACQUISITION.is_dir() or not OFFLINE.is_dir():
    pytest.skip("verified Checkout Batch 4 Group 2 packages are not available")
  assert _sha256(ACQUISITION / "package-files.sha256") == (
    ACQUISITION_MANIFEST_SHA256)
  assert _sha256(OFFLINE / "package-files.sha256") == OFFLINE_MANIFEST_SHA256


def test_co_sem_047_uses_exact_emitted_selection_reason_and_cart_context() -> None:
  _require_external_packages()
  planned, variant = _declarations("co-sem-047")
  candidate = _candidate("co-sem-047", "cand_2804963c2532")

  assert planned["expected_candidate_cardinality"] == 1
  assert variant["expected_candidate"]["selection_reason"] == (
    "heading_with_section_context_evidence")
  assert candidate["selection_reason"] == [
    "heading_with_section_context_evidence"]
  assert candidate["state_id"] == "state_0001"
  assert candidate["primary_element_ref"]["element_id"] == "e_dcf0d55b"
  assert candidate["evidence"]["primary"]["heading"] == {
    "element_id": "e_dcf0d55b",
    "tag": "h1",
    "role": None,
    "selector": "h1:nth-of-type(1)",
    "text": "Products",
    "level": 1,
    "accessible_name": "Products",
  }
  page = candidate["evidence"]["supporting"]["page"]
  assert page["title"] == "Cart | Brightlane Checkout"
  assert "/cart" in page["url"]
  assert "Cart summary" in page["body_text_sample"]
  assert seeded_scorer._candidate_matches_expected_evidence(
    candidate, variant["expected_evidence"])
  prepare_checkout_batch._verify_target_candidate(
    "co-sem-047", planned, variant, _summaries("co-sem-047"), "state_0001")


def test_co_sem_094_declares_one_candidate_and_two_mandatory_effects() -> None:
  _require_external_packages()
  planned, variant = _declarations("co-sem-094")
  candidate = _candidate("co-sem-094", "cand_0864f2e3c245")

  assert planned["expected_candidate_cardinality"] == 1
  assert planned["drafting_feasibility"] == "MANUAL_CONTRACT_REQUIRED"
  assert len(variant["mutation_targets"]) == 2
  assert variant["mutation_targets"] == [
    {"mutation_property": "visible_text", "subject": "checkout.cart.pageHeading"},
    {"mutation_property": "visible_text", "subject": "checkout.cart.pageSummary"},
  ]
  assert candidate["selection_reason"] == [
    "heading_with_section_context_evidence"]
  assert candidate["primary_element_ref"]["element_id"] == "e_dcf0d55b"
  assert seeded_scorer._candidate_matches_expected_evidence(
    candidate, variant["expected_evidence"])
  prepare_checkout_batch._verify_target_candidate(
    "co-sem-094", planned, variant, _summaries("co-sem-094"), "state_0001")

  mapping = _json(OFFLINE / "payload/target-mapping/co-sem-094.json")
  assert mapping["actual_matched_candidate_count"] == 1
  assert mapping["authoritative_effect_count"] == 2
  assert {item["path"] for item in mapping["actual_dom_differences"]} == DOM_PATHS_094
  report = _json(OFFLINE / "payload/isolation/co-sem-094-strict-isolation.json")
  assert report["overall_status"] == "PASS"
  assert report["dom_isolation_result"]["status"] == "PASS"
  assert report["ax_isolation_result"]["status"] == "PASS"


def test_co_sem_094_declared_cardinality_still_rejects_two_matches() -> None:
  _require_external_packages()
  planned, variant = _declarations("co-sem-094")
  summaries = _summaries("co-sem-094")
  summaries["seeded"]["counts"]["matched_candidates"] = 2
  with pytest.raises(ValueError, match="declared cardinality"):
    prepare_checkout_batch._verify_target_candidate(
      "co-sem-094", planned, variant, summaries, "state_0001")


@pytest.mark.parametrize(
  ("mutation", "value"),
  (
    ("missing-heading", "Cart"),
    ("wrong-heading", "Weather forecast"),
    ("missing-paragraph", "Review cart items and quantity controls."),
    ("wrong-paragraph", "Unrelated cart introduction."),
  ),
)
def test_co_sem_094_candidate_evidence_rejects_missing_or_wrong_effect(
  mutation: str,
  value: str,
) -> None:
  _require_external_packages()
  _, variant = _declarations("co-sem-094")
  candidate = copy.deepcopy(_candidate("co-sem-094", "cand_0864f2e3c245"))
  if mutation.endswith("heading"):
    heading = candidate["evidence"]["primary"]["heading"]
    heading["text"] = value
    heading["accessible_name"] = value
  else:
    samples = candidate["evidence"]["supporting"]["heading_scope"][
      "sampled_items"]
    paragraph = next(item for item in samples if item["kind"] == "paragraph")
    paragraph["text"] = value
  primary = candidate["evidence"]["primary"]["heading"]
  assert not all((
    seeded_scorer._element_matches_expected(
      primary, variant["expected_evidence"], record=candidate),
    seeded_scorer._candidate_matches_expected_evidence(
      candidate, variant["expected_evidence"]),
  ))


def test_co_sem_094_candidate_evidence_rejects_wrong_paragraph_relationship() -> None:
  _require_external_packages()
  _, variant = _declarations("co-sem-094")
  candidate = copy.deepcopy(_candidate("co-sem-094", "cand_0864f2e3c245"))
  samples = candidate["evidence"]["supporting"]["heading_scope"]["sampled_items"]
  paragraph = next(item for item in samples if item["kind"] == "paragraph")
  paragraph["kind"] = "unrelated_text"
  assert not seeded_scorer._candidate_matches_expected_evidence(
    candidate, variant["expected_evidence"])


@pytest.mark.parametrize(
  ("label", "old", "new"),
  (
    ("missing heading", ">Products<", ">Cart<"),
    ("missing paragraph", "Browse featured products and update the cart summary.",
     "Review cart items and quantity controls."),
    ("wrong heading", ">Products<", ">Weather forecast<"),
    ("wrong paragraph", "Browse featured products and update the cart summary.",
     "Unrelated cart introduction."),
    ("unrelated heading", ">Cart items<", ">Products<"),
  ),
)
def test_co_sem_094_strict_isolation_rejects_incomplete_or_unrelated_dom(
  tmp_path: Path,
  label: str,
  old: str,
  new: str,
) -> None:
  _require_external_packages()
  clean_source = ACQUISITION / "payload/clean/cart"
  seeded_source = ACQUISITION / "payload/seeded/co-sem-094"
  clean = tmp_path / "clean"
  seeded = tmp_path / "seeded"
  shutil.copytree(clean_source, clean)
  shutil.copytree(seeded_source, seeded)
  dom = seeded / "states/state_0001/dom.html"
  content = dom.read_text(encoding="utf-8")
  assert old in content, label
  dom.write_text(content.replace(old, new, 1), encoding="utf-8")
  model = _json(
    OFFLINE / "payload/isolation/co-sem-094-observed-comparison-model.json")
  report = artifact_isolation.validate_case(
    clean, seeded, artifact_isolation.contract_from_dict(model))
  assert report["overall_status"] == "FAIL", label


def test_co_sem_094_strict_isolation_rejects_paragraph_reparenting(
  tmp_path: Path,
) -> None:
  _require_external_packages()
  clean = tmp_path / "clean"
  seeded = tmp_path / "seeded"
  shutil.copytree(ACQUISITION / "payload/clean/cart", clean)
  shutil.copytree(ACQUISITION / "payload/seeded/co-sem-094", seeded)
  dom = seeded / "states/state_0001/dom.html"
  content = dom.read_text(encoding="utf-8")
  paragraph = "<p>Browse featured products and update the cart summary.</p>"
  assert paragraph in content
  content = content.replace(paragraph, f"<aside>{paragraph}</aside>", 1)
  dom.write_text(content, encoding="utf-8")
  model = _json(
    OFFLINE / "payload/isolation/co-sem-094-observed-comparison-model.json")
  report = artifact_isolation.validate_case(
    clean, seeded, artifact_isolation.contract_from_dict(model))
  assert report["overall_status"] == "FAIL"
