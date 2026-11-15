from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from extension.tools.artifact_isolation import _DomParser, _Node, _Text
from extension.tools.transformed_references import (
  TransformedReferenceError,
  compute_expected_digests,
  load_transformation_authorizations,
  recipe_sha256,
  tree_sha256,
)


ROOT = Path(__file__).resolve().parents[2]
VALIDATION = ROOT / "extension" / "artifact_validation"
PACKAGE = VALIDATION / "review-evidence" / "fp-sem-058"
REQUIREMENTS = (
  VALIDATION / "transformed-reference-fp-sem-058-requirements-review-pending.json"
)
PACKET = VALIDATION / "transformed-reference-fp-sem-058-evidence-review-pending.json"
MANIFEST = PACKAGE / "package-manifest.json"


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def _canonical_sha256(value: object) -> str:
  encoded = json.dumps(
    value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
  ).encode("utf-8")
  return hashlib.sha256(encoded).hexdigest()


def _semantic_dom(path: Path) -> tuple:
  parser = _DomParser()
  parser.feed(path.read_text(encoding="utf-8"))

  def normalize(node: _Node) -> tuple:
    children = []
    for child in node.children:
      if isinstance(child, _Text):
        if child.value.strip():
          children.append(("text", child.value))
      elif isinstance(child, _Node):
        children.append((
          "node", child.tag, tuple(sorted(child.attrs.items())), normalize(child),
        ))
    return tuple(children)

  return normalize(parser.root)


def test_fp_sem_058_packet_pins_all_review_evidence() -> None:
  manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
  packet = json.loads(PACKET.read_text(encoding="utf-8"))

  assert manifest["review_status"] == "pending-independent-review"
  assert manifest["formal_authorization_established"] is False
  assert manifest["approval_record"] is None
  assert packet["review_status"] == "pending-independent-review"
  assert packet["formal_authorization_established"] is False
  assert packet["approval_record"] is None
  assert _sha256(REQUIREMENTS) == manifest["requirements"]["sha256"]
  assert _sha256(PACKET) == manifest["evidence_packet"]["sha256"]
  assert _sha256(PACKAGE / "README.md") == manifest["readme"]["sha256"]

  for evidence in manifest["evidence_trees"]:
    assert tree_sha256(ROOT / evidence["path"]) == evidence["tree_sha256"]


def test_fp_sem_058_review_pending_recipe_recomputes_but_cannot_activate() -> None:
  document = json.loads(REQUIREMENTS.read_text(encoding="utf-8"))
  authorization = document["authorizations"][0]
  source_root = PACKAGE / "clean-references-v2"

  assert document["review_status"] == "review-pending"
  with pytest.raises(
    TransformedReferenceError, match="review_status must be approved or test-only",
  ):
    load_transformation_authorizations(REQUIREMENTS)

  assert recipe_sha256(authorization) == (
    "551934d058ec061f5c1762c0ae63463454fa5b3e9c6b10cca1fed95ec5c4180a"
  )
  assert compute_expected_digests(authorization, source_root) == authorization["expected"]

  derived_ax = json.loads((
    PACKAGE
    / "derived-preview/fp-sem-058-email-status/states/state_0001/aria_snapshot.json"
  ).read_text(encoding="utf-8"))
  assert hashlib.sha256(derived_ax["raw"].encode("utf-8")).hexdigest() == (
    "ca71a05b76cfd303ff905b5fad60f5b7e147282240fa4be31a7973f578de599c"
  )
  assert _canonical_sha256(derived_ax) == authorization["expected"]["ax_sha256"]


def test_fp_sem_058_derived_and_seeded_destinations_are_semantically_equal() -> None:
  derived = PACKAGE / "derived-preview/fp-sem-058-email-status/states/state_0001"
  seeded_run = PACKAGE / "seeded-observation/fp-sem-058-seeded"
  seeded = seeded_run / "states/state_0001"
  packet = json.loads(PACKET.read_text(encoding="utf-8"))

  assert _semantic_dom(derived / "dom.html") == _semantic_dom(seeded / "dom.html")
  assert json.loads((derived / "aria_snapshot.json").read_text(encoding="utf-8")) == (
    json.loads((seeded / "aria_snapshot.json").read_text(encoding="utf-8"))
  )

  metadata = json.loads((seeded / "metadata.json").read_text(encoding="utf-8"))
  focused = metadata["focused_acquisition"]
  assert metadata["route"] == "/profile"
  assert focused["focused_state_name"] == "profile-destination"
  assert focused["benchmark_state_id"] == "FP-S007"

  transitions = json.loads((seeded_run / "transitions.json").read_text(encoding="utf-8"))
  assert len(transitions) == 1
  trigger = transitions[0]["action"]["primary_trigger"]
  assert trigger["data_testid"] == "send-code-sms"
  assert trigger["text"] == "Send code by SMS"
  assert trigger["accessible_name"] == "Send code by SMS"
  comparison = packet["seeded_versus_derived_comparison"]
  assert comparison["parsed_complete_dom_equal"] is True
  assert comparison["canonical_ax_artifact_equal"] is True
  assert comparison["raw_ax_text_equal"] is True
  assert comparison["unrelated_semantic_dom_differences"] == 0
  assert comparison["unrelated_ax_differences"] == 0
