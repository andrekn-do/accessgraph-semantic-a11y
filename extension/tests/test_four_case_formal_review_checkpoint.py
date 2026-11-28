from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath

import pytest

from extension.tools import current_policy_validation
from extension.tools.artifact_isolation import Status, contract_from_dict, validate_case
from extension.tools.materialize_observed_evidence import ObservedEvidenceError, materialize_observed_evidence
from extension.tools.transformed_references import tree_sha256

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension" / "artifact_validation"
CASES = {'fp-sem-036': {'prefix': 'finance',
                'pending': 'finance-review-pending',
                'reviewed': 'finance-fp-sem-036-reviewed',
                'contract': '2fab4ca828308e9377320ff82ec3064caf05045795b086a1c83da27de858a6fe',
                'source_sha': '118051b323e2959aa42f0e5cc1b1f0aa54be74534f2e728b617801f6d2c2fbb2',
                'candidate': 'cand_6675f68fc189',
                'negatives': 20,
                'payload': [682,
                            '33736330ba832d21b538363841585ce33cf94458a035f62dcc473ebe9ec648aa'],
                'route': '/transfer',
                'state': 'FP-S003',
                'focused': 'transfer',
                'clean': [8,
                          326760,
                          'e72647869dc2c71df055431e1204db3b844f06d117c207631bbd1a6735cd67a1'],
                'seeded': [8,
                           328844,
                           '9c30a7b3985eee45b3a0b6e5fdcb398fb1ea70a5e108b8c28f39dc41e5daee04'],
                'complete_clean': [28,
                                   578697,
                                   '71c3fe97420e0715cf6adf2d2145411804296f3b8036743cdcf91d5e5feb582d',
                                   'fce10a9fdde1e1fa1f3883eca733f1094588107fe7483731a0d63fc84c8128ad'],
                'complete_seeded': [79,
                                    693779,
                                    '93b65e39ab7f1277eeabadeb378c4936d9199417b16b7ff18a3434994668b317',
                                    '3e572d74a376d06902d0c07cffd6c8cf58714303189a6b4e1575d5c39edeafc2']},
 'fp-sem-039': {'prefix': 'finance',
                'pending': 'finance-review-pending',
                'reviewed': 'finance-fp-sem-039-reviewed',
                'contract': '970495abd18d226ec30c873764111350e87ebef2f6244d759a46ef6ad5674453',
                'source_sha': '118051b323e2959aa42f0e5cc1b1f0aa54be74534f2e728b617801f6d2c2fbb2',
                'candidate': 'cand_321d1ce99e0b',
                'negatives': 24,
                'payload': [830,
                            '5068ebcd10e3e0736128896464f75878286d7e25b83653581530d3c31764c767'],
                'route': '/transfer',
                'state': 'FP-S003',
                'focused': 'transfer-recipient-name-error',
                'clean': [8,
                          372266,
                          '20bae92566e51504b8d3c272fed214468490834a6755072da874fa4d48d81a29'],
                'seeded': [8,
                           372194,
                           '6654179ef44f853ae199d0a79151b1cdbdb411a498985c529b1aeba9ce3644da'],
                'complete_clean': [28,
                                   415946,
                                   'bed46d04a454e3b34c657f1786a3d9019c17c660d5f49b6419bdf672baf65064',
                                   '2baf5208a3d468361c2db1dc22f6030d5886365bcbe799ed50968be12e04452a'],
                'complete_seeded': [100,
                                    712027,
                                    'f480de48a3e60157e56be84cf5ac8e7eff4f4c47814cd34beb81a6016fa1c574',
                                    '5147a627ac43705dbdb8e33bf6cf04bdc272ba225c50031a504fd7d75503dc05']},
 'cp-sem-077': {'prefix': 'course',
                'pending': 'course-review-pending',
                'reviewed': 'course-cp-sem-077-reviewed',
                'contract': '475d90f01fea4a04484b09987db23b4374679acb62deedba4245ad0d790a68ff',
                'source_sha': 'cef10c92ffc3a28c1166c1ee7afb2b767ed9fcb2a68a50c3268b0515a3a59559',
                'candidate': 'cand_4d506e607769',
                'negatives': 26,
                'payload': [822,
                            'c68036e5bed1f312ad49d98750da9556a9ac22b84722ebc8f99f4df1c05ef09b'],
                'route': '/enroll',
                'state': 'CP-S010',
                'focused': 'enroll',
                'clean': [8,
                          256340,
                          'e3eefb4dd638db249c29877adb6b9a8e76a3aa625fa51772386607135f22661a'],
                'seeded': [8,
                           256353,
                           '4b049b33c2cc9682ce50a82fdb107e9429763fd9cecb2bb30e6a95794187f029'],
                'complete_clean': [28,
                                   386557,
                                   '5a5e323ad7eb256606a5c6f8adc6512308a863acb6697c9294559f11e5da3f5a',
                                   '30df9fb579699487b1dcb6be5844744becd8b7e65de31e84f60e491ca23c15a6'],
                'complete_seeded': [88,
                                    523876,
                                    'e3658641c8086debada4f9bdaa810befb224510ea6a474d33c2d9436aa12519d',
                                    '711a60aa392114eab36824f310339f0df78399055de0248666652a2beac09ea0']},
 'cp-sem-010': {'prefix': 'course',
                'pending': 'course-review-pending',
                'reviewed': 'course-cp-sem-010-reviewed',
                'contract': 'd16de05d4f615f7e4c038d48bd565ccb98039fea87ad0cb996dcaf62a38c9228',
                'source_sha': 'cef10c92ffc3a28c1166c1ee7afb2b767ed9fcb2a68a50c3268b0515a3a59559',
                'candidate': 'cand_c95cdc187393',
                'negatives': 22,
                'payload': [1218,
                            'fc9b3503074a1af912b2f86260a3102bd7cb06f8749afefd2783c4269669fef4'],
                'route': '/grades',
                'state': 'CP-S009',
                'focused': 'grades',
                'clean': [8,
                          292613,
                          '68e8c997969c9c9e3d7280674393de99ca7c7ba4123d0b94df55b6b9d0e50f8a'],
                'seeded': [8,
                           292594,
                           '6d5576b54a3c2502a56b8eb9e2dd418cb9cbf20ab781f4b14acac66709211e81'],
                'complete_clean': [28,
                                   352984,
                                   '7127b2115a3ffaae7ccad7dfebb092afc0944bf3637b437e7770a68d001e07dc',
                                   '175c8127e772cc77c4d5e42813de524761e004856e4e5b74318bcab28bfab6a6'],
                'complete_seeded': [49,
                                    391182,
                                    'a2ebefc0743574d1e00bcea7b882123aa8e1122809c1b4ba6e1ebe759d59c4cc',
                                    '10b487db71dcf2fee60618fbb8740835bab2f64b355065d1b9038b5c50015efc']}}
BATCH_TREE = "ef5bd6d2b0ba792dd4aab107d8a825331a121b8dcadcb284eb8fdaefcf2a5590"
BATCH_SUMMARY = "bb2edc739e98b72ff1b47d036e366d90baaf81ef00e57467c67e55a6c73483fd"
BATCH_MANIFEST = "2125eac26544eb6193f4897b7e6ff1562ee9d55000d7940d9e5c09af13486503"
PLAN_SHA = "019d1592170a398216d09b1ad3823e93f5db213b5515dea2e5011925805d3977"
STATUS_SHA = "46aef6300b47a9ed8ebdfd6b731b42d58de7f7ea2296f5044fc793221f8677e6"
GRAPH_SHA = "b71d401b99bce986b40c88b7667aafa29943deb8889e53cefabeb75bdfac4183"

def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))

def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()

def _inventory(root: Path) -> tuple[int, int, str]:
  files = [path for path in root.rglob("*") if path.is_file()]
  return len(files), sum(path.stat().st_size for path in files), tree_sha256(root)

def _tree_bytes(root: Path) -> dict[str, bytes]:
  return {path.relative_to(root).as_posix(): path.read_bytes()
          for path in root.rglob("*") if path.is_file()}

@pytest.mark.parametrize("case_id", CASES)
def test_contract_copies_are_identical_and_review_pending(case_id: str) -> None:
  item = CASES[case_id]
  source = PACKAGE / "contracts" / item["pending"] / f"{case_id}.json"
  target = PACKAGE / "contracts" / item["reviewed"] / f"{case_id}.json"
  assert source.read_bytes() == target.read_bytes()
  assert _sha(source) == _sha(target) == item["contract"]
  assert _json(target)["draft_review"]["status"] == "review-pending"

@pytest.mark.parametrize("case_id", CASES)
def test_pending_proposals_bind_reviewed_sources_without_approval(case_id: str) -> None:
  item = CASES[case_id]
  proposal = _json(PACKAGE / "review-evidence" / case_id / "review-inputs"
                   / f"{case_id}-formal-review-proposal.json")
  assert proposal["record_status"] == "pending-formal-decision"
  assert proposal["affirmative_formal_review_decision_recorded"] is False
  assert proposal["active_policy_acceptance_performed"] is False
  assert proposal["contract"]["sha256"] == item["contract"]
  assert proposal["frozen_application_source"]["sha256"] == item["source_sha"]
  evidence = proposal["evidence_package"]
  assert evidence["batch_tree_sha256"] == BATCH_TREE
  assert evidence["batch_summary_sha256"] == BATCH_SUMMARY
  assert evidence["batch_manifest_sha256"] == BATCH_MANIFEST
  assert (evidence["case_payload_file_count"], evidence["case_payload_tree_sha256"]) == tuple(item["payload"])
  assert proposal["technical_evidence_review"]["verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert proposal["technical_evidence_review"]["does_not_constitute_formal_contract_approval"] is True
  results = proposal["evidence_results"]
  assert results["clean_recovery"] == "0/1" and results["seeded_recovery"] == "1/1"
  assert results["retained_candidate_id"] == item["candidate"]
  assert results["counterfactual_count"] == item["negatives"]
  assert results["llm_judgment_performed"] is False
  assert proposal["formal_contract_review"]["decision"] is None
  assert proposal["formal_contract_review"]["reviewer_identity"] is None
  assert not (PACKAGE / f"{item['prefix']}-{case_id}-review.json").exists()

@pytest.mark.parametrize("case_id", CASES)
def test_inactive_manifest_cohort_mapping_and_evidence(case_id: str) -> None:
  item = CASES[case_id]
  mapping = _json(PACKAGE / f"{case_id}-observed-runs-v1.json")
  manifest = _json(PACKAGE / f"{item['reviewed']}-proposal-manifest.json")
  cohort = _json(PACKAGE / "cohorts" / f"{item['reviewed']}-proposal.json")
  assert cohort["case_ids"] == [case_id]
  assert [case["case_id"] for case in manifest["cases"]] == [case_id]
  assert mapping["status"] == "inactive"
  assert mapping["accepted_current_policy_membership"] == 125
  assert mapping["reviewed_sources"]["four_case_evidence_batch"]["batch_tree_sha256"] == BATCH_TREE
  assert {(run["case_id"], run["role"]) for run in mapping["runs"]} == {(case_id, "clean"), (case_id, "seeded")}
  for run in mapping["runs"]:
    role = run["role"]
    assert _inventory(ROOT / run["source_path"]) == tuple(item[role])
    assert (run["file_count"], run["size_bytes"], run["tree_sha256"]) == tuple(item[role])
    complete = item[f"complete_{role}"]
    assert run["original_complete_run"] == {
      "file_count": complete[0], "size_bytes": complete[1],
      "materializer_tree_sha256": complete[2],
      "reviewed_path_manifest_sha256": complete[3]}
    assert run["route"] == item["route"] and run["canonical_state"] == item["state"]
    assert run["focused_state"] == item["focused"] and run["transition"] is None

@pytest.mark.parametrize("case_id", CASES)
def test_materialization_is_exact_idempotent_and_contract_valid(case_id: str, tmp_path: Path) -> None:
  item = CASES[case_id]
  mapping_path = PACKAGE / f"{case_id}-observed-runs-v1.json"
  mapping = _json(mapping_path)
  root = tmp_path / case_id
  root.mkdir()
  first = materialize_observed_evidence(mapping_path, root)
  second = materialize_observed_evidence(mapping_path, root)
  assert {run["action"] for run in first["runs"]} == {"materialize"}
  assert {run["action"] for run in second["runs"]} == {"verified-existing"}
  for run in mapping["runs"]:
    assert _tree_bytes(root / run["runtime_path"]) == _tree_bytes(ROOT / run["source_path"])
  case = _json(PACKAGE / f"{item['reviewed']}-proposal-manifest.json")["cases"][0]
  contract = contract_from_dict(_json(PACKAGE / "contracts" / item["reviewed"] / f"{case_id}.json"))
  result = validate_case(root / case["clean_run"], root / case["seeded_run"], contract)
  assert result["overall_status"] == Status.PASS.value, result
  assert result["unexpected_differences"] == [] and result["missing_evidence"] == []

def test_materializer_rejects_unsafe_and_conflicting_destinations(tmp_path: Path) -> None:
  path = PACKAGE / "fp-sem-036-observed-runs-v1.json"
  mapping = _json(path)
  unsafe = json.loads(json.dumps(mapping))
  unsafe["runs"][0]["runtime_path"] = "../escape"
  unsafe_path = tmp_path / "unsafe.json"
  unsafe_path.write_text(json.dumps(unsafe), encoding="utf-8")
  root = tmp_path / "unsafe-root"
  root.mkdir()
  with pytest.raises(ObservedEvidenceError, match="relative|traversal|confined"):
    materialize_observed_evidence(unsafe_path, root)
  conflict = tmp_path / "conflict"
  conflict.mkdir()
  materialize_observed_evidence(path, conflict)
  dom = conflict / mapping["runs"][1]["runtime_path"] / "states" / "state_0000" / "dom.html"
  dom.write_bytes(dom.read_bytes() + b"modified")
  with pytest.raises(ObservedEvidenceError, match="identity mismatch"):
    materialize_observed_evidence(path, conflict)

def test_destinations_are_unique_relative_and_non_overlapping() -> None:
  paths = [PurePosixPath(run["runtime_path"]) for case_id in CASES
           for run in _json(PACKAGE / f"{case_id}-observed-runs-v1.json")["runs"]]
  assert len(paths) == len(set(paths))
  assert all(not path.is_absolute() and ".." not in path.parts for path in paths)
  for index, left in enumerate(paths):
    for right in paths[index + 1:]:
      assert left not in right.parents and right not in left.parents

def test_active_policy_is_unchanged_and_excludes_all_four_cases() -> None:
  plan_path = PACKAGE / "current-policy-validation-plan.json"
  status_path = PACKAGE / "implemented-current-policy-status.json"
  graph_path = PACKAGE / "graph-validation-requirements.json"
  assert (_sha(plan_path), _sha(status_path), _sha(graph_path)) == (PLAN_SHA, STATUS_SHA, GRAPH_SHA)
  plan, status = _json(plan_path), _json(status_path)
  accepted = [case["case_id"] for case in current_policy_validation.build_combined_manifest(plan)["cases"]]
  inactive = {f"{item['reviewed']}-proposal-manifest.json" for item in CASES.values()}
  assert len(accepted) == len(set(accepted)) == 125
  assert set(CASES).isdisjoint(accepted) and inactive.isdisjoint(plan["active_manifests"])
  assert status["implemented_case_count"] == 125
  assert status["status_counts"] == {"PASS": 123, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0}
