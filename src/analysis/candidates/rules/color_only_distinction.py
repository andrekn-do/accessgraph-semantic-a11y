from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Any

from ..evidence_helpers import (
  bounding_box_ref,
  dom_snippet,
  element_ref,
  evidence_items,
  is_visible,
  truncate_text,
)
from ..models import RunArtifacts, RunState, sanitize_action
from ..payload import build_candidate_payload

CANDIDATE_TYPE = "color-only-distinction"
COLOR_ONLY_CONTEXT_SCHEMA_VERSION = "color_only_context_v1"

_CUE_RE = re.compile(
  r"\b(error|warning|success|failed|invalid|valid|required|selected|active|inactive|"
  r"critical|important|new|updated|disabled)\b",
  re.IGNORECASE,
)
_STATE_VALUE_RE = re.compile(
  r"\b(error|warning|success|failed|invalid|valid|required|selected|active|inactive|"
  r"critical|important|new|updated|disabled)\b",
  re.IGNORECASE,
)
_OBVIOUS_STATUS_WORD_RE = re.compile(
  r"\b(error|warning|success|failed|invalid|valid|required|selected|active|inactive|"
  r"complete|completed|done|critical|important|new|updated|disabled)\b",
  re.IGNORECASE,
)
_STATEFUL_ROLES = frozenset({
  "alert",
  "status",
  "progressbar",
  "meter",
  "tab",
  "option",
  "radio",
  "checkbox",
  "switch",
})
_ICON_LIKE_DESCENDANT_TAGS = frozenset({"canvas", "img", "picture", "svg", "use"})
_IMAGE_OR_SVG_DESCENDANT_TAGS = frozenset({"img", "picture", "svg", "use"})
_CHECKMARK_OR_SYMBOL_RE = re.compile(r"[\u2611\u2612\u2713\u2714]")
_STATE_TOKEN_SOURCE_KEYS = ("class", "id", "data-testid", "data-state", "data-status")
_MEANINGFUL_STATE_ATTRIBUTE_KEYS = (
  "aria_current",
  "aria_selected",
  "aria_invalid",
  "aria_expanded",
  "aria_checked",
  "aria_pressed",
  "data_state",
  "data_status",
)


def build_color_only_distinction_candidates(
  run: RunArtifacts,
  state: RunState,
  graph_context: dict[str, object],
) -> list[dict[str, object]]:
  records: list[dict[str, object]] = []
  for cue in evidence_items(state, "visual_cues"):
    if (
      not is_visible(cue)
      or not _has_meaningful_cue(cue)
      or not _has_color_difference(cue)
      or _visible_text_resolves_cue(cue)
    ):
      continue
    snippet = dom_snippet(cue)
    supporting: dict[str, object] = {
      "page": _compact_page(state),
      "nearby_context": cue.get("context") if isinstance(cue.get("context"), dict) else {},
    }
    state_change = _state_change_evidence(run, state, graph_context, cue)
    if state_change:
      supporting["state_change_evidence"] = state_change
    supporting["color_only_context_v1"] = _build_color_only_context(
      state,
      cue,
      state_change=state_change,
    )
    records.append(
      build_candidate_payload(
        run=run,
        state=state,
        candidate_type=CANDIDATE_TYPE,
        element_refs=[element_ref("visual_cues", cue)],
        primary_element_ref=element_ref("visual_cues", cue),
        selection_reason=["visible_state_cue_with_color_style_evidence"],
        required_context=[
          "meaning communicated by the cue",
          "color and non-color indicators",
          "visible state context",
        ],
        evidence={
          "primary": {
            "visual_cue": _compact_visual_cue(cue),
          },
          "supporting": supporting,
          "bounding_boxes": [bounding_box_ref(cue)],
          "dom_snippets": [snippet] if snippet else [],
        },
        graph_context=graph_context,
      )
    )
  return records


def _has_meaningful_cue(cue: dict[str, Any]) -> bool:
  attributes = cue.get("cue_attributes") if isinstance(cue.get("cue_attributes"), dict) else {}
  role = truncate_text(attributes.get("role"), max_length=80).casefold()
  state_values = [attributes.get(key) for key in _MEANINGFUL_STATE_ATTRIBUTE_KEYS]
  if role in _STATEFUL_ROLES or any(str(value or "").strip() for value in state_values):
    return True
  identity = " ".join(
    truncate_text(cue.get(key), max_length=240)
    for key in ("selector", "text", "accessible_name", "raw_html")
  )
  return bool(_CUE_RE.search(identity))


def _has_color_difference(cue: dict[str, Any]) -> bool:
  style = cue.get("computed_style") if isinstance(cue.get("computed_style"), dict) else {}
  parent_style = (
    cue.get("parent_computed_style")
    if isinstance(cue.get("parent_computed_style"), dict)
    else {}
  )
  if bool(cue.get("has_inline_color")):
    return True
  color = truncate_text(style.get("color"), max_length=80)
  background = truncate_text(style.get("background_color"), max_length=80)
  parent_color = truncate_text(parent_style.get("color"), max_length=80)
  parent_background = truncate_text(parent_style.get("background_color"), max_length=80)
  return bool(
    (color and parent_color and color != parent_color)
    or (
      background
      and parent_background
      and background != parent_background
      and not _is_transparent(background)
    )
  )


def _visible_text_resolves_cue(cue: dict[str, Any]) -> bool:
  text = truncate_text(cue.get("text"), max_length=240)
  if not text:
    return False
  if _STATE_VALUE_RE.search(text):
    return True
  if re.search(r"\bcurrent\s+step\b", text, re.IGNORECASE):
    return True
  return len(text.split()) >= 4


def _is_transparent(value: str) -> bool:
  normalized = value.replace(" ", "").casefold()
  return normalized in {"transparent", "rgba(0,0,0,0)"}


def _compact_visual_cue(cue: dict[str, Any]) -> dict[str, object]:
  return {
    "element_id": str(cue.get("element_id") or ""),
    "tag": truncate_text(cue.get("tag"), max_length=30),
    "role": truncate_text(cue.get("role"), max_length=80),
    "selector": truncate_text(cue.get("selector"), max_length=240),
    "text": truncate_text(cue.get("text"), max_length=240),
    "accessible_name": truncate_text(cue.get("accessible_name"), max_length=240),
    "inline_style": truncate_text(cue.get("inline_style"), max_length=300),
    "has_inline_color": bool(cue.get("has_inline_color")),
    "computed_style": cue.get("computed_style") if isinstance(cue.get("computed_style"), dict) else {},
    "parent_computed_style": (
      cue.get("parent_computed_style")
      if isinstance(cue.get("parent_computed_style"), dict)
      else {}
    ),
    "cue_attributes": cue.get("cue_attributes") if isinstance(cue.get("cue_attributes"), dict) else {},
  }


def _build_color_only_context(
  state: RunState,
  cue: dict[str, Any],
  *,
  state_change: dict[str, object] | None,
) -> dict[str, object]:
  context = cue.get("context") if isinstance(cue.get("context"), dict) else {}
  bounding_box = cue.get("bounding_box") if isinstance(cue.get("bounding_box"), dict) else {}
  style = cue.get("computed_style") if isinstance(cue.get("computed_style"), dict) else {}
  parent_style = (
    cue.get("parent_computed_style")
    if isinstance(cue.get("parent_computed_style"), dict)
    else {}
  )
  attributes = cue.get("cue_attributes") if isinstance(cue.get("cue_attributes"), dict) else {}
  aria_attributes = _available_state_attributes(
    attributes,
    (
      "aria_current",
      "aria_selected",
      "aria_checked",
      "aria_invalid",
      "aria_disabled",
      "aria_expanded",
      "aria_pressed",
      "aria_required",
    ),
  )
  internal_data_attributes = _available_state_attributes(
    attributes,
    ("data_state", "data_status"),
  )
  page = state.accessibility_context.get("page")
  page = page if isinstance(page, dict) else {}
  focused = state.metadata.get("focused_acquisition")
  focused = focused if isinstance(focused, dict) else {}
  icon_shape_observation: object = "unknown"
  comparison: dict[str, object] = {}
  if state_change:
    raw_comparison = state_change.get("neutral_comparison")
    if isinstance(raw_comparison, dict):
      comparison = raw_comparison
      icon_shape_observation = comparison.get(
        "obvious_icon_or_shape_in_affected_cue",
        "unknown",
      )
  markup_observation = _saved_markup_observation(cue)
  root_state_tokens = (
    markup_observation.get("root_state_tokens")
    if isinstance(markup_observation.get("root_state_tokens"), list)
    else []
  )

  return {
    "schema_version": COLOR_ONLY_CONTEXT_SCHEMA_VERSION,
    "target_cue": {
      "element_id": str(cue.get("element_id") or ""),
      "tag": truncate_text(cue.get("tag"), max_length=30),
      "role": truncate_text(_cue_role(cue), max_length=80),
      "selector": truncate_text(cue.get("selector"), max_length=240),
      "text": truncate_text(cue.get("text"), max_length=240),
      "accessible_name": truncate_text(cue.get("accessible_name"), max_length=240),
      "is_visible": is_visible(cue),
      "bounding_box": bounding_box,
    },
    "color_evidence": {
      "foreground_color": truncate_text(style.get("color"), max_length=80),
      "background_color": truncate_text(style.get("background_color"), max_length=80),
      "parent_foreground_color": truncate_text(parent_style.get("color"), max_length=80),
      "parent_background_color": truncate_text(
        parent_style.get("background_color"),
        max_length=80,
      ),
      "inline_style": truncate_text(cue.get("inline_style"), max_length=300),
      "has_inline_color": bool(cue.get("has_inline_color")),
    },
    "meaning_context": {
      "nearby_text": truncate_text(context.get("nearby_text"), max_length=240),
      "parent_text": truncate_text(context.get("parent_text"), max_length=240),
      "section_heading": truncate_text(context.get("section_heading"), max_length=240),
      "state_id": state.state_id,
      "route": str(page.get("route") or state.metadata.get("route") or ""),
      "title": str(page.get("title") or state.metadata.get("title") or ""),
      "benchmark_state": truncate_text(focused.get("benchmark_state_id"), max_length=80),
    },
    "state_comparison": state_change or {},
    "visual_non_color_cue_observations": {
      "visible_text": truncate_text(cue.get("text"), max_length=240),
      "visible_status_words_in_target": _status_words(
        truncate_text(cue.get("text"), max_length=240)
      ),
      "visible_status_words_in_nearby_context": {
        key: _status_words(truncate_text(context.get(key), max_length=240))
        for key in ("nearby_text", "parent_text", "section_heading")
      },
      "target_markup_observation": markup_observation,
      "same_section_visual_cues": _same_section_visual_cues(state, cue, context),
      "text_changed_between_states": _changed_from_unchanged(
        comparison.get("visible_text_unchanged")
      ),
      "accessible_name_changed_between_states": _changed_from_unchanged(
        comparison.get("accessible_name_unchanged")
      ),
      "role_changed_between_states": _changed_from_unchanged(
        comparison.get("role_unchanged")
      ),
      "shape_or_pattern_observation": (
        "not_recorded_in_neutral_dom_evidence"
        if icon_shape_observation == "unknown"
        else icon_shape_observation
      ),
      "pseudo_element_content_observation": "not_recorded_in_neutral_dom_evidence",
    },
    "programmatic_state_observations": {
      "role": truncate_text(_cue_role(cue), max_length=80),
      "accessible_name": truncate_text(cue.get("accessible_name"), max_length=240),
      "aria_state_attributes": aria_attributes,
    },
    "internal_state_observations": {
      "data_attributes": internal_data_attributes,
      "root_state_tokens": root_state_tokens,
    },
    "visual_reference": {
      "bounding_box": bounding_box,
      "state_screenshot_available": bool(state.metadata.get("screenshot")),
      "target_crop_supported": False,
      "highlighted_state_supported": False,
    },
  }


def _available_state_attributes(
  attributes: dict[str, Any],
  keys: tuple[str, ...],
) -> dict[str, object]:
  return {
    key: truncate_text(attributes.get(key), max_length=80)
    for key in keys
    if key in attributes
  }


def _status_words(text: str) -> list[str]:
  return list(dict.fromkeys(match.casefold() for match in _OBVIOUS_STATUS_WORD_RE.findall(text)))


def _changed_from_unchanged(value: object) -> bool | str:
  if isinstance(value, bool):
    return not value
  return "unknown"


def _saved_markup_observation(cue: dict[str, Any]) -> dict[str, object]:
  raw_html = str(cue.get("raw_html") or "")
  parser = _CueMarkupParser()
  if raw_html:
    try:
      parser.feed(raw_html)
      parser.close()
    except (AssertionError, ValueError):
      return {
        "source": "saved_raw_html",
        "parse_status": "parse_error",
        "descendant_tag_counts": {},
        "icon_like_descendants": [],
        "image_or_svg_descendants": [],
        "checkmark_or_symbol_text": [],
      }
  return {
    "source": "saved_raw_html" if raw_html else "not_available",
    "parse_status": "parsed" if raw_html else "not_available",
    "root_attributes": _compact_root_attributes(parser.root_attributes),
    "root_state_tokens": _state_tokens_from_attributes(parser.root_attributes),
    "descendant_tag_counts": dict(sorted(parser.descendant_tag_counts.items())),
    "icon_like_descendants": parser.icon_like_descendants,
    "image_or_svg_descendants": parser.image_or_svg_descendants,
    "checkmark_or_symbol_text": parser.checkmark_or_symbol_text,
  }


class _CueMarkupParser(HTMLParser):
  def __init__(self) -> None:
    super().__init__(convert_charrefs=True)
    self.depth = 0
    self.root_seen = False
    self.root_attributes: dict[str, str] = {}
    self.descendant_tag_counts: dict[str, int] = {}
    self.icon_like_descendants: list[dict[str, str]] = []
    self.image_or_svg_descendants: list[dict[str, str]] = []
    self.checkmark_or_symbol_text: list[str] = []

  def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
    normalized_tag = tag.casefold()
    if not self.root_seen:
      self.root_seen = True
      self.depth = 1
      self.root_attributes = {key.casefold(): str(value or "") for key, value in attrs}
      return
    self._record_descendant(normalized_tag, attrs)
    self.depth += 1

  def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
    normalized_tag = tag.casefold()
    if not self.root_seen:
      self.root_seen = True
      self.root_attributes = {key.casefold(): str(value or "") for key, value in attrs}
      return
    self._record_descendant(normalized_tag, attrs)

  def handle_endtag(self, tag: str) -> None:
    del tag
    if self.depth > 0:
      self.depth -= 1

  def handle_data(self, data: str) -> None:
    for match in _CHECKMARK_OR_SYMBOL_RE.findall(data):
      if match not in self.checkmark_or_symbol_text:
        self.checkmark_or_symbol_text.append(match)

  def _record_descendant(
    self,
    tag: str,
    attrs: list[tuple[str, str | None]],
  ) -> None:
    self.descendant_tag_counts[tag] = self.descendant_tag_counts.get(tag, 0) + 1
    descriptor = _compact_markup_descriptor(tag, attrs)
    if _is_icon_like_descendant(tag, attrs):
      self.icon_like_descendants.append(descriptor)
    if tag in _IMAGE_OR_SVG_DESCENDANT_TAGS:
      self.image_or_svg_descendants.append(descriptor)


def _compact_markup_descriptor(
  tag: str,
  attrs: list[tuple[str, str | None]],
) -> dict[str, str]:
  attributes = {key.casefold(): str(value or "") for key, value in attrs}
  return {
    key: value
    for key, value in {
      "tag": tag,
      "role": truncate_text(attributes.get("role"), max_length=80),
      "aria_hidden": truncate_text(attributes.get("aria-hidden"), max_length=20),
      "alt": truncate_text(attributes.get("alt"), max_length=120),
      "title": truncate_text(attributes.get("title"), max_length=120),
      "class": truncate_text(attributes.get("class"), max_length=120),
    }.items()
    if value
  }


def _compact_root_attributes(attributes: dict[str, str]) -> dict[str, str]:
  return {
    key: truncate_text(attributes.get(key), max_length=160)
    for key in _STATE_TOKEN_SOURCE_KEYS
    if attributes.get(key)
  }


def _state_tokens_from_attributes(attributes: dict[str, str]) -> list[str]:
  identity = " ".join(attributes.get(key, "") for key in _STATE_TOKEN_SOURCE_KEYS)
  normalized = re.sub(r"[-_]+", " ", identity)
  return list(dict.fromkeys(match.casefold() for match in _STATE_VALUE_RE.findall(normalized)))


def _same_section_visual_cues(
  state: RunState,
  cue: dict[str, Any],
  context: dict[str, Any],
) -> list[dict[str, object]]:
  section_heading = truncate_text(context.get("section_heading"), max_length=240)
  tag = truncate_text(cue.get("tag"), max_length=30)
  rows: list[dict[str, object]] = []
  for peer in evidence_items(state, "visual_cues"):
    if not is_visible(peer) or truncate_text(peer.get("tag"), max_length=30) != tag:
      continue
    peer_context = peer.get("context") if isinstance(peer.get("context"), dict) else {}
    if section_heading and truncate_text(peer_context.get("section_heading"), max_length=240) != section_heading:
      continue
    style = peer.get("computed_style") if isinstance(peer.get("computed_style"), dict) else {}
    peer_markup = _saved_markup_observation(peer)
    rows.append(
      {
        "is_target": str(peer.get("element_id") or "") == str(cue.get("element_id") or ""),
        "text": truncate_text(peer.get("text"), max_length=120),
        "accessible_name": truncate_text(peer.get("accessible_name"), max_length=120),
        "selector": truncate_text(peer.get("selector"), max_length=160),
        "foreground_color": truncate_text(style.get("color"), max_length=80),
        "background_color": truncate_text(style.get("background_color"), max_length=80),
        "root_state_tokens": peer_markup.get("root_state_tokens")
        if isinstance(peer_markup.get("root_state_tokens"), list)
        else [],
      }
    )
    if len(rows) >= 6:
      break
  return rows


def _is_icon_like_descendant(
  tag: str,
  attrs: list[tuple[str, str | None]],
) -> bool:
  if tag in _ICON_LIKE_DESCENDANT_TAGS:
    return True
  attributes = {key.casefold(): str(value or "") for key, value in attrs}
  if attributes.get("role", "").casefold() == "img":
    return True
  identity = " ".join(
    attributes.get(key, "")
    for key in ("class", "id", "data-testid")
  )
  return bool(re.search(r"\b(icon|checkmark|symbol)\b", identity, re.IGNORECASE))


def _state_change_evidence(
  run: RunArtifacts,
  state: RunState,
  graph_context: dict[str, object],
  cue: dict[str, Any],
) -> dict[str, object] | None:
  parent_state = _parent_state_for_comparison(run, state, graph_context)
  if parent_state is None:
    return None
  matches = [
    parent_cue
    for parent_cue in evidence_items(parent_state, "visual_cues")
    if _same_visual_cue(parent_cue, cue)
  ]
  if len(matches) != 1:
    return None
  before_cue = matches[0]
  action = _incoming_action(graph_context, state)
  return {
    "description": "State comparison evidence for the affected visual cue.",
    "matching": {
      "status": "matched_unique",
      "basis": _matching_basis(before_cue, cue),
    },
    "before_action": _state_change_cue(parent_state.state_id, before_cue),
    "action": action,
    "after_action": _state_change_cue(state.state_id, cue),
    "neutral_comparison": _neutral_comparison(before_cue, cue),
  }


def _parent_state_for_comparison(
  run: RunArtifacts,
  state: RunState,
  graph_context: dict[str, object],
) -> RunState | None:
  parent_state_id = _parent_state_id(state, graph_context)
  if not parent_state_id:
    return None
  return next((candidate for candidate in run.states if candidate.state_id == parent_state_id), None)


def _parent_state_id(state: RunState, graph_context: dict[str, object]) -> str:
  transition_path = graph_context.get("transition_path")
  if isinstance(transition_path, list) and transition_path:
    latest = transition_path[-1]
    if isinstance(latest, dict) and latest.get("from"):
      return str(latest.get("from") or "")
  state_context = state.accessibility_context.get("state_context")
  if isinstance(state_context, dict) and state_context.get("parent_state"):
    return str(state_context.get("parent_state") or "")
  return str(state.metadata.get("parent_state") or "")


def _same_visual_cue(before: dict[str, Any], after: dict[str, Any]) -> bool:
  if not is_visible(before):
    return False
  for key in ("selector", "text", "accessible_name"):
    if not _same_text(before.get(key), after.get(key)):
      return False
  if not _same_text(_cue_role(before), _cue_role(after)):
    return False
  return _has_matching_context(before, after)


def _matching_basis(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
  basis = ["same selector", "same text", "same accessible name", "same role"]
  for key, label in (
    ("section_heading", "same section heading"),
    ("nearby_text", "same nearby text"),
    ("parent_text", "same parent text"),
  ):
    before_value = _context_text(before, key)
    after_value = _context_text(after, key)
    if before_value and after_value and before_value.casefold() == after_value.casefold():
      basis.append(label)
  return basis


def _has_matching_context(before: dict[str, Any], after: dict[str, Any]) -> bool:
  compared = False
  for key in ("section_heading", "nearby_text", "parent_text"):
    before_value = _context_text(before, key)
    after_value = _context_text(after, key)
    if before_value or after_value:
      compared = True
    if before_value and after_value and before_value.casefold() == after_value.casefold():
      return True
  return not compared


def _state_change_cue(state_id: str, cue: dict[str, Any]) -> dict[str, object]:
  return {
    "state_id": state_id,
    "selector": truncate_text(cue.get("selector"), max_length=240),
    "text": truncate_text(cue.get("text"), max_length=240),
    "accessible_name": truncate_text(cue.get("accessible_name"), max_length=240),
    "role": truncate_text(_cue_role(cue), max_length=80),
    "cue_attributes": _compact_cue_attributes(cue),
    "computed_style": _compact_color_style(cue),
    "target_markup_observation": _saved_markup_observation(cue),
  }


def _compact_cue_attributes(cue: dict[str, Any]) -> dict[str, object]:
  attributes = cue.get("cue_attributes") if isinstance(cue.get("cue_attributes"), dict) else {}
  return {
    "data_status": truncate_text(attributes.get("data_status"), max_length=80),
    "data_state": truncate_text(attributes.get("data_state"), max_length=80),
    "aria_current": truncate_text(attributes.get("aria_current"), max_length=80),
    "aria_selected": truncate_text(attributes.get("aria_selected"), max_length=80),
    "aria_invalid": truncate_text(attributes.get("aria_invalid"), max_length=80),
    "aria_expanded": truncate_text(attributes.get("aria_expanded"), max_length=80),
    "aria_checked": truncate_text(attributes.get("aria_checked"), max_length=80),
    "aria_pressed": truncate_text(attributes.get("aria_pressed"), max_length=80),
  }


def _compact_color_style(cue: dict[str, Any]) -> dict[str, object]:
  style = cue.get("computed_style") if isinstance(cue.get("computed_style"), dict) else {}
  return {
    "color": truncate_text(style.get("color"), max_length=80),
    "background_color": truncate_text(style.get("background_color"), max_length=80),
  }


def _neutral_comparison(before: dict[str, Any], after: dict[str, Any]) -> dict[str, object]:
  return {
    "visible_text_unchanged": _same_text_or_unknown(before.get("text"), after.get("text")),
    "accessible_name_unchanged": _same_text_or_unknown(
      before.get("accessible_name"),
      after.get("accessible_name"),
    ),
    "role_unchanged": _same_text_or_unknown(_cue_role(before), _cue_role(after)),
    "color_changed": _style_changed(before, after, "color"),
    "background_color_changed": _style_changed(before, after, "background_color"),
    "state_attribute_changed": _state_attribute_changed(before, after),
    "obvious_status_word_in_affected_cue": _obvious_status_word(after),
    "obvious_icon_or_shape_in_affected_cue": "unknown",
  }


def _incoming_action(graph_context: dict[str, object], state: RunState) -> dict[str, object]:
  raw = graph_context.get("incoming_action")
  if isinstance(raw, dict) and raw:
    return sanitize_action(raw)
  state_context = state.accessibility_context.get("state_context")
  if isinstance(state_context, dict):
    action = state_context.get("action_from_parent")
    if isinstance(action, dict) and action:
      return sanitize_action(action)
  return sanitize_action(state.metadata.get("action_from_parent"))


def _state_attribute_changed(before: dict[str, Any], after: dict[str, Any]) -> bool | str:
  before_attrs = _compact_cue_attributes(before)
  after_attrs = _compact_cue_attributes(after)
  compared = [
    key
    for key in before_attrs
    if before_attrs.get(key) not in ("", None) or after_attrs.get(key) not in ("", None)
  ]
  if not compared:
    return "unknown"
  return any(before_attrs.get(key) != after_attrs.get(key) for key in compared)


def _style_changed(before: dict[str, Any], after: dict[str, Any], key: str) -> bool | str:
  before_value = _compact_color_style(before).get(key)
  after_value = _compact_color_style(after).get(key)
  if not before_value or not after_value:
    return "unknown"
  return before_value != after_value


def _obvious_status_word(cue: dict[str, Any]) -> bool | str:
  text = " ".join(
    value
    for value in (
      truncate_text(cue.get("text"), max_length=240),
      truncate_text(cue.get("accessible_name"), max_length=240),
    )
    if value
  )
  if not text:
    return "unknown"
  return bool(_OBVIOUS_STATUS_WORD_RE.search(text))


def _same_text_or_unknown(first: object, second: object) -> bool | str:
  first_text = truncate_text(first, max_length=240)
  second_text = truncate_text(second, max_length=240)
  if not first_text and not second_text:
    return "unknown"
  return first_text.casefold() == second_text.casefold()


def _same_text(first: object, second: object) -> bool:
  first_text = truncate_text(first, max_length=240)
  second_text = truncate_text(second, max_length=240)
  return bool(first_text and second_text and first_text.casefold() == second_text.casefold())


def _cue_role(cue: dict[str, Any]) -> str:
  role = truncate_text(cue.get("role"), max_length=80)
  if role:
    return role
  attributes = cue.get("cue_attributes") if isinstance(cue.get("cue_attributes"), dict) else {}
  return truncate_text(attributes.get("role"), max_length=80)


def _context_text(cue: dict[str, Any], key: str) -> str:
  context = cue.get("context") if isinstance(cue.get("context"), dict) else {}
  return truncate_text(context.get(key), max_length=240)


def _compact_page(state: RunState) -> dict[str, object]:
  page = state.accessibility_context.get("page")
  page = page if isinstance(page, dict) else {}
  return {
    "url": truncate_text(page.get("url") or state.metadata.get("url")),
    "title": truncate_text(page.get("title") or state.metadata.get("title")),
    "body_text_sample": truncate_text(page.get("body_text_sample"), max_length=320),
  }
