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
                'proposal': '3de8242a13bd5d52cbc4448dc3789556a87dcc843a52e1b90f9c59f1b4a60dd5',
                'source_sha': '118051b323e2959aa42f0e5cc1b1f0aa54be74534f2e728b617801f6d2c2fbb2',
                'candidate': 'cand_6675f68fc189',
                'negatives': 20,
                'package_meta': ['594e578149844a16766930c0275b2d3f9663b9bb75a975f0506c541f321d6ae4',
                                 '761df841ea828e3a24508632a523aab444e5835b75cbec1e0c33fbde0491f948',
                                 'fb990f02333c91cf459bb7728c87f6814b76328893b3bf36cce53f8b3f7e7bbe',
                                 'd79bfb772bb334d1c43d43b0b6b6e1334504a18b16d5ea5dc10b0db817ba403c'],
                'required_findings': ['Bounded form-group evidence',
                                      'selective relationship-cap regression',
                                      'both radio controls'],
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
                'proposal': '2a8cf335ecd331c059dacd83813d0ee5001c392cb2e5cc008d110dd6741304c1',
                'source_sha': '118051b323e2959aa42f0e5cc1b1f0aa54be74534f2e728b617801f6d2c2fbb2',
                'candidate': 'cand_321d1ce99e0b',
                'negatives': 24,
                'package_meta': ['35d2fd8dcd66a2fcf2151b747f82899055fcc5e50e4adb096b7e00ea599cd353',
                                 '429c850ce89f34ad37ce91c73071cdf7a971f81af320ab5fa196aa76920c4ee1',
                                 '64e4b3f18c1c6017528f4c9636fa2f63f8bc6c3946a678f67fdde8bb60201086',
                                 '13a47bc5b28a29ed848520f0c3f85395d6fb7f72584af0e305f75b4b2889c29f'],
                'required_findings': ['Fragment resolution is document-wide',
                                      'retained DOM evidence enforces',
                                      'required interaction'],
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
                'proposal': 'd8373e70f9fdb370c558375ffb067a7bbcde1da51827994e3898c66adbfb5ceb',
                'source_sha': 'cef10c92ffc3a28c1166c1ee7afb2b767ed9fcb2a68a50c3268b0515a3a59559',
                'candidate': 'cand_4d506e607769',
                'negatives': 26,
                'package_meta': ['3537c45f7915975b5ea51b322251261066b28ff4d63526a5f13a9a5b7b1734aa',
                                 'be8884f4c9b2645e7b6a872c72feec7e84ae82210af9f44352f610358d5edede',
                                 '2b6f7046364130a34ad112040c449bf5939b3298a6abbfc497d34e224679e0fe',
                                 '5048999e3e34040eff7e20fb937e78e221cd9dcc0515bf9925f4c9f50ebf9bde'],
                'required_findings': ['cand_4d506e607769',
                                      'Candidate IDs changed',
                                      'complete native Date of birth fieldset',
                                      'npm dependency audit findings'],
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
                'proposal': '1d4737f3b9045e6906bdd49cb305c00a54d5b4892fb924b7222976aef5368df0',
                'source_sha': 'cef10c92ffc3a28c1166c1ee7afb2b767ed9fcb2a68a50c3268b0515a3a59559',
                'candidate': 'cand_c95cdc187393',
                'negatives': 22,
                'package_meta': ['e8adf59db3eca54a2c3cd9ca3937838ad3d18d53e43bb1d8ba826b0848652443',
                                 '70ae5f452196f7262ab70b890f5a07e8aafc894aba6df9f011a9a8dce588d628',
                                 '7531e899c91742c90aa456bd32bbfe3e32b6b61c75c63749ebb251e03f9049e1',
                                 'cecc1686de139c5945f5f137454a119be3c75546058f0570e6f18936937fea48'],
                'required_findings': ['DOM-only',
                                      'byte-identical clean and seeded screenshots and ARIA snapshots',
                                      'All four Total-row cells',
                                      'same recovered candidate',
                                      'npm dependency audit findings'],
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
BASELINE_COMMIT = "5f8d38383ebe70c89159a45d14808ba3a5bc53a5"
BASELINE_TREE = "2c10cffdfc64fdd014218962f68b7d7c6b5e70a4"
CHECKPOINT_COMMIT = "63ad8c6d922f1dd4fc436e9f728c2cb579f4cf85"
CHECKPOINT_TREE = "6232d5e325c493193f9ed687017a93b6b63d9842"
HISTORICAL_PLAN_SHA = (
  "4a8adb878e3a536b5178bceea9dcde954077f009b1829ff32fd09ba389fba5ac")
CURRENT_PLAN_SHA = (
  "a55620e950462883cb6d3bfed9ef21eb18d5f136ee78d99e5a78c6ef17d9da19")
STATUS_SHA = "5e7b48bde54dfd56d5a1aabd91dd7d63eaded1b209ff7e8fa51907db4af2808c"
HISTORICAL_GRAPH_SHA = "b71d401b99bce986b40c88b7667aafa29943deb8889e53cefabeb75bdfac4183"
CURRENT_GRAPH_SHA = "8120743a95a9910ac22d4def974e3c7fd1df538d2c775dfeb29deadb5b12584e"
ACTIVATION_RESULTS = PACKAGE / "four-case-artifact-policy-activation-results.json"
ACTIVATION_RESULTS_SHA = (
  "9c3d50a5554a6abdbc6450285ceaf6d75a9828eb1bfdbafe882c63e2e64f6a95")
ACTIVATION_COMMIT = "67ae09bda6aff521b7cd20c525ff18941682348e"
ACTIVATION_TREE = "818ac7d1e96e3b35fa826f6c1fd2e52845fbeae1"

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
def test_formal_decisions_bind_verified_contracts_and_evidence(case_id: str) -> None:
  item = CASES[case_id]
  proposal_path = (PACKAGE / "review-evidence" / case_id / "review-inputs"
                   / f"{case_id}-formal-review-proposal.json")
  proposal = _json(proposal_path)
  review = _json(PACKAGE / f"{item['prefix']}-{case_id}-review.json")
  assert _sha(proposal_path) == item["proposal"]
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

  assert review["schema_version"] == "artifact-contract-review-v1"
  assert review["cohort"] == item["reviewed"]
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
  assert review["contract_count"] == 1
  assert review["contract_directory"] == f"contracts/{item['reviewed']}"
  assert review["manifest"] == f"{item['reviewed']}-proposal-manifest.json"
  assert review["expected_cohort"] == f"cohorts/{item['reviewed']}-proposal.json"
  assert review["clean_first_provenance"] == (
    f"review-evidence/{case_id}/review-inputs/{case_id}-formal-review-proposal.json")
  assert review["review_completed_on"] == "2026-11-28"
  assert review["completion_marker"] == (
    f"ACCESSGRAPH_EXTENSION_{case_id.replace('-', '_').upper()}_FORMAL_REVIEW_READY")
  assert review["reviewed_contracts"] == [{
    "case_id": case_id,
    "sha256": item["contract"],
  }]

  findings = " ".join(review["findings"])
  for fragment in (
    "no clean-first acquisition provenance is claimed",
    "isolated browser contexts within one immutable source checkout",
    "Historical absolute acquisition paths",
    "external digest-bound package",
    "network access or equivalent dependency caches",
    "short Windows output paths",
    "unresolved PowerShell template placeholders such as $Commit",
    "executable replay script and independently verified commands",
    "Candidate recovery is not LLM-confirmed judgment",
    *item["required_findings"],
  ):
    assert fragment in findings
  for identity in (
    item["proposal"], item["source_sha"], item["candidate"],
    BASELINE_COMMIT, BASELINE_TREE, CHECKPOINT_COMMIT, CHECKPOINT_TREE,
    BATCH_SUMMARY, BATCH_MANIFEST, BATCH_TREE, item["payload"][1],
    item["clean"][2], item["seeded"][2], item["complete_clean"][2],
    item["complete_clean"][3], item["complete_seeded"][2],
    item["complete_seeded"][3], *item["package_meta"],
  ):
    assert identity in findings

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

def test_active_policy_selects_all_four_cases_without_rewriting_history() -> None:
  plan_path = PACKAGE / "current-policy-validation-plan.json"
  status_path = PACKAGE / "implemented-current-policy-status.json"
  graph_path = PACKAGE / "graph-validation-requirements.json"
  assert (_sha(plan_path), _sha(status_path), _sha(graph_path)) == (
    CURRENT_PLAN_SHA, STATUS_SHA, CURRENT_GRAPH_SHA)
  plan, status = _json(plan_path), _json(status_path)
  accepted = [case["case_id"] for case in current_policy_validation.build_combined_manifest(plan)["cases"]]
  selected = {f"{item['reviewed']}-proposal-manifest.json" for item in CASES.values()}
  assert len(accepted) == len(set(accepted)) == 233
  assert set(CASES).issubset(accepted) and selected.issubset(plan["active_manifests"])
  assert status["implemented_case_count"] == 233
  assert status["status_counts"] == {"PASS": 231, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0}
  assert status["status_count_basis"] == (
    "post-activation-checkout-batch3-27-233-case-validation")
  assert status["four_case_activation"] == {
    "review_status": "active-validation-complete-with-documented-limitations",
    "case_ids": ["fp-sem-036", "fp-sem-039", "cp-sem-077", "cp-sem-010"],
    "formal_reviews": {
      "fp-sem-036": "finance-fp-sem-036-review.json",
      "fp-sem-039": "finance-fp-sem-039-review.json",
      "cp-sem-077": "course-cp-sem-077-review.json",
      "cp-sem-010": "course-cp-sem-010-review.json",
    },
    "activation_results": ACTIVATION_RESULTS.name,
    "activation_commit": ACTIVATION_COMMIT,
    "activation_tree": ACTIVATION_TREE,
    "post_activation_validation_status": "complete-with-documented-limitations",
    "actual_case_statuses": {case_id: "PASS" for case_id in CASES},
  }
  for case_id in CASES:
    proposal = _json(
      PACKAGE / "review-evidence" / case_id / "review-inputs"
      / f"{case_id}-formal-review-proposal.json")
    mapping = _json(PACKAGE / f"{case_id}-observed-runs-v1.json")
    assert proposal["record_status"] == "pending-formal-decision"
    assert proposal["active_policy_acceptance_performed"] is False
    assert mapping["status"] == "inactive"


def test_post_activation_result_binds_committed_run_and_preserves_history() -> None:
  assert _sha(ACTIVATION_RESULTS) == ACTIVATION_RESULTS_SHA
  result = _json(ACTIVATION_RESULTS)

  assert result["schema_version"] == "artifact-policy-case-activation-results-v1"
  assert result["review_status"] == "implementation-pending-independent-review"
  assert result["case_ids"] == [
    "fp-sem-036", "fp-sem-039", "cp-sem-077", "cp-sem-010"]
  assert result["activation"] == {
    "status": "active-and-post-activation-validated",
    "commit": ACTIVATION_COMMIT,
    "tree": ACTIVATION_TREE,
    "parent_commit": "845d9d0743515ab293b39f157f9dfc881b8b1c3e",
    "patch_sha256": (
      "64b61459f2ccb1e53ba5c50f40d81534c4172052e163e7c5117b8c8dbc3de89e"),
    "accepted_current_policy_membership": 129,
    "validated_branch": "feature/four-case-formal-review",
    "local_main_at_validation": BASELINE_COMMIT,
  }

  for case_id, expected in CASES.items():
    approval = result["formal_approvals"][case_id]
    review = PACKAGE / approval["path"].split("extension/artifact_validation/")[1]
    contract = PACKAGE / approval["reviewed_contract"]["path"].split(
      "extension/artifact_validation/")[1]
    assert approval["sha256"] == _sha(review)
    assert approval["reviewed_contract"]["sha256"] == (
      _sha(contract)) == expected["contract"]
    assert approval["verdict"] == "PASS"

  policy = result["active_policy_binding"]
  assert policy["current_policy_plan"]["sha256"] == HISTORICAL_PLAN_SHA
  assert policy["graph_validation_requirements"]["sha256"] == HISTORICAL_GRAPH_SHA
  assert policy["active_manifest_count"] == len(policy["active_manifests"]) == 17
  assert policy["active_reference_id_count"] == (
    policy["unique_reference_id_count"]) == 46
  assert policy["graph_requirement_case_count"] == 27
  assert policy["duplicate_reference_ids"] == []
  assert policy["only_cases_added_to_prior_policy"] == sorted(CASES)
  assert policy["all_prior_case_configurations_unchanged"] is True

  validation = result["post_activation_validation"]
  package = validation["package"]
  assert package["package_manifest"]["sha256"] == (
    "ea468249f04637be3c73b1ee7ca0cf0d572e46b09be8a16360561b976ff7790a")
  assert package["package_tree_sha256"] == (
    "8eb4bc36c659870a8a2b3da6ef8f22acffb24e6917593d3e27baeada803ee124")
  assert package["payload_manifest"]["sha256"] == (
    "288081a2c23b74acaf3a53bde4a3958eb17b6dee840e8155fab0166e6ed88ebb")
  assert package["payload_manifest"]["file_count"] == 871
  assert package["results"]["sha256"] == (
    "59353ea806ce540be0d3633efe2474c42dfed2ffd754dccb0fb626d1bb5a87d1")
  assert validation["execution"]["exit_code"] == 0
  assert validation["execution"]["repository_commit"] == ACTIVATION_COMMIT
  assert validation["execution"]["repository_tree"] == ACTIVATION_TREE
  assert validation["execution"]["classification"] == (
    "post-activation-validation-of-committed-feature-branch")
  assert validation["execution"]["cli_source_sha256"] == (
    "7b8a3f1869c1cd5f2212210f0b3c8de2de6272b53ee4b3b06b57a8247ca0f00c")
  assert validation["input_corpus"] == {
    "file_count": 7513,
    "size_bytes": 133892153,
    "inventory_sha256": (
      "3d8951a0bfbba961e34fa936b01a4813ca81838e9e388cfbe7629d735d5b6365"),
    "tree_sha256": (
      "0a48072ce4f0bab42c2b8785f984626b864a6d792bec7684235eb3d09bd8ed47"),
    "all_files_verified": True,
    "reused_materialized_evidence": True,
    "reused_validation_results": False,
  }
  assert validation["production_output"] == {
    "file_count": 845,
    "report_count": 129,
    "size_bytes": 37862141,
    "inventory_sha256": (
      "e103b7b447413c2b31d7fdb3695ed5a914708ed235901c17da81c1fabd0a7de8"),
    "tree_sha256": (
      "9305b0fdf9b6c0b7d4755384a64729fdcbe8e60577b84c691c841a5489723063"),
  }

  cohort = validation["cohort_result"]
  assert cohort["case_count"] == cohort["unique_case_count"] == 129
  assert cohort["report_count"] == 129
  assert cohort["executed_case_count"] == 128
  assert cohort["status_counts"] == {
    "PASS": 127,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 2,
    "NOT_APPLICABLE": 0,
  }
  assert cohort["insufficient_evidence_cases"] == ["fp-sem-029", "fp-sem-063"]
  assert cohort["missing_reports"] == cohort["unexpected_reports"] == []
  assert cohort["duplicate_case_ids"] == []
  assert cohort["prospective_status_map_identical"] is True
  assert cohort["prior_125_statuses_unchanged"] is True
  assert {case_id: item["status"] for case_id, item in result[
    "activated_cases"].items()} == {case_id: "PASS" for case_id in CASES}

  prior = result["prior_result_bindings"]
  historical_125 = PACKAGE / prior["historical_125_case_record"]
  historical_122 = PACKAGE / prior["historical_122_case_record"]
  assert _sha(historical_125) == prior["historical_125_case_record_sha256"] == (
    "4e9aaa3059654d2b4bd948e592ddfd08f9ba3956d11c0b87b9e493e358e80106")
  assert _sha(historical_122) == prior["historical_122_case_record_sha256"] == (
    "6773e8c0ab6ccf62501b42707104c5d778bc0cab8a4fcac03990bba9e4ddf32f")
  assert prior["historical_125_case_record_unchanged"] is True
  assert prior["historical_122_case_record_unchanged"] is True
  assert result["package_verification"]["status"] == "PASS"
  assert result["package_verification"]["workaround_scope"] == "process-only"
  assert result["status_distinctions"]["local_main_validated"] is False
  assert result["boundaries"]["modifies_active_policy"] is False
  assert result["boundaries"]["rewrites_historical_125_case_results"] is False
  assert result["verdict"] == "PASS_WITH_DOCUMENTED_LIMITATIONS"
