from __future__ import annotations

import copy
import hashlib
import json
import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from extension.tools import artifact_isolation
from extension.tools.artifact_isolation import Status


REPOSITORY = Path(__file__).resolve().parents[2]
ACQUISITION = Path(
  r"D:\Thesis\checkpoint-reviews\accessgraph-checkout-batch4-group3-"
  r"address-payment-acquisition-655993c8-v1"
)
OFFLINE = Path(
  r"D:\Thesis\checkpoint-reviews\accessgraph-checkout-batch4-group3-"
  r"address-payment-offline-655993c8-v1"
)
ACQUISITION_MANIFEST_SHA256 = (
  "329308b7d6930f224469f1ba24fae7a17eb6cd8f78fafd6d56868fba1e3d9b8e")
OFFLINE_MANIFEST_SHA256 = (
  "b56c43c90caee55c232ab50d45b008771464991f2692d60b28cc133afe51e1a4")

CASES = {
  "co-sem-087": {
    "state": "state_0002",
    "route": "/checkout/address",
    "canonical": "CO-S003",
    "candidate_id": "cand_f0ae1db34f5a",
    "element_id": "e_881e4981",
    "control_selector": "input#address-email",
    "control_id": "address-email",
    "control_name": "email",
    "control_test_id": "address-email",
    "label_element_id": "e_cb2f6b81",
    "label_path": "testid:address-form>div[0]>div[1]>label[0]",
    "text_path": (
      "testid:address-form>div[0]>div[1]>label[0]>span[0]>#text[0]"),
    "clean_text": "Email",
    "seeded_text": "Full name",
    "unrelated_label": (
      '<label for="address-fullName"><span>Full name</span>',
      '<label for="address-fullName"><span>Customer name</span>',
    ),
    "other_control": ('name="fullName"', 'name="givenName"'),
    "extra_text": ("Shipping details</h2>", "Delivery details</h2>"),
    "wrong_state": "state_0003",
  },
  "co-sem-088": {
    "state": "state_0003",
    "route": "/checkout/payment",
    "canonical": "CO-S004",
    "candidate_id": "cand_328b7a43d0b0",
    "element_id": "e_ad4adaaf",
    "control_selector": "input#payment-cardNumber",
    "control_id": "payment-cardNumber",
    "control_name": "cardNumber",
    "control_test_id": "payment-card-number",
    "label_element_id": "e_a3fbacff",
    "label_path": (
      "testid:payment-form>fieldset[0]>div[0]>div[1]>label[0]"),
    "text_path": (
      "testid:payment-form>fieldset[0]>div[0]>div[1]>label[0]>span[0]>#text[0]"),
    "clean_text": "Card number",
    "seeded_text": "Street address",
    "unrelated_label": (
      '<label for="payment-securityCode"><span>Security code</span>',
      '<label for="payment-securityCode"><span>Security token</span>',
    ),
    "other_control": ('name="securityCode"', 'name="securityToken"'),
    "extra_text": ("Payment method</h2>", "Payment details</h2>"),
    "wrong_state": "state_0002",
  },
}


def _json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8-sig"))


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _require_packages() -> None:
  if not ACQUISITION.is_dir() or not OFFLINE.is_dir():
    pytest.skip("verified Checkout Batch 4 Group 3 packages are not available")
  assert _sha256(ACQUISITION / "package-files.sha256") == (
    ACQUISITION_MANIFEST_SHA256)
  assert _sha256(OFFLINE / "package-files.sha256") == OFFLINE_MANIFEST_SHA256


def _candidate(case_id: str) -> dict:
  path = (
    OFFLINE / "payload/candidate-recovery" / case_id
    / "seeded-candidates/candidates.jsonl"
  )
  candidate_id = CASES[case_id]["candidate_id"]
  for line in path.read_text(encoding="utf-8").splitlines():
    candidate = json.loads(line)
    if candidate.get("candidate_id") == candidate_id:
      return candidate
  raise AssertionError(f"candidate {candidate_id} not found for {case_id}")


def _contract(case_id: str) -> artifact_isolation.IsolationContract:
  spec = CASES[case_id]
  original = _json(OFFLINE / "payload/strict-isolation" / f"{case_id}.json")
  authoritative = artifact_isolation._resolve_authoritative_mutation(
    "checkout-flow", f"checkout-{case_id}", REPOSITORY)
  replacements = original["states_compared"][0]["ax"]["replacements"]
  return artifact_isolation.IsolationContract(
    case_id=case_id,
    application="checkout-flow",
    profile=f"checkout-{case_id}",
    effects=authoritative.effects,
    mutation_targets=authoritative.targets,
    states=(artifact_isolation.StateContract(
      label="target",
      clean_state=spec["state"],
      seeded_state=spec["state"],
      expected_route=spec["route"],
      expected_canonical_state=spec["canonical"],
      dom_differences=(artifact_isolation.DomDifference(
        path=spec["text_path"], kind="text", field="value",
        clean=spec["clean_text"], seeded=spec["seeded_text"],
      ),),
      ax_replacements=tuple(
        artifact_isolation.AxReplacement(**item) for item in replacements),
    ),),
  )


def _run(case_id: str, clean: Path, seeded: Path,
         contract: artifact_isolation.IsolationContract | None = None) -> dict:
  return artifact_isolation.validate_case(
    clean, seeded, contract or _contract(case_id))


def _source_runs(case_id: str) -> tuple[Path, Path]:
  return (
    ACQUISITION / "payload/clean/address-payment",
    ACQUISITION / "payload/seeded" / case_id,
  )


def _copy_runs(tmp_path: Path, case_id: str, label: str) -> tuple[Path, Path]:
  clean_source, seeded_source = _source_runs(case_id)
  clean, seeded = tmp_path / label / "clean", tmp_path / label / "seeded"
  shutil.copytree(clean_source, clean)
  shutil.copytree(seeded_source, seeded)
  return clean, seeded


def _replace_once(path: Path, old: str, new: str) -> None:
  content = path.read_text(encoding="utf-8")
  assert content.count(old) == 1, (path, old)
  path.write_text(content.replace(old, new, 1), encoding="utf-8")


@pytest.mark.parametrize("case_id", CASES)
def test_corrected_label_target_preserves_control_relationship_and_history(
  case_id: str,
) -> None:
  _require_packages()
  spec = CASES[case_id]
  original = _json(OFFLINE / "payload/strict-isolation" / f"{case_id}.json")
  contract = _contract(case_id)
  candidate = _candidate(case_id)

  assert original["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert original["dom_isolation_result"]["status"] == (
    Status.INSUFFICIENT_EVIDENCE.value)
  assert original["mutation_targets"] == [spec["control_test_id"]]
  assert contract.mutation_targets == (spec["text_path"],)

  assert candidate["candidate_id"] == spec["candidate_id"]
  assert candidate["state_id"] == spec["state"]
  assert candidate["primary_element_ref"]["element_id"] == spec["element_id"]
  assert candidate["primary_element_ref"]["selector"] == spec["control_selector"]
  control = candidate["evidence"]["primary"]["form_control"]
  assert (control["id"], control["name"]) == (
    spec["control_id"], spec["control_name"])
  labels = candidate["evidence"]["supporting"]["labels"]
  assert len(labels) == 1
  assert labels[0]["element_id"] == spec["label_element_id"]
  assert (labels[0]["relationship_type"], labels[0]["method"]) == (
    "labels", "for")

  seeded_dom = (
    _source_runs(case_id)[1] / "states" / spec["state"] / "dom.html"
  ).read_text(encoding="utf-8")
  assert f'<label for="{spec["control_id"]}">' in seeded_dom
  assert f'id="{spec["control_id"]}"' in seeded_dom
  assert spec["text_path"].startswith(spec["label_path"] + ">")


@pytest.mark.parametrize("case_id", CASES)
def test_corrected_production_isolation_passes_exact_label_only(case_id: str) -> None:
  _require_packages()
  report = _run(case_id, *_source_runs(case_id))
  assert report["overall_status"] == Status.PASS.value, report
  assert report["dom_isolation_result"]["status"] == Status.PASS.value
  assert report["ax_isolation_result"]["status"] == Status.PASS.value
  assert report["mutation_targets"] == [CASES[case_id]["text_path"]]
  assert report["target_coverage"]["accounted_targets"] == [
    CASES[case_id]["text_path"]]
  assert report["unexpected_differences"] == []


@pytest.mark.parametrize("case_id", CASES)
def test_label_authorization_rejects_all_bounded_negative_probes(
  tmp_path: Path, case_id: str,
) -> None:
  _require_packages()
  spec = CASES[case_id]
  contract = _contract(case_id)
  target = (
    f'<label for="{spec["control_id"]}"><span>{spec["seeded_text"]}</span>')
  clean_target = (
    f'<label for="{spec["control_id"]}"><span>{spec["clean_text"]}</span>')
  probes = {
    "unrelated-label": spec["unrelated_label"],
    "other-control": spec["other_control"],
    "incorrect-seeded-label": (
      target,
      f'<label for="{spec["control_id"]}"><span>Incorrect label</span>',
    ),
    "missing-intended-label": (target, clean_target),
    "broken-label-association": (
      target,
      f'<label for="unrelated-control"><span>{spec["seeded_text"]}</span>',
    ),
    "additional-unrelated-text": spec["extra_text"],
  }
  for label, (old, new) in probes.items():
    clean, seeded = _copy_runs(tmp_path, case_id, label)
    dom = seeded / "states" / spec["state"] / "dom.html"
    _replace_once(dom, old, new)
    report = _run(case_id, clean, seeded, contract)
    assert report["overall_status"] == Status.FAIL.value, (label, report)
    assert report["dom_isolation_result"]["status"] == Status.FAIL.value, (
      label, report)

  wrong_path = replace(
    contract, mutation_targets=(spec["label_path"] + ">span[1]>#text[0]",))
  report = _run(case_id, *_source_runs(case_id), wrong_path)
  assert report["overall_status"] == Status.FAIL.value
  assert report["provenance"]["status"] == Status.FAIL.value

  state = replace(
    contract.states[0], clean_state=spec["wrong_state"],
    seeded_state=spec["wrong_state"])
  report = _run(
    case_id, *_source_runs(case_id), replace(contract, states=(state,)))
  assert report["overall_status"] == Status.FAIL.value
  assert report["dom_isolation_result"]["status"] == Status.FAIL.value


def test_unrelated_existing_form_label_targets_are_unchanged() -> None:
  expected = {
    "checkout-co-sem-086": (
      "testid:payment-form>fieldset[0]>div[0]>div[1]>label[0]>span[0]>#text[0]",
      "testid:payment-form>fieldset[0]>div[0]>div[3]>label[0]>span[0]>#text[0]",
    ),
    "checkout-co-sem-107": (
      "testid:address-form>div[0]>div[5]>label[0]>span[0]>#text[0]",),
  }
  for profile, targets in expected.items():
    mutation = artifact_isolation._resolve_authoritative_mutation(
      "checkout-flow", profile, REPOSITORY)
    assert mutation.targets == targets
