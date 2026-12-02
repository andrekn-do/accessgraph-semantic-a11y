from __future__ import annotations

import copy
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension/artifact_validation"
CHECKPOINT = PACKAGE / "review-evidence/checkout-batch4-group2-provisional"
CASES = {
  "co-sem-047": ("heading-not-descriptive", "cand_2804963c2532", "e_dcf0d55b"),
  "co-sem-091": ("heading-not-descriptive", "cand_4c257b9bc9b0", "e_70df8cb5"),
  "co-sem-094": ("heading-not-descriptive", "cand_0864f2e3c245", "e_dcf0d55b"),
  "co-sem-116": ("landmark-purpose-mismatch", "cand_e745925b2c8c", "e_4ff67b81"),
  "co-sem-117": ("landmark-purpose-mismatch", "cand_1fd8be7b223a", "e_6b9b0279"),
}
H1_PATH = "testid:route-cart>div[0]>h1[0]>#text[0]"
PARAGRAPH_PATH = "testid:route-cart>div[0]>p[0]>#text[0]"


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> tuple[int, int, str]:
  files = sorted((path for path in root.rglob("*") if path.is_file()),
                 key=lambda path: path.relative_to(root).as_posix())
  records = [
    {"path": path.relative_to(root).as_posix(), "sha256": _sha(path)}
    for path in files
  ]
  tree = hashlib.sha256(json.dumps(
    records, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
  return len(files), sum(path.stat().st_size for path in files), tree


def _case(case_id: str) -> tuple[dict, dict, Path, Path]:
  item = _json(CHECKPOINT / "checkpoint-index.json")["cases"][case_id]
  contract = _json(ROOT / item["contract"]["path"])
  runs = CHECKPOINT / "observed-runs-v1" / case_id
  return item, contract, runs / "clean", runs / "seeded"


def _candidate_errors(item: dict, expected: tuple[str, str, str]) -> list[str]:
  taxonomy, candidate_id, element_id = expected
  candidate = item.get("candidate", {})
  errors = []
  if item.get("taxonomy") != taxonomy:
    errors.append("taxonomy")
  if candidate.get("ids") != [candidate_id]:
    errors.append("candidate identity")
  if candidate.get("semantic_element_id") != element_id:
    errors.append("semantic element identity")
  if candidate.get("expected_cardinality") != 1:
    errors.append("expected cardinality")
  if candidate.get("raw_match_cardinality") != 1:
    errors.append("raw cardinality")
  if candidate.get("unique_candidate_cardinality") != 1:
    errors.append("logical cardinality")
  if candidate.get("clean_recovery") != "0/1" or candidate.get("seeded_recovery") != "1/1":
    errors.append("recovery")
  return errors


def test_checkpoint_membership_provenance_and_inactive_boundaries() -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")
  assert index["case_ids"] == list(CASES)
  assert index["case_count"] == 5
  assert index["readme_sha256"] == _sha(CHECKPOINT / "README.md")
  assert index["source_packages"]["acquisition"]["package_manifest_sha256"] == (
    "30efdcbb1f8ff34ab72271c7e02bc64ef2dff363b05b70e5654e5162a6641417")
  assert index["source_packages"]["original_offline_validation"]["package_manifest_sha256"] == (
    "2da084d612df4a49553ebe59a303cc311cd6648143a43b59d8d68dcb29b33740")
  assert index["source_packages"]["corrected_recovery"]["package_manifest_sha256"] == (
    "5ad973fcd7b0f3a3288316149a11abbb792ef9943cd9cdc33b30156d1a6bf2f1")
  assert index["shared_clean"] == {
    "profile": "checkout-clean-v1",
    "route": "/cart",
    "scenario": "CO-S002",
    "state": "state_0001",
    "physical_run_tree_sha256": "4a3ca077850c8568c389da251163b91d2d6ce8d327e523b0886de35f83d4c86d",
    "physical_acquisition_count": 1,
    "bounded_per_case_copies": 5,
    "reason": "existing validator and review conventions consume per-case clean/seeded run directories",
  }
  assert index["boundaries"] == {
    "formal_approvals_created": False,
    "active_policy_modified": False,
    "production_validator_modified": False,
    "llm_judgment_performed": False,
  }


@pytest.mark.parametrize("case_id", CASES)
def test_contract_identity_bounded_evidence_and_positive_validation(case_id: str) -> None:
  item, contract, clean, seeded = _case(case_id)
  assert _sha(ROOT / item["contract"]["path"]) == item["contract"]["sha256"]
  assert _candidate_errors(item, CASES[case_id]) == []
  assert contract["schema_version"] == "artifact-isolation-contract-v1"
  assert contract["draft_review"]["status"] == "review-pending"
  assert contract["draft_review"]["formal_approval_created"] is False
  assert contract["draft_review"]["preparation_validation"] == {
    "status": "PASS",
    "source": "verified-checkout-batch4-group2-offline-and-corrections-v1",
    "dom_isolation": "PASS",
    "ax_isolation": "PASS",
  }
  for side, run in (("clean", clean), ("seeded", seeded)):
    retained = item["retained_runs"][side]
    assert _inventory(run) == (
      retained["file_count"], retained["size_bytes"], retained["tree_sha256"])
  report = validate_case(clean, seeded, contract_from_dict(contract))
  assert report["overall_status"] == Status.PASS.value, report
  assert report["dom_isolation_result"]["status"] == Status.PASS.value
  assert report["ax_isolation_result"]["status"] == Status.PASS.value
  assert report["unexpected_differences"] == []


def test_case_specific_targets_and_recovery_corrections_are_preserved() -> None:
  cases = _json(CHECKPOINT / "checkpoint-index.json")["cases"]
  c047 = _json(ROOT / cases["co-sem-047"]["contract"]["path"])
  expected = c047["effects"][0]["value"]["expected_candidate"]
  assert expected["selection_reason"] == "heading_with_section_context_evidence"
  assert c047["states"][0]["dom_differences"][0]["path"] == H1_PATH

  c091 = _json(ROOT / cases["co-sem-091"]["contract"]["path"])
  assert c091["effects"][0]["value"]["expected_candidate"]["text"] == "Shipping address"
  assert cases["co-sem-091"]["candidate"]["ids"] == ["cand_4c257b9bc9b0"]

  c116 = _json(ROOT / cases["co-sem-116"]["contract"]["path"])
  assert c116["states"][0]["dom_differences"] == [{
    "clean": "Checkout routes", "field": "aria-label", "kind": "attribute",
    "path": "testid:checkout-benchmark-app>header[0]>nav[0]",
    "seeded": "Checkout progress",
  }]

  c117 = _json(ROOT / cases["co-sem-117"]["contract"]["path"])
  assert c117["states"][0]["dom_differences"] == [
    {"clean": None, "field": "aria-label", "kind": "attribute",
     "path": "testid:checkout-progress", "seeded": "Order totals"},
    {"clean": "checkout-progress-heading", "field": "aria-labelledby",
     "kind": "attribute", "path": "testid:checkout-progress", "seeded": None},
  ]


def test_co_sem_094_requires_one_candidate_and_both_coordinated_effects() -> None:
  item, contract, clean, seeded = _case("co-sem-094")
  assert contract["draft_review"]["preparation_method"] == "coordinated-manual-contract-v1"
  assert item["candidate"]["unique_candidate_cardinality"] == 1
  assert item["candidate"]["authoritative_effect_count"] == 2
  assert item["coordination"]["both_effects_required"] is True
  assert item["coordination"]["subtree_authorization"] is False
  assert [entry["path"] for entry in contract["states"][0]["dom_differences"]] == [
    H1_PATH, PARAGRAPH_PATH]
  assert [effect["subject_id"] for effect in contract["effects"]] == [
    "checkout.cart.pageHeading", "checkout.cart.pageSummary"]
  assert validate_case(clean, seeded, contract_from_dict(contract))["overall_status"] == "PASS"


@pytest.mark.parametrize(
  ("label", "path", "wrong_value"),
  (
    ("missing h1 mutation", H1_PATH, None),
    ("missing paragraph mutation", PARAGRAPH_PATH, None),
    ("wrong h1 text", H1_PATH, "Weather forecast"),
    ("wrong paragraph text", PARAGRAPH_PATH, "Unrelated cart introduction."),
  ),
)
def test_co_sem_094_contract_rejects_missing_or_wrong_effect(
  label: str, path: str, wrong_value: str | None,
) -> None:
  _, contract, clean, seeded = _case("co-sem-094")
  changed = copy.deepcopy(contract)
  if wrong_value is None:
    changed["states"][0]["dom_differences"] = [
      item for item in changed["states"][0]["dom_differences"] if item["path"] != path]
  else:
    difference = next(
      item for item in changed["states"][0]["dom_differences"] if item["path"] == path)
    difference["seeded"] = wrong_value
  report = validate_case(clean, seeded, contract_from_dict(changed))
  assert report["overall_status"] != "PASS", label


@pytest.mark.parametrize(
  ("label", "old", "new"),
  (
    ("incorrect heading paragraph relationship",
     "<p>Browse featured products and update the cart summary.</p>",
     "<div>Browse featured products and update the cart summary.</div>"),
    ("paragraph reparenting",
     "<p>Browse featured products and update the cart summary.</p>",
     "<aside><p>Browse featured products and update the cart summary.</p></aside>"),
    ("unrelated heading mutation", ">Cart items<", ">Products<"),
    ("separate unrelated paragraph mutation",
     "Review selected products before entering checkout details.",
     "Unrelated paragraph mutation."),
  ),
)
def test_co_sem_094_rejects_relationship_and_unrelated_dom_changes(
  tmp_path: Path, label: str, old: str, new: str,
) -> None:
  _, contract, clean_source, seeded_source = _case("co-sem-094")
  clean = tmp_path / "clean"
  seeded = tmp_path / "seeded"
  shutil.copytree(clean_source, clean)
  shutil.copytree(seeded_source, seeded)
  dom = seeded / "states/state_0001/dom.html"
  content = dom.read_text(encoding="utf-8")
  assert old in content, label
  dom.write_text(content.replace(old, new, 1), encoding="utf-8")
  report = validate_case(clean, seeded, contract_from_dict(contract))
  assert report["overall_status"] == "FAIL", label


def test_co_sem_094_rejects_wrong_candidate_cardinality_identity_and_state() -> None:
  item, contract, clean, seeded = _case("co-sem-094")
  expected = CASES["co-sem-094"]

  wrong_id = copy.deepcopy(item)
  wrong_id["candidate"]["ids"] = ["cand_unrelated"]
  assert "candidate identity" in _candidate_errors(wrong_id, expected)

  duplicate = copy.deepcopy(item)
  duplicate["candidate"]["unique_candidate_cardinality"] = 2
  assert "logical cardinality" in _candidate_errors(duplicate, expected)

  wrong_state = copy.deepcopy(contract)
  wrong_state["states"][0]["clean_state"] = "state_0000"
  wrong_state["states"][0]["seeded_state"] = "state_0000"
  report = validate_case(clean, seeded, contract_from_dict(wrong_state))
  assert report["overall_status"] != "PASS"


def test_json_control_bytes_and_active_policy_exclusion() -> None:
  added_text = [CHECKPOINT / "README.md", CHECKPOINT / "checkpoint-index.json"]
  added_text.extend(ROOT / _json(CHECKPOINT / "checkpoint-index.json")["cases"][case_id]["contract"]["path"]
                    for case_id in CASES)
  for path in added_text:
    data = path.read_bytes()
    assert not any(byte < 32 and byte not in {9, 10, 13} for byte in data), path
    if path.suffix == ".json":
      json.loads(data.decode("utf-8"))

  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  active = set()
  for relative in plan["active_manifests"]:
    manifest = _json(PACKAGE / relative)
    active.update(item["case_id"] for item in manifest["cases"])
  assert not active & set(CASES)
  for case_id in CASES:
    assert not (PACKAGE / f"checkout-{case_id}-review.json").exists()
