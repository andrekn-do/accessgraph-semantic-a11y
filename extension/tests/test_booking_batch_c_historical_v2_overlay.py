from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.current_policy_validation import build_combined_manifest
from extension.tools.validate_artifact_contracts import (
  _load_manifest_entries,
  load_expected_case_ids,
  load_graph_validation_requirements,
)


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension/artifact_validation"
OVERLAY = PACKAGE / "contracts/booking-batch-c-v2-review-pending"
BATCH_C = PACKAGE / "review-evidence/booking-14-contract-recovery/batch-c"
V1 = BATCH_C / "reference-binding-recovery"
CASES = {
  "bs-sem-115": ("change-appointment", "schedule", "services"),
  "bs-sem-124": ("confirm-booking", "confirmation", "details"),
}


def _json(path: Path) -> dict:
  return json.loads(path.read_bytes())


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _reference(case_id: str, destination: str) -> str:
  return f"booking-{case_id}-clean-{destination}-historical-v2"


@pytest.mark.parametrize("case_id", CASES)
def test_overlay_loads_only_the_named_contract_with_its_v2_bindings(case_id):
  tracker = V1 / "prospective-tracker.csv"
  requirements = load_graph_validation_requirements(
    OVERLAY / "prospective-graph-requirements.json", tracker,
    PACKAGE / "remaining-case-inventory.json", tracker,
  )
  assert set(requirements) == set(CASES)
  expected = load_expected_case_ids(OVERLAY / f"{case_id}-cohort.json")
  entries = _load_manifest_entries(
    OVERLAY / f"{case_id}-manifest.json", expected, requirements)
  assert expected == {case_id}
  assert len(entries) == 1 and entries[0]["case_id"] == case_id
  prior = {
    row["case_id"]: row for row in
    _json(V1 / "prospective-graph-requirements.json")["cases"]
  }[case_id]
  action, clean, seeded = CASES[case_id]
  references = {
    "clean": _reference(case_id, clean),
    "seeded": _reference(case_id, seeded),
  }
  assert requirements[case_id] == {**prior, "destination_references": references}
  assert entries[0]["destination_references"] == references
  assert entries[0]["contract_path"] == OVERLAY / f"{case_id}.json"
  assert entries[0]["contract_path"].read_bytes() == (
    BATCH_C / "contracts" / f"{case_id}.json").read_bytes()
  for side in ("clean", "seeded"):
    assert requirements[case_id][f"{side}_destination"]["trigger"]["data_testid"] == action
  if case_id == "bs-sem-124":
    assert requirements[case_id]["clean_destination"]["canonical_state"] is None
    assert entries[0]["contract_data"]["transition"]["clean"]["expected_canonical_state"] is None


@pytest.mark.parametrize("case_id", CASES)
def test_production_report_binds_pass_and_retained_candidates(case_id):
  results = _json(OVERLAY / "validation-results.json")
  assert results["cases"] == dict.fromkeys(CASES, "PASS")
  record = next(row for row in results["executions"] if row["case_id"] == case_id)
  assert record["exit_code"] == 0
  path = ROOT / record["report"]["path"]
  assert path == OVERLAY / "reports" / f"{case_id}.json"
  assert _sha(path) == record["report"]["sha256"]
  report = _json(path)
  assert report["batch_status"] == report["overall_status"] == "PASS"
  assert report["case_id"] == case_id
  assert report["unexpected_differences"] == report["missing_evidence"] == []
  assert report["capture_identity"]["status"] == "NOT_APPLICABLE"
  for key in ("provenance", "transition", "dom_isolation_result",
              "ax_isolation_result", "destination_isolation"):
    assert report[key]["status"] == "PASS"
  assert report["destination_isolation"]["reference_comparison"]["status"] == "PASS"
  action, clean, seeded = CASES[case_id]
  for side, destination in (("clean", clean), ("seeded", seeded)):
    comparison = report["destination_isolation"]["reference_comparison"][side]
    assert comparison["status"] == comparison["dom"]["status"] == comparison["ax"]["status"] == "PASS"
    assert comparison["dom"]["unexpected_differences"] == []
    assert comparison["ax"]["snapshots_equal"] is True
    assert report["transition"][side]["trigger"]["data_testid"] == action
    ref = report["destination_graph_references"][side]
    assert ref["reference_id"] == _reference(case_id, destination)
    assert ref["status"] == ref["provenance"]["status"] == "PASS"
    assert ref["source_identity"]["status"] == "PASS"
  assert (record["candidate_recovery"]["clean"], record["candidate_recovery"]["seeded"]) == (0, 1)
  retained = _json(OVERLAY / f"{case_id}.json")["draft_review"]["candidate_binding"]
  assert record["candidate_recovery"]["candidate_id"] == retained["candidate_id"]
  assert record["candidate_recovery"]["element_id"] == retained["semantic_element_ids"][0]


def test_checkpoint_pins_approvals_and_keeps_cases_out_of_active_policy():
  index = _json(OVERLAY / "checkpoint-index.json")
  bound = {ROOT / item["path"]: item["sha256"] for item in index["files"]}
  expected = {p for p in OVERLAY.rglob("*") if p.is_file()} - {OVERLAY / "checkpoint-index.json"}
  assert set(bound) == expected
  for path, digest in bound.items():
    assert _sha(path) == digest
  test_source = index["test_source"]
  assert ROOT / test_source["path"] == Path(__file__).resolve()
  assert test_source["hash_mode"] == "sha256-lf-normalized"
  source = Path(__file__).read_bytes().replace(b"\r\n", b"\n")
  assert hashlib.sha256(source).hexdigest() == test_source["sha256"]
  provenance = _json(OVERLAY / "draft-provenance.json")
  overlay_ids = set()
  for row in provenance["contracts"]:
    case_id = row["case_id"]
    assert _sha(ROOT / row["prior_v1_report"]["path"]) == row["prior_v1_report"]["sha256"]
    for entry in row["reference_approvals"].values():
      rid = entry["reference_id"]
      overlay_ids.add(rid)
      paths = {kind: ROOT / entry[kind]["path"] for kind in ("approval", "proposal")}
      for kind, path in paths.items():
        assert _sha(path) == entry[kind]["sha256"]
      approval, proposal = _json(paths["approval"]), _json(paths["proposal"])
      assert approval["approval_id"] == entry["approval_id"]
      assert approval["reference"]["reference_id"] == proposal["reference_id"] == rid
      assert approval["reference"]["case_id"] == proposal["case_id"] == case_id
      assert approval["decision"]["outcome"] == "APPROVED"
      assert approval["proposal"]["sha256"] == entry["proposal"]["sha256"]
      assert entry["previous_validation"] == "VALID_AUTHORITATIVE_REFERENCE_APPROVAL"
  assert len(overlay_ids) == 4
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  active = {r["case_id"] for r in build_combined_manifest(plan)["cases"]}
  refs = {rid for row in plan["reference_sources"] for rid in row["references"]}
  assert len(active) == 286 and len(plan["active_manifests"]) == 174 and len(refs) == 54
  assert not (set(CASES) | {"co-sem-092"}) & active
  assert not overlay_ids & refs
  requirements = load_graph_validation_requirements()
  assert len(requirements) == 35 and not set(CASES) & requirements.keys()
