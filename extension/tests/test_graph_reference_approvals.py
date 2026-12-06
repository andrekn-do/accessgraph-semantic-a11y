from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from extension.tools import graph_reference_approvals
from extension.tools.graph_reference_approvals import (
  DEFAULT_SCHEMA_PATH,
  VALID_STATUS,
  GraphReferenceApprovalValidationError,
  load_approval_validator,
  main,
  validate_approval_file,
  validate_approval_files,
)


def _write_json(path: Path, value: object) -> None:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _synthetic_checkpoint(
  tmp_path: Path,
  *,
  application: str = "booking-scheduler",
  profile: str = "booking-clean",
  provenance_method: str = "external-acquisition-package",
  source_canonical: str | None = None,
  destination_canonical: str | None = "GEN-S002",
  decision: str = "APPROVED",
) -> tuple[Path, Path, dict, dict]:
  repo = tmp_path / "synthetic-repository"
  repo.mkdir()
  artifacts = repo / "synthetic-artifacts"
  technical_path = artifacts / "technical-results.json"
  evidence_path = artifacts / "graph.json"
  provenance_path = artifacts / "package-manifest.json"
  _write_json(technical_path, {"synthetic": True, "outcome": "PASS"})
  _write_json(evidence_path, {"synthetic": True, "states": 2})
  _write_json(provenance_path, {"synthetic": True, "files": []})

  technical_outcome = "PASS"
  review_outcome = "PASS_WITH_LIMITATIONS"
  if decision == "REJECTED":
    technical_outcome = "FAIL"
    review_outcome = "FAIL"
  elif decision == "NEEDS_ADDITIONAL_EVIDENCE":
    technical_outcome = "INSUFFICIENT_EVIDENCE"
    review_outcome = "NEEDS_ADDITIONAL_EVIDENCE"

  proposal = {
    "schema_version": "synthetic-graph-reference-proposal-v1",
    "proposal_id": "synthetic-reference-proposal-v1",
    "reference_id": "synthetic-reference-001",
    "case_id": "synthetic-sem-001",
    "application": application,
    "profile": profile,
    "status": {
      "technical_validation": "TECHNICALLY_CHECKED",
      "independent_review": review_outcome,
      "approval_recommendation": "READY_FOR_APPROVAL",
    },
    "source_revision": {"identity": "synthetic-source-revision-001"},
    "acquisition": {"run_id": "synthetic-acquisition-run-001"},
    "transition": {
      "source_state": "state_0000",
      "destination_state": "state_0001",
      "source": {
        "route": "/synthetic-source",
        "canonical_state": source_canonical,
      },
      "trigger": {"data_testid": "synthetic-continue"},
      "destination": {
        "route": "/synthetic-destination",
        "canonical_state": destination_canonical,
      },
    },
    "technical_validation": {
      "outcome": technical_outcome,
      "result_sha256": _sha256(technical_path),
    },
    "evidence": {"graph_sha256": _sha256(evidence_path)},
    "provenance": {
      "method": provenance_method,
      "package_manifest_sha256": _sha256(provenance_path),
    },
    "independent_review": {"outcome": review_outcome},
  }
  proposal_path = repo / "synthetic-proposal.json"
  _write_json(proposal_path, proposal)

  def relative(path: Path) -> str:
    return path.relative_to(repo).as_posix()

  approval = {
    "schema_version": "graph-reference-approval-v1",
    "approval_id": "synthetic-authoritative-approval-001",
    "reference": {
      "reference_id": proposal["reference_id"],
      "case_id": proposal["case_id"],
      "application": application,
      "profile": profile,
    },
    "proposal": {
      "proposal_id": proposal["proposal_id"],
      "path": relative(proposal_path),
      "sha256": _sha256(proposal_path),
    },
    "transition": {
      "source_state": "state_0000",
      "destination_state": "state_0001",
      "source": {
        "route": "/synthetic-source",
        "canonical_state": source_canonical,
      },
      "action": "synthetic-continue",
      "destination": {
        "route": "/synthetic-destination",
        "canonical_state": destination_canonical,
      },
    },
    "source_revision": {
      "name": "application-source-revision",
      "value": "synthetic-source-revision-001",
      "proposal_pointer": "/source_revision/identity",
    },
    "technical_validation": {
      "outcome": technical_outcome,
      "proposal_pointer": "/technical_validation/outcome",
      "result": {
        "name": "technical-result",
        "path": relative(technical_path),
        "sha256": _sha256(technical_path),
        "proposal_pointer": "/technical_validation/result_sha256",
      },
    },
    "evidence": {
      "bindings": [{
        "name": "graph",
        "path": relative(evidence_path),
        "sha256": _sha256(evidence_path),
        "proposal_pointer": "/evidence/graph_sha256",
      }],
    },
    "provenance": {
      "method": provenance_method,
      "identities": [{
        "name": "acquisition-run",
        "value": "synthetic-acquisition-run-001",
        "proposal_pointer": "/acquisition/run_id",
      }],
      "bindings": [{
        "name": "package-manifest",
        "path": relative(provenance_path),
        "sha256": _sha256(provenance_path),
        "proposal_pointer": "/provenance/package_manifest_sha256",
      }],
    },
    "independent_review": {
      "outcome": review_outcome,
      "proposal_pointer": "/independent_review/outcome",
      "basis": "Synthetic independent-review fixture; not an actual approval.",
    },
    "decision": {
      "outcome": decision,
      "reviewer": {
        "identity": "synthetic-reviewer@example.invalid",
        "role": "synthetic-test-reviewer",
        "authority_basis": "Synthetic test fixture only; no external authority.",
      },
      "decided_at": "2026-12-06T00:00:00Z",
      "rationale": "Synthetic decision used only to test structural validation.",
      "limitations": ["No real reference or reviewer is represented."],
    },
  }
  approval_path = repo / "synthetic-approval.json"
  _write_json(approval_path, approval)
  return repo, approval_path, approval, proposal


def _rewrite_approval(path: Path, approval: dict) -> None:
  _write_json(path, approval)


def _assert_invalid(repo: Path, path: Path, message: str) -> None:
  with pytest.raises(GraphReferenceApprovalValidationError, match=message):
    validate_approval_file(path, repo_root=repo)


def test_schema_is_valid_draft_2020_12() -> None:
  validator = load_approval_validator(DEFAULT_SCHEMA_PATH)
  assert validator.schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
  assert validator.schema["title"] == "Authoritative approval for one graph reference"


@pytest.mark.parametrize(("application", "profile", "method"), [
  ("booking-scheduler", "booking-clean", "external-acquisition-package"),
  ("checkout-flow", "checkout-clean", "repository-owned-capture"),
  ("generic-initialized-app", "initialized-clean", "initialized-reference"),
])
def test_generic_approved_record_supports_application_and_provenance_forms(
  tmp_path: Path,
  application: str,
  profile: str,
  method: str,
) -> None:
  repo, path, _, _ = _synthetic_checkpoint(
    tmp_path,
    application=application,
    profile=profile,
    provenance_method=method,
  )
  result = validate_approval_file(path, repo_root=repo)
  assert result == {
    "status": VALID_STATUS,
    "approval_id": "synthetic-authoritative-approval-001",
    "reference_id": "synthetic-reference-001",
    "case_id": "synthetic-sem-001",
    "decision": "APPROVED",
  }


@pytest.mark.parametrize(("source", "destination"), [
  (None, "GEN-S002"),
  ("GEN-S001", None),
  ("GEN-S001", "GEN-S002"),
])
def test_explicit_null_and_nonempty_canonical_identities_are_exact(
  tmp_path: Path,
  source: str | None,
  destination: str | None,
) -> None:
  repo, path, _, _ = _synthetic_checkpoint(
    tmp_path,
    source_canonical=source,
    destination_canonical=destination,
  )
  assert validate_approval_file(path, repo_root=repo)["status"] == VALID_STATUS


@pytest.mark.parametrize(
  "decision", ["APPROVED", "REJECTED", "NEEDS_ADDITIONAL_EVIDENCE"])
def test_all_authoritative_decisions_are_representable(
  tmp_path: Path,
  decision: str,
) -> None:
  repo, path, _, _ = _synthetic_checkpoint(tmp_path, decision=decision)
  assert validate_approval_file(path, repo_root=repo)["decision"] == decision


def test_validation_is_registry_graph_requirement_and_policy_independent(
  tmp_path: Path,
) -> None:
  repo, path, _, _ = _synthetic_checkpoint(tmp_path)
  unrelated = {
    repo / "extension/artifact_validation/current-policy-validation-plan.json": b"not json\n",
    repo / "extension/artifact_validation/graph-validation-requirements.json": b"{}\n",
    repo / "extension/artifact_validation/reference-registry.json": b"[]\n",
  }
  for file_path, content in unrelated.items():
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_bytes(content)
  before = {file_path: file_path.read_bytes() for file_path in unrelated}
  assert validate_approval_file(path, repo_root=repo)["status"] == VALID_STATUS
  for file_path, content in before.items():
    assert file_path.read_bytes() == content
  for file_path in unrelated:
    file_path.unlink()
  assert validate_approval_file(path, repo_root=repo)["status"] == VALID_STATUS
  for file_path in before:
    assert not file_path.exists()


def test_cli_reports_authoritative_approval_without_activation_claim(
  tmp_path: Path,
  capsys: pytest.CaptureFixture[str],
) -> None:
  repo, path, _, _ = _synthetic_checkpoint(tmp_path)
  assert main([
    "validate", "--approval", str(path), "--repo-root", str(repo),
  ]) == 0
  output = json.loads(capsys.readouterr().out)
  assert output["status"] == VALID_STATUS
  assert output["approval_count"] == 1
  assert "ACTIVE" not in json.dumps(output)


@pytest.mark.parametrize(("mutation", "message"), [
  (lambda record: record.pop("schema_version"), "schema_version"),
  (lambda record: record.pop("approval_id"), "approval_id"),
  (lambda record: record["decision"]["reviewer"].pop("identity"), "identity"),
  (lambda record: record["decision"].pop("decided_at"), "decided_at"),
  (
    lambda record: record["decision"].update({"decided_at": "not-a-timestamp"}),
    "does not match",
  ),
  (
    lambda record: record["decision"].update({"outcome": "AUTHORIZED"}),
    "AUTHORIZED",
  ),
  (lambda record: record["proposal"].pop("sha256"), "sha256"),
  (
    lambda record: record["proposal"].update({"sha256": "f" * 64}),
    "proposal digest mismatch",
  ),
  (
    lambda record: record["reference"].update({"reference_id": "other-reference"}),
    "reference reference_id mismatch",
  ),
  (
    lambda record: record["reference"].update({"case_id": "other-sem-999"}),
    "reference case_id mismatch",
  ),
  (
    lambda record: record["reference"].update({"application": "other-app"}),
    "reference application mismatch",
  ),
  (
    lambda record: record["reference"].update({"profile": "other-profile"}),
    "reference profile mismatch",
  ),
  (
    lambda record: record["transition"]["source"].update({"route": "/wrong"}),
    "source route mismatch",
  ),
  (
    lambda record: record["transition"]["destination"].update({"route": "/wrong"}),
    "destination route mismatch",
  ),
  (
    lambda record: record["transition"].update({"action": "wrong-action"}),
    "transition action mismatch",
  ),
  (
    lambda record: record["technical_validation"].update({"outcome": "FAIL"}),
    "was expected",
  ),
  (
    lambda record: record["evidence"]["bindings"][0].update({"sha256": "f" * 64}),
    "evidence graph file digest mismatch",
  ),
  (
    lambda record: record["transition"]["source"].pop("canonical_state"),
    "canonical_state",
  ),
  (
    lambda record: record["transition"]["source"].update({
      "canonical_state": "INVENTED-S999"}),
    "source canonical identity mismatch",
  ),
  (
    lambda record: record["transition"]["source"].update({"canonical_state": ""}),
    "canonical_state",
  ),
  (
    lambda record: record.update({"active_reference_registry": "enabled"}),
    "Additional properties are not allowed",
  ),
  (
    lambda record: record["technical_validation"].update({
      "proposal_pointer": "/status/technical_validation"}),
    "does not match",
  ),
])
def test_distinct_invalid_approval_mechanisms_are_rejected(
  tmp_path: Path,
  mutation,
  message: str,
) -> None:
  repo, path, approval, _ = _synthetic_checkpoint(tmp_path)
  mutation(approval)
  _rewrite_approval(path, approval)
  _assert_invalid(repo, path, message)


def test_approved_decision_requires_ready_proposal(
  tmp_path: Path,
) -> None:
  repo, path, approval, proposal = _synthetic_checkpoint(tmp_path)
  proposal["status"]["approval_recommendation"] = "NOT_READY"
  proposal_path = repo / approval["proposal"]["path"]
  _write_json(proposal_path, proposal)
  approval["proposal"]["sha256"] = _sha256(proposal_path)
  _rewrite_approval(path, approval)
  _assert_invalid(repo, path, "approved proposal status approval_recommendation")


def test_independent_review_cannot_be_substituted(
  tmp_path: Path,
) -> None:
  repo, path, approval, _ = _synthetic_checkpoint(tmp_path)
  approval["independent_review"]["outcome"] = "PASS"
  _rewrite_approval(path, approval)
  _assert_invalid(repo, path, "independent review outcome mismatch")


def test_duplicate_reference_ownership_is_rejected_for_a_supplied_set(
  tmp_path: Path,
) -> None:
  repo, first_path, approval, _ = _synthetic_checkpoint(tmp_path)
  second = copy.deepcopy(approval)
  second["approval_id"] = "synthetic-authoritative-approval-002"
  second_path = repo / "synthetic-approval-2.json"
  _write_json(second_path, second)
  with pytest.raises(
    GraphReferenceApprovalValidationError, match="duplicate reference ownership"):
    validate_approval_files([first_path, second_path], repo_root=repo)


def test_duplicate_binding_names_are_rejected(
  tmp_path: Path,
) -> None:
  repo, path, approval, _ = _synthetic_checkpoint(tmp_path)
  duplicate = copy.deepcopy(approval["evidence"]["bindings"][0])
  duplicate["name"] = "technical-result"
  approval["evidence"]["bindings"].append(duplicate)
  _rewrite_approval(path, approval)
  _assert_invalid(repo, path, "duplicate artifact binding name")


def test_validation_is_read_only_for_every_fixture_file(tmp_path: Path) -> None:
  repo, path, _, _ = _synthetic_checkpoint(tmp_path)
  before = {
    file_path.relative_to(repo): file_path.read_bytes()
    for file_path in repo.rglob("*") if file_path.is_file()
  }
  validate_approval_file(path, repo_root=repo)
  after = {
    file_path.relative_to(repo): file_path.read_bytes()
    for file_path in repo.rglob("*") if file_path.is_file()
  }
  assert after == before


def test_proposal_replacement_after_single_read_uses_verified_bytes(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  repo, approval_path, approval, proposal = _synthetic_checkpoint(tmp_path)
  proposal_path = repo / approval["proposal"]["path"]
  original_bytes = proposal_path.read_bytes()
  expected_digest = approval["proposal"]["sha256"]
  assert hashlib.sha256(original_bytes).hexdigest() == expected_digest

  replacement = copy.deepcopy(proposal)
  replacement["schema_version"] = "synthetic-graph-reference-proposal-v1-replaced"
  replacement_bytes = (json.dumps(replacement, indent=2) + "\n").encode("utf-8")
  assert hashlib.sha256(replacement_bytes).hexdigest() != expected_digest

  proposal_reads = 0
  original_read_bytes = Path.read_bytes
  parsed_proposal_buffers: list[bytes] = []
  original_json_loads = json.loads

  def replace_after_proposal_read(path: Path) -> bytes:
    nonlocal proposal_reads
    data = original_read_bytes(path)
    if path.resolve() == proposal_path.resolve():
      proposal_reads += 1
      if proposal_reads == 1:
        proposal_path.write_bytes(replacement_bytes)
    return data

  def capture_json_loads(data, *args, **kwargs):
    parsed = original_json_loads(data, *args, **kwargs)
    if isinstance(parsed, dict) and parsed.get("proposal_id") == proposal["proposal_id"]:
      parsed_proposal_buffers.append(
        data if isinstance(data, bytes) else data.encode("utf-8"))
    return parsed

  monkeypatch.setattr(Path, "read_bytes", replace_after_proposal_read)
  monkeypatch.setattr(graph_reference_approvals.json, "loads", capture_json_loads)
  result = validate_approval_file(approval_path, repo_root=repo)

  assert result["status"] == VALID_STATUS
  assert proposal_reads == 1
  assert parsed_proposal_buffers == [original_bytes]
  assert hashlib.sha256(parsed_proposal_buffers[0]).hexdigest() == expected_digest
  assert original_read_bytes(proposal_path) == replacement_bytes
  assert hashlib.sha256(replacement_bytes).hexdigest() != expected_digest
