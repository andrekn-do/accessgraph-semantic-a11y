from __future__ import annotations

import copy
import hashlib
import json
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import (
  Status,
  _resolve_authoritative_mutation,
  contract_from_dict,
  validate_case,
)
from extension.tools.transformed_references import tree_sha256


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extension/artifact_validation"
CHECKPOINT = PACKAGE / "review-evidence/booking-14-contract-recovery"
CONTRACTS = PACKAGE / "contracts/booking-14-contract-recovery-review-pending"
SOURCE_CONTRACTS = PACKAGE / "contracts/booking-scaled-batch-review-pending"
SPEC = PACKAGE / "batch-specs/booking-14-contract-recovery-v1.json"
BOOKING_ROOT = ROOT / "benchmarks/local-spas/booking-scheduler"
EFFECTS = BOOKING_ROOT / "src/benchmark/effects.js"
PREPARATION = Path(
  r"D:\Thesis\checkpoint-reviews\accessgraph-booking-50-preparation-ce5a0a10-v1")
BATCH_A = (
  "bs-sem-128", "bs-sem-129", "bs-sem-130",
  "bs-sem-119", "bs-sem-138", "bs-sem-140",
)
BATCH_B = (
  "bs-sem-118", "bs-sem-133", "bs-sem-134",
  "bs-sem-159", "bs-sem-161", "bs-sem-162",
)
BATCH_B_TARGETS = {
  "bs-sem-118": "id:review-service-heading>#text[0]",
  "bs-sem-133": "id:review-heading>#text[0]",
  "bs-sem-134": "id:directions>h2[0]>#text[0]",
  "bs-sem-159": "document>html[0]",
  "bs-sem-161": "document>html[0]",
  "bs-sem-162": "document>html[0]",
}
BATCH_C = ("bs-sem-115", "bs-sem-124")


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_tree_file(tree: str, repository_path: str) -> bytes:
  prefix = "benchmarks/local-spas/booking-scheduler/"
  assert repository_path.startswith(prefix)
  relative = repository_path.removeprefix(prefix)
  return subprocess.run(
    ["git", "show", f"{tree}:{relative}"],
    cwd=ROOT,
    check=True,
    capture_output=True,
  ).stdout


def _windows_checkout_sha(source: bytes) -> str:
  assert b"\r" not in source
  return hashlib.sha256(source.replace(b"\n", b"\r\n")).hexdigest()


def _effects_without_authorized_metadata(source: str) -> str:
  for target in set(BATCH_B_TARGETS.values()):
    line = f'    validationTargetDomPathOverride: "{target}",\n'
    expected_count = tuple(BATCH_B_TARGETS.values()).count(target)
    assert source.count(line) == expected_count
    source = source.replace(line, "")
  return source


def _contract(case_id: str) -> dict:
  return _json(CONTRACTS / f"{case_id}.json")


def _run(contract: dict, role: str) -> Path:
  return Path(contract["draft_review"]["derived_from"][f"{role}_run"])


def _summary(contract: dict, role: str) -> tuple[Path, dict]:
  case_id = contract["case_id"]
  path = (
    _run(contract, role) / "evaluation/seeded_recovery" /
    f"{case_id}-{role}/seeded_recovery_summary.json")
  return path, _json(path)


class _Snapshot(HTMLParser):
  def __init__(self) -> None:
    super().__init__()
    self.attrs: dict[str, dict[str, str | None]] = {}
    self.text: dict[str, list[str]] = {}
    self.labels: dict[str, str] = {}
    self._stack: list[tuple[str, str | None]] = []
    self._label_for: str | None = None
    self._label_text: list[str] = []

  def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
    values = dict(attrs)
    element_id = values.get("id")
    if element_id:
      self.attrs[element_id] = values
      self.text.setdefault(element_id, [])
    self._stack.append((tag, element_id))
    if tag == "label":
      self._label_for = values.get("for")
      self._label_text = []

  def handle_data(self, data: str) -> None:
    if self._label_for is not None:
      self._label_text.append(data)
    for _, element_id in reversed(self._stack):
      if element_id is not None:
        self.text[element_id].append(data)
        break

  def handle_endtag(self, tag: str) -> None:
    if tag == "label" and self._label_for is not None:
      self.labels[self._label_for] = " ".join(
        " ".join(self._label_text).split())
      self._label_for = None
      self._label_text = []
    for index in range(len(self._stack) - 1, -1, -1):
      if self._stack[index][0] == tag:
        del self._stack[index:]
        break

  def element_text(self, element_id: str) -> str:
    return " ".join("".join(self.text[element_id]).split())


def _snapshot(run: Path) -> _Snapshot:
  parser = _Snapshot()
  parser.feed((run / "states/state_0000/dom.html").read_text(encoding="utf-8"))
  return parser


def _relationship_errors(contract: dict, snapshot: _Snapshot, role: str) -> list[str]:
  binding = contract["draft_review"]["relationship_binding"]
  errors: list[str] = []
  control_id = binding["control_dom_id"]
  control = snapshot.attrs.get(control_id)
  if control is None:
    return ["control"]
  if control.get("data-testid") != binding["authoritative_target_testid"]:
    errors.append("authoritative target")
  if binding["kind"] == "native-label-for":
    if binding["label_for"] != control_id:
      errors.append("label target")
    if snapshot.labels.get(binding["label_for"]) != binding[f"{role}_label"]:
      errors.append("label text")
    required = binding["preserved_control_attributes"]
  else:
    error_id = binding["error_dom_id"]
    if control.get("aria-describedby") != binding["control_aria_describedby"]:
      errors.append("describedby")
    if binding["control_aria_describedby"] != error_id:
      errors.append("error target")
    if error_id not in snapshot.attrs:
      errors.append("error element")
    elif snapshot.element_text(error_id) != binding[f"{role}_error"]:
      errors.append("error text")
    required = binding["required_control_attributes"]
  for name, value in required.items():
    if control.get(name) != value:
      errors.append(f"control attribute {name}")
  sibling = binding.get("preserved_sibling")
  if sibling:
    sibling_attrs = snapshot.attrs.get(sibling["dom_id"])
    if sibling_attrs is None:
      errors.append("sibling")
    else:
      for name in ("data-testid", "type"):
        expected = sibling["testid" if name == "data-testid" else name]
        if sibling_attrs.get(name) != expected:
          errors.append(f"sibling {name}")
      if snapshot.labels.get(sibling["dom_id"]) != sibling["label"]:
        errors.append("sibling label")
  return errors


def test_fixed_cohort_membership_boundaries_and_projection() -> None:
  spec = _json(SPEC)
  assert spec["case_count"] == 14
  assert spec["batches"] == {
    "A": list(BATCH_A), "B": list(BATCH_B), "C": list(BATCH_C)}
  assert [case["case_id"] for case in spec["cases"]] == [
    *BATCH_A, *BATCH_B, *BATCH_C]
  assert len({case["case_id"] for case in spec["cases"]}) == 14
  assert spec["projected_if_all_fourteen_pass"] == {
    "active_cases": 300,
    "selected_manifests": 188,
    "references": 54,
    "graph_requirements": 37,
    "new_graph_requirement_cases": list(BATCH_C),
  }
  assert [item["case_id"] for item in spec["reserves"]] == [
    "bs-sem-160", "bs-sem-139", "bs-sem-116", "co-sem-092"]
  assert spec["substitution_policy"].startswith("No reserve substitution")
  assert all(case["semantic_assessment_status"] == "not-performed"
             for case in spec["cases"])
  assert all(case["approval_status"] == "not-created" for case in spec["cases"])


@pytest.mark.parametrize("case_id", BATCH_A)
def test_contract_source_evidence_candidate_and_cardinality_bindings(case_id: str) -> None:
  contract = _contract(case_id)
  review = contract["draft_review"]
  assert contract["schema_version"] == "artifact-isolation-contract-v1"
  assert contract["case_id"] == case_id
  assert contract["application"] == "booking-scheduler"
  assert contract["transition"] is None
  assert len(contract["effects"]) == len(contract["mutation_targets"]) == 1
  assert review["status"] == "technical-pass-pending-independent-review"
  assert review["formal_semantic_assessment_performed"] is False
  assert review["formal_approval_created"] is False
  assert review["active_policy_selection_created"] is False
  assert review["source_binding"]["booking_git_tree"] == (
    "517a65aadffcd65ae9a2f4e2197d657a3368db5c")
  historical_subjects = _git_tree_file(
    review["source_binding"]["booking_git_tree"],
    review["source_binding"]["subjects_path"],
  )
  historical_effects = _git_tree_file(
    review["source_binding"]["booking_git_tree"],
    review["source_binding"]["effects_path"],
  )
  assert _windows_checkout_sha(historical_subjects) == (
    review["source_binding"]["subjects_sha256"])
  assert _windows_checkout_sha(historical_effects) == (
    review["source_binding"]["effects_sha256"])
  assert _sha(ROOT / review["source_binding"]["subjects_path"]) == (
    review["source_binding"]["subjects_sha256"])
  assert _effects_without_authorized_metadata(
    (ROOT / review["source_binding"]["effects_path"]).read_text(
      encoding="utf-8")) == historical_effects.decode("utf-8")
  historical = ROOT / review["derived_from"]["historical_contract_path"]
  assert _sha(historical) == review["derived_from"]["historical_contract_sha256"]
  binding = review["candidate_binding"]
  for role in ("clean", "seeded"):
    run = _run(contract, role)
    assert run.is_relative_to(PREPARATION)
    assert tree_sha256(run) == review["retained_evidence"][f"{role}_run_tree_sha256"]
    path, summary = _summary(contract, role)
    assert _sha(path) == binding[f"{role}_summary_sha256"]
    assert summary["counts"]["candidate_recovered"] == (
      binding[f"observed_{role}_candidate_count"])
  _, seeded = _summary(contract, "seeded")
  matched = seeded["results"][0]["matched_candidates"]
  assert {entry["candidate_id"] for entry in matched} == {binding["candidate_id"]}
  assert len(matched) == binding["observed_seeded_linked_element_count"]
  assert [entry["element_id"] for entry in matched] == binding["semantic_element_ids"]
  assert binding["expected_clean_candidate_count"] == 0
  assert binding["expected_seeded_candidate_count"] == 1


@pytest.mark.parametrize("case_id,target", BATCH_B_TARGETS.items())
def test_batch_b_target_resolution_and_retained_evidence(
    case_id: str,
    target: str,
) -> None:
  contract = _json(SOURCE_CONTRACTS / f"{case_id}.json")
  contract["mutation_targets"] = [target]
  authoritative = _resolve_authoritative_mutation(
    "booking-scheduler", contract["profile"], ROOT)
  assert authoritative.targets == (target,)
  assert len(authoritative.effects) == len(contract["effects"]) == 1
  expected_effect = contract["effects"][0]
  assert authoritative.effects[0].seed_id == expected_effect["seed_id"]
  assert authoritative.effects[0].subject_id == expected_effect["subject_id"]
  assert authoritative.effects[0].property == expected_effect["property"]
  assert authoritative.effects[0].value == expected_effect["value"]

  report = validate_case(
    _run(contract, "clean"), _run(contract, "seeded"),
    contract_from_dict(contract))
  assert report["overall_status"] == Status.PASS.value
  assert report["provenance"]["status"] == Status.PASS.value
  assert report["dom_isolation_result"]["status"] == Status.PASS.value
  assert report["unexpected_differences"] == []
  assert report["missing_evidence"] == []
  assert report["states_compared"][0]["dom"]["accounted_targets"] == [target]

  _, clean = _summary(contract, "clean")
  _, seeded = _summary(contract, "seeded")
  assert clean["counts"]["candidate_recovered"] == 0
  assert seeded["counts"]["candidate_recovered"] == 1

  wrong_effect = copy.deepcopy(contract)
  wrong_effect["effects"][0]["value"] = "unrelated-value"
  wrong_report = validate_case(
    _run(contract, "clean"), _run(contract, "seeded"),
    contract_from_dict(wrong_effect))
  assert wrong_report["overall_status"] != Status.PASS.value
  assert wrong_report["provenance"]["status"] != Status.PASS.value


@pytest.mark.parametrize("case_id", BATCH_A[:3])
def test_native_label_relationships_and_preserved_siblings(case_id: str) -> None:
  contract = _contract(case_id)
  for role in ("clean", "seeded"):
    assert _relationship_errors(contract, _snapshot(_run(contract, role)), role) == []


@pytest.mark.parametrize("case_id", BATCH_A[3:])
def test_error_relationships_required_state_and_two_linked_elements(case_id: str) -> None:
  contract = _contract(case_id)
  assert contract["draft_review"]["candidate_binding"][
    "observed_seeded_linked_element_count"] == 2
  for role in ("clean", "seeded"):
    assert _relationship_errors(contract, _snapshot(_run(contract, role)), role) == []


@pytest.mark.parametrize("case_id", BATCH_A)
def test_production_validation_traces_exact_target_relationship(
    case_id: str,
) -> None:
  contract = _contract(case_id)
  report = validate_case(
    _run(contract, "clean"), _run(contract, "seeded"),
    contract_from_dict(contract))
  recorded = contract["draft_review"]["preparation_validation"]
  assert report["overall_status"] == recorded["status"] == Status.PASS.value
  assert report["provenance"]["status"] == recorded["provenance_status"] == (
    Status.PASS.value)
  assert report["dom_isolation_result"]["status"] == recorded["dom_status"] == (
    Status.PASS.value)
  assert report["ax_isolation_result"]["status"] == recorded["ax_status"] == (
    Status.PASS.value)
  assert report["transition"]["status"] == recorded["transition_status"] == (
    Status.NOT_APPLICABLE.value)
  assert report["destination_isolation"]["status"] == Status.NOT_APPLICABLE.value
  assert report["unexpected_differences"] == []
  assert len(report["missing_evidence"]) == recorded["missing_evidence_count"] == 0
  state = report["states_compared"][0]
  assert state["dom"]["accounted_targets"] == contract["mutation_targets"]


def test_targeted_negative_relationship_and_cardinality_probes() -> None:
  label = _contract("bs-sem-129")
  wrong_label = copy.deepcopy(label)
  wrong_label["draft_review"]["relationship_binding"]["label_for"] = "details-email"
  assert "label target" in _relationship_errors(
    wrong_label, _snapshot(_run(label, "seeded")), "seeded")

  error = _contract("bs-sem-138")
  wrong_error = copy.deepcopy(error)
  wrong_error["draft_review"]["relationship_binding"]["error_dom_id"] = (
    "details-email-error")
  assert "error target" in _relationship_errors(
    wrong_error, _snapshot(_run(error, "seeded")), "seeded")

  required = _contract("bs-sem-140")
  snapshot = _snapshot(_run(required, "seeded"))
  del snapshot.attrs["details-phone"]["required"]
  assert "control attribute required" in _relationship_errors(
    required, snapshot, "seeded")

  _, summary = _summary(error, "seeded")
  wrong_binding = copy.deepcopy(error["draft_review"]["candidate_binding"])
  wrong_binding["candidate_id"] = "cand_wrong"
  matched = summary["results"][0]["matched_candidates"]
  assert {entry["candidate_id"] for entry in matched} != {
    wrong_binding["candidate_id"]}
  assert len(matched) != 1


def test_checkpoint_index_historical_preservation_and_deferred_batches() -> None:
  index = _json(CHECKPOINT / "checkpoint-index.json")
  assert index["status"] == "batch-a-technical-pass-pending-independent-review"
  assert index["case_ids"] == [*BATCH_A, *BATCH_B, *BATCH_C]
  assert index["batch_spec_sha256"] == _sha(SPEC)
  assert index["readme_sha256"] == _sha(CHECKPOINT / "README.md")
  for case_id in BATCH_A:
    item = index["batch_a_cases"][case_id]
    assert _sha(ROOT / item["contract"]["path"]) == item["contract"]["sha256"]
    contract = _contract(case_id)
    assert item["candidate_id"] == contract["draft_review"][
      "candidate_binding"]["candidate_id"]
    assert item["technical_validation"] == "PASS"
  spec = _json(SPEC)
  by_id = {case["case_id"]: case for case in spec["cases"]}
  for case_id in (*BATCH_B, *BATCH_C):
    source = by_id[case_id]["source_contract"]
    assert _sha(ROOT / source["path"]) == source["sha256"]
  bs124 = _json(ROOT / by_id["bs-sem-124"]["source_contract"]["path"])
  assert bs124["transition"]["clean"]["expected_canonical_state"] == ""


def test_json_control_bytes_scope_and_current_policy_exclusion() -> None:
  paths = [SPEC, CHECKPOINT / "README.md", CHECKPOINT / "checkpoint-index.json"]
  paths.extend(sorted(CONTRACTS.glob("*.json")))
  for path in paths:
    data = path.read_bytes()
    assert not any(byte < 32 and byte not in {9, 10, 13} for byte in data), path
    if path.suffix == ".json":
      json.loads(data.decode("utf-8"))
  status = _json(PACKAGE / "implemented-current-policy-status.json")
  assert status["implemented_case_count"] == 286
  assert status["status_counts"] == {
    "PASS": 284, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "UNCONTRACTED": 0}
  plan = _json(PACKAGE / "current-policy-validation-plan.json")
  assert len(plan["active_manifests"]) == 174
  active: set[str] = set()
  for relative in plan["active_manifests"]:
    active.update(case["case_id"] for case in _json(PACKAGE / relative)["cases"])
  assert len(active) == 286
  assert not set((*BATCH_A, *BATCH_B, *BATCH_C)) & active
  assert "co-sem-092" not in active
  approval_records = list(PACKAGE.glob("*-artifact-contract-review.json"))
  for case_id in (*BATCH_A, *BATCH_B, *BATCH_C):
    assert all(case_id not in path.name for path in approval_records)
