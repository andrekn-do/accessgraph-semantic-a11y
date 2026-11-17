"""Shared helpers for compacting Accessibility context into candidate records."""

from __future__ import annotations

from typing import Any

from .models import MAX_SNIPPET_LENGTH, RunState

CURRENT_NAVIGATION_SCHEMA = "state_current_navigation_v1"
CURRENT_NAVIGATION_ITEM_LIMIT = 8


def evidence_items(state: RunState, key: str) -> list[dict[str, Any]]:
  raw = state.accessibility_context.get(key)
  return [item for item in raw if isinstance(item, dict)] if isinstance(raw, list) else []


def truncate_text(value: object, *, max_length: int = MAX_SNIPPET_LENGTH) -> str:
  normalized = " ".join(str(value or "").split())
  return normalized[:max_length]


def optional_text(value: object, *, max_length: int = MAX_SNIPPET_LENGTH) -> str:
  return truncate_text(value, max_length=max_length)


def is_visible(item: dict[str, Any]) -> bool:
  return item.get("visible") is not False


def first_present_text(item: dict[str, Any], keys: tuple[str, ...]) -> str:
  for key in keys:
    value = optional_text(item.get(key))
    if value:
      return value
  return ""


def current_navigation_context(state: RunState) -> dict[str, object]:
  """Return bounded, neutral evidence for links declaring a current state."""
  items: list[dict[str, object]] = []
  for link in evidence_items(state, "links"):
    aria_current = truncate_text(link.get("aria_current"))
    if not is_visible(link) or not aria_current or aria_current.casefold() == "false":
      continue
    structure = link.get("structure") if isinstance(link.get("structure"), dict) else {}
    landmark = (
      structure.get("nearest_landmark")
      if isinstance(structure.get("nearest_landmark"), dict)
      else {}
    )
    items.append(
      {
        "kind": "link",
        "element_id": str(link.get("element_id") or ""),
        "tag": str(link.get("tag") or ""),
        "role": link.get("role"),
        "selector": str(link.get("selector") or ""),
        "text": truncate_text(link.get("text")),
        "accessible_name": truncate_text(link.get("accessible_name")),
        "href": str(link.get("href") or ""),
        "aria_current": aria_current,
        "visible": True,
        "navigation_landmark": {
          "element_id": str(landmark.get("element_id") or ""),
          "tag": str(landmark.get("tag") or ""),
          "role": landmark.get("role"),
          "accessible_name": truncate_text(landmark.get("accessible_name")),
          "selector": str(landmark.get("selector") or ""),
        },
      }
    )

  return {
    "schema_version": CURRENT_NAVIGATION_SCHEMA,
    "source_bucket": "links",
    "items": items[:CURRENT_NAVIGATION_ITEM_LIMIT],
    "truncated": len(items) > CURRENT_NAVIGATION_ITEM_LIMIT,
  }


def element_ref(bucket: str, item: dict[str, Any]) -> dict[str, object]:
  return {
    "bucket": bucket,
    "element_id": str(item.get("element_id") or ""),
    "selector": str(item.get("selector") or ""),
    "xpath": str(item.get("xpath") or ""),
  }


def bounding_box_ref(item: dict[str, Any]) -> dict[str, object]:
  return {
    "element_id": str(item.get("element_id") or ""),
    "selector": str(item.get("selector") or ""),
    "bounding_box": item.get("bounding_box") if isinstance(item.get("bounding_box"), dict) else {},
  }


def dom_snippet(item: dict[str, Any]) -> dict[str, object] | None:
  raw_html = truncate_text(item.get("raw_html"))
  if not raw_html:
    return None
  return {
    "element_id": str(item.get("element_id") or ""),
    "selector": str(item.get("selector") or ""),
    "html": raw_html,
  }
