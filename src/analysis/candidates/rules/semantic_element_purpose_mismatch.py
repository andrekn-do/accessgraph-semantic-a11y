from __future__ import annotations

from typing import Any

from ..destination_state_context import build_destination_state_context, saved_html_attributes
from ..evidence_helpers import (
  bounding_box_ref,
  dom_snippet,
  element_ref,
  evidence_items,
  first_present_text,
  is_visible,
  truncate_text,
)
from ..models import RunArtifacts, RunState
from ..payload import build_candidate_payload
from .structure_common import compact_page, relationships_for_element

CANDIDATE_TYPE = "semantic-element-purpose-mismatch"
SEMANTIC_ELEMENT_CONTEXT_SCHEMA_VERSION = "semantic_element_purpose_context_v1"
GENERIC_NATIVE_SEMANTIC_TAGS = frozenset(
  {
    "article",
    "details",
    "dialog",
    "figcaption",
    "figure",
    "table",
  }
)
SEMANTIC_ROLES = frozenset(
  {
    "alert",
    "article",
    "banner",
    "complementary",
    "contentinfo",
    "dialog",
    "form",
    "main",
    "navigation",
    "region",
    "search",
    "status",
    "table",
    "grid",
    "row",
    "cell",
    "columnheader",
    "rowheader",
  }
)
LANDMARK_PURPOSE_ROLES = frozenset(
  {
    "banner",
    "complementary",
    "contentinfo",
    "form",
    "main",
    "navigation",
    "region",
    "search",
  }
)
NATIVE_LANDMARK_TAGS_BY_ROLE = {
  "banner": {"header"},
  "complementary": {"aside"},
  "contentinfo": {"footer"},
  "form": {"form"},
  "main": {"main"},
  "navigation": {"nav"},
  "region": {"section"},
  "search": {"search"},
}
LANDMARK_PURPOSE_TAGS = frozenset(
  tag
  for tags in NATIVE_LANDMARK_TAGS_BY_ROLE.values()
  for tag in tags
)
WIDGET_LABEL_PURPOSE_ROLES = frozenset(
  {
    "tab",
    "menuitem",
    "menuitemcheckbox",
    "menuitemradio",
    "treeitem",
    "option",
    "switch",
    "checkbox",
    "radio",
    "slider",
    "spinbutton",
    "combobox",
    "button",
  }
)
WIDGET_LABEL_PURPOSE_TAGS = frozenset({"summary"})
DEDICATED_NATIVE_INTERACTIVE_TAGS = frozenset({"a", "button", "input", "textarea", "select"})
DEDICATED_INTERACTIVE_BUCKETS = frozenset({"links", "buttons", "form_controls"})


def build_semantic_element_purpose_mismatch_candidates(
  run: RunArtifacts,
  state: RunState,
  graph_context: dict[str, object],
) -> list[dict[str, object]]:
  records: list[dict[str, object]] = []
  for bucket, element in _semantic_element_sources(state):
    if not is_visible(element) or not _has_review_context(element):
      continue
    relationships = relationships_for_element(state, str(element.get("element_id") or ""))
    snippet = dom_snippet(element)
    supporting: dict[str, object] = {
      "page": compact_page(state),
      "context": element.get("context") if isinstance(element.get("context"), dict) else {},
      "structure": element.get("structure") if isinstance(element.get("structure"), dict) else {},
      "relationships": relationships,
      "semantic_element_purpose_context_v1": _build_semantic_element_context(
        state,
        bucket,
        element,
        relationships,
      ),
    }
    destination_context = build_destination_state_context(run, state, element, bucket=bucket)
    if destination_context:
      supporting["destination_state_context_v1"] = destination_context
    primary_ref = element_ref(bucket, element)
    records.append(
      build_candidate_payload(
        run=run,
        state=state,
        candidate_type=CANDIDATE_TYPE,
        primary_element_ref=primary_ref,
        element_refs=[primary_ref],
        selection_reason=["semantic_role_or_element_with_content_context"],
        required_context=[
          "semantic element or ARIA role",
          "component content and surrounding structure",
          "behavior or interaction context when available",
        ],
        evidence={
          "primary": {"semantic_element": _compact_semantic_element(bucket, element)},
          "supporting": supporting,
          "bounding_boxes": [bounding_box_ref(element)],
          "dom_snippets": [snippet] if snippet else [],
        },
        graph_context=graph_context,
      )
    )
  return records


def _semantic_element_sources(state: RunState) -> list[tuple[str, dict[str, Any]]]:
  sources: list[tuple[str, dict[str, Any]]] = []
  seen: set[str] = set()
  for bucket in ("landmarks", "forms", "focusables", "visual_cues", "tables"):
    for item in evidence_items(state, bucket):
      if not _has_generic_semantic_role_or_tag(bucket, item):
        continue
      key = _identity_key(bucket, item)
      if key in seen:
        continue
      seen.add(key)
      sources.append((bucket, item))
  return sources


def _has_generic_semantic_role_or_tag(bucket: str, item: dict[str, Any]) -> bool:
  attrs = saved_html_attributes(item.get("raw_html"))
  role = _role(item, attrs)
  tag = _tag(item)
  if _is_more_specific_widget_or_interactive_source(bucket, tag, role):
    return False
  if _is_landmark_purpose_only_source(bucket, tag, role):
    return False
  return role in SEMANTIC_ROLES or tag in GENERIC_NATIVE_SEMANTIC_TAGS


def _role(item: dict[str, Any], attrs: dict[str, str]) -> str:
  return str(item.get("role") or attrs.get("role") or "").strip().lower()


def _tag(item: dict[str, Any]) -> str:
  return str(item.get("tag") or "").strip().lower()


def _is_more_specific_widget_or_interactive_source(
  bucket: str,
  tag: str,
  role: str,
) -> bool:
  if role in WIDGET_LABEL_PURPOSE_ROLES or tag in WIDGET_LABEL_PURPOSE_TAGS:
    return True
  if role:
    return False
  return bucket in DEDICATED_INTERACTIVE_BUCKETS or tag in DEDICATED_NATIVE_INTERACTIVE_TAGS


def _is_landmark_purpose_only_source(bucket: str, tag: str, role: str) -> bool:
  if role and role not in LANDMARK_PURPOSE_ROLES:
    return False
  if role in LANDMARK_PURPOSE_ROLES:
    return not _has_non_native_landmark_role(tag, role)
  return bucket == "landmarks" or tag in LANDMARK_PURPOSE_TAGS


def _has_non_native_landmark_role(tag: str, role: str) -> bool:
  return role in LANDMARK_PURPOSE_ROLES and tag not in NATIVE_LANDMARK_TAGS_BY_ROLE.get(role, set())


def _identity_key(bucket: str, item: dict[str, Any]) -> str:
  element_id = str(item.get("element_id") or "")
  if element_id:
    return element_id
  return f"{bucket}|{item.get('selector') or ''}|{item.get('xpath') or ''}"


def _has_review_context(element: dict[str, Any]) -> bool:
  context = element.get("context") if isinstance(element.get("context"), dict) else {}
  return bool(
    first_present_text(element, ("text", "text_sample", "accessible_name", "aria_label", "title"))
    or first_present_text(context, ("nearby_text", "parent_text", "section_heading"))
  )


def _compact_semantic_element(bucket: str, element: dict[str, Any]) -> dict[str, object]:
  attrs = saved_html_attributes(element.get("raw_html"))
  return {
    "bucket": bucket,
    "element_id": str(element.get("element_id") or ""),
    "tag": str(element.get("tag") or ""),
    "role": element.get("role") or attrs.get("role") or None,
    "selector": str(element.get("selector") or ""),
    "text": truncate_text(element.get("text") or element.get("text_sample"), max_length=280),
    "accessible_name": truncate_text(element.get("accessible_name")),
    "aria_label": truncate_text(element.get("aria_label")),
    "aria_labelledby": truncate_text(element.get("aria_labelledby")),
    "aria_describedby": truncate_text(element.get("aria_describedby")),
    "title": truncate_text(element.get("title")),
  }


def _build_semantic_element_context(
  state: RunState,
  bucket: str,
  element: dict[str, Any],
  relationships: list[dict[str, object]],
) -> dict[str, object]:
  return {
    "schema_version": SEMANTIC_ELEMENT_CONTEXT_SCHEMA_VERSION,
    "element": _compact_semantic_element(bucket, element),
    "content_context": {
      "text_excerpt": truncate_text(element.get("text") or element.get("text_sample"), max_length=360),
      "accessible_name": truncate_text(element.get("accessible_name")),
      "nearby_context": element.get("context") if isinstance(element.get("context"), dict) else {},
      "surrounding_structure": element.get("structure") if isinstance(element.get("structure"), dict) else {},
    },
    "interaction_context": {
      "focusable": bucket == "focusables",
      "href": truncate_text(element.get("href")),
      "type": truncate_text(element.get("type")),
      "disabled": bool(element.get("disabled")),
    },
    "relationship_types": sorted(
      {
        str(relationship.get("type") or "")
        for relationship in relationships
        if str(relationship.get("type") or "")
      }
    ),
    "state_context": {
      "state_id": state.state_id,
      "route": str(state.metadata.get("route") or ""),
      "title": str(state.metadata.get("title") or ""),
    },
  }
