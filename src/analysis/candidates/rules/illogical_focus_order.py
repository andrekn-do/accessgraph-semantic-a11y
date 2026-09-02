from __future__ import annotations

import re
from typing import Any

from ..evidence_helpers import element_ref, evidence_items, truncate_text
from ..models import RunArtifacts, RunState
from ..payload import build_candidate_payload

CANDIDATE_TYPE = "illogical-focus-order"
DIALOG_FOCUS_CONTEXT_SCHEMA_VERSION = "dialog_focus_context_v1"


def build_illogical_focus_order_candidates(
  run: RunArtifacts,
  state: RunState,
  graph_context: dict[str, object],
) -> list[dict[str, object]]:
  focusables = evidence_items(state, "focusables")
  traversal = evidence_items(state, "focus_traversal")
  traversal_metadata = _compact_traversal_metadata(
    state.accessibility_context.get("focus_traversal_metadata")
  )
  if len(traversal) < 2:
    return _build_dialog_initial_focus_candidates(
      run=run,
      state=state,
      graph_context=graph_context,
      focusables=focusables,
      traversal=traversal,
      traversal_metadata=traversal_metadata,
    )

  matched_focusables = _matched_focusables(focusables, traversal)
  positive_tabindex = _positive_tabindex_focusables(focusables)
  dialog_focus_context = _build_dialog_focus_context(
    state=state,
    focusables=focusables,
    traversal=traversal,
    traversal_metadata=traversal_metadata,
  )
  has_dialog_scoped_traversal = dialog_focus_context is not None
  relevant_focusables = _merge_focusables(matched_focusables, positive_tabindex)
  visual_order = sorted(traversal, key=_visual_sort_key)
  reference_order = sorted(relevant_focusables, key=_reference_sort_key)
  traversal_keys = [_item_key(item) for item in traversal]
  visual_keys = [_item_key(item) for item in visual_order]
  differs_from_visual_order = traversal_keys != visual_keys
  first_dom_order = _as_int(traversal[0].get("dom_order_index"))
  if (
    not positive_tabindex
    and first_dom_order is not None
    and first_dom_order > 0
    and not has_dialog_scoped_traversal
  ):
    return []
  if not positive_tabindex and not differs_from_visual_order and not has_dialog_scoped_traversal:
    return []

  reasons: list[str] = []
  if positive_tabindex:
    reasons.append("observed_focus_traversal_with_positive_tabindex")
  if has_dialog_scoped_traversal:
    reasons.append("observed_dialog_scoped_focus_traversal")
  if differs_from_visual_order:
    reasons.append("observed_focus_traversal_differs_from_visual_order")

  refs = [element_ref("focusables", item) for item in relevant_focusables]
  boxes = [
    {
      "selector": truncate_text(item.get("selector"), max_length=240),
      "bounding_box": item.get("bounding_box") if isinstance(item.get("bounding_box"), dict) else {},
    }
    for item in traversal
  ]
  candidate = build_candidate_payload(
    run=run,
    state=state,
    candidate_type=CANDIDATE_TYPE,
    element_refs=refs,
    selection_reason=reasons,
    required_context=[
      "observed keyboard traversal sequence",
      "visual and DOM order",
      "interaction purpose",
    ],
    evidence={
      "primary": {
        "focus_traversal": [_compact_traversal_item(item) for item in traversal],
        "positive_tabindex_focusables": [
          _compact_focusable(item) for item in positive_tabindex
        ],
        "focus_order_evidence": _focus_order_evidence(
          traversal=traversal,
          reference_order=reference_order,
          positive_tabindex=positive_tabindex,
          traversal_metadata=traversal_metadata,
          observed_order_differs=differs_from_visual_order,
        ),
      },
      "supporting": {
        "focusables": [_compact_focusable(item) for item in relevant_focusables],
        "visual_order": [_compact_traversal_item(item) for item in visual_order],
        "reference_order": [
          _compact_reference_item(item, position=index + 1)
          for index, item in enumerate(reference_order)
        ],
        "positive_tabindex_count": len(positive_tabindex),
        "focus_traversal_metadata": traversal_metadata,
        "page": _compact_page(state),
      },
      "bounding_boxes": boxes,
      "dom_snippets": [],
    },
    graph_context=graph_context,
  )
  if dialog_focus_context is not None:
    candidate["evidence"]["supporting"]["dialog_focus_context_v1"] = dialog_focus_context
  return [candidate]


def _build_dialog_initial_focus_candidates(
  *,
  run: RunArtifacts,
  state: RunState,
  graph_context: dict[str, object],
  focusables: list[dict[str, Any]],
  traversal: list[dict[str, Any]],
  traversal_metadata: dict[str, object],
) -> list[dict[str, object]]:
  dialog_focus_context = _build_dialog_focus_context(
    state=state,
    focusables=focusables,
    traversal=traversal,
    traversal_metadata=traversal_metadata,
  )
  if dialog_focus_context is None:
    return []

  scope_detection = dialog_focus_context.get("scope_detection")
  scope_key = (
    str(scope_detection.get("dialog_xpath_scope") or "")
    if isinstance(scope_detection, dict)
    else ""
  )
  scoped_focusables = [
    item for item in focusables if _dialog_scope_from_xpath(item.get("xpath")) == scope_key
  ]
  if len(scoped_focusables) < 2:
    return []

  reference_order = sorted(scoped_focusables, key=_reference_sort_key)
  boxes = [
    {
      "selector": truncate_text(item.get("selector"), max_length=240),
      "bounding_box": item.get("bounding_box") if isinstance(item.get("bounding_box"), dict) else {},
    }
    for item in reference_order
  ]
  candidate = build_candidate_payload(
    run=run,
    state=state,
    candidate_type=CANDIDATE_TYPE,
    element_refs=[element_ref("focusables", item) for item in reference_order],
    selection_reason=["observed_dialog_initial_focus"],
    required_context=[
      "dialog initial focus",
      "dialog focusable reference order",
      "interaction purpose",
    ],
    evidence={
      "primary": {
        "focus_traversal": [_compact_traversal_item(item) for item in traversal],
        "positive_tabindex_focusables": [],
        "focus_order_evidence": _focus_order_evidence(
          traversal=traversal,
          reference_order=reference_order,
          positive_tabindex=[],
          traversal_metadata=traversal_metadata,
          observed_order_differs=False,
        ),
      },
      "supporting": {
        "focusables": [_compact_focusable(item) for item in reference_order],
        "visual_order": [],
        "reference_order": [
          _compact_reference_item(item, position=index + 1)
          for index, item in enumerate(reference_order)
        ],
        "positive_tabindex_count": 0,
        "focus_traversal_metadata": traversal_metadata,
        "dialog_focus_context_v1": dialog_focus_context,
        "page": _compact_page(state),
      },
      "bounding_boxes": boxes,
      "dom_snippets": [],
    },
    graph_context=graph_context,
  )
  return [candidate]


def _positive_tabindex_focusables(focusables: list[dict[str, Any]]) -> list[dict[str, Any]]:
  return [
    item for item in focusables
    if (_as_int(item.get("tabindex_value")) or 0) > 0
  ]


def _merge_focusables(
  matched_focusables: list[dict[str, Any]],
  positive_tabindex: list[dict[str, Any]],
) -> list[dict[str, Any]]:
  merged: list[dict[str, Any]] = []
  seen: set[str] = set()
  for item in [*matched_focusables, *positive_tabindex]:
    key = str(item.get("element_id") or _item_key(item))
    if key in seen:
      continue
    seen.add(key)
    merged.append(item)
  return merged


def _matched_focusables(
  focusables: list[dict[str, Any]],
  traversal: list[dict[str, Any]],
) -> list[dict[str, Any]]:
  by_selector = {
    truncate_text(item.get("selector"), max_length=240): item
    for item in focusables
    if truncate_text(item.get("selector"), max_length=240)
  }
  by_xpath = {
    truncate_text(item.get("xpath"), max_length=500): item
    for item in focusables
    if truncate_text(item.get("xpath"), max_length=500)
  }
  matched: list[dict[str, Any]] = []
  seen: set[str] = set()
  for item in traversal:
    focusable = (
      by_selector.get(truncate_text(item.get("selector"), max_length=240))
      or by_xpath.get(truncate_text(item.get("xpath"), max_length=500))
    )
    if not focusable:
      continue
    key = str(focusable.get("element_id") or _item_key(focusable))
    if key in seen:
      continue
    seen.add(key)
    matched.append(focusable)
  return matched


def _compact_traversal_item(item: dict[str, Any]) -> dict[str, object]:
  return {
    "order": _as_int(item.get("order")),
    "selector": truncate_text(item.get("selector"), max_length=240),
    "xpath": truncate_text(item.get("xpath"), max_length=500),
    "tag": truncate_text(item.get("tag"), max_length=30),
    "role": truncate_text(item.get("role"), max_length=80),
    "type": truncate_text(item.get("type"), max_length=80),
    "text": truncate_text(item.get("text"), max_length=240),
    "accessible_name_hint": truncate_text(item.get("accessible_name_hint"), max_length=240),
    "tabindex": truncate_text(item.get("tabindex"), max_length=30),
    "tabindex_value": _as_int(item.get("tabindex_value")),
    "dom_order_index": _as_int(item.get("dom_order_index")),
    "is_visible": bool(item.get("is_visible", True)),
    "is_disabled": bool(item.get("is_disabled", False)),
    "hidden": bool(item.get("hidden", False)),
    "bounding_box": item.get("bounding_box") if isinstance(item.get("bounding_box"), dict) else {},
  }


def _compact_focusable(item: dict[str, Any]) -> dict[str, object]:
  return {
    "element_id": str(item.get("element_id") or ""),
    "selector": truncate_text(item.get("selector"), max_length=240),
    "xpath": truncate_text(item.get("xpath"), max_length=500),
    "tag": truncate_text(item.get("tag"), max_length=30),
    "role": truncate_text(item.get("role"), max_length=80),
    "type": truncate_text(item.get("type"), max_length=80),
    "text": truncate_text(item.get("text"), max_length=240),
    "accessible_name": truncate_text(item.get("accessible_name"), max_length=240),
    "tabindex": truncate_text(item.get("tabindex"), max_length=30),
    "tabindex_value": _as_int(item.get("tabindex_value")),
    "dom_order_index": _as_int(item.get("dom_order_index")),
    "is_visible": bool(item.get("visible", item.get("is_visible", True))),
    "is_disabled": bool(item.get("disabled", item.get("is_disabled", False))),
    "bounding_box": item.get("bounding_box") if isinstance(item.get("bounding_box"), dict) else {},
  }


def _focus_order_evidence(
  *,
  traversal: list[dict[str, Any]],
  reference_order: list[dict[str, Any]],
  positive_tabindex: list[dict[str, Any]],
  traversal_metadata: dict[str, object],
  observed_order_differs: bool,
) -> dict[str, object]:
  observed_keys = {
    key for item in traversal if (key := _focus_compare_key(item))
  }
  reference_items_not_observed = [
    item for item in reference_order
    if (key := _focus_compare_key(item)) and key not in observed_keys
  ]
  positive_tabindex_not_observed = [
    item for item in positive_tabindex
    if (key := _focus_compare_key(item)) and key not in observed_keys
  ]
  return {
    "description": "Observed keyboard focus sequence compared with saved visual/focusable order.",
    "observed_tab_sequence": [
      _compact_observed_item(item, position=index + 1)
      for index, item in enumerate(traversal)
    ],
    "reference_order": [
      _compact_reference_item(item, position=index + 1)
      for index, item in enumerate(reference_order)
    ],
    "positive_tabindex": [
      _compact_positive_tabindex_item(item) for item in positive_tabindex
    ],
    "reference_items_not_observed_in_tab_sequence": [
      _compact_reference_item(item, position=reference_order.index(item) + 1)
      for item in reference_items_not_observed
    ],
    "positive_tabindex_not_observed_in_tab_sequence": [
      _compact_positive_tabindex_item(item) for item in positive_tabindex_not_observed
    ],
    "traversal_metadata": traversal_metadata,
    "neutral_comparison": {
      "observed_order_differs_from_reference_order": observed_order_differs,
      "positive_tabindex_present": bool(positive_tabindex),
      "positive_tabindex_observed_in_tab_sequence": (
        None if not positive_tabindex else not positive_tabindex_not_observed
      ),
      "reference_items_not_observed_in_tab_sequence_count": len(reference_items_not_observed),
      "positive_tabindex_not_observed_in_tab_sequence_count": len(positive_tabindex_not_observed),
      "traversal_complete": traversal_metadata.get("traversal_complete"),
      "traversal_partial": traversal_metadata.get("partial"),
      "stop_reason": traversal_metadata.get("stop_reason"),
    },
  }


def _build_dialog_focus_context(
  *,
  state: RunState,
  focusables: list[dict[str, Any]],
  traversal: list[dict[str, Any]],
  traversal_metadata: dict[str, object],
) -> dict[str, object] | None:
  focused_acquisition = _focused_acquisition_payload(state)
  initial_focus_item: dict[str, Any] | None = None
  if traversal:
    observed_scopes = [_dialog_scope_from_xpath(item.get("xpath")) for item in traversal]
    observed_scope_values = [scope for scope in observed_scopes if scope]
    if len(observed_scope_values) != len(traversal):
      return None

    unique_scopes = sorted(set(observed_scope_values))
    if len(unique_scopes) != 1:
      return None
    scope_key = unique_scopes[0]
    scope_strategy = "dialog_xpath_scope_from_focus_evidence"
    all_observed_share_scope: bool | None = True
    background_items_observed: bool | None = False
  else:
    initial_focus_item = _initial_focus_focusable(
      focusables=focusables,
      traversal_metadata=traversal_metadata,
      focused_acquisition=focused_acquisition,
    )
    if initial_focus_item is None:
      return None
    scope_key = _dialog_scope_from_xpath(initial_focus_item.get("xpath"))
    if not scope_key:
      return None
    scope_strategy = "focused_acquisition_initial_focus_dialog_scope"
    all_observed_share_scope = None
    background_items_observed = None

  scoped_focusables = [
    item for item in focusables if _dialog_scope_from_xpath(item.get("xpath")) == scope_key
  ]
  if len(scoped_focusables) < 2:
    return None

  key_validated_selectors = focused_acquisition.get("key_validated_selectors", [])
  return {
    "schema_version": DIALOG_FOCUS_CONTEXT_SCHEMA_VERSION,
    "scope_type": "dialog",
    "scope_detection": {
      "strategy": scope_strategy,
      "source": "saved_neutral_focus_evidence",
      "dialog_xpath_scope": scope_key,
    },
    "scope_element": {
      "tag": "dialog",
      "role": "dialog",
      "selector": _dialog_scope_selector(key_validated_selectors),
      "xpath_scope": scope_key,
    },
    "focused_acquisition": focused_acquisition,
    "initial_focus": {
      "selector": truncate_text(
        traversal_metadata.get("initial_focus_selector"),
        max_length=240,
      ),
      "active_test_id": focused_acquisition.get("active_test_id", ""),
    },
    "observed_scoped_sequence": [
      _compact_dialog_focus_item(item, position=index + 1)
      for index, item in enumerate(traversal[:10])
    ],
    "reference_scoped_order": [
      _compact_dialog_focus_item(item, position=index + 1)
      for index, item in enumerate(sorted(scoped_focusables, key=_reference_sort_key)[:10])
    ],
    "focus_trap_evidence": {
      "all_observed_items_share_dialog_scope": all_observed_share_scope,
      "background_items_observed": background_items_observed,
      "observed_scoped_count": len(traversal),
      "scoped_focusable_count": len(scoped_focusables),
    },
    "traversal_metadata": traversal_metadata,
  }


def _focused_acquisition_payload(state: RunState) -> dict[str, object]:
  metadata = state.metadata if isinstance(state.metadata, dict) else {}
  focused = metadata.get("focused_acquisition")
  if not isinstance(focused, dict):
    return {}

  return {
    "active_test_id": truncate_text(focused.get("active_test_id"), max_length=120),
    "benchmark_state_id": truncate_text(focused.get("benchmark_state_id"), max_length=80),
    "focused_state_name": truncate_text(focused.get("focused_state_name"), max_length=120),
    "key_validated_selectors": _string_list(
      focused.get("key_validated_selectors"),
      limit=8,
    ),
  }


def _string_list(value: object, *, limit: int) -> list[str]:
  if not isinstance(value, list):
    return []
  return [truncate_text(item, max_length=160) for item in value[:limit] if item is not None]


def _initial_focus_focusable(
  *,
  focusables: list[dict[str, Any]],
  traversal_metadata: dict[str, object],
  focused_acquisition: dict[str, object],
) -> dict[str, Any] | None:
  active_test_id = str(focused_acquisition.get("active_test_id") or "")
  if active_test_id:
    for item in focusables:
      if _dialog_scope_from_xpath(item.get("xpath")) and _focusable_matches_test_id(item, active_test_id):
        return item

  initial_selector = truncate_text(
    traversal_metadata.get("initial_focus_selector"),
    max_length=240,
  )
  if not initial_selector:
    return None
  for item in focusables:
    if (
      _dialog_scope_from_xpath(item.get("xpath"))
      and truncate_text(item.get("selector"), max_length=240) == initial_selector
    ):
      return item
  return None


def _focusable_matches_test_id(item: dict[str, Any], test_id: str) -> bool:
  if not test_id:
    return False
  chunks = [
    truncate_text(item.get("selector"), max_length=240),
    truncate_text(item.get("raw_html"), max_length=500),
  ]
  return any(test_id in chunk for chunk in chunks)


def _dialog_scope_from_xpath(value: object) -> str:
  xpath = truncate_text(value, max_length=500)
  if not xpath:
    return ""
  match = re.match(r"^(.*?/dialog\[\d+\])(?:/.*)?$", xpath)
  if not match:
    return ""
  return match.group(1)


def _dialog_scope_selector(selectors: object) -> str:
  if not isinstance(selectors, list):
    return ""
  for selector in selectors:
    selector_text = truncate_text(selector, max_length=160)
    if "dialog" in selector_text.lower():
      return selector_text
  return ""


def _compact_dialog_focus_item(item: dict[str, Any], *, position: int) -> dict[str, object]:
  compact = _compact_traversal_item(item)
  if "accessible_name" not in compact:
    compact["accessible_name"] = truncate_text(item.get("accessible_name"), max_length=240)
  compact["position"] = position
  return compact


def _compact_observed_item(item: dict[str, Any], *, position: int) -> dict[str, object]:
  compact = _compact_traversal_item(item)
  compact["position"] = position
  return compact


def _compact_reference_item(item: dict[str, Any], *, position: int) -> dict[str, object]:
  compact = _compact_focusable(item)
  compact["position"] = position
  return compact


def _compact_positive_tabindex_item(item: dict[str, Any]) -> dict[str, object]:
  return {
    "selector": truncate_text(item.get("selector"), max_length=240),
    "xpath": truncate_text(item.get("xpath"), max_length=500),
    "text": truncate_text(item.get("text"), max_length=240),
    "accessible_name": truncate_text(item.get("accessible_name"), max_length=240),
    "role": truncate_text(item.get("role"), max_length=80),
    "tag": truncate_text(item.get("tag"), max_length=30),
    "tabindex": truncate_text(item.get("tabindex"), max_length=30),
    "tabindex_value": _as_int(item.get("tabindex_value")),
    "bounding_box": item.get("bounding_box") if isinstance(item.get("bounding_box"), dict) else {},
  }


def _compact_traversal_metadata(value: object) -> dict[str, object]:
  metadata = value if isinstance(value, dict) else {}
  return {
    "start_strategy": truncate_text(metadata.get("start_strategy"), max_length=120),
    "max_steps": _as_int(metadata.get("max_steps")),
    "captured_steps": _as_int(metadata.get("captured_steps")),
    "traversal_complete": _as_bool_or_none(metadata.get("traversal_complete")),
    "partial": _as_bool_or_none(metadata.get("partial")),
    "cycle_detected": _as_bool_or_none(metadata.get("cycle_detected")),
    "stop_reason": truncate_text(metadata.get("stop_reason"), max_length=120),
    "initial_focus_selector": truncate_text(
      metadata.get("initial_focus_selector"),
      max_length=240,
    ),
    "focus_reset_target": truncate_text(metadata.get("focus_reset_target"), max_length=120),
  }


def _visual_sort_key(item: dict[str, Any]) -> tuple[float, float]:
  box = item.get("bounding_box") if isinstance(item.get("bounding_box"), dict) else {}
  return (_as_float(box.get("y")), _as_float(box.get("x")))


def _reference_sort_key(item: dict[str, Any]) -> tuple[float, float, int]:
  box = item.get("bounding_box") if isinstance(item.get("bounding_box"), dict) else {}
  dom_order = _as_int(item.get("dom_order_index"))
  return (_as_float(box.get("y")), _as_float(box.get("x")), dom_order if dom_order is not None else 999999)


def _focus_compare_key(item: dict[str, Any]) -> str:
  xpath = truncate_text(item.get("xpath"), max_length=500)
  if xpath:
    return f"xpath:{xpath}"
  selector = truncate_text(item.get("selector"), max_length=240)
  tag = truncate_text(item.get("tag"), max_length=30)
  text = truncate_text(
    item.get("text") or item.get("accessible_name") or item.get("accessible_name_hint"),
    max_length=240,
  )
  if selector:
    return f"selector:{selector}|tag:{tag}|text:{text}"
  if tag or text:
    return f"tag:{tag}|text:{text}"
  return ""


def _item_key(item: dict[str, Any]) -> str:
  return "|".join(
    (
      truncate_text(item.get("selector"), max_length=240),
      truncate_text(item.get("xpath"), max_length=500),
    )
  )


def _compact_page(state: RunState) -> dict[str, object]:
  page = state.accessibility_context.get("page")
  page = page if isinstance(page, dict) else {}
  return {
    "url": truncate_text(page.get("url") or state.metadata.get("url")),
    "title": truncate_text(page.get("title") or state.metadata.get("title")),
  }


def _as_int(value: object) -> int | None:
  try:
    return int(str(value))
  except (TypeError, ValueError):
    return None


def _as_float(value: object) -> float:
  try:
    return float(str(value))
  except (TypeError, ValueError):
    return 0.0


def _as_bool_or_none(value: object) -> bool | None:
  if isinstance(value, bool):
    return value
  return None
