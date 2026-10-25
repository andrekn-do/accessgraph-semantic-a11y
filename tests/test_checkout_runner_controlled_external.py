from __future__ import annotations

import asyncio
import json
import socket
import subprocess
import time
from contextlib import closing
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

import pytest

from src.analysis.candidates import build_semantic_candidates


REPO_ROOT = Path(__file__).resolve().parents[1]
CHECKOUT_DIR = REPO_ROOT / "benchmarks" / "local-spas" / "checkout-flow"


def test_co_sem_027_profile_captures_controlled_support_destination(tmp_path):
  pytest.importorskip("playwright.async_api")
  from scripts.benchmarks.checkout import runner as checkout_runner

  _require_vite_preview()
  if not _port_available(
    checkout_runner.CONTROLLED_SUPPORT_HOST,
    checkout_runner.CONTROLLED_SUPPORT_PORT,
  ):
    pytest.skip(
      "Controlled support test requires 127.0.0.1:8771 to be available."
    )

  support_server: subprocess.Popen[str] | None = None
  vite_server: subprocess.Popen[str] | None = None
  try:
    support_server = checkout_runner._start_controlled_support_server()
    vite_port = _find_free_port()
    vite_server = checkout_runner._start_vite_preview(port=vite_port)
    base_url = f"http://127.0.0.1:{vite_port}"

    checkout_runner._wait_for_url(
      checkout_runner.CONTROLLED_SUPPORT_RETURNS_URL,
      timeout_seconds=20,
    )
    _wait_for_url(f"{base_url}/products", timeout_seconds=20)

    opt_in_run = tmp_path / "controlled_support"
    opt_in_manifest = asyncio.run(
      checkout_runner._run_capture(
        base_url=base_url,
        run_dir=opt_in_run,
        profile="checkout-co-sem-027",
        capture_controlled_support_destination=(
          checkout_runner._requires_controlled_support_destination_capture(
            "checkout-co-sem-027"
          )
        ),
      )
    )

    default_run = tmp_path / "default"
    default_manifest = asyncio.run(
      checkout_runner._run_capture(
        base_url=base_url,
        run_dir=default_run,
        profile=None,
        capture_controlled_support_destination=False,
      )
    )
  finally:
    if vite_server is not None:
      checkout_runner._stop_process(vite_server)
    if support_server is not None:
      checkout_runner._stop_process(support_server)

  assert [state["focused_state_name"] for state in opt_in_manifest["states"]] == [
    "products",
    "cart",
    "address",
    "payment",
    "review",
    checkout_runner.CONTROLLED_SUPPORT_DESTINATION_FOCUSED_STATE,
  ]
  assert opt_in_manifest["state_count"] == 6
  assert opt_in_manifest["transition_count"] == 5

  products_state = _state_by_focused_name(opt_in_manifest, "products")
  destination_state = _state_by_focused_name(
    opt_in_manifest,
    checkout_runner.CONTROLLED_SUPPORT_DESTINATION_FOCUSED_STATE,
  )
  assert (
    destination_state["benchmark_state_id"]
    == checkout_runner.CONTROLLED_SUPPORT_DESTINATION_BENCHMARK_STATE_ID
  )
  assert destination_state["parent_state_id"] == products_state["state_id"]

  transitions = _read_json(opt_in_run / "transitions.json")
  support_edge = _single(
    edge
    for edge in transitions
    if edge["from"] == products_state["state_id"]
    and edge["to"] == destination_state["state_id"]
  )
  trigger = support_edge["action"]["primary_trigger"]
  assert trigger["selector"] == checkout_runner.CONTROLLED_SUPPORT_LINK_SELECTOR
  assert trigger["data_testid"] == "support-returns"
  assert trigger["tag_name"] == "a"
  assert trigger["href"] == checkout_runner.CONTROLLED_SUPPORT_RETURNS_URL
  assert trigger["text"] == "Shipping information"
  assert trigger["accessible_name"] == "Shipping information"
  assert not any(edge["from"] == destination_state["state_id"] for edge in transitions)

  graph = _read_json(opt_in_run / "graph.json")
  node_by_id = {node["state_id"]: node for node in graph["nodes"]}
  destination_node = node_by_id[destination_state["state_id"]]
  assert destination_node["parent_state_id"] == products_state["state_id"]
  assert destination_node["url"] == checkout_runner.CONTROLLED_SUPPORT_RETURNS_URL
  assert destination_node["title"] == "Returns and refunds"

  destination_dir = opt_in_run / "states" / destination_state["state_id"]
  metadata = _read_json(destination_dir / "metadata.json")
  accessibility_context = _read_json(destination_dir / "accessibility_context.json")
  assert metadata["url"] == checkout_runner.CONTROLLED_SUPPORT_RETURNS_URL
  assert metadata["title"] == "Returns and refunds"
  assert metadata["route"] == checkout_runner.CONTROLLED_SUPPORT_RETURNS_PATH
  assert metadata["parent_state"] == products_state["state_id"]
  assert metadata["focused_acquisition"]["focused_state_name"] == (
    checkout_runner.CONTROLLED_SUPPORT_DESTINATION_FOCUSED_STATE
  )
  assert accessibility_context["page"]["url"] == (
    checkout_runner.CONTROLLED_SUPPORT_RETURNS_URL
  )
  assert accessibility_context["page"]["title"] == "Returns and refunds"
  assert any(
    heading.get("text") == "Returns and refunds"
    for heading in accessibility_context["headings"]
  )
  for filename in (
    "dom.html",
    "screenshot.png",
    "aria_snapshot.json",
    "accessibility_context.json",
    "metadata.json",
  ):
    assert (destination_dir / filename).exists()

  summary = build_semantic_candidates(
    opt_in_run,
    candidate_types=["link-text-mismatch"],
  )
  records = _read_jsonl(summary.output_dir / "candidates.jsonl")
  support_candidate = _single(
    record
    for record in records
    if record["evidence"]["primary"]["link"]["text"] == "Shipping information"
  )
  link = support_candidate["evidence"]["primary"]["link"]
  assert link["accessible_name"] == "Shipping information"
  assert link["href"] == checkout_runner.CONTROLLED_SUPPORT_RETURNS_URL
  supporting = support_candidate["evidence"]["supporting"]
  link_context = supporting["link_destination_context_v1"]
  assert link_context["resolved_url"] == checkout_runner.CONTROLLED_SUPPORT_RETURNS_URL
  assert link_context["resolved_path"] == (
    checkout_runner.CONTROLLED_SUPPORT_RETURNS_PATH
  )
  assert link_context["match_status"] == "external_or_out_of_scope"

  destination_context = supporting["destination_state_context_v1"]
  assert destination_context["source_state_id"] == products_state["state_id"]
  assert destination_context["match_basis"] == ["data_testid"]
  assert destination_context["match_count"] == 1
  captured_destination = destination_context["destinations"][0]
  assert captured_destination["target_state_id"] == destination_state["state_id"]
  assert captured_destination["target_url"] == (
    checkout_runner.CONTROLLED_SUPPORT_RETURNS_URL
  )
  assert captured_destination["target_title"] == "Returns and refunds"
  assert captured_destination["target_primary_headings"][0]["text"] == (
    "Returns and refunds"
  )
  assert captured_destination["trigger"]["data_testid"] == "support-returns"
  assert captured_destination["trigger"]["href"] == (
    checkout_runner.CONTROLLED_SUPPORT_RETURNS_URL
  )
  assert captured_destination["trigger"]["text"] == "Shipping information"
  assert captured_destination["trigger"]["accessible_name"] == (
    "Shipping information"
  )
  parsed_target = urlparse(captured_destination["target_url"])
  assert parsed_target.netloc == "127.0.0.1:8771"
  assert parsed_target.path == checkout_runner.CONTROLLED_SUPPORT_RETURNS_PATH

  assert [
    state["focused_state_name"]
    for state in default_manifest["states"]
  ] == ["products", "cart", "address", "payment", "review"]
  assert default_manifest["state_count"] == 5
  assert default_manifest["transition_count"] == 4
  default_transitions = _read_json(default_run / "transitions.json")
  assert not any(
    edge.get("action", {}).get("primary_trigger", {}).get("data_testid")
    == "support-returns"
    for edge in default_transitions
  )


def test_controlled_support_destination_capture_profile_membership_is_narrow():
  pytest.importorskip("playwright.async_api")
  from scripts.benchmarks.checkout import runner as checkout_runner

  assert checkout_runner._requires_controlled_support_destination_capture(
    "checkout-co-sem-027"
  )
  for case_number in range(20, 27):
    assert not checkout_runner._requires_controlled_support_destination_capture(
      f"checkout-co-sem-{case_number:03d}"
    )
  assert not checkout_runner._requires_controlled_support_destination_capture(None)
  assert not checkout_runner._requires_controlled_support_destination_capture(
    "checkout-clean-v1"
  )


def test_co_sem_089_profile_captures_delivery_estimate_wrong_result(tmp_path):
  pytest.importorskip("playwright.async_api")
  from scripts.benchmarks.checkout import runner as checkout_runner

  _require_vite_preview()

  vite_server: subprocess.Popen[str] | None = None
  try:
    vite_port = _find_free_port()
    vite_server = checkout_runner._start_vite_preview(port=vite_port)
    base_url = f"http://127.0.0.1:{vite_port}"
    _wait_for_url(f"{base_url}/products", timeout_seconds=20)

    opt_in_run = tmp_path / "delivery_wrong_result"
    opt_in_manifest = asyncio.run(
      checkout_runner._run_capture(
        base_url=base_url,
        run_dir=opt_in_run,
        profile="checkout-co-sem-089",
        capture_controlled_support_destination=False,
      )
    )

    default_run = tmp_path / "default"
    default_manifest = asyncio.run(
      checkout_runner._run_capture(
        base_url=base_url,
        run_dir=default_run,
        profile=None,
        capture_controlled_support_destination=False,
      )
    )
  finally:
    if vite_server is not None:
      checkout_runner._stop_process(vite_server)

  assert [state["focused_state_name"] for state in opt_in_manifest["states"]] == [
    "products",
    "cart",
    checkout_runner.DELIVERY_ESTIMATE_WRONG_RESULT_FOCUSED_STATE,
    "address",
    "payment",
    "review",
  ]
  assert opt_in_manifest["state_count"] == 6
  assert opt_in_manifest["transition_count"] == 5

  cart_state = _state_by_focused_name(opt_in_manifest, "cart")
  destination_state = _state_by_focused_name(
    opt_in_manifest,
    checkout_runner.DELIVERY_ESTIMATE_WRONG_RESULT_FOCUSED_STATE,
  )
  assert (
    destination_state["benchmark_state_id"]
    == checkout_runner.DELIVERY_ESTIMATE_WRONG_RESULT_BENCHMARK_STATE_ID
  )
  assert destination_state["parent_state_id"] == cart_state["state_id"]

  transitions = _read_json(opt_in_run / "transitions.json")
  delivery_edge = _single(
    edge
    for edge in transitions
    if edge["from"] == cart_state["state_id"]
    and edge["to"] == destination_state["state_id"]
  )
  trigger = delivery_edge["action"]["primary_trigger"]
  assert trigger["selector"] == checkout_runner.DELIVERY_ESTIMATE_TRIGGER_SELECTOR
  assert trigger["data_testid"] == "delivery-estimate-trigger"
  assert trigger["tag_name"] == "button"
  assert trigger["button_type"] == "button"
  assert trigger["text"] == "Delivery estimate"
  assert trigger["accessible_name"] == "Delivery estimate"

  destination_dir = opt_in_run / "states" / destination_state["state_id"]
  metadata = _read_json(destination_dir / "metadata.json")
  accessibility_context = _read_json(destination_dir / "accessibility_context.json")
  assert metadata["route"] == "/cart"
  assert metadata["parent_state"] == cart_state["state_id"]
  assert metadata["focused_acquisition"]["focused_state_name"] == (
    checkout_runner.DELIVERY_ESTIMATE_WRONG_RESULT_FOCUSED_STATE
  )
  assert any(
    heading.get("text") == "Shipping information"
    for heading in accessibility_context["headings"]
  )
  assert any(
    button.get("text") == "Close"
    for button in accessibility_context["buttons"]
  )

  summary = build_semantic_candidates(
    opt_in_run,
    candidate_types=["button-label-mismatch"],
  )
  records = _read_jsonl(summary.output_dir / "candidates.jsonl")
  delivery_candidate = _single(
    record
    for record in records
    if record["state_id"] == cart_state["state_id"]
    and record["evidence"]["supporting"]["button_action_context_v1"][
      "action_evidence"
    ]["data_testid"]
    == "delivery-estimate-trigger"
  )
  button = delivery_candidate["evidence"]["primary"]["button"]
  assert button["text"] == "Delivery estimate"
  assert button["accessible_name"] == "Delivery estimate"
  assert button["aria_label"] is None
  supporting = delivery_candidate["evidence"]["supporting"]

  destination_context = supporting["destination_state_context_v1"]
  assert destination_context["source_state_id"] == cart_state["state_id"]
  assert destination_context["match_basis"] == ["data_testid"]
  assert destination_context["match_count"] == 1
  captured_destination = destination_context["destinations"][0]
  assert captured_destination["target_state_id"] == destination_state["state_id"]
  assert captured_destination["target_route"] == "/cart"
  assert captured_destination["trigger"]["data_testid"] == "delivery-estimate-trigger"
  assert captured_destination["trigger"]["text"] == "Delivery estimate"
  assert captured_destination["trigger"]["accessible_name"] == "Delivery estimate"

  action_evidence = supporting["button_action_context_v1"]["action_evidence"]
  assert action_evidence["matched_outgoing_transition"]["from_state"] == (
    cart_state["state_id"]
  )
  assert action_evidence["matched_outgoing_transition"]["to_state"] == (
    destination_state["state_id"]
  )
  assert action_evidence["matched_outgoing_transition"]["trigger"]["data_testid"] == (
    "delivery-estimate-trigger"
  )
  assert any(
    heading == "Shipping information"
    for heading in action_evidence["result_state_context"]["headings"]
  )

  assert [
    state["focused_state_name"]
    for state in default_manifest["states"]
  ] == ["products", "cart", "address", "payment", "review"]
  assert default_manifest["state_count"] == 5
  assert default_manifest["transition_count"] == 4
  default_transitions = _read_json(default_run / "transitions.json")
  assert not any(
    edge.get("action", {}).get("primary_trigger", {}).get("data_testid")
    == "delivery-estimate-trigger"
    for edge in default_transitions
  )


def test_delivery_estimate_wrong_result_capture_profile_membership_is_narrow():
  from scripts.benchmarks.checkout import runner as checkout_runner

  assert checkout_runner._requires_delivery_estimate_result_capture(
    "checkout-co-sem-089"
  )
  for profile in (
    None,
    "checkout-clean-v1",
    "checkout-co-sem-028",
    "checkout-co-sem-029",
    "checkout-co-sem-031",
    "checkout-co-sem-032",
    "checkout-co-sem-035",
    "checkout-co-sem-088",
  ):
    assert not checkout_runner._requires_delivery_estimate_result_capture(profile)


def test_co_sem_103_profile_captures_continue_to_payment_wrong_result(tmp_path):
  pytest.importorskip("playwright.async_api")
  from scripts.benchmarks.checkout import runner as checkout_runner

  _require_vite_preview()

  vite_server: subprocess.Popen[str] | None = None
  try:
    vite_port = _find_free_port()
    vite_server = checkout_runner._start_vite_preview(port=vite_port)
    base_url = f"http://127.0.0.1:{vite_port}"
    _wait_for_url(f"{base_url}/products", timeout_seconds=20)

    opt_in_run = tmp_path / "address_wrong_result"
    opt_in_manifest = asyncio.run(
      checkout_runner._run_capture(
        base_url=base_url,
        run_dir=opt_in_run,
        profile="checkout-co-sem-103",
        capture_controlled_support_destination=False,
      )
    )

    default_run = tmp_path / "default"
    default_manifest = asyncio.run(
      checkout_runner._run_capture(
        base_url=base_url,
        run_dir=default_run,
        profile=None,
        capture_controlled_support_destination=False,
      )
    )
  finally:
    if vite_server is not None:
      checkout_runner._stop_process(vite_server)

  assert [state["focused_state_name"] for state in opt_in_manifest["states"]] == [
    "products",
    "cart",
    "address",
    checkout_runner.ADDRESS_CONTINUE_WRONG_RESULT_FOCUSED_STATE,
  ]
  assert opt_in_manifest["state_count"] == 4
  assert opt_in_manifest["transition_count"] == 3

  address_state = _state_by_focused_name(opt_in_manifest, "address")
  destination_state = _state_by_focused_name(
    opt_in_manifest,
    checkout_runner.ADDRESS_CONTINUE_WRONG_RESULT_FOCUSED_STATE,
  )
  assert address_state["benchmark_state_id"] == "CO-S003"
  assert destination_state["benchmark_state_id"] == (
    checkout_runner.ADDRESS_CONTINUE_WRONG_RESULT_BENCHMARK_STATE_ID
  )
  assert destination_state["parent_state_id"] == address_state["state_id"]

  transitions = _read_json(opt_in_run / "transitions.json")
  result_edge = _single(
    edge
    for edge in transitions
    if edge["from"] == address_state["state_id"]
    and edge["to"] == destination_state["state_id"]
  )
  trigger = result_edge["action"]["primary_trigger"]
  assert trigger["selector"] == checkout_runner.ADDRESS_CONTINUE_TO_PAYMENT_SELECTOR
  assert trigger["data_testid"] == "continue-to-payment"
  assert trigger["tag_name"] == "button"
  assert trigger["button_type"] == "submit"
  assert trigger["text"] == "Continue to payment"
  assert trigger["accessible_name"] == "Continue to payment"

  destination_dir = opt_in_run / "states" / destination_state["state_id"]
  metadata = _read_json(destination_dir / "metadata.json")
  accessibility_context = _read_json(destination_dir / "accessibility_context.json")
  assert metadata["route"] == "/cart"
  assert metadata["title"] == "Cart | Brightlane Checkout"
  assert metadata["parent_state"] == address_state["state_id"]
  assert any(
    heading.get("text") == "Cart"
    for heading in accessibility_context["headings"]
  )

  summary = build_semantic_candidates(
    opt_in_run,
    candidate_types=["button-label-mismatch"],
  )
  records = _read_jsonl(summary.output_dir / "candidates.jsonl")
  source_candidate = _single(
    record
    for record in records
    if record["state_id"] == address_state["state_id"]
    and record["evidence"]["supporting"]["button_action_context_v1"][
      "action_evidence"
    ]["data_testid"]
    == "continue-to-payment"
  )
  button = source_candidate["evidence"]["primary"]["button"]
  assert button["text"] == "Continue to payment"
  assert button["accessible_name"] == "Continue to payment"
  assert button["aria_label"] is None
  assert button["type"] == "submit"
  assert button["disabled"] is False

  supporting = source_candidate["evidence"]["supporting"]
  destination_context = supporting["destination_state_context_v1"]
  assert destination_context["source_state_id"] == address_state["state_id"]
  assert destination_context["match_basis"] == ["data_testid"]
  assert destination_context["match_count"] == 1
  captured_destination = destination_context["destinations"][0]
  assert captured_destination["target_state_id"] == destination_state["state_id"]
  assert captured_destination["target_route"] == "/cart"
  assert captured_destination["target_title"] == "Cart | Brightlane Checkout"
  assert captured_destination["target_primary_headings"][0]["text"] == "Cart"
  assert captured_destination["trigger"]["data_testid"] == "continue-to-payment"

  action_evidence = supporting["button_action_context_v1"]["action_evidence"]
  assert action_evidence["matched_outgoing_transition"]["from_state"] == (
    address_state["state_id"]
  )
  assert action_evidence["matched_outgoing_transition"]["to_state"] == (
    destination_state["state_id"]
  )
  assert action_evidence["result_state_context"]["route"] == "/cart"
  assert action_evidence["result_state_context"]["title"] == (
    "Cart | Brightlane Checkout"
  )
  assert "Cart" in action_evidence["result_state_context"]["headings"]

  assert [
    state["focused_state_name"]
    for state in default_manifest["states"]
  ] == ["products", "cart", "address", "payment", "review"]
  default_summary = build_semantic_candidates(
    default_run,
    candidate_types=["button-label-mismatch"],
  )
  default_records = _read_jsonl(default_summary.output_dir / "candidates.jsonl")
  default_address = _state_by_focused_name(default_manifest, "address")
  default_candidate = _single(
    record
    for record in default_records
    if record["state_id"] == default_address["state_id"]
    and record["evidence"]["supporting"]["button_action_context_v1"][
      "action_evidence"
    ]["data_testid"]
    == "continue-to-payment"
  )
  default_destinations = default_candidate["evidence"]["supporting"][
    "destination_state_context_v1"
  ]["destinations"]
  assert [item["target_route"] for item in default_destinations] == [
    "/checkout/payment"
  ]


def test_address_continue_wrong_result_capture_profile_membership_is_narrow():
  from scripts.benchmarks.checkout import runner as checkout_runner

  assert checkout_runner._requires_address_continue_wrong_result_capture(
    "checkout-co-sem-103"
  )
  for profile in (
    None,
    "checkout-clean-v1",
    "checkout-co-sem-089",
    "checkout-co-sem-100",
    "checkout-co-sem-104",
  ):
    assert not checkout_runner._requires_address_continue_wrong_result_capture(profile)


def test_empty_cart_capture_profile_membership_is_narrow():
  from scripts.benchmarks.checkout import runner as checkout_runner

  assert checkout_runner._requires_empty_cart_capture("checkout-co-sem-092")
  for profile in (
    None,
    "checkout-clean-v1",
    "checkout-co-sem-047",
    "checkout-co-sem-091",
    "checkout-co-sem-093",
  ):
    assert not checkout_runner._requires_empty_cart_capture(profile)


def test_gift_receipt_enabled_capture_profile_membership_is_narrow():
  from scripts.benchmarks.checkout import runner as checkout_runner

  assert checkout_runner._requires_gift_receipt_enabled_capture(
    "checkout-co-sem-070"
  )
  for profile in (
    None,
    "checkout-clean-v1",
    "checkout-co-sem-066",
    "checkout-co-sem-067",
    "checkout-co-sem-068",
    "checkout-co-sem-069",
    "checkout-co-sem-071",
    "checkout-co-sem-072",
    "checkout-co-sem-090",
  ):
    assert not checkout_runner._requires_gift_receipt_enabled_capture(profile)


def test_save_cart_active_capture_profile_membership_is_narrow():
  from scripts.benchmarks.checkout import runner as checkout_runner

  assert checkout_runner._requires_save_cart_active_capture(
    "checkout-co-sem-072"
  )
  for profile in (
    None,
    "checkout-clean-v1",
    "checkout-co-sem-066",
    "checkout-co-sem-067",
    "checkout-co-sem-068",
    "checkout-co-sem-069",
    "checkout-co-sem-070",
    "checkout-co-sem-071",
    "checkout-co-sem-073",
    "checkout-co-sem-090",
  ):
    assert not checkout_runner._requires_save_cart_active_capture(profile)


def _require_vite_preview() -> None:
  vite_bin = CHECKOUT_DIR / "node_modules" / "vite" / "bin" / "vite.js"
  if not vite_bin.exists():
    pytest.skip(f"Vite executable is unavailable: {vite_bin}")
  dist_index = CHECKOUT_DIR / "dist" / "index.html"
  if not dist_index.exists():
    pytest.skip(f"Checkout preview build is unavailable: {dist_index}")


def _find_free_port() -> int:
  with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as sock:
    sock.bind(("127.0.0.1", 0))
    return int(sock.getsockname()[1])


def _port_available(host: str, port: int) -> bool:
  with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as sock:
    try:
      sock.bind((host, port))
    except OSError:
      return False
    return True


def _wait_for_url(url: str, *, timeout_seconds: int) -> None:
  deadline = time.perf_counter() + timeout_seconds
  last_error: Exception | None = None
  while time.perf_counter() < deadline:
    try:
      with urlopen(url, timeout=1) as response:
        if response.status == 200:
          return
    except Exception as error:
      last_error = error
      time.sleep(0.25)
  raise RuntimeError(f"Timed out waiting for {url}: {last_error}")


def _read_json(path: Path):
  return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, object]]:
  return [
    json.loads(line)
    for line in path.read_text(encoding="utf-8").splitlines()
    if line.strip()
  ]


def _state_by_focused_name(manifest: dict[str, object], focused_name: str):
  return _single(
    state
    for state in manifest["states"]
    if state["focused_state_name"] == focused_name
  )


def _single(items):
  matches = list(items)
  assert len(matches) == 1
  return matches[0]
