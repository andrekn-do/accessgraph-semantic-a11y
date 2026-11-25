from __future__ import annotations

from urllib.parse import unquote, urlsplit

from ..evidence_helpers import (
  bounding_box_ref,
  dom_snippet,
  element_ref,
  evidence_items,
  first_present_text,
  truncate_text,
)
from ..models import RunArtifacts, RunState
from ..payload import build_candidate_payload
from .form_common import (
  FormControlEvidence,
  build_form_control_evidence,
  compact_form_control,
  is_reviewable_control,
  supporting_payload,
)
from .structure_common import compact_page

CANDIDATE_TYPE = "error-message-mismatch"
ERROR_MESSAGE_CONTEXT_SCHEMA_VERSION = "error_message_context_v1"
ERROR_SUMMARY_LINK_CONTEXT_SCHEMA_VERSION = "error_summary_link_context_v1"
FRAGMENT_RESOLUTION_SCHEMA_VERSION = "fragment_resolution_v1"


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
  records.extend(_build_error_summary_link_candidates(run, state, graph_context))
  return records


def _build_error_summary_link_candidates(
  run: RunArtifacts,
  state: RunState,
  graph_context: dict[str, object],
) -> list[dict[str, object]]:
  controls = [
    control
    for control in evidence_items(state, "form_controls")
    if is_reviewable_control(control)
  ]
  control_evidence = [build_form_control_evidence(state, control) for control in controls]
  records: list[dict[str, object]] = []

  for link in evidence_items(state, "links"):
    link_form = _link_parent_form(link)
    summary_context = _link_summary_context(link)
    message = _normalized_error_text(
      first_present_text(link, ("accessible_name", "text"))
    )
    if not _is_alert_context(summary_context) or not message:
      continue

    source_matches: list[tuple[FormControlEvidence, dict[str, object]]] = []
    for evidence in control_evidence:
      if not _has_invalid_state(evidence.control):
        continue
      matching_descriptions = [
        description
        for description in evidence.descriptions
        if _normalized_error_text(description.get("text")) == message
      ]
      if matching_descriptions:
        source_matches.append((evidence, matching_descriptions[0]))
    if len(source_matches) != 1:
      continue

    source, description = source_matches[0]
    fragment_resolution = _unique_fragment_resolution(link)
    destination_id = str(fragment_resolution.get("fragment_id") or "")
    if not destination_id:
      continue
    source_form_id = str(source.parent_form.get("element_id") or "")
    if not source_form_id:
      continue
    target = (
      fragment_resolution.get("target")
      if isinstance(fragment_resolution.get("target"), dict)
      else {}
    )
    target_element_id = str(target.get("element_id") or "")
    destination_matches = [
      evidence
      for evidence in control_evidence
      if str(evidence.control.get("element_id") or "") == target_element_id
      and str(evidence.control.get("id") or "") == destination_id
    ]
    if len(destination_matches) != 1:
      continue

    destination = destination_matches[0]
    if str(destination.parent_form.get("element_id") or "") != source_form_id:
      continue
    link_ref = {
      **element_ref("links", link),
      "relationship_role": "error_summary_link",
    }
    source_refs = [
      {
        **ref,
        "relationship_role": f"source_{ref.get('relationship_role') or 'evidence'}",
      }
      for ref in source.element_refs
    ]
    destination_ref = {
      **destination.control_ref,
      "relationship_role": "destination_control",
    }
    link_snippet = dom_snippet(link)
    records.append(
      build_candidate_payload(
        run=run,
        state=state,
        candidate_type=CANDIDATE_TYPE,
        primary_element_ref=link_ref,
        element_refs=_dedupe_element_refs([link_ref, *source_refs, destination_ref]),
        selection_reason=["error_summary_link_with_resolved_form_control_evidence"],
        required_context=[
          "error summary link message",
          "invalid source control with an associated message",
          "document-unique same-form fragment destination control",
        ],
        evidence={
          "primary": {
            "link": _compact_summary_link(link, link_form),
          },
          "supporting": {
            "page": compact_page(state),
            ERROR_SUMMARY_LINK_CONTEXT_SCHEMA_VERSION: _build_error_summary_link_context(
              link=link,
              link_form=link_form,
              summary_context=summary_context,
              source=source,
              description=description,
              destination=destination,
              destination_id=destination_id,
              fragment_resolution=fragment_resolution,
            ),
          },
          "bounding_boxes": [
            bounding_box_ref(link),
            *source.bounding_boxes,
            *destination.bounding_boxes,
          ],
          "dom_snippets": [
            *([link_snippet] if link_snippet else []),
            *source.dom_snippets,
            *destination.dom_snippets,
          ],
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


def _link_parent_form(link: dict[str, object]) -> dict[str, object]:
  structure = link.get("structure") if isinstance(link.get("structure"), dict) else {}
  parent_form = (
    structure.get("parent_form")
    if isinstance(structure.get("parent_form"), dict)
    else {}
  )
  return {
    "element_id": str(parent_form.get("element_id") or ""),
    "selector": str(parent_form.get("selector") or ""),
    "accessible_name": parent_form.get("accessible_name"),
  }


def _link_summary_context(link: dict[str, object]) -> dict[str, object]:
  structure = link.get("structure") if isinstance(link.get("structure"), dict) else {}
  raw_roles = (
    structure.get("ancestor_roles")
    if isinstance(structure.get("ancestor_roles"), list)
    else []
  )
  nearest_heading = (
    structure.get("nearest_heading")
    if isinstance(structure.get("nearest_heading"), dict)
    else {}
  )
  return {
    "ancestor_roles": [str(role) for role in raw_roles if str(role)],
    "nearest_heading": {
      "element_id": str(nearest_heading.get("element_id") or ""),
      "selector": str(nearest_heading.get("selector") or ""),
      "tag": str(nearest_heading.get("tag") or ""),
      "text": truncate_text(nearest_heading.get("text")),
    },
  }


def _is_alert_context(context: dict[str, object]) -> bool:
  roles = context.get("ancestor_roles")
  return isinstance(roles, list) and any(
    str(role).casefold() == "alert" for role in roles
  )


def _same_page_fragment_id(value: object) -> str:
  href = str(value or "").strip()
  if not href.startswith("#"):
    return ""
  parsed = urlsplit(href)
  if parsed.scheme or parsed.netloc or parsed.path or parsed.query:
    return ""
  return unquote(parsed.fragment).strip()


def _unique_fragment_resolution(link: dict[str, object]) -> dict[str, object]:
  resolution = (
    link.get("fragment_resolution")
    if isinstance(link.get("fragment_resolution"), dict)
    else {}
  )
  target = resolution.get("target") if isinstance(resolution.get("target"), dict) else {}
  destination_id = _same_page_fragment_id(link.get("href"))
  if (
    resolution.get("schema_version") != FRAGMENT_RESOLUTION_SCHEMA_VERSION
    or resolution.get("status") != "unique"
    or resolution.get("match_count") != 1
    or str(resolution.get("raw_href") or "") != str(link.get("href") or "")
    or str(resolution.get("fragment_id") or "") != destination_id
    or not destination_id
    or str(target.get("id") or "") != destination_id
    or not str(target.get("element_id") or "")
  ):
    return {}
  return resolution


def _normalized_error_text(value: object) -> str:
  text = truncate_text(value, max_length=240)
  if text.casefold().startswith("error:"):
    text = text[len("error:"):].strip()
  return " ".join(text.casefold().split())


def _compact_summary_link(
  link: dict[str, object],
  parent_form: dict[str, object],
) -> dict[str, object]:
  return {
    "element_id": str(link.get("element_id") or ""),
    "selector": str(link.get("selector") or ""),
    "tag": str(link.get("tag") or ""),
    "role": link.get("role"),
    "text": truncate_text(link.get("text")),
    "accessible_name": truncate_text(link.get("accessible_name")),
    "href": str(link.get("href") or ""),
    "target": link.get("target"),
    "parent_form": parent_form,
  }


def _build_error_summary_link_context(
  *,
  link: dict[str, object],
  link_form: dict[str, object],
  summary_context: dict[str, object],
  source: FormControlEvidence,
  description: dict[str, object],
  destination: FormControlEvidence,
  destination_id: str,
  fragment_resolution: dict[str, object],
) -> dict[str, object]:
  source_control = compact_form_control(source.control)
  destination_control = compact_form_control(destination.control)
  return {
    "schema_version": ERROR_SUMMARY_LINK_CONTEXT_SCHEMA_VERSION,
    "summary_link": _compact_summary_link(link, link_form),
    "summary_context": summary_context,
    "source": {
      "form_control": source_control,
      "associated_error_message": _compact_error_message(description),
      "parent_form": source.parent_form,
    },
    "destination": {
      "fragment_id": destination_id,
      "fragment_resolution": _compact_fragment_resolution(fragment_resolution),
      "form_control": destination_control,
      "parent_form": destination.parent_form,
    },
    "relationship_observations": {
      "summary_message_matches_associated_error": True,
      "summary_link_in_alert_context": True,
      "source_and_destination_share_form": True,
      "document_unique_fragment_target": True,
      "fragment_matches_destination_control_id": True,
      "resolved_target_matches_destination_control": True,
      "source_and_destination_differ": (
        str(source.control.get("element_id") or "")
        != str(destination.control.get("element_id") or "")
      ),
    },
  }


def _compact_fragment_resolution(resolution: dict[str, object]) -> dict[str, object]:
  target = resolution.get("target") if isinstance(resolution.get("target"), dict) else {}
  return {
    "schema_version": resolution.get("schema_version"),
    "status": resolution.get("status"),
    "raw_href": str(resolution.get("raw_href") or ""),
    "fragment_id": str(resolution.get("fragment_id") or ""),
    "match_count": resolution.get("match_count"),
    "target": {
      "element_id": str(target.get("element_id") or ""),
      "selector": str(target.get("selector") or ""),
      "xpath": str(target.get("xpath") or ""),
      "tag": str(target.get("tag") or ""),
      "role": target.get("role"),
      "id": str(target.get("id") or ""),
      "visible": target.get("visible"),
    },
  }


def _compact_error_message(description: dict[str, object]) -> dict[str, object]:
  return {
    "element_id": str(description.get("element_id") or ""),
    "selector": str(description.get("selector") or ""),
    "text": truncate_text(description.get("text"), max_length=240),
    "relationship_type": description.get("relationship_type"),
    "method": description.get("method"),
  }


def _dedupe_element_refs(refs: list[dict[str, object]]) -> list[dict[str, object]]:
  deduped: list[dict[str, object]] = []
  seen: set[tuple[str, str, str]] = set()
  for ref in refs:
    key = (
      str(ref.get("bucket") or ""),
      str(ref.get("element_id") or ""),
      str(ref.get("relationship_role") or ""),
    )
    if key in seen:
      continue
    seen.add(key)
    deduped.append(ref)
  return deduped
