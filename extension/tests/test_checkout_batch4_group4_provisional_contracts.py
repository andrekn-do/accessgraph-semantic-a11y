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
CHECKPOINT = PACKAGE / "review-evidence/checkout-batch4-group4-provisional"
CONTRACT = PACKAGE / "contracts/checkout-scaled-batch-review-pending/co-sem-092.json"
DOM_PATH = "id:empty-cart-heading>#text[0]"
CANDIDATE_ID = "cand_1d84f47849cf"
ELEMENT_ID = "e_c61bed2b"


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


def _case() -> tuple[dict, dict, Path, Path]:
  item = _json(CHECKPOINT / "checkpoint-index.json")["cases"]["co-sem-092"]
  runs = CHECKPOINT / "observed-runs-v1/co-sem-092"
  return item, _json(CONTRACT), runs / "clean", runs / "seeded"


def _binding_errors(
  item: dict, contract: dict, clean: Path, seeded: Path,
) -> list[str]:
  candidate = item.get("candidate", {})
  retained = item.get("retained_runs", {})
  binding = contract.get("draft_review", {}).get("candidate_binding", {})
  errors = []
  if item.get("taxonomy") != "heading-not-descriptive":
    errors.append("taxonomy")
  if candidate.get("ids") != [CANDIDATE_ID] or binding.get("candidate_id") != CANDIDATE_ID:
    errors.append("candidate identity")
  if (candidate.get("semantic_element_id") != ELEMENT_ID
      or binding.get("semantic_element_id") != ELEMENT_ID):
    errors.append("semantic element identity")
  if candidate.get("selector") != "h2#empty-cart-heading":
    errors.append("target selector")
  if candidate.get("expected_cardinality") != 1 or candidate.get("actual_logical_cardinality") != 1:
    errors.append("logical cardinality")
  if candidate.get("clean_recovery") != "0/1" or candidate.get("seeded_recovery") != "1/1":
    errors.append("recovery")
  for side, run in (("clean", clean), ("seeded", seeded)):
    if retained.get(side, {}).get("tree_sha256") != _inventory(run)[2]:
      errors.append(f"{side} tree")
  return errors


def test_checkpoint_membership_provenance_and_inactive_boundaries() -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")
  assert index["case_ids"] == ["co-sem-092"]
  assert index["case_count"] == 1
  assert index["readme_sha256"] == _sha(CHECKPOINT / "README.md")
  assert index["workflow_correction_commit"] == "2cc0d0d924e4fbdf799ad9b2d5819847673361e2"
  assert index["boundaries"] == {
    "formal_semantic_assessment_performed": False,
    "formal_approval_created": False,
    "active_policy_modified": False,
    "production_validator_modified": False,
    "llm_judgment_performed": False,
  }
  assert index["source_packages"]["historical_blocked_offline"]["clean_acquisition_exit_code"] == 2
  assert index["source_packages"]["historical_blocked_offline"]["candidate_generation"] == "NOT_RUN"


def test_contract_identity_bounded_evidence_and_positive_validation() -> None:
  item, contract, clean, seeded = _case()
  assert _sha(CONTRACT) == item["contract"]["sha256"]
  assert _binding_errors(item, contract, clean, seeded) == []
  assert contract["schema_version"] == "artifact-isolation-contract-v1"
  assert contract["draft_review"]["status"] == "review-pending"
  assert contract["draft_review"]["formal_approval_created"] is False
  for side, run in (("clean", clean), ("seeded", seeded)):
    retained = item["retained_runs"][side]
    assert _inventory(run) == (
      retained["file_count"], retained["size_bytes"], retained["tree_sha256"])
  report = validate_case(clean, seeded, contract_from_dict(contract))
  assert report["overall_status"] == Status.PASS.value, report
  assert report["dom_isolation_result"]["status"] == Status.PASS.value
  assert report["ax_isolation_result"]["status"] == Status.PASS.value
  assert report["transition"]["status"] == Status.NOT_APPLICABLE.value
  assert report["unexpected_differences"] == []


def test_exact_empty_cart_h2_candidate_context_and_authorization() -> None:
  item, contract, _, _ = _case()
  assert item["state"] == {
    "clean": "state_0002", "seeded": "state_0002", "route": "/cart",
    "canonical_state": "CO-S017", "graph_requirement": "helpful_not_required",
    "transition_validation": "NOT_APPLICABLE",
    "incoming_transition": {"from": "state_0001", "to": "state_0002",
                            "trigger": "cart-decrement-prod-desk-lamp"},
    "clean_graph": {"state_count": 3, "transition_count": 2},
    "seeded_graph": {"state_count": 6, "transition_count": 5},
  }
  assert contract["states"][0]["dom_differences"] == [{
    "clean": "Your cart is empty", "field": "value", "kind": "text",
    "path": DOM_PATH, "seeded": "Cart items",
  }]
  assert contract["states"][0]["ax_replacements"] == [{
    "clean": "  - region \"Your cart is empty\":\n    - heading \"Your cart is empty\" [level=2]",
    "seeded": "  - region \"Cart items\":\n    - heading \"Cart items\" [level=2]",
  }]
  expected = contract["effects"][0]["value"]["expected_candidate"]
  assert (expected["selector_hint"], expected["tag"], expected["level"],
          expected["text"]) == ("h2#empty-cart-heading", "h2", 2, "Cart items")
  assert "candidate_evidence" not in contract["effects"][0]["value"]["expected_evidence"]
  evidence = contract["draft_review"]["candidate_binding"]["recovered_candidate_evidence"]
  scope = evidence["supporting"]["heading_scope"]
  assert [entry["text"] for entry in scope["sampled_items"]] == [
    "Add a product before continuing checkout.", "Browse products"]
  assert evidence["supporting"]["heading_outline"]["window"][1]["element_id"] == ELEMENT_ID
  assert item["authorized_scope"]["not_authorized"]


@pytest.mark.parametrize(
  ("label", "mutate"),
  (
    ("wrong path", lambda value: value["states"][0]["dom_differences"][0].update(path="id:unrelated-heading>#text[0]")),
    ("wrong clean value", lambda value: value["states"][0]["dom_differences"][0].update(clean="Cart")),
    ("wrong seeded value", lambda value: value["states"][0]["dom_differences"][0].update(seeded="Weather forecast")),
    ("wrong state", lambda value: value["states"][0].update(clean_state="state_0001", seeded_state="state_0001")),
    ("wrong route", lambda value: value["states"][0].update(expected_route="/products")),
    ("wrong canonical state", lambda value: value["states"][0].update(expected_canonical_state="CO-S002")),
    ("missing intended mutation", lambda value: value["states"][0].update(dom_differences=[])),
  ),
)
def test_production_validation_rejects_wrong_contract_bindings(label, mutate) -> None:
  _, contract, clean, seeded = _case()
  changed = copy.deepcopy(contract)
  mutate(changed)
  report = validate_case(clean, seeded, contract_from_dict(changed))
  assert report["overall_status"] != Status.PASS.value, label


@pytest.mark.parametrize(
  ("old", "new"),
  (
    ("Add a product before continuing checkout.", "Unrelated empty-cart explanation."),
    (">Cart<", ">Weather forecast<"),
  ),
)
def test_production_validation_rejects_unrelated_dom_mutations(
  tmp_path: Path, old: str, new: str,
) -> None:
  _, contract, clean_source, seeded_source = _case()
  clean = tmp_path / "clean"
  seeded = tmp_path / "seeded"
  shutil.copytree(clean_source, clean)
  shutil.copytree(seeded_source, seeded)
  dom = seeded / "states/state_0002/dom.html"
  content = dom.read_text(encoding="utf-8")
  assert old in content
  dom.write_text(content.replace(old, new, 1), encoding="utf-8")
  assert validate_case(clean, seeded, contract_from_dict(contract))["overall_status"] == Status.FAIL.value


def test_checkpoint_binding_rejects_wrong_candidate_element_and_tree() -> None:
  item, contract, clean, seeded = _case()
  wrong_candidate = copy.deepcopy(item)
  wrong_candidate["candidate"]["ids"] = ["cand_unrelated"]
  assert "candidate identity" in _binding_errors(wrong_candidate, contract, clean, seeded)
  wrong_element = copy.deepcopy(item)
  wrong_element["candidate"]["semantic_element_id"] = "e_unrelated"
  assert "semantic element identity" in _binding_errors(wrong_element, contract, clean, seeded)
  wrong_tree = copy.deepcopy(item)
  wrong_tree["retained_runs"]["clean"]["tree_sha256"] = "0" * 64
  assert "clean tree" in _binding_errors(wrong_tree, contract, clean, seeded)


def test_json_control_bytes_and_active_policy_exclusion() -> None:
  paths = [CHECKPOINT / "README.md", CHECKPOINT / "checkpoint-index.json", CONTRACT]
  paths.extend(path for path in CHECKPOINT.rglob("*.json"))
  for path in paths:
    data = path.read_bytes()
    assert not any(byte < 32 and byte not in {9, 10, 13} for byte in data), path
    if path.suffix == ".json":
      json.loads(data.decode("utf-8"))
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  active = set()
  for relative in plan["active_manifests"]:
    active.update(item["case_id"] for item in _json(PACKAGE / relative)["cases"])
  assert "co-sem-092" not in active
  assert not (PACKAGE / "checkout-co-sem-092-review.json").exists()
