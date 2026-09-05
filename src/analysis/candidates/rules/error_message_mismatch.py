from __future__ import annotations

from ..evidence_helpers import evidence_items, first_present_text, truncate_text
from ..models import RunArtifacts, RunState
from ..payload import build_candidate_payload
from .form_common import (
  build_form_control_evidence,
  compact_form_control,
  is_reviewable_control,
  supporting_payload,
)
from .structure_common import compact_page

CANDIDATE_TYPE = "error-message-mismatch"
ERROR_MESSAGE_CONTEXT_SCHEMA_VERSION = "error_message_context_v1"


def build_error_message_mismatch_candidates(
  run: RunArtifacts,
  state: RunState,
  graph_context: dict[str, object],
) -> list[dict[str, object]]:
  records: list[dict[str, object]] = []
  for control in evidence_items(state, "form_controls"):
    if not is_reviewable_control(control):
      continue
    evidence = build_form_control_evidence(state, control)
    if not _has_invalid_state(control) or not _has_associated_error_message(evidence.descriptions):
      continue
    records.append(
      build_candidate_payload(
        run=run,
        state=state,
        candidate_type=CANDIDATE_TYPE,
        primary_element_ref=evidence.control_ref,
        element_refs=evidence.element_refs,
        selection_reason=["invalid_form_control_with_associated_message_evidence"],
        required_context=[
          "form control and label",
          "current invalid or validation state",
          "associated error message",
        ],
        evidence={
          "primary": {
            "form_control": compact_form_control(control),
            "error_message": _primary_error_message(evidence.descriptions),
          },
          "supporting": {
            **supporting_payload(evidence),
            "page": compact_page(state),
            "error_message_context_v1": _build_error_message_context(control, evidence.descriptions),
          },
          "bounding_boxes": evidence.bounding_boxes,
          "dom_snippets": evidence.dom_snippets,
        },
        graph_context=graph_context,
      )
    )
  return records


def _has_invalid_state(control: dict[str, object]) -> bool:
  if control.get("invalid") is True:
    return True
  if str(control.get("aria_invalid") or "").strip().lower() in {"true", "grammar", "spelling"}:
    return True
  native = control.get("native_validity") if isinstance(control.get("native_validity"), dict) else {}
  return native.get("valid") is False


def _has_associated_error_message(descriptions: list[dict[str, object]]) -> bool:
  return bool(_description_texts(descriptions))


def _primary_error_message(descriptions: list[dict[str, object]]) -> dict[str, object]:
  for description in descriptions:
    text = truncate_text(description.get("text"), max_length=240)
    if text:
      return {
        "element_id": str(description.get("element_id") or ""),
        "selector": str(description.get("selector") or ""),
        "text": text,
        "relationship_type": description.get("relationship_type"),
        "method": description.get("method"),
      }
  return {}


def _build_error_message_context(
  control: dict[str, object],
  descriptions: list[dict[str, object]],
) -> dict[str, object]:
  native = control.get("native_validity") if isinstance(control.get("native_validity"), dict) else {}
  return {
    "schema_version": ERROR_MESSAGE_CONTEXT_SCHEMA_VERSION,
    "control": {
      "element_id": str(control.get("element_id") or ""),
      "selector": str(control.get("selector") or ""),
      "tag": str(control.get("tag") or ""),
      "role": control.get("role"),
      "type": control.get("type"),
      "name": control.get("name"),
      "id": control.get("id"),
      "label": first_present_text(control, ("label", "wrapping_label", "accessible_name", "aria_label")),
      "aria_invalid": control.get("aria_invalid"),
      "invalid": control.get("invalid"),
      "value_state": _value_state(control),
      "native_validity": native,
    },
    "associated_error_messages": [
      {
        "element_id": str(description.get("element_id") or ""),
        "selector": str(description.get("selector") or ""),
        "text": truncate_text(description.get("text"), max_length=240),
        "relationship_type": description.get("relationship_type"),
        "method": description.get("method"),
      }
      for description in descriptions
      if truncate_text(description.get("text"), max_length=240)
    ],
    "validation_state_observations": {
      "aria_invalid": control.get("aria_invalid"),
      "native_validity": native,
      "has_value": control.get("has_value"),
      "value_content_recorded": False,
    },
  }


def _description_texts(descriptions: list[dict[str, object]]) -> list[str]:
  return [
    text
    for description in descriptions
    if (text := truncate_text(description.get("text"), max_length=240))
  ]


def _value_state(control: dict[str, object]) -> str:
  has_value = control.get("has_value")
  if has_value is True:
    return "filled"
  if has_value is False:
    return "empty"
  return "unknown"
