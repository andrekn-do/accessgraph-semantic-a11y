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
  OUT_OF_SCOPE_CURRENT_SEMANTIC_TYPES,
  REMOVED_OLD_SEMANTIC_TYPES,
  SEMANTIC_TAXONOMY_ENTRIES,
  SUPPORTED_CANDIDATE_TYPES,
  TEMPORARY_LEGACY_IMPLEMENTATION_TYPES,
  is_excluded_taxonomy_type,
  is_semantic_taxonomy_type,
  is_supported_candidate_type,
  is_temporary_legacy_implementation_type,
  require_supported_candidate_type,
)

CANONICAL_17_TYPES = (
  "image-alt-not-descriptive",
  "lang-mismatch",
  "language-of-parts-mismatch",
  "link-text-mismatch",
  "button-label-mismatch",
  "form-label-mismatch",
  "widget-label-purpose-mismatch",
  "heading-not-descriptive",
  "semantic-element-purpose-mismatch",
  "landmark-purpose-mismatch",
  "page-title-not-descriptive",
  "autocomplete-purpose-mismatch",
  "aria-state-mismatch",
  "table-header-association-mismatch",
  "error-message-mismatch",
  "color-only-distinction",
  "illogical-focus-order",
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


def test_taxonomy_exposes_canonical_current_rules_from_root_json():
  assert ALL_SEMANTIC_TYPES == CANONICAL_17_TYPES
  assert CURRENT_REUSABLE_CANDIDATE_TYPES == CANONICAL_17_TYPES
  assert SUPPORTED_CANDIDATE_TYPES == CANONICAL_17_TYPES
  assert len(SEMANTIC_TAXONOMY_ENTRIES) == 17
  assert TEMPORARY_LEGACY_IMPLEMENTATION_TYPES == ()
  assert not is_temporary_legacy_implementation_type("ambiguous-heading")

  assert all(is_semantic_taxonomy_type(candidate_type) for candidate_type in CANONICAL_17_TYPES)
  assert all(is_supported_candidate_type(candidate_type) for candidate_type in CANONICAL_17_TYPES)

  dropped = {
    *OUT_OF_SCOPE_CURRENT_SEMANTIC_TYPES,
    *REMOVED_OLD_SEMANTIC_TYPES,
  }
  assert {
    "video-captions-inaccurate",
    "video-captions-not-descriptive",
    "missing-lang-tag",
    "landmark-structural-violation",
    "label-name-mismatch",
    "incorrect-semantic-tag",
    "ambiguous-heading",
  } <= dropped
  assert not any(is_supported_candidate_type(candidate_type) for candidate_type in dropped)
  for candidate_type in dropped:
    with pytest.raises(ValueError):
      require_supported_candidate_type(candidate_type)
    assert is_excluded_taxonomy_type(candidate_type)

  assert all(is_excluded_taxonomy_type(candidate_type) for candidate_type in EXCLUDED_SYNTAX_TYPES)
  assert all(is_excluded_taxonomy_type(candidate_type) for candidate_type in EXCLUDED_LAYOUT_TYPES)


def test_builder_writes_outputs_for_current_candidate_rules(tmp_path):
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=_semantic_payload())
  _write_graph(run_dir, ["state_0000"])

  summary = build_semantic_candidates(run_dir)

  manifest = _read_json(summary.output_dir / "manifest.json")
  assert manifest["schema_version"] == "1"
  assert manifest["taxonomy_scope"]["included_categories"] == ["semantic"]
  assert set(manifest["taxonomy_scope"]["candidate_types"]) == set(CANONICAL_17_TYPES)
  assert set(manifest["counts"]["by_type"]) == set(CANONICAL_17_TYPES)

  records = _read_jsonl(summary.output_dir / "candidates.jsonl")
  produced_types = {record["candidate_type"] for record in records}
  assert set(CANONICAL_17_TYPES) <= produced_types
  assert "ambiguous-heading" not in produced_types


def test_builder_rejects_dropped_old_taxonomy_types(tmp_path):
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=_semantic_payload())
  _write_graph(run_dir, ["state_0000"])

  for candidate_type in REMOVED_OLD_SEMANTIC_TYPES + OUT_OF_SCOPE_CURRENT_SEMANTIC_TYPES:
    with pytest.raises(ValueError, match="Unsupported semantic candidate type"):
      build_semantic_candidates(run_dir, candidate_types=[candidate_type])


def test_image_alt_candidate_requires_present_text_alternative(tmp_path):
  payload = _semantic_payload()
  payload["images"] = [
    _element("e_missing_image", tag="img", selector="img#missing", text="", raw_html='<img id="missing" src="missing.png">')
  ]
  payload["images"][0]["alt"] = None
  payload["images"][0]["accessible_name"] = None
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=payload)
  _write_graph(run_dir, ["state_0000"])

  summary = build_semantic_candidates(run_dir, candidate_types=["image-alt-not-descriptive"])

  assert summary.manifest["counts"]["total_candidates"] == 0


def test_language_of_parts_ignores_page_language_scope_samples(tmp_path):
  payload = _semantic_payload()
  payload["language_samples"] = [
    {
      **_element(
        "e_html_lang",
        tag="html",
        selector="html",
        text="Checkout page with ordinary English content",
        raw_html='<html lang="en">Checkout page with ordinary English content</html>',
      ),
      "kind": "language_sample",
      "xpath": "/html[1]",
      "language_text": "Checkout page with ordinary English content",
      "word_count": 6,
      "root_lang": "en",
      "body_lang": "",
      "page_lang": "en",
      "local_lang": "en",
      "ancestor_lang": "",
      "effective_lang": "en",
    },
    {
      **_element(
        "e_body_lang",
        tag="body",
        selector="body:nth-of-type(1)",
        text="Checkout body with ordinary English content",
        raw_html='<body lang="en">Checkout body with ordinary English content</body>',
      ),
      "kind": "language_sample",
      "xpath": "/html[1]/body[1]",
      "language_text": "Checkout body with ordinary English content",
      "word_count": 6,
      "root_lang": "en",
      "body_lang": "en",
      "page_lang": "en",
      "local_lang": "en",
      "ancestor_lang": "",
      "effective_lang": "en",
    },
  ]
  payload["page"]["body_lang"] = "en"
  payload["page"]["page_lang"] = "en"
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=payload)
  _write_graph(run_dir, ["state_0000"])

  language_parts_summary = build_semantic_candidates(
    run_dir,
    candidate_types=["language-of-parts-mismatch"],
  )
  assert language_parts_summary.manifest["counts"]["total_candidates"] == 0

  lang_summary = build_semantic_candidates(run_dir, candidate_types=["lang-mismatch"])
  assert lang_summary.manifest["counts"]["total_candidates"] == 1


def test_language_of_parts_requires_explicit_descendant_local_language(tmp_path):
  payload = _semantic_payload()
  payload["language_samples"] = [
    _language_sample("e_plain_text", tag="p", selector="p#plain", text="sehr interessant", local_lang=""),
    _language_sample("e_local_lang", tag="span", selector="span#local-lang", text="sehr interessant", local_lang="fr"),
  ]
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=payload)
  _write_graph(run_dir, ["state_0000"])

  summary = build_semantic_candidates(run_dir, candidate_types=["language-of-parts-mismatch"])
  records = _read_jsonl(summary.output_dir / "candidates.jsonl")

  assert summary.manifest["counts"]["total_candidates"] == 1
  assert records[0]["evidence"]["primary"]["language_sample"]["selector"] == "span#local-lang"


def test_semantic_element_keeps_explicit_non_native_role_candidate(tmp_path):
  payload = _semantic_payload()
  payload["landmarks"] = [_explicit_role_component()]
  payload["forms"] = []
  payload["focusables"] = []
  payload["visual_cues"] = []
  payload["tables"] = []
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=payload)
  _write_graph(run_dir, ["state_0000"])

  summary = build_semantic_candidates(
    run_dir,
    candidate_types=["semantic-element-purpose-mismatch"],
  )
  records = _read_jsonl(summary.output_dir / "candidates.jsonl")

  assert summary.manifest["counts"]["total_candidates"] == 1
  assert records[0]["evidence"]["primary"]["semantic_element"]["tag"] == "div"
  assert records[0]["evidence"]["primary"]["semantic_element"]["role"] == "search"


def test_semantic_element_defers_native_landmark_purpose_to_landmark_type(tmp_path):
  payload = _semantic_payload()
  payload["landmarks"] = [_native_nav_landmark()]
  payload["forms"] = []
  payload["focusables"] = []
  payload["visual_cues"] = []
  payload["tables"] = []
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=payload)
  _write_graph(run_dir, ["state_0000"])

  generic_summary = build_semantic_candidates(
    run_dir,
    candidate_types=["semantic-element-purpose-mismatch"],
  )
  assert generic_summary.manifest["counts"]["total_candidates"] == 0

  landmark_summary = build_semantic_candidates(
    run_dir,
    candidate_types=["landmark-purpose-mismatch"],
  )
  assert landmark_summary.manifest["counts"]["total_candidates"] == 1


def test_semantic_element_defers_widget_and_plain_focusable_sources(tmp_path):
  payload = _semantic_payload()
  payload["buttons"] = []
  payload["form_controls"] = []
  payload["landmarks"] = []
  payload["links"] = []
  payload["forms"] = []
  payload["focusables"] = [_summary_widget(), _plain_focusable()]
  payload["visual_cues"] = []
  payload["tables"] = []
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=payload)
  _write_graph(run_dir, ["state_0000"])

  generic_summary = build_semantic_candidates(
    run_dir,
    candidate_types=["semantic-element-purpose-mismatch"],
  )
  assert generic_summary.manifest["counts"]["total_candidates"] == 0

  widget_summary = build_semantic_candidates(
    run_dir,
    candidate_types=["widget-label-purpose-mismatch"],
  )
  assert widget_summary.manifest["counts"]["total_candidates"] == 1


def test_semantic_element_deduplicates_same_element_across_sources(tmp_path):
  payload = _semantic_payload()
  status_focusable = _status_role_element(kind="focusable")
  status_cue = {**status_focusable, "kind": "visual_cue"}
  payload["landmarks"] = []
  payload["forms"] = []
  payload["focusables"] = [status_focusable, _plain_focusable()]
  payload["visual_cues"] = [status_cue]
  payload["tables"] = []
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=payload)
  _write_graph(run_dir, ["state_0000"])

  summary = build_semantic_candidates(
    run_dir,
    candidate_types=["semantic-element-purpose-mismatch"],
  )
  records = _read_jsonl(summary.output_dir / "candidates.jsonl")

  assert summary.manifest["counts"]["total_candidates"] == 1
  assert records[0]["primary_element_ref"]["element_id"] == "e_status_role"


def test_color_only_candidate_accepts_explicit_aria_pressed_state(tmp_path):
  payload = _semantic_payload()
  payload["visual_cues"] = [
    _color_state_visual_cue(
      "e_pin",
      selector="button#pin",
      text="Pin item",
      raw_html='<button id="pin" aria-pressed="true">Pin item</button>',
      cue_attributes={"aria_pressed": "true"},
    )
  ]
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=payload)
  _write_graph(run_dir, ["state_0000"])

  summary = build_semantic_candidates(
    run_dir,
    candidate_types=["color-only-distinction"],
  )
  records = _read_jsonl(summary.output_dir / "candidates.jsonl")

  assert summary.manifest["counts"]["total_candidates"] == 1
  visual_cue = records[0]["evidence"]["primary"]["visual_cue"]
  assert visual_cue["text"] == "Pin item"
  assert visual_cue["cue_attributes"]["aria_pressed"] == "true"
  assert visual_cue["computed_style"]["color"] == "rgb(21, 94, 84)"
  context = records[0]["evidence"]["supporting"]["color_only_context_v1"]
  assert context["programmatic_state_observations"]["aria_state_attributes"][
    "aria_pressed"
  ] == "true"
  assert context["visual_reference"]["state_screenshot_available"] is True


@pytest.mark.parametrize(
  "attribute",
  [
    "aria_checked",
    "aria_selected",
    "aria_expanded",
  ],
)
def test_color_only_candidate_accepts_explicit_aria_state_attributes(
  tmp_path,
  attribute,
):
  payload = _semantic_payload()
  payload["visual_cues"] = [
    _color_state_visual_cue(
      "e_stateful_control",
      selector="button#stateful-control",
      text="Toggle option",
      raw_html=f'<button id="stateful-control">{attribute}</button>',
      cue_attributes={attribute: "true"},
    )
  ]
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=payload)
  _write_graph(run_dir, ["state_0000"])

  summary = build_semantic_candidates(
    run_dir,
    candidate_types=["color-only-distinction"],
  )
  records = _read_jsonl(summary.output_dir / "candidates.jsonl")

  assert summary.manifest["counts"]["total_candidates"] == 1
  visual_cue = records[0]["evidence"]["primary"]["visual_cue"]
  assert visual_cue["cue_attributes"][attribute] == "true"


def test_color_only_candidate_still_skips_explicit_visible_state_text(tmp_path):
  payload = _semantic_payload()
  payload["visual_cues"] = [
    _color_state_visual_cue(
      "e_active_option",
      selector="button#active-option",
      text="Active option",
      raw_html='<button id="active-option" aria-pressed="true">Active option</button>',
      cue_attributes={"aria_pressed": "true"},
    )
  ]
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=payload)
  _write_graph(run_dir, ["state_0000"])

  summary = build_semantic_candidates(
    run_dir,
    candidate_types=["color-only-distinction"],
  )

  assert summary.manifest["counts"]["total_candidates"] == 0


def test_button_candidate_includes_matched_destination_state_context(tmp_path):
  source_payload = _semantic_payload()
  source_payload["buttons"] = [
    _element(
      "e_continue",
      tag="button",
      selector="button:nth-of-type(1)",
      text="Continue",
      raw_html='<button type="button" data-testid="continue-to-address">Continue</button>',
    )
  ]
  source_payload["buttons"][0]["type"] = "button"
  source_payload["links"] = []
  target_payload = _semantic_payload_for_page(
    state_id="state_0001",
    url="https://example.com/address",
    title="Address | Checkout",
    body_text_sample="Address Shipping address Full name Email Continue to payment",
    heading_text="Address",
  )
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=source_payload)
  _write_state(run_dir, "state_0001", accessibility_context=target_payload)
  _write_graph(
    run_dir,
    ["state_0000", "state_0001"],
    transitions=[
      _transition(
        "state_0000",
        "state_0001",
        {
          "type": "focused_script_step",
          "text": "Continue to address",
          "primary_trigger": {
            "type": "click",
            "selector": '[data-testid="continue-to-address"]',
            "data_testid": "continue-to-address",
            "text": "Continue",
            "accessible_name": "Continue",
            "button_type": "button",
            "tag_name": "button",
          },
        },
      )
    ],
  )

  summary = build_semantic_candidates(run_dir, candidate_types=["button-label-mismatch"])
  records = _read_jsonl(summary.output_dir / "candidates.jsonl")

  assert len(records) == 1
  supporting = records[0]["evidence"]["supporting"]
  destination = supporting["destination_state_context_v1"]
  assert destination["source_state_id"] == "state_0000"
  assert destination["match_basis"] == ["data_testid"]
  assert destination["match_count"] == 1
  assert destination["destinations"][0]["target_state_id"] == "state_0001"
  assert destination["destinations"][0]["target_title"] == "Address | Checkout"
  assert destination["destinations"][0]["trigger"]["data_testid"] == "continue-to-address"
  assert destination["destinations"][0]["target_primary_headings"][0]["text"] == "Address"
  assert (
    supporting["button_action_context_v1"]["action_evidence"]["matched_outgoing_transition"][
      "to_state"
    ]
    == "state_0001"
  )


def test_button_candidate_with_multiple_matching_transitions_reports_all_destinations(tmp_path):
  source_payload = _semantic_payload()
  source_payload["buttons"] = [
    _element(
      "e_continue",
      tag="button",
      selector="button:nth-of-type(1)",
      text="Continue",
      raw_html='<button type="submit" data-testid="continue-to-payment">Continue</button>',
    )
  ]
  source_payload["buttons"][0]["type"] = "submit"
  target_one = _semantic_payload_for_page(
    state_id="state_0001",
    url="https://example.com/address",
    title="Address validation | Checkout",
    body_text_sample="Address ZIP code required",
    heading_text="Address",
  )
  target_two = _semantic_payload_for_page(
    state_id="state_0002",
    url="https://example.com/payment",
    title="Payment | Checkout",
    body_text_sample="Payment Card details",
    heading_text="Payment",
  )
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=source_payload)
  _write_state(run_dir, "state_0001", accessibility_context=target_one)
  _write_state(run_dir, "state_0002", accessibility_context=target_two)
  trigger = {
    "type": "click",
    "selector": '[data-testid="continue-to-payment"]',
    "data_testid": "continue-to-payment",
    "text": "Continue",
    "accessible_name": "Continue",
    "button_type": "submit",
    "tag_name": "button",
  }
  _write_graph(
    run_dir,
    ["state_0000", "state_0001", "state_0002"],
    transitions=[
      _transition(
        "state_0000",
        "state_0001",
        {"type": "focused_script_step", "text": "Validation", "primary_trigger": trigger},
      ),
      _transition(
        "state_0000",
        "state_0002",
        {"type": "focused_script_step", "text": "Payment", "primary_trigger": trigger},
      ),
    ],
  )

  summary = build_semantic_candidates(run_dir, candidate_types=["button-label-mismatch"])
  records = _read_jsonl(summary.output_dir / "candidates.jsonl")

  assert len(records) == 1
  supporting = records[0]["evidence"]["supporting"]
  destination = supporting["destination_state_context_v1"]
  assert destination["match_basis"] == ["data_testid"]
  assert destination["match_count"] == 2
  assert [item["target_state_id"] for item in destination["destinations"]] == [
    "state_0001",
    "state_0002",
  ]
  action_evidence = supporting["button_action_context_v1"]["action_evidence"]
  assert "matched_outgoing_transition" not in action_evidence
  assert "result_state_context" not in action_evidence


def test_button_candidate_without_reliable_transition_match_omits_destination_context(tmp_path):
  source_payload = _semantic_payload()
  source_payload["buttons"] = [
    _element(
      "e_continue",
      tag="button",
      selector="button:nth-of-type(1)",
      text="Continue",
      raw_html='<button type="button" data-testid="continue-to-address">Continue</button>',
    )
  ]
  source_payload["buttons"][0]["type"] = "button"
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=source_payload)
  _write_state(
    run_dir,
    "state_0001",
    accessibility_context=_semantic_payload_for_page(
      state_id="state_0001",
      url="https://example.com/payment",
      title="Payment | Checkout",
      body_text_sample="Payment Card details",
      heading_text="Payment",
    ),
  )
  _write_graph(
    run_dir,
    ["state_0000", "state_0001"],
    transitions=[
      _transition(
        "state_0000",
        "state_0001",
        {
          "type": "focused_script_step",
          "text": "Unrelated click",
          "primary_trigger": {
            "type": "click",
            "data_testid": "unrelated-control",
            "text": "Continue",
            "tag_name": "button",
          },
        },
      )
    ],
  )

  summary = build_semantic_candidates(run_dir, candidate_types=["button-label-mismatch"])
  records = _read_jsonl(summary.output_dir / "candidates.jsonl")

  assert len(records) == 1
  supporting = records[0]["evidence"]["supporting"]
  assert "destination_state_context_v1" not in supporting
  action_evidence = supporting["button_action_context_v1"]["action_evidence"]
  assert "matched_outgoing_transition" not in action_evidence
  assert "result_state_context" not in action_evidence


def test_link_candidate_includes_graph_destination_context_when_transition_matches(tmp_path):
  source_payload = _semantic_payload_for_page(
    state_id="state_0000",
    url="https://example.com/products",
    title="Products | Checkout",
    body_text_sample="Products Product list Cart",
    heading_text="Products",
  )
  source_payload["links"] = [
    _element(
      "e_cart_link",
      tag="a",
      selector="a:nth-of-type(1)",
      text="Cart",
      raw_html='<a href="/cart" data-testid="nav-cart">Cart</a>',
    )
  ]
  source_payload["links"][0]["href"] = "/cart"
  target_payload = _semantic_payload_for_page(
    state_id="state_0001",
    url="https://example.com/cart",
    title="Cart | Checkout",
    body_text_sample="Cart Cart items Continue to address",
    heading_text="Cart",
  )
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=source_payload)
  _write_state(run_dir, "state_0001", accessibility_context=target_payload)
  _write_graph(
    run_dir,
    ["state_0000", "state_0001"],
    transitions=[
      _transition(
        "state_0000",
        "state_0001",
        {
          "type": "focused_script_step",
          "text": "Open cart",
          "primary_trigger": {
            "type": "click",
            "selector": '[data-testid="nav-cart"]',
            "data_testid": "nav-cart",
            "href": "/cart",
            "text": "Cart",
            "accessible_name": "Cart",
            "tag_name": "a",
          },
        },
      )
    ],
  )

  summary = build_semantic_candidates(run_dir, candidate_types=["link-text-mismatch"])
  records = _read_jsonl(summary.output_dir / "candidates.jsonl")

  assert len(records) == 1
  supporting = records[0]["evidence"]["supporting"]
  assert supporting["link_destination_context_v1"]["match_status"] == "matched_state"
  destination = supporting["destination_state_context_v1"]
  assert destination["match_basis"] == ["data_testid"]
  assert destination["destinations"][0]["target_state_id"] == "state_0001"
  assert destination["destinations"][0]["trigger"]["href"] == "/cart"
  assert destination["destinations"][0]["target_primary_headings"][0]["text"] == "Cart"


def test_widget_candidate_keeps_same_state_controlled_content_without_transition(tmp_path):
  payload = _semantic_payload()
  payload["buttons"] = [
    _element(
      "e_profile_tab",
      tag="button",
      selector="button#account-tab",
      text="Profile",
      raw_html=(
        '<button id="account-tab" role="tab" aria-controls="panel-a" '
        'aria-selected="false">Profile</button>'
      ),
    )
  ]
  payload["buttons"][0]["role"] = "tab"
  payload["buttons"][0]["aria_controls"] = "panel-a"
  payload["buttons"][0]["aria_selected"] = "false"
  payload["relationships"] = [
    {
      "type": "controls",
      "from_element_id": "e_profile_tab",
      "to_element_id": "e_panel",
      "method": "aria-controls",
    }
  ]
  run_dir = _make_run(tmp_path)
  _write_state(run_dir, "state_0000", accessibility_context=payload)
  _write_graph(run_dir, ["state_0000"])

  summary = build_semantic_candidates(run_dir, candidate_types=["widget-label-purpose-mismatch"])
  records = _read_jsonl(summary.output_dir / "candidates.jsonl")

  assert len(records) == 1
  supporting = records[0]["evidence"]["supporting"]
  controlled = supporting["widget_label_purpose_context_v1"]["controlled_or_revealed_content"]
  assert controlled == [
    {
      "relationship_type": "controls",
      "bucket": "referenced_elements",
      "element_id": "e_panel",
      "tag": "div",
      "role": None,
      "selector": "div#panel-a",
      "text_excerpt": "Billing address and payment history",
      "visible": True,
    }
  ]
  assert "destination_state_context_v1" not in supporting


def _make_run(tmp_path: Path) -> Path:
  run_dir = tmp_path / "20260429_120000"
  run_dir.mkdir()
  return run_dir


def _write_state(run_dir: Path, state_id: str, *, accessibility_context: dict[str, object]) -> None:
  state_dir = run_dir / "states" / state_id
  state_dir.mkdir(parents=True)
  page = accessibility_context.get("page")
  page = page if isinstance(page, dict) else {}
  url = str(page.get("url") or f"https://example.com/{state_id}")
  route = "/" + url.rsplit("/", maxsplit=1)[-1]
  metadata = {
    "state_id": state_id,
    "url": url,
    "route": route,
    "title": page.get("title") or "",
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


def _write_graph(
  run_dir: Path,
  state_ids: list[str],
  *,
  transitions: list[dict[str, object]] | None = None,
) -> None:
  transitions = transitions or []
  nodes = [
    {
      "state_id": state_id,
      "url": f"https://example.com/{state_id}",
      "route": f"/{state_id}",
      "title": "",
      "html_hash": f"hash-{state_id}",
      "dom_identity_hash": f"identity-{state_id}",
      "stable_state_key": f"identity-{state_id}|https://example.com/{state_id}",
      "parent_state_id": None,
      "incoming_action": None,
    }
    for state_id in state_ids
  ]
  for edge in transitions:
    target = str(edge.get("to") or "")
    source = str(edge.get("from") or "")
    action = edge.get("action") if isinstance(edge.get("action"), dict) else {}
    for node in nodes:
      if node["state_id"] == target:
        node["parent_state_id"] = source
        node["incoming_action"] = action
  run_dir.joinpath("graph.json").write_text(
    json.dumps(
      {
        "start_state": state_ids[0],
        "states": state_ids,
        "nodes": nodes,
        "edges": transitions,
      }
    ),
    encoding="utf-8",
  )
  run_dir.joinpath("transitions.json").write_text(json.dumps(transitions), encoding="utf-8")


def _transition(
  source_state_id: str,
  target_state_id: str,
  action: dict[str, object],
) -> dict[str, object]:
  return {
    "from": source_state_id,
    "to": target_state_id,
    "action": action,
  }


def _semantic_payload_for_page(
  *,
  state_id: str,
  url: str,
  title: str,
  body_text_sample: str,
  heading_text: str,
) -> dict[str, object]:
  payload = _semantic_payload()
  payload["state_id"] = state_id
  payload["page"] = {
    "url": url,
    "title": title,
    "document_lang": "en",
    "html_lang": "en",
    "body_text_sample": body_text_sample,
    "body_text_length": len(body_text_sample),
  }
  payload["headings"] = [
    {
      **_heading(),
      "element_id": f"e_heading_{state_id}",
      "text": heading_text,
      "accessible_name": heading_text,
    }
  ]
  payload["landmarks"] = [
    {
      **_landmark(),
      "element_id": f"e_main_{state_id}",
      "text": body_text_sample,
      "text_sample": body_text_sample,
      "accessible_name": body_text_sample,
    }
  ]
  payload["links"] = []
  payload["buttons"] = []
  payload["forms"] = []
  payload["form_controls"] = []
  payload["visual_cues"] = []
  payload["focusables"] = []
  payload["focus_order"] = []
  payload["focus_traversal"] = []
  payload["relationships"] = []
  return payload


def _color_state_visual_cue(
  element_id: str,
  *,
  selector: str,
  text: str,
  raw_html: str,
  cue_attributes: dict[str, object],
) -> dict[str, object]:
  cue = _element(
    element_id,
    tag="button",
    selector=selector,
    text=text,
    raw_html=raw_html,
  )
  cue.update(
    {
      "kind": "visual_cue",
      "inline_style": "",
      "has_inline_color": False,
      "computed_style": {
        "display": "block",
        "color": "rgb(21, 94, 84)",
        "background_color": "rgb(227, 241, 237)",
      },
      "parent_computed_style": {
        "color": "rgb(31, 37, 40)",
        "background_color": "rgb(255, 255, 255)",
      },
      "cue_attributes": cue_attributes,
    }
  )
  return cue


def _semantic_payload() -> dict[str, object]:
  link = _element("e_link", tag="a", selector="a#docs", text="Project docs", raw_html='<a id="docs" href="/docs">Project docs</a>')
  link["href"] = "/docs"

  button = _element(
    "e_button",
    tag="button",
    selector="button#account-tab",
    text="Profile",
    raw_html='<button id="account-tab" role="tab" aria-selected="false" aria-expanded="false" aria-controls="panel-a">Profile</button>',
  )
  button["role"] = "tab"
  button["aria_selected"] = "false"
  button["aria_expanded"] = "false"
  button["aria_controls"] = "panel-a"

  control = _element("e_email", tag="input", selector="input#email", text="", raw_html='<input id="email" name="email" type="text" autocomplete="postal-code" aria-invalid="true" aria-describedby="email-error">')
  control.update(
    {
      "kind": "form_control",
      "type": "text",
      "name": "email",
      "id": "email",
      "label": "Email address",
      "placeholder": "name@example.com",
      "autocomplete": "postal-code",
      "aria_invalid": "true",
      "aria_describedby": "email-error",
      "invalid": True,
      "native_validity": {"valid": False, "type_mismatch": True},
      "has_value": True,
      "parent_form": {"element_id": "e_form", "selector": "form#account", "accessible_name": "Account form"},
    }
  )

  visual_cue = _element("e_status", tag="span", selector="span#status", text="Status", raw_html='<span id="status" class="status-danger" style="color: red">Status</span>')
  visual_cue.update(
    {
      "kind": "visual_cue",
      "inline_style": "color: red",
      "has_inline_color": True,
      "computed_style": {"color": "rgb(255, 0, 0)", "background_color": "rgba(0, 0, 0, 0)"},
      "parent_computed_style": {"color": "rgb(0, 0, 0)", "background_color": "rgba(0, 0, 0, 0)"},
      "cue_attributes": {"data_status": "requires-action"},
    }
  )

  focus_a = _focusable("e_focus_a", "input#name", "Name", y=10, tabindex=2, dom_order=0)
  focus_b = _focusable("e_focus_b", "input#newsletter", "Newsletter", y=80, tabindex=1, dom_order=1)

  return {
    "schema_version": "1",
    "state_id": "state_0000",
    "state_context": {"depth": 0, "parent_state": None, "action_from_parent": None},
    "page": {
      "url": "https://example.com/state_0000",
      "title": "Workspace dashboard",
      "document_lang": "en",
      "html_lang": "en",
      "body_text_sample": "Workspace dashboard account profile payment status Kontaktformular absenden",
      "body_text_length": 72,
    },
    "referenced_elements": [
      _element("e_label", tag="label", selector="label#email-label", text="Email address"),
      _element("e_error", tag="p", selector="p#email-error", text="Your password must contain eight characters."),
      _element("e_panel", tag="div", selector="div#panel-a", text="Billing address and payment history"),
    ],
    "images": [_element("e_image", tag="img", selector="img#hero", alt="Planning board", text="", raw_html='<img id="hero" src="board.png" alt="Planning board">')],
    "videos": [],
    "links": [link],
    "buttons": [button],
    "forms": [_element("e_form", tag="form", selector="form#account", text="Account form Email address")],
    "form_controls": [control],
    "headings": [_heading()],
    "landmarks": [_landmark()],
    "tables": [_table()],
    "language_samples": [
      {
        **_element("e_local_lang", tag="span", selector="span#local-lang", text="sehr interessant", raw_html='<span id="local-lang" lang="fr">sehr interessant</span>'),
        "kind": "language_sample",
        "language_text": "sehr interessant",
        "word_count": 2,
        "root_lang": "en",
        "local_lang": "fr",
        "ancestor_lang": "",
        "effective_lang": "fr",
      }
    ],
    "visual_cues": [visual_cue],
    "focusables": [focus_a, focus_b],
    "focus_order": [{"order": 1, "element_id": "e_focus_a"}, {"order": 2, "element_id": "e_focus_b"}],
    "focus_traversal": [
      {**focus_b, "order": 1, "accessible_name_hint": "Newsletter", "is_visible": True, "is_disabled": False},
      {**focus_a, "order": 2, "accessible_name_hint": "Name", "is_visible": True, "is_disabled": False},
    ],
    "focus_traversal_metadata": {"captured_steps": 2, "traversal_complete": True, "partial": False, "stop_reason": "cycle_detected"},
    "relationships": [
      {"type": "labels", "from_element_id": "e_label", "to_element_id": "e_email", "method": "for"},
      {"type": "describes", "from_element_id": "e_error", "to_element_id": "e_email", "method": "aria-describedby"},
      {"type": "controls", "from_element_id": "e_button", "to_element_id": "e_panel", "method": "aria-controls"},
      {"type": "landmark_contains", "from_element_id": "e_main", "to_element_id": "e_button", "method": "nearest"},
    ],
    "extraction_metadata": {"status": "success", "truncated": False, "truncation": {}, "limits": {}},
  }


def _element(
  element_id: str,
  *,
  tag: str,
  selector: str,
  text: str = "",
  alt: str | None = None,
  raw_html: str | None = None,
) -> dict[str, object]:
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
    "computed_style": {"display": "block", "color": "rgb(0, 0, 0)", "background_color": "rgba(0, 0, 0, 0)"},
    "structure": {"nearest_landmark": {"element_id": "e_main", "tag": "main"}, "nearest_heading": {"element_id": "e_heading", "text": "Workspace dashboard"}},
    "context": {"nearby_text": "Nearby context", "parent_text": "Parent context", "section_heading": "Evidence section"},
    "raw_html": raw_html or f"<{tag} id='{element_id}'>{text}</{tag}>",
  }


def _language_sample(
  element_id: str,
  *,
  tag: str,
  selector: str,
  text: str,
  local_lang: str,
) -> dict[str, object]:
  raw_html = (
    f'<{tag} id="{element_id}" lang="{local_lang}">{text}</{tag}>'
    if local_lang
    else f'<{tag} id="{element_id}">{text}</{tag}>'
  )
  sample = _element(
    element_id,
    tag=tag,
    selector=selector,
    text=text,
    raw_html=raw_html,
  )
  sample.update(
    {
      "kind": "language_sample",
      "language_text": text,
      "word_count": len(text.split()),
      "root_lang": "en",
      "body_lang": "",
      "page_lang": "en",
      "local_lang": local_lang,
      "ancestor_lang": "",
      "effective_lang": local_lang or "en",
    }
  )
  return sample


def _explicit_role_component() -> dict[str, object]:
  component = _element(
    "e_role_search",
    tag="div",
    selector='div[role="search"]',
    text="Review your order Total EUR 79 Confirm purchase",
    raw_html=(
      '<div role="search" aria-label="Product search">'
      "<h2>Review your order</h2><p>Total EUR 79</p><button>Confirm purchase</button>"
      "</div>"
    ),
  )
  component.update(
    {
      "kind": "landmark",
      "role": "search",
      "aria_label": "Product search",
      "accessible_name": "Product search",
      "text_sample": "Review your order Total EUR 79 Confirm purchase",
    }
  )
  return component


def _native_nav_landmark() -> dict[str, object]:
  nav = _element(
    "e_nav",
    tag="nav",
    selector="nav#checkout",
    text="Home Products Contact",
    raw_html='<nav id="checkout" aria-label="Footer navigation">Home Products Contact</nav>',
  )
  nav.update(
    {
      "kind": "landmark",
      "aria_label": "Footer navigation",
      "accessible_name": "Footer navigation",
      "text_sample": "Home Products Contact",
    }
  )
  return nav


def _summary_widget() -> dict[str, object]:
  summary = _element(
    "e_summary",
    tag="summary",
    selector="summary#profile",
    text="Profile",
    raw_html='<summary id="profile">Profile</summary>',
  )
  summary.update({"kind": "focusable"})
  return summary


def _plain_focusable() -> dict[str, object]:
  focusable = _element(
    "e_plain_focusable",
    tag="div",
    selector="div#plain-focusable",
    text="Focusable text",
    raw_html='<div id="plain-focusable" tabindex="0">Focusable text</div>',
  )
  focusable.update({"kind": "focusable", "tabindex": "0", "tabindex_value": 0})
  return focusable


def _status_role_element(*, kind: str) -> dict[str, object]:
  status = _element(
    "e_status_role",
    tag="div",
    selector="div#status",
    text="Saving complete",
    raw_html='<div id="status" role="status" tabindex="0">Saving complete</div>',
  )
  status.update({"kind": kind, "role": "status", "accessible_name": "Saving complete"})
  return status


def _heading() -> dict[str, object]:
  heading = _element("e_heading", tag="h1", selector="h1#dashboard", text="Workspace dashboard")
  heading["level"] = 1
  heading["heading_scope"] = {
    "schema_version": "heading_scope_v1",
    "text_excerpt": "Account profile payment status controls",
    "sampled_items": [{"kind": "paragraph", "text": "Account profile payment status controls"}],
    "content_counts": {"paragraphs": 1},
  }
  return heading


def _landmark() -> dict[str, object]:
  landmark = _element("e_main", tag="main", selector="main", text="Account profile payment status controls")
  landmark.update({"kind": "landmark", "text_sample": "Account profile payment status controls"})
  return landmark


def _table() -> dict[str, object]:
  table = _element("e_table", tag="table", selector="table#orders", text="Product Price Office chair EUR 120", raw_html='<table id="orders"><tr><th id="product">Product</th><th id="price">Price</th></tr><tr><td headers="price">Office chair</td><td headers="product">EUR 120</td></tr></table>')
  product = {"id": "product", "text": "Product", "selector": "th#product", "row_index": 0, "column_index": 0, "scope": ""}
  price = {"id": "price", "text": "Price", "selector": "th#price", "row_index": 0, "column_index": 1, "scope": ""}
  table.update(
    {
      "kind": "table",
      "caption": "Order lines",
      "header_count": 2,
      "data_cell_count": 2,
      "headers": [product, price],
      "data_cells": [
        {"text": "Office chair", "header_ids": ["price"], "headers_all_resolved": True, "associated_headers": [price], "row_index": 1, "column_index": 0, "selector": "td:nth-of-type(1)"},
        {"text": "EUR 120", "header_ids": ["product"], "headers_all_resolved": True, "associated_headers": [product], "row_index": 1, "column_index": 1, "selector": "td:nth-of-type(2)"},
      ],
    }
  )
  return table


def _focusable(element_id: str, selector: str, text: str, *, y: int, tabindex: int, dom_order: int) -> dict[str, object]:
  item = _element(element_id, tag="input", selector=selector, text="", raw_html=f'<input id="{element_id}" tabindex="{tabindex}">')
  item.update(
    {
      "kind": "focusable",
      "text": text,
      "accessible_name": text,
      "type": "text",
      "tabindex": str(tabindex),
      "tabindex_value": tabindex,
      "dom_order_index": dom_order,
      "bounding_box": {"x": 10, "y": y, "width": 100, "height": 20},
    }
  )
  return item


def _read_json(path: Path) -> dict[str, object]:
  return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, object]]:
  return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
