from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from src.analysis.candidates.taxonomy import SUPPORTED_CANDIDATE_TYPES
from src.analysis.confirmation.models import (
  CALIBRATED_TEXT_PROMPT_VERSION,
  CALIBRATED_VISION_PROMPT_VERSION,
  CONTEXT_MODE_GRAPH,
  CONTEXT_MODE_ISOLATED,
  CONTEXT_MODE_MINIMAL_HTML_SCREENSHOT,
  GUIDED_HTML_SCREENSHOT_PROMPT_VERSION,
  ReviewBundle,
)
from src.analysis.confirmation.prompt_builder import build_confirmation_prompt, load_prompt_templates


def test_prompt_guidance_matches_supported_candidate_types():
  for prompt_version in (
    CALIBRATED_TEXT_PROMPT_VERSION,
    CALIBRATED_VISION_PROMPT_VERSION,
    GUIDED_HTML_SCREENSHOT_PROMPT_VERSION,
  ):
    templates = load_prompt_templates(prompt_version)
    assert set(templates.type_guidance) == set(SUPPORTED_CANDIDATE_TYPES)
    assert "heading-not-descriptive" in templates.type_guidance
    assert "ambiguous-heading" not in templates.type_guidance
    video_guidance = templates.type_guidance["video-captions-inaccurate"]
    assert "semantic caption content" in video_guidance
    assert "spoken narration or authoritative transcript evidence" in video_guidance
    assert "not caption presence" in video_guidance
    assert "timing accuracy" in video_guidance
    assert "Choose uncertain" in video_guidance
    if prompt_version == GUIDED_HTML_SCREENSHOT_PROMPT_VERSION:
      assert "supplied WCAG/type guidance" in templates.system_template
    else:
      assert "AccessGraph currently exposes exactly these executable semantic candidate types" in templates.system_template
    assert "missing-lang-tag" not in templates.system_template
    assert "label-name-mismatch" not in templates.system_template
    if prompt_version != GUIDED_HTML_SCREENSHOT_PROMPT_VERSION:
      assert "- video-captions-inaccurate" in templates.system_template


def test_build_confirmation_prompt_includes_candidate_payload_and_no_graph_in_isolated_mode():
  prompt = build_confirmation_prompt(_bundle(), context_mode=CONTEXT_MODE_ISOLATED)
  payload = _candidate_payload(prompt.user_prompt)

  assert prompt.prompt_version == CALIBRATED_TEXT_PROMPT_VERSION
  assert prompt.context_mode == CONTEXT_MODE_ISOLATED
  assert prompt.graph_context_included is False
  assert payload["candidate_id"] == "cand_prompt"
  assert payload["candidate_type"] == "button-label-mismatch"
  assert "graph_context" not in payload
  assert "button_action_context_v1" in prompt.user_prompt


def test_build_confirmation_prompt_keeps_graph_context_when_requested():
  prompt = build_confirmation_prompt(_heading_bundle(), context_mode=CONTEXT_MODE_GRAPH)
  payload = _candidate_payload(prompt.user_prompt)

  assert prompt.graph_context_included is True
  assert payload["candidate_type"] == "heading-not-descriptive"
  assert "transition_heading_context" in payload["graph_context"]
  assert "heading-not-descriptive" in prompt.user_prompt


def test_guided_html_screenshot_prompt_uses_local_type_guidance_without_external_glossary_dependency(tmp_path):
  run_dir = tmp_path / "run"
  state_dir = run_dir / "states" / "state_0001"
  state_dir.mkdir(parents=True)
  dom_path = state_dir / "dom.html"
  dom_path.write_text('<button id="save" aria-label="Save task">Delete</button>', encoding="utf-8")

  bundle = replace(
    _bundle(run_dir=run_dir),
    evidence={"supporting": {}},
    artifact_refs={"dom_html": "states/state_0001/dom.html"},
  )
  prompt = build_confirmation_prompt(
    bundle,
    templates=load_prompt_templates(GUIDED_HTML_SCREENSHOT_PROMPT_VERSION),
    context_mode=CONTEXT_MODE_MINIMAL_HTML_SCREENSHOT,
  )

  assert prompt.prompt_version == GUIDED_HTML_SCREENSHOT_PROMPT_VERSION
  assert prompt.graph_context_included is False
  assert '<button id="save" aria-label="Save task">Delete</button>' in prompt.user_prompt
  assert "button-label-mismatch" in prompt.user_prompt


def test_guided_html_screenshot_prompt_requires_matching_context_mode():
  with pytest.raises(ValueError, match="requires"):
    build_confirmation_prompt(
      _bundle(),
      templates=load_prompt_templates(GUIDED_HTML_SCREENSHOT_PROMPT_VERSION),
      context_mode=CONTEXT_MODE_ISOLATED,
    )


def _bundle(*, run_dir: Path | None = None) -> ReviewBundle:
  resolved_run_dir = run_dir or Path("runs/example").resolve()
  return ReviewBundle(
    run_dir=resolved_run_dir,
    source_path=resolved_run_dir / "candidates" / "candidates.jsonl",
    source_line_number=3,
    record={"candidate_id": "cand_prompt", "candidate_type": "button-label-mismatch", "state_id": "state_0001"},
    candidate_id="cand_prompt",
    candidate_type="button-label-mismatch",
    state_id="state_0001",
    element_refs=({"bucket": "buttons", "element_id": "button-1", "selector": "#save"},),
    primary_element_ref={"bucket": "buttons", "element_id": "button-1", "selector": "#save"},
    selection_reason=("visible_button_with_label_and_context_evidence",),
    required_context=("button label", "nearby text"),
    evidence={
      "primary": {
        "button": {
          "element_id": "button-1",
          "selector": "#save",
          "text": "Delete",
          "accessible_name": "Save task",
        }
      },
      "supporting": {
        "button_action_context_v1": {
          "schema_version": "button_action_context_v1",
          "button": {"element_id": "button-1", "selector": "#save", "html": '<button id="save" aria-label="Save task">Delete</button>'},
          "labeling": {"visible_text": "Delete", "computed_accessible_name": "Save task"},
        },
        "dom_snippets": [
          {"element_id": "button-1", "selector": "#save", "html": '<button id="save" aria-label="Save task">Delete</button>'}
        ],
      },
      "dom_snippets": [
        {"element_id": "button-1", "selector": "#save", "html": '<button id="save" aria-label="Save task">Delete</button>'}
      ],
    },
    state_context={"url": "https://example.com/settings", "title": "Settings", "depth": 1, "parent_state": "state_0000"},
    graph_context={"transition_path": [{"from": "state_0000", "to": "state_0001"}]},
    artifact_refs={"screenshot": "states/state_0001/screenshot.png"},
    generator={"name": "offline_semantic_candidate_builder", "version": "1"},
  )


def _heading_bundle() -> ReviewBundle:
  return replace(
    _bundle(),
    record={"candidate_id": "cand_heading", "candidate_type": "heading-not-descriptive", "state_id": "state_0002"},
    candidate_id="cand_heading",
    candidate_type="heading-not-descriptive",
    state_id="state_0002",
    element_refs=({"bucket": "headings", "element_id": "heading-1", "selector": "h2#slot-list-heading"},),
    primary_element_ref={"bucket": "headings", "element_id": "heading-1", "selector": "h2#slot-list-heading"},
    evidence={"primary": {"heading": {"text": "Available times", "level": 2}}, "supporting": {}},
    graph_context={"transition_heading_context": {"current_heading": {"text": "Available times"}}},
  )


def _candidate_payload(user_prompt: str) -> dict[str, object]:
  marker = "Candidate payload:"
  start = user_prompt.index(marker) + len(marker)
  raw = user_prompt[start:].strip()
  return json.loads(raw)
