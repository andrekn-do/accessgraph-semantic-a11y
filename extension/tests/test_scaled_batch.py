from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from extension.tools import scaled_batch as scaled_batch_module
from extension.tools.current_policy_validation import build_combined_manifest
from extension.tools.scaled_batch import (
  PRESERVATION_BOUNDARIES,
  BatchPhaseError,
  BatchSpecError,
  _module_case_results,
  _normalize_scorer_runs,
  _replay_script,
  _score_summaries,
  _validate_score_outputs,
  _verify_graph_evidence,
  _verify_run_artifacts,
  _write_package_integrity,
  find_case_evidence_root,
  run_batch,
  validate_spec,
)


REPOSITORY = Path(__file__).resolve().parents[2]
SPEC = (
  REPOSITORY
  / "extension/artifact_validation/batch-specs/task-manager-17-pilot-v1.json"
)
CASE_IDS = {
  "tm-sem-004", "tm-sem-005", "tm-sem-006", "tm-sem-010", "tm-sem-014",
  "tm-sem-015", "tm-sem-101", "tm-sem-102", "tm-sem-103", "tm-sem-104",
  "tm-sem-107", "tm-sem-109", "tm-sem-110", "tm-sem-111", "tm-sem-112",
  "tm-sem-113", "tm-sem-114",
}


def _write_json(path: Path, value: object) -> None:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(value), encoding="utf-8")


def _synthetic_spec() -> dict[str, object]:
  def case(case_id: str) -> dict[str, object]:
    return {
      "case_id": case_id,
      "contract": {
        "path": (
          "extension/artifact_validation/contracts/"
          "task-manager-review-pending/tm-sem-004.json"
        ),
        "sha256": "a" * 64,
      },
      "clean_profile": None,
      "seeded_profile": case_id,
      "target": {"routes": ["/tasks"], "states": ["state_0000"]},
      "focused_test_node": f"tests/test_cases.py::test_{case_id.replace('-', '_')}",
      "limitations": [],
    }

  smoke_cases = ["tm-sem-004", "tm-sem-015"]
  case_ids = [*smoke_cases, *sorted(CASE_IDS - set(smoke_cases))]
  return {
    "schema_version": "batch-spec-v1",
    "batch_id": "synthetic-failure-isolation",
    "source": {"commit": "1" * 40, "tree": "2" * 40},
    "application": {
      "name": "task-manager",
      "source_root": "extension/apps/task-manager",
      "git_tree": "3" * 40,
      "tracked_content_sha256": "4" * 64,
      "lockfile_sha256": "5" * 64,
    },
    "smoke_cases": smoke_cases,
    "cases": [case(case_id) for case_id in case_ids],
  }


def test_find_case_evidence_root_uses_booking_run_metadata(tmp_path: Path) -> None:
  root = tmp_path / "test_bs_sem_112_clean_and_seed0"
  (root / "clean").mkdir(parents=True)
  (root / "seeded").mkdir()
  _write_json(root / "seeded/run_metadata.json", {
    "benchmark_name": "booking-bs-sem-112-seeded",
  })

  assert find_case_evidence_root(tmp_path, "bs-sem-112") == root.resolve()


def test_artifact_contract_graph_mode_requires_all_transition_checks() -> None:
  requirement = {"required": True, "validation": "artifact-contract"}
  passing = {
    "transition": {
      "clean": {"status": "PASS"},
      "seeded": {"status": "PASS"},
    },
    "destination_isolation": {"status": "PASS"},
  }
  failing = json.loads(json.dumps(passing))
  failing["destination_isolation"]["status"] = "NOT_APPLICABLE"

  assert _verify_graph_evidence(Path("."), requirement, passing)["status"] == "PASS"
  assert _verify_graph_evidence(Path("."), requirement, failing)["status"] == "FAIL"


def test_run_batch_retains_explicit_contract_quarantine(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  spec = _synthetic_spec()
  quarantined = "tm-sem-005"
  next(case for case in spec["cases"] if case["case_id"] == quarantined)[
    "quarantine"
  ] = {
    "disposition": "INSUFFICIENT_EVIDENCE",
    "reason": "authoritative target metadata cannot express the observed change",
  }
  observed: list[str] = []

  def phase_runner(_repository, case_ids, _cases, _work, _logs, phase):
    observed.extend(case_ids)
    return {
      case_id: {"status": "PASSED", "tests": [], "phase": phase}
      for case_id in case_ids
    }

  spec_path = tmp_path / "spec.json"
  _write_json(spec_path, spec)
  monkeypatch.setattr(scaled_batch_module, "validate_spec", lambda *_: spec)
  monkeypatch.setattr(
    scaled_batch_module, "_shared_setup", lambda *_: {"status": "PASS"})
  monkeypatch.setattr(scaled_batch_module, "_assess_case", _ready_assessment)
  output = tmp_path / "output"
  summary = run_batch(
    spec_path, REPOSITORY, output, tmp_path / "work", phase_runner=phase_runner)

  assert quarantined not in observed
  assert summary["cases"][quarantined]["disposition"] == "INSUFFICIENT_EVIDENCE"
  dossier = json.loads((
    output / summary["cases"][quarantined]["dossier"]
  ).read_text(encoding="utf-8"))
  assert dossier["execution_checks"]["acquisition"]["status"] == "NOT_RUN"
  assert summary["case_count"] == len(CASE_IDS)


def _run_synthetic_batch(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
  *,
  setup: dict[str, object],
  phase_runner: object,
  assess_case: object | None = None,
) -> tuple[dict[str, object], Path]:
  spec = _synthetic_spec()
  spec_path = tmp_path / "synthetic-spec.json"
  _write_json(spec_path, spec)
  monkeypatch.setattr(scaled_batch_module, "validate_spec", lambda *_: spec)
  monkeypatch.setattr(scaled_batch_module, "_shared_setup", lambda *_: setup)
  if assess_case is not None:
    monkeypatch.setattr(scaled_batch_module, "_assess_case", assess_case)
  output = tmp_path / "output"
  summary = run_batch(
    spec_path, REPOSITORY, output, tmp_path / "work", phase_runner=phase_runner)
  return summary, output


def _ready_assessment(
  _repository: Path,
  _package_root: Path,
  _work_root: Path,
  case: dict[str, object],
  _test_result: dict[str, object],
  _source_identity: dict[str, object],
) -> dict[str, object]:
  return {
    "schema_version": "scaled-batch-case-dossier-v1",
    "case_id": case["case_id"],
    "disposition": "READY_FOR_REVIEW",
    "reason": "all required pilot checks passed",
    "formal_approval_created": False,
    "policy_activated": False,
  }


def _assert_package_integrity(output: Path, summary: dict[str, object]) -> None:
  manifest_path = output / "package-files.sha256"
  records = []
  for line in manifest_path.read_text(encoding="ascii").splitlines():
    digest, relative = line.split("  ", 1)
    assert hashlib.sha256((output / relative).read_bytes()).hexdigest() == digest
    records.append({"path": relative, "sha256": digest})
  manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
  tree_sha = hashlib.sha256(json.dumps(
    records, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
  ).encode("utf-8")).hexdigest()
  assert summary["package_manifest_sha256"] == manifest_sha
  assert summary["package_tree_sha256"] == tree_sha
  assert (output / "package-tree-sha256.txt").read_text(
    encoding="ascii").strip() == tree_sha


def _main_exit_code(
  monkeypatch: pytest.MonkeyPatch,
  tmp_path: Path,
  summary: dict[str, object],
) -> int:
  monkeypatch.setattr(scaled_batch_module, "run_batch", lambda *_args, **_kwargs: summary)
  monkeypatch.setattr(sys, "argv", [
    "scaled_batch.py", "--repository", str(REPOSITORY),
    "--spec", str(SPEC), "--output", str(tmp_path / "unused"),
  ])
  return scaled_batch_module.main()


def test_task_manager_pilot_has_exact_membership_and_immutable_bindings() -> None:
  spec = validate_spec(SPEC, REPOSITORY)
  cases = {item["case_id"]: item for item in spec["cases"]}

  assert set(cases) == CASE_IDS
  assert spec["smoke_cases"] == ["tm-sem-004", "tm-sem-015"]
  assert sum(item["graph_evidence"]["required"] for item in cases.values()) == 1
  assert cases["tm-sem-015"]["graph_evidence"]["required"] is True
  assert sum(len(item["controls"]) for item in cases.values()) == 171
  assert all(item["contract"]["path"].endswith(f"{case_id}.json")
             for case_id, item in cases.items())
  assert PRESERVATION_BOUNDARIES == {
    "formal_approvals_created": False,
    "active_policy_modified": False,
    "llm_judgment_performed": False,
    "crawler_semantics_modified": False,
  }

  pinned_plan = json.loads(subprocess.run(
    ["git", "-C", str(REPOSITORY), "show", (
      f"{spec['source']['commit']}:extension/artifact_validation/"
      "current-policy-validation-plan.json"
    )], check=True, capture_output=True, text=True,
  ).stdout)
  pinned_active = {
    item["case_id"] for item in build_combined_manifest(pinned_plan)["cases"]
  }
  assert pinned_active.isdisjoint(CASE_IDS)

  current_plan = json.loads((
    REPOSITORY / "extension/artifact_validation/current-policy-validation-plan.json"
  ).read_text(encoding="utf-8"))
  current_active = {
    item["case_id"] for item in build_combined_manifest(current_plan)["cases"]
  }
  assert CASE_IDS <= current_active


def test_run_batch_quarantines_smoke_failure_and_continues_unrelated_cases(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  phase_calls: list[tuple[str, list[str]]] = []

  def phase_runner(
    _repository: Path,
    case_ids: list[str],
    _cases_by_id: dict[str, dict[str, object]],
    _work_root: Path,
    _log_root: Path,
    phase: str,
  ) -> dict[str, dict[str, object]]:
    phase_calls.append((phase, case_ids))
    return {
      case_id: {"status": "PASSED", "tests": [], "phase": phase}
      for case_id in case_ids
    }

  def assess_case(
    _repository: Path,
    _package_root: Path,
    _work_root: Path,
    case: dict[str, object],
    _test_result: dict[str, object],
    _source_identity: dict[str, object],
  ) -> dict[str, object]:
    if case["case_id"] == "tm-sem-004":
      disposition = "INSUFFICIENT_EVIDENCE"
      reason = "conflicting duplicate scorer output"
    else:
      disposition = "READY_FOR_REVIEW"
      reason = "all required pilot checks passed"
    return {
      "schema_version": "scaled-batch-case-dossier-v1",
      "case_id": case["case_id"],
      "disposition": disposition,
      "reason": reason,
      "formal_approval_created": False,
      "policy_activated": False,
    }

  summary, output = _run_synthetic_batch(
    tmp_path,
    monkeypatch,
    setup={"status": "PASS"},
    phase_runner=phase_runner,
    assess_case=assess_case,
  )

  assert phase_calls == [
    ("smoke", ["tm-sem-004", "tm-sem-015"]),
    ("remaining", sorted(CASE_IDS - {"tm-sem-004", "tm-sem-015"})),
  ]
  assert summary["disposition_counts"] == {
    "BLOCKED": 0,
    "FAILED": 0,
    "INSUFFICIENT_EVIDENCE": 1,
    "READY_FOR_REVIEW": 16,
  }
  assert summary["cases"]["tm-sem-004"]["disposition"] == "INSUFFICIENT_EVIDENCE"
  assert summary["cases"]["tm-sem-015"]["disposition"] == "READY_FOR_REVIEW"
  assert all(
    summary["cases"][case_id]["disposition"] == "READY_FOR_REVIEW"
    for case_id in CASE_IDS - {"tm-sem-004"}
  )
  for item in summary["cases"].values():
    assert (output / item["dossier"]).is_file()


def test_run_batch_success_retains_established_package_shape(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  def phase_runner(
    _repository: Path,
    case_ids: list[str],
    _cases_by_id: dict[str, dict[str, object]],
    _work_root: Path,
    _log_root: Path,
    phase: str,
  ) -> dict[str, dict[str, object]]:
    return {
      case_id: {"status": "PASSED", "tests": [], "phase": phase}
      for case_id in case_ids
    }

  summary, output = _run_synthetic_batch(
    tmp_path,
    monkeypatch,
    setup={"status": "PASS"},
    phase_runner=phase_runner,
    assess_case=_ready_assessment,
  )

  assert summary["case_count"] == len(CASE_IDS)
  assert summary["disposition_counts"]["READY_FOR_REVIEW"] == len(CASE_IDS)
  assert "phase_failures" not in summary
  _assert_package_integrity(output, summary)
  assert _main_exit_code(monkeypatch, tmp_path, summary) == 0


def test_main_rejects_phase_failure_when_all_completed_cases_are_ready(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  def phase_runner(
    _repository: Path,
    case_ids: list[str],
    _cases_by_id: dict[str, dict[str, object]],
    _work_root: Path,
    _log_root: Path,
    phase: str,
  ) -> dict[str, dict[str, object]]:
    completed = {
      case_id: {"status": "PASSED", "tests": [], "phase": phase}
      for case_id in case_ids
    }
    if phase == "remaining":
      raise BatchPhaseError(
        "remaining worker raised after returning all case results",
        completed_results=completed,
        diagnostics={"stderr": "worker teardown failed"},
      )
    return completed

  summary, output = _run_synthetic_batch(
    tmp_path,
    monkeypatch,
    setup={"status": "PASS"},
    phase_runner=phase_runner,
    assess_case=_ready_assessment,
  )

  assert summary["disposition_counts"]["READY_FOR_REVIEW"] == len(CASE_IDS)
  assert summary["phase_failures"][0]["phase"] == "remaining"
  assert summary["phase_failures"][0]["reported_completed_case_ids"] == sorted(
    CASE_IDS - {"tm-sem-004", "tm-sem-015"})
  assert set(summary["cases"]) == CASE_IDS
  assert all((output / item["dossier"]).is_file() for item in summary["cases"].values())
  _assert_package_integrity(output, summary)
  assert _main_exit_code(monkeypatch, tmp_path, summary) == 1


def test_run_batch_finalizes_after_unexpected_smoke_phase_exception(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  phase_calls: list[str] = []

  def phase_runner(
    _repository: Path,
    _case_ids: list[str],
    _cases_by_id: dict[str, dict[str, object]],
    _work_root: Path,
    _log_root: Path,
    phase: str,
  ) -> dict[str, dict[str, object]]:
    phase_calls.append(phase)
    raise RuntimeError("browser process terminated before results were returned")

  summary, output = _run_synthetic_batch(
    tmp_path,
    monkeypatch,
    setup={"status": "PASS"},
    phase_runner=phase_runner,
    assess_case=_ready_assessment,
  )

  assert phase_calls == ["smoke"]
  assert summary["disposition_counts"] == {
    "BLOCKED": len(CASE_IDS),
    "FAILED": 0,
    "INSUFFICIENT_EVIDENCE": 0,
    "READY_FOR_REVIEW": 0,
  }
  assert summary["cases"]["tm-sem-004"]["disposition"] == "BLOCKED"
  assert summary["cases"]["tm-sem-015"]["disposition"] == "BLOCKED"
  assert summary["phase_failures"][0]["exception_type"] == "RuntimeError"
  assert summary["phase_failures"][0]["message"] == (
    "browser process terminated before results were returned"
  )
  for case_id, item in summary["cases"].items():
    dossier = json.loads((output / item["dossier"]).read_text(encoding="utf-8"))
    assert dossier["case_id"] == case_id
    expected_state = (
      "ATTEMPTED_UNVERIFIED"
      if case_id in {"tm-sem-004", "tm-sem-015"}
      else "NOT_STARTED"
    )
    assert dossier["execution_state"] == expected_state
  _assert_package_integrity(output, summary)


def test_run_batch_preserves_partial_results_after_remaining_phase_exception(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  remaining_ids = sorted(CASE_IDS - {"tm-sem-004", "tm-sem-015"})
  completed_ids = remaining_ids[:3]
  interrupted_id = remaining_ids[3]

  def phase_runner(
    _repository: Path,
    case_ids: list[str],
    _cases_by_id: dict[str, dict[str, object]],
    _work_root: Path,
    _log_root: Path,
    phase: str,
  ) -> dict[str, dict[str, object]]:
    if phase == "smoke":
      return {
        case_id: {"status": "PASSED", "tests": [], "phase": phase}
        for case_id in case_ids
      }
    completed = {
      case_id: {"status": "PASSED", "tests": [], "phase": phase}
      for case_id in completed_ids
    }
    raise BatchPhaseError(
      "remaining worker crashed",
      completed_results=completed,
      interrupted_case_id=interrupted_id,
      diagnostics={"stderr": "worker exit 3"},
    )

  summary, output = _run_synthetic_batch(
    tmp_path,
    monkeypatch,
    setup={"status": "PASS"},
    phase_runner=phase_runner,
    assess_case=_ready_assessment,
  )

  ready_ids = {"tm-sem-004", "tm-sem-015", *completed_ids}
  assert summary["disposition_counts"] == {
    "BLOCKED": len(CASE_IDS) - len(ready_ids) - 1,
    "FAILED": 1,
    "INSUFFICIENT_EVIDENCE": 0,
    "READY_FOR_REVIEW": len(ready_ids),
  }
  assert all(
    summary["cases"][case_id]["disposition"] == "READY_FOR_REVIEW"
    for case_id in ready_ids
  )
  assert summary["cases"][interrupted_id]["disposition"] == "FAILED"
  interrupted = json.loads((
    output / summary["cases"][interrupted_id]["dossier"]
  ).read_text(encoding="utf-8"))
  assert interrupted["execution_state"] == "ATTEMPTED_INCOMPLETE"
  for case_id in remaining_ids[4:]:
    dossier = json.loads((
      output / summary["cases"][case_id]["dossier"]
    ).read_text(encoding="utf-8"))
    assert dossier["disposition"] == "BLOCKED"
    assert dossier["execution_state"] == "NOT_STARTED"
  assert summary["phase_failures"][0]["reported_completed_case_ids"] == completed_ids
  assert set(summary["cases"]) == CASE_IDS
  assert all((output / item["dossier"]).is_file() for item in summary["cases"].values())
  _assert_package_integrity(output, summary)

  assert _main_exit_code(monkeypatch, tmp_path, summary) == 1


def test_run_batch_writes_blocked_dossiers_when_shared_setup_fails(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  setup = {
    "status": "FAIL",
    "commands": {
      "npm": {"exit_code": 1, "stdout": "", "stderr": "npm unavailable"},
    },
    "python_imports": {"status": "PASS"},
    "node_modules_present": False,
  }

  def phase_runner(*_args: object, **_kwargs: object) -> dict[str, object]:
    raise AssertionError("case execution must not start after shared setup failure")

  summary, output = _run_synthetic_batch(
    tmp_path, monkeypatch, setup=setup, phase_runner=phase_runner)

  assert summary["disposition_counts"]["BLOCKED"] == len(CASE_IDS)
  for case_id, item in summary["cases"].items():
    dossier_path = output / item["dossier"]
    assert dossier_path.is_file(), case_id
    dossier = json.loads(dossier_path.read_text(encoding="utf-8"))
    assert dossier["disposition"] == "BLOCKED"
    assert dossier["shared_setup"] == setup
    assert dossier["focused_test"]["result"]["status"] == "NOT_RUN"
    assert set(dossier["execution_checks"]) == {
      "focused_test", "acquisition", "mutation_isolation",
      "candidate_recovery", "counterfactual_controls", "graph_evidence",
    }
    assert {
      check["status"] for check in dossier["execution_checks"].values()
    } == {"NOT_RUN"}


def test_run_batch_rejects_duplicate_membership_before_writing_package(
  tmp_path: Path,
) -> None:
  spec = json.loads(SPEC.read_text(encoding="utf-8"))
  spec["cases"].append(json.loads(json.dumps(spec["cases"][0])))
  spec_path = tmp_path / "duplicate-spec.json"
  _write_json(spec_path, spec)
  output = tmp_path / "output"

  with pytest.raises(BatchSpecError, match="duplicate case IDs"):
    run_batch(spec_path, REPOSITORY, output, tmp_path / "work")

  assert not output.exists()


def test_junit_results_isolate_pass_failure_and_missing_case(tmp_path: Path) -> None:
  junit = tmp_path / "results.xml"
  junit.write_text(
    """<testsuites><testsuite>
      <testcase classname="extension.tests.task_manager.test_tm_sem_004"
                name="test_tm_sem_004_browser" />
      <testcase classname="extension.tests.task_manager.test_tm_sem_015"
                name="test_tm_sem_015_browser"><failure message="failed" /></testcase>
    </testsuite></testsuites>""",
    encoding="utf-8",
  )

  results = _module_case_results(
    junit, ["tm-sem-004", "tm-sem-015", "tm-sem-101"])
  assert results["tm-sem-004"]["status"] == "PASSED"
  assert results["tm-sem-015"]["status"] == "FAILED"
  assert results["tm-sem-101"]["status"] == "MISSING"


def test_scorer_outputs_reject_missing_unexpected_and_duplicate_results(
  tmp_path: Path,
) -> None:
  expected = [
    {"label": "clean", "recovered": 0, "matched": 0},
    {"label": "seeded", "recovered": 1, "matched": 1},
  ]
  summaries = {
    "clean": {
      "sha256": "a" * 64,
      "counts": {"expected_seeds": 1, "recovered_seeds": 0,
                 "matched_candidates": 0},
    },
    "seeded": {
      "sha256": "b" * 64,
      "counts": {"expected_seeds": 1, "recovered_seeds": 1,
                 "matched_candidates": 1},
    },
  }
  assert [item["label"] for item in _validate_score_outputs(
    summaries, expected
  )] == ["clean", "seeded"]
  with pytest.raises(BatchSpecError, match="missing=.*seeded"):
    _validate_score_outputs({"clean": summaries["clean"]}, expected)
  with pytest.raises(BatchSpecError, match="unexpected=.*extra"):
    _validate_score_outputs({**summaries, "extra": summaries["clean"]}, expected)

  binding = {
    "clean": {
      "run_id": "tm-sem-004-clean",
      "application": "task-manager",
      "case_id": "tm-sem-004",
      "configuration": "task-manager-tm-sem-004",
      "profile": "task-manager-clean-v1",
      "phase": "remaining",
    },
  }
  _write_json(tmp_path / "clean/run_metadata.json", {
    "app_name": "task-manager", "run_id": "clean",
  })
  summary = {
    "score_run_id": "tm-sem-004-clean",
    "app": "task-manager",
    "config_id": "task-manager-tm-sem-004",
    "inputs": {"run_dir": "D:/work/remaining/tm-sem-004/clean"},
    "outputs": {"output_dir": "D:/work/remaining/tm-sem-004/clean/evaluation/tm-sem-004-clean"},
    "results": [{"seed_id": "tm-sem-004"}],
    "counts": {"expected_seeds": 1, "recovered_seeds": 0,
               "matched_candidates": 0},
  }
  _write_json(tmp_path / "one/seeded_recovery_summary.json", summary)
  _write_json(tmp_path / "two/seeded_recovery_summary.json", summary)
  aliases = _score_summaries(tmp_path, binding)
  assert len(aliases["clean"]["alias_paths"]) == 1
  summary["counts"]["recovered_seeds"] = 1
  _write_json(tmp_path / "two/seeded_recovery_summary.json", summary)
  with pytest.raises(BatchSpecError, match="conflicting duplicate scorer output"):
    _score_summaries(tmp_path, binding)


def test_run_artifact_check_supports_list_transitions_and_detects_missing_files(
  tmp_path: Path,
) -> None:
  run = tmp_path / "run"
  state = run / "states/state_0000"
  for name in ("dom.html", "screenshot.png", "aria_snapshot.json",
               "accessibility_context.json", "metadata.json"):
    path = state / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"evidence")
  _write_json(run / "graph.json", {"nodes": []})
  _write_json(run / "run_metadata.json", {"profile": None})
  _write_json(run / "transitions.json", [{"from_state": "state_0000"}])

  assert _verify_run_artifacts(run, require_transition=True) == {
    "status": "PASS", "missing": [], "state_count": 1, "transition_count": 1,
  }
  (state / "accessibility_context.json").unlink()
  failed = _verify_run_artifacts(run, require_transition=True)
  assert failed["status"] == "FAIL"
  assert failed["missing"] == [
    "states/state_0000/accessibility_context.json",
  ]


def test_graph_required_case_needs_the_exact_referentially_closed_transition(
  tmp_path: Path,
) -> None:
  seeded = tmp_path / "seeded"
  candidate = {
    "evidence": {"supporting": {"button_action_context_v1": {
      "action_evidence": {
        "matched_outgoing_transition": {
          "from_state": "state_0000",
          "to_state": "state_0001",
          "trigger": {"data_testid": "delete-task-dialog-confirm"},
        },
        "result_state_context": {
          "route": "/tasks/completed",
          "headings": ["No completed tasks"],
          "status_texts": ["Archive crawl notes deleted."],
        },
      },
    }}},
  }
  path = seeded / "candidates/candidates.jsonl"
  path.parent.mkdir(parents=True)
  path.write_text(json.dumps(candidate) + "\n", encoding="utf-8")
  requirement = {
    "required": True,
    "transition": {
      "from_state": "state_0000",
      "to_state": "state_0001",
      "trigger_testid": "delete-task-dialog-confirm",
      "result_route": "/tasks/completed",
      "result_heading": "No completed tasks",
      "result_status": "Archive crawl notes deleted.",
    },
  }

  assert _verify_graph_evidence(seeded, requirement)["status"] == "PASS"
  candidate["evidence"]["supporting"]["button_action_context_v1"][
    "action_evidence"
  ]["result_state_context"]["status_texts"] = []
  path.write_text(json.dumps(candidate) + "\n", encoding="utf-8")
  assert _verify_graph_evidence(seeded, requirement)["status"] == "FAIL"


def test_package_integrity_covers_selected_files_without_self_reference(
  tmp_path: Path,
) -> None:
  (tmp_path / "batch-summary.json").write_text("{}\n", encoding="utf-8")
  nested = tmp_path / "cases/tm-sem-004/dossier.json"
  nested.parent.mkdir(parents=True)
  nested.write_text("{}\n", encoding="utf-8")

  manifest_sha, tree_sha = _write_package_integrity(tmp_path)
  manifest = (tmp_path / "package-files.sha256").read_text(encoding="ascii")
  assert "batch-summary.json" in manifest
  assert "cases/tm-sem-004/dossier.json" in manifest
  assert "package-files.sha256" not in manifest
  assert len(manifest_sha) == len(tree_sha) == 64


def test_replay_script_guards_native_exit_codes_and_disposable_cleanup(
  tmp_path: Path,
) -> None:
  script = _replay_script(validate_spec(SPEC, REPOSITORY))
  assert "function Invoke-LoggedNative" in script
  assert "npm.cmd ci --ignore-scripts" in script
  assert "worktree remove --force $Worktree" in script
  assert "Replay output already exists" in script
  assert "function Get-RelativeChildPath" in script
  assert "Path is outside repository inputs" in script
  assert ".Substring($RootFull.Length)" in script
  assert "[System.IO.Path]::GetRelativePath" not in script
  assert "*>&1 | Tee-Object" not in script

  powershell = shutil.which("powershell.exe")
  if powershell is not None:
    path = tmp_path / "replay.ps1"
    path.write_text(script, encoding="utf-8")
    parsed = subprocess.run([
      powershell, "-NoProfile", "-Command",
      f"[scriptblock]::Create((Get-Content -Raw -LiteralPath '{path}')) | Out-Null",
    ], capture_output=True, text=True, check=False)
    assert parsed.returncode == 0, parsed.stderr



def _scorer_case(*, explicit: bool = True) -> dict[str, object]:
  case: dict[str, object] = {
    "case_id": "co-sem-006",
    "clean_profile": "checkout-clean-v1",
    "seeded_profile": "checkout-co-sem-006",
    "controls": [],
  }
  if explicit:
    case["scorer_runs"] = {
      label: {
        "run_id": f"checkout-co-sem-006-{label}",
        "application": "checkout-flow",
        "case_id": "co-sem-006",
        "configuration": "checkout-co-sem-006",
        "profile": "checkout-clean-v1" if label == "clean" else "checkout-co-sem-006",
        "phase": "smoke",
      }
      for label in ("clean", "seeded")
    }
  return case


def _write_checkout_score(
  root: Path,
  label: str,
  *,
  run_id: str | None = None,
  case_id: str = "co-sem-006",
  config_id: str = "checkout-co-sem-006",
) -> Path:
  run_id = run_id or f"checkout-co-sem-006-{label}"
  _write_json(root / label / "run_metadata.json", {
    "app_name": "checkout-flow", "run_id": label,
  })
  path = root / label / "evaluation" / run_id / "seeded_recovery_summary.json"
  _write_json(path, {
    "score_run_id": run_id,
    "app": "checkout-flow",
    "config_id": config_id,
    "inputs": {"run_dir": f"D:/work/smoke/co-sem-006/{label}"},
    "outputs": {"output_dir": f"D:/work/smoke/co-sem-006/{label}/evaluation/{run_id}"},
    "results": [{"seed_id": case_id}],
    "counts": {
      "expected_seeds": 1,
      "recovered_seeds": 0 if label == "clean" else 1,
      "matched_candidates": 0 if label == "clean" else 1,
    },
  })
  return path


def test_explicit_checkout_and_legacy_scorer_declarations() -> None:
  explicit = _normalize_scorer_runs(_scorer_case(), "checkout-flow", "smoke")
  assert explicit["clean"]["run_id"] == "checkout-co-sem-006-clean"
  assert explicit["seeded"]["profile"] == "checkout-co-sem-006"
  legacy = _normalize_scorer_runs(_scorer_case(explicit=False), "checkout-flow", "smoke")
  assert legacy["clean"]["run_id"] == "co-sem-006-clean"
  assert legacy["seeded"]["run_id"] == "co-sem-006-seeded"


def test_scorer_declarations_reject_duplicate_and_profile_mismatch() -> None:
  case = _scorer_case()
  case["scorer_runs"]["seeded"]["run_id"] = case["scorer_runs"]["clean"]["run_id"]
  with pytest.raises(BatchSpecError, match="duplicate scorer run ID"):
    _normalize_scorer_runs(case, "checkout-flow", "smoke")
  case = _scorer_case()
  case["scorer_runs"]["clean"]["profile"] = "checkout-co-sem-006"
  with pytest.raises(BatchSpecError, match="binding mismatch"):
    _normalize_scorer_runs(case, "checkout-flow", "smoke")


def test_strict_checkout_discovery_accepts_exact_original_ids(tmp_path: Path) -> None:
  bindings = _normalize_scorer_runs(_scorer_case(), "checkout-flow", "smoke")
  _write_checkout_score(tmp_path, "clean")
  _write_checkout_score(tmp_path, "seeded")
  summaries = _score_summaries(tmp_path, bindings)
  results = _validate_score_outputs(summaries, [
    {"label": "clean", "recovered": 0, "matched": 0},
    {"label": "seeded", "recovered": 1, "matched": 1},
  ])
  assert [item["label"] for item in results] == ["clean", "seeded"]


def test_strict_checkout_discovery_rejects_missing_and_unknown(tmp_path: Path) -> None:
  bindings = _normalize_scorer_runs(_scorer_case(), "checkout-flow", "smoke")
  _write_checkout_score(tmp_path, "clean")
  with pytest.raises(BatchSpecError, match="missing=.*seeded"):
    _score_summaries(tmp_path, bindings)
  _write_checkout_score(tmp_path, "seeded")
  _write_checkout_score(tmp_path, "control", run_id="checkout-co-sem-006-control")
  with pytest.raises(BatchSpecError, match="unknown scorer output"):
    _score_summaries(tmp_path, bindings)


def test_strict_checkout_discovery_rejects_cross_case_and_configuration(
  tmp_path: Path,
) -> None:
  bindings = _normalize_scorer_runs(_scorer_case(), "checkout-flow", "smoke")
  _write_checkout_score(tmp_path, "clean", case_id="co-sem-007")
  _write_checkout_score(tmp_path, "seeded")
  with pytest.raises(BatchSpecError, match="cross-case"):
    _score_summaries(tmp_path, bindings)
  shutil.rmtree(tmp_path / "clean/evaluation")
  _write_checkout_score(tmp_path, "clean", config_id="checkout-co-sem-007")
  with pytest.raises(BatchSpecError, match="configuration mismatch"):
    _score_summaries(tmp_path, bindings)


@pytest.mark.parametrize(
  "scenario",
  [
    "missing",
    "null",
    "empty",
    "duplicate-same-case",
    "correct-plus-foreign",
    "malformed",
  ],
)
def test_strict_checkout_discovery_rejects_invalid_result_membership(
  tmp_path: Path,
  scenario: str,
) -> None:
  bindings = _normalize_scorer_runs(_scorer_case(), "checkout-flow", "smoke")
  clean_path = _write_checkout_score(tmp_path, "clean")
  _write_checkout_score(tmp_path, "seeded")
  summary = json.loads(clean_path.read_text(encoding="utf-8"))
  expected = {"seed_id": "co-sem-006"}
  if scenario == "missing":
    summary.pop("results")
  elif scenario == "null":
    summary["results"] = None
  elif scenario == "empty":
    summary["results"] = []
  elif scenario == "duplicate-same-case":
    summary["results"] = [expected, dict(expected)]
  elif scenario == "correct-plus-foreign":
    summary["results"] = [expected, {"seed_id": "co-sem-007"}]
  else:
    summary["results"] = ["not-an-object"]
  _write_json(clean_path, summary)
  with pytest.raises(BatchSpecError, match="result membership mismatch"):
    _score_summaries(tmp_path, bindings)


def test_strict_checkout_discovery_rejects_wrong_single_case_result(
  tmp_path: Path,
) -> None:
  bindings = _normalize_scorer_runs(_scorer_case(), "checkout-flow", "smoke")
  _write_checkout_score(tmp_path, "clean", case_id="co-sem-007")
  _write_checkout_score(tmp_path, "seeded")
  with pytest.raises(BatchSpecError, match="cross-case scorer output"):
    _score_summaries(tmp_path, bindings)


def test_case_result_membership_does_not_bypass_invalid_counts(
  tmp_path: Path,
) -> None:
  bindings = _normalize_scorer_runs(_scorer_case(), "checkout-flow", "smoke")
  _write_checkout_score(tmp_path, "clean")
  seeded_path = _write_checkout_score(tmp_path, "seeded")
  seeded = json.loads(seeded_path.read_text(encoding="utf-8"))
  seeded["counts"]["recovered_seeds"] = 0
  _write_json(seeded_path, seeded)
  summaries = _score_summaries(tmp_path, bindings)
  with pytest.raises(BatchSpecError, match="scorer output mismatch"):
    _validate_score_outputs(summaries, [
      {"label": "clean", "recovered": 0, "matched": 0},
      {"label": "seeded", "recovered": 1, "matched": 1},
    ])


def test_one_case_result_can_retain_two_matched_candidates(tmp_path: Path) -> None:
  bindings = _normalize_scorer_runs(_scorer_case(), "checkout-flow", "smoke")
  _write_checkout_score(tmp_path, "clean")
  seeded_path = _write_checkout_score(tmp_path, "seeded")
  seeded = json.loads(seeded_path.read_text(encoding="utf-8"))
  seeded["results"][0]["matched_candidates"] = [
    {"candidate_id": "cand_one"}, {"candidate_id": "cand_two"},
  ]
  seeded["counts"]["matched_candidates"] = 2
  _write_json(seeded_path, seeded)
  summaries = _score_summaries(tmp_path, bindings)
  results = _validate_score_outputs(summaries, [
    {"label": "clean", "recovered": 0, "matched": 0},
    {"label": "seeded", "recovered": 1, "matched": 2},
  ])
  assert results[1]["observed"]["matched_candidates"] == 2
