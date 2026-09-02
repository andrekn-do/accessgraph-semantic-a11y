from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.analysis.candidates import build_semantic_candidates
from src.analysis.candidates.payload import stable_candidate_id
from src.analysis.candidates.taxonomy import (
  ALL_SEMANTIC_TYPES,
  CURRENT_REUSABLE_CANDIDATE_TYPES,
  EXCLUDED_LAYOUT_TYPES,
  EXCLUDED_SYNTAX_TYPES,
  SUPPORTED_CANDIDATE_TYPES,
  TEMPORARY_LEGACY_IMPLEMENTATION_TYPES,
  is_excluded_taxonomy_type,
  is_semantic_taxonomy_type,
  is_supported_candidate_type,
  is_temporary_legacy_implementation_type,
  require_supported_candidate_type,
)


def test_stable_candidate_id_is_deterministic_and_sorts_element_ids():
  first = stable_candidate_id(
    run_id="run_a",
    state_id="state_0001",
    candidate_type="image-alt-not-descriptive",
    element_ids=["e_b", "e_a"],
  )
  second = stable_candidate_id(
    run_id="run_a",
    state_id="state_0001",
    candidate_type="image-alt-not-descriptive",
    element_ids=["e_a", "e_b"],
  )
  assert first == second
  assert first.startswith("cand_")


def test_taxonomy_exposes_only_migrated_current_rules_plus_temporary_heading_material():
  expected_current = {
    "image-alt-not-descriptive",
    "lang-mismatch",
    "link-text-mismatch",
    "button-label-mismatch",
    "form-label-mismatch",
    "landmark-purpose-mismatch",
    "page-title-not-descriptive",
    "autocomplete-purpose-mismatch",
    "color-only-distinction",
    "illogical-focus-order",
  }
  assert set(CURRENT_REUSABLE_CANDIDATE_TYPES) == expected_current
  assert set(ALL_SEMANTIC_TYPES) == expected_current
  assert set(TEMPORARY_LEGACY_IMPLEMENTATION_TYPES) == {"ambiguous-heading"}
  assert set(SUPPORTED_CANDIDATE_TYPES) == expected_current | {"ambiguous-heading"}
  assert is_temporary_legacy_implementation_type("ambiguous-heading")
  assert not is_semantic_taxonomy_type("ambiguous-heading")
  assert is_supported_candidate_type("ambiguous-heading")

  dropped = {
    "missing-lang-tag",
    "landmark-structural-violation",
    "label-name-mismatch",
    "video-captions-not-descriptive",
    "incorrect-semantic-tag",
  }
  assert not any(is_supported_candidate_type(candidate_type) for candidate_type in dropped)
  for candidate_type in dropped:
    with pytest.raises(ValueError):
      require_supported_candidate_type(candidate_type)

  assert all(is_excluded_taxonomy_type(candidate_type) for candidate_type in EXCLUDED_SYNTAX_TYPES)
  assert all(is_excluded_taxonomy_type(candidate_type) for candidate_type in EXCLUDED_LAYOUT_TYPES)


def test_builder_writes_outputs_for_migrated_candidate_rules(tmp_path):
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=_semantic_payload())
  _write_graph(run_dir, ["state_0000"])

  summary = build_semantic_candidates(
    run_dir,
    candidate_types=(
      "image-alt-not-descriptive",
      "lang-mismatch",
      "button-label-mismatch",
      "link-text-mismatch",
      "page-title-not-descriptive",
      "ambiguous-heading",
    ),
  )

  manifest = _read_json(summary.output_dir / "manifest.json")
  assert manifest["schema_version"] == "1"
  assert manifest["taxonomy_scope"]["included_categories"] == ["semantic"]
  assert set(manifest["counts"]["by_type"]) == set(SUPPORTED_CANDIDATE_TYPES)
  assert manifest["counts"]["total_candidates"] >= 6
  records = _read_jsonl(summary.output_dir / "candidates.jsonl")
  assert {record["candidate_type"] for record in records} >= {
    "image-alt-not-descriptive",
    "lang-mismatch",
    "button-label-mismatch",
    "link-text-mismatch",
    "page-title-not-descriptive",
    "ambiguous-heading",
  }


def test_builder_rejects_dropped_old_taxonomy_types(tmp_path):
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=_semantic_payload())
  _write_graph(run_dir, ["state_0000"])

  with pytest.raises(ValueError, match="Unsupported semantic candidate type"):
    build_semantic_candidates(run_dir, candidate_types=["missing-lang-tag"])


def _make_run(tmp_path: Path) -> Path:
  run_dir = tmp_path / "20260429_120000"
  run_dir.mkdir()
  return run_dir


def _write_state(run_dir: Path, state_id: str, *, accessibility_context: dict[str, object]) -> None:
  state_dir = run_dir / "states" / state_id
  state_dir.mkdir(parents=True)
  metadata = {
    "state_id": state_id,
    "url": f"https://example.com/{state_id}",
    "route": f"/{state_id}",
    "title": accessibility_context.get("page", {}).get("title") or "",
    "depth": 0,
    "parent_state": None,
    "action_from_parent": None,
    "html_hash": f"hash-{state_id}",
    "html": "dom.html",
    "screenshot": "screenshot.png",
    "accessibility_context": "accessibility_context.json",
  }
  state_dir.joinpath("metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
  state_dir.joinpath("accessibility_context.json").write_text(json.dumps(accessibility_context), encoding="utf-8")
  state_dir.joinpath("dom.html").write_text("<html></html>", encoding="utf-8")
  state_dir.joinpath("screenshot.png").write_bytes(b"png")


def _write_graph(run_dir: Path, state_ids: list[str]) -> None:
  run_dir.joinpath("graph.json").write_text(
    json.dumps({"start_state": state_ids[0], "states": state_ids, "nodes": [], "edges": []}),
    encoding="utf-8",
  )
  run_dir.joinpath("transitions.json").write_text("[]", encoding="utf-8")


def _semantic_payload() -> dict[str, object]:
  link = _element("e_link", tag="a", selector="a#docs", text="Project docs")
  link["href"] = "/docs"
  return {
    "schema_version": "1",
    "state_id": "state_0000",
    "state_context": {"depth": 0, "parent_state": None, "action_from_parent": None},
    "page": {
      "url": "https://example.com/state_0000",
      "title": "Workspace dashboard",
      "document_lang": "en",
      "html_lang": "en",
      "body_text_sample": "Workspace dashboard content",
      "body_text_length": 27,
    },
    "referenced_elements": [],
    "images": [_element("e_image", tag="img", selector="img#hero", alt="Planning board", text="")],
    "videos": [],
    "links": [link],
    "buttons": [_element("e_button", tag="button", selector="button#save", text="Save profile")],
    "forms": [],
    "form_controls": [],
    "headings": [_heading()],
    "landmarks": [],
    "language_samples": [],
    "visual_cues": [],
    "focusables": [],
    "focus_order": [],
    "focus_traversal": [],
    "focus_traversal_metadata": {},
    "relationships": [],
    "extraction_metadata": {"status": "success", "truncated": False, "truncation": {}, "limits": {}},
  }


def _element(element_id: str, *, tag: str, selector: str, text: str = "", alt: str | None = None) -> dict[str, object]:
  name = alt or text or "Named element"
  return {
    "element_id": element_id,
    "kind": tag,
    "tag": tag,
    "role": None,
    "selector": selector,
    "xpath": f"/html[1]/body[1]/{tag}[1]",
    "text": text,
    "accessible_name": name,
    "alt": alt,
    "aria_label": None,
    "aria_labelledby": None,
    "aria_describedby": None,
    "title": None,
    "visible": True,
    "bounding_box": {"x": 1, "y": 2, "width": 30, "height": 40},
    "computed_style": {"display": "block"},
    "structure": {"nearest_landmark": {}, "nearest_heading": {}},
    "context": {"nearby_text": "Nearby context", "parent_text": "Parent context", "section_heading": "Evidence section"},
    "raw_html": f"<{tag} id='{element_id}'>{text}</{tag}>",
  }


def _heading() -> dict[str, object]:
  heading = _element("e_heading", tag="h1", selector="h1#dashboard", text="Workspace dashboard")
  heading["level"] = 1
  return heading


def _read_json(path: Path) -> dict[str, object]:
  return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, object]]:
  return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
