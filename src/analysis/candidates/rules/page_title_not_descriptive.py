from __future__ import annotations

from typing import Any

from ..evidence_helpers import evidence_items, truncate_text
from ..models import RunArtifacts, RunState
from ..payload import build_candidate_payload
from .form_common import compact_form_control, is_reviewable_control

CANDIDATE_TYPE = "page-title-not-descriptive"


def build_page_title_candidates(
  run: RunArtifacts,
  state: RunState,
  graph_context: dict[str, object],
) -> list[dict[str, object]]:
  page = state.accessibility_context.get("page")
  if not isinstance(page, dict):
    return []
  title = truncate_text(page.get("title"))
  if not title:
    return []
  headings = _headings(state)
  buttons = _buttons(state)
  form_controls = _form_controls(state)
  landmarks = _landmarks(state)
  body_text_sample = truncate_text(page.get("body_text_sample"))
  route = str(state.metadata.get("route") or "")
  if not any([body_text_sample, headings, route, graph_context.get("transition_path")]):
    return []

  return [
    build_candidate_payload(
      run=run,
      state=state,
      candidate_type=CANDIDATE_TYPE,
      element_refs=[],
      selection_reason=["page_title_with_route_and_content_context"],
      required_context=["page purpose", "route context", "visible page content"],
      evidence={
        "primary": {
          "page": {
            "url": str(page.get("url") or state.metadata.get("url") or ""),
            "title": title,
            "document_lang": str(page.get("document_lang") or ""),
            "html_lang": page.get("html_lang"),
          },
        },
        "supporting": {
          "headings": headings[:10],
          **({"buttons": buttons[:10]} if buttons else {}),
          **({"form_controls": form_controls[:10]} if form_controls else {}),
          **({"landmarks": landmarks[:10]} if landmarks else {}),
          "body_text_sample": body_text_sample,
          "route": route,
        },
        "bounding_boxes": [],
        "dom_snippets": [],
      },
      graph_context=graph_context,
    )
  ]


def _headings(state: RunState) -> list[dict[str, object]]:
  raw = state.accessibility_context.get("headings")
  if not isinstance(raw, list):
    return []
  headings: list[dict[str, object]] = []
  for item in raw:
    if not isinstance(item, dict):
      continue
    text = truncate_text(item.get("text"))
    if not text:
      continue
    headings.append(
      {
        "element_id": str(item.get("element_id") or ""),
        "level": item.get("level"),
        "text": text,
        "selector": str(item.get("selector") or ""),
      }
    )
  return headings


def _buttons(state: RunState) -> list[dict[str, object]]:
  raw = state.accessibility_context.get("buttons")
  if not isinstance(raw, list):
    return []
  buttons: list[dict[str, object]] = []
  for item in raw:
    if not isinstance(item, dict):
      continue
    text = truncate_text(item.get("text"))
    accessible_name = truncate_text(item.get("accessible_name"))
    if not text and not accessible_name:
      continue
    buttons.append(
      {
        "tag": str(item.get("tag") or ""),
        "type": str(item.get("type") or ""),
        "text": text,
        "accessible_name": accessible_name,
        "disabled": item.get("disabled"),
        "visible": item.get("visible"),
      }
    )
  return buttons


def _form_controls(state: RunState) -> list[dict[str, object]]:
  return [
    compact_form_control(control)
    for control in evidence_items(state, "form_controls")
    if is_reviewable_control(control)
  ]


def _landmarks(state: RunState) -> list[dict[str, object]]:
  landmarks: list[dict[str, object]] = []
  for item in evidence_items(state, "landmarks"):
    if item.get("visible") is False:
      continue
    accessible_name = truncate_text(item.get("accessible_name"))
    text_sample = truncate_text(item.get("text_sample"))
    if not accessible_name and not text_sample:
      continue
    landmarks.append(
      {
        "tag": str(item.get("tag") or ""),
        "role": item.get("role"),
        "accessible_name": accessible_name,
        "aria_label": item.get("aria_label"),
        "aria_labelledby": item.get("aria_labelledby"),
        "text_sample": text_sample,
        "visible": item.get("visible"),
      }
    )
  return landmarks
