from __future__ import annotations

import json
import os
import re
import shutil
from collections import Counter
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterable
from urllib.parse import urljoin

if TYPE_CHECKING:
  from playwright.async_api import Page
else:
  Page = Any

from ...graph.graph import StateGraph
from ...platform.browser import BrowserController
from ...state.hashing import rendered_dom_identity_hash_for_page, state_dedup_key
from ..actions import ActionCandidate, get_action_candidates
from ..crawl_config import CrawlConfig
from ..crawl_session import CrawlSession
from ..priority import _action_meta, _candidate_scan_limit
from .artifacts import (
  ActionLedgerRecord,
  ResumeArtifactWriter,
  _legacy_policy_fingerprint_payload,
  build_action_descriptor,
  build_action_descriptor_fingerprint,
  config_fingerprint_payload,
  policy_fingerprint_payload,
  read_action_ledger_jsonl,
)
from ..actions.execution import ActionTimeout, perform_action


class ResumeExecutionError(RuntimeError):
  pass


@dataclass(frozen=True)
class ResumeOptions:
  run_dir: Path
  max_new_states: int
  max_depth: int | None = None
  back_timeout_ms: int | None = None
  wait_timeout_ms: int | None = None
  headless: bool = True


@dataclass
class ResumeSummary:
  run_dir: str
  status: str
  started_at: str
  ended_at: str = ""
  states_before: int = 0
  states_after: int = 0
  transitions_before: int = 0
  transitions_after: int = 0
  actions_attempted: int = 0
  actions_stale: int = 0
  actions_failed: int = 0
  actions_no_change: int = 0
  actions_existing_state: int = 0
  actions_new_state: int = 0
  pending_before: int = 0
  pending_after: int = 0
  initial_pending_attempted: int = 0
  newly_discovered_pending_after: int = 0
  overall_frontier_has_pending: bool = False
  failed_terminal_actions: int = 0
  stale_terminal_actions: int = 0
  states_with_failed_actions: list[str] = field(default_factory=list)
  overall_frontier_has_failed_actions: bool = False
  failed_action_reasons: dict[str, int] = field(default_factory=dict)
  action_timeout_count: int = 0
  overall_frontier_cleanly_exhausted: bool = False
  completion_diagnostic: str = ""
  completion_reason: str = ""
  errors: list[str] = field(default_factory=list)

  def to_dict(self) -> dict[str, object]:
    return asdict(self)


STATE_ID_RE = re.compile(r"^state_(\d{4,})$")
ALLOWED_CONFIG_INCREASES = {"max_states", "max_depth", "back_timeout_ms", "wait_timeout_ms"}


def utc_iso_now() -> str:
  return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _load_json(path: Path) -> object:
  try:
    return json.loads(path.read_text(encoding="utf-8"))
  except FileNotFoundError as error:
    raise ResumeExecutionError(f"Missing required file: {path}") from error
  except json.JSONDecodeError as error:
    raise ResumeExecutionError(f"Invalid JSON file: {path}: {error}") from error


def _write_json_atomic(path: Path, payload: object) -> None:
  tmp = path.with_name(f"{path.name}.tmp")
  tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
  json.loads(tmp.read_text(encoding="utf-8"))
  os.replace(tmp, path)


def _write_jsonl_atomic(path: Path, rows: Iterable[dict[str, object]]) -> None:
  lines = [json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows]
  tmp = path.with_name(f"{path.name}.tmp")
  tmp.write_text(("\n".join(lines) + "\n") if lines else "", encoding="utf-8")
  for line in tmp.read_text(encoding="utf-8").splitlines():
    if line.strip():
      json.loads(line)
  os.replace(tmp, path)


def _backup_file(path: Path, *, timestamp: str) -> Path:
  backup_dir = path.parent / "crawl_resume" / "backups"
  backup_dir.mkdir(parents=True, exist_ok=True)
  backup_path = backup_dir / f"{path.name}.{timestamp}.bak"
  shutil.copy2(path, backup_path)
  return backup_path


def _append_event(run_dir: Path, payload: dict[str, object]) -> None:
  events_path = run_dir / "crawl_resume" / "events.jsonl"
  events_path.parent.mkdir(parents=True, exist_ok=True)
  with events_path.open("a", encoding="utf-8") as handle:
    handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")


@contextmanager
def _resume_lock(run_dir: Path):
  lock_path = run_dir / "crawl_resume" / "resume.lock"
  if lock_path.exists():
    raise ResumeExecutionError(f"Resume lock already exists: {lock_path}")
  lock_path.write_text(
    json.dumps({"created_at": utc_iso_now(), "pid": os.getpid()}, ensure_ascii=False, indent=2),
    encoding="utf-8",
  )
  try:
    yield
  finally:
    try:
      lock_path.unlink()
    except FileNotFoundError:
      pass


def _required_paths(run_dir: Path) -> dict[str, Path]:
  return {
    "graph": run_dir / "graph.json",
    "transitions": run_dir / "transitions.json",
    "states": run_dir / "states",
    "manifest": run_dir / "crawl_resume" / "manifest.json",
    "frontier": run_dir / "crawl_resume" / "frontier.json",
    "ledger": run_dir / "crawl_resume" / "action_ledger.jsonl",
  }


def _validate_required_paths(run_dir: Path) -> None:
  if not run_dir.exists() or not run_dir.is_dir():
    raise ResumeExecutionError(f"Run directory does not exist: {run_dir}")
  for label, path in _required_paths(run_dir).items():
    if label == "states":
      if not path.exists() or not path.is_dir():
        raise ResumeExecutionError(f"Missing required states directory: {path}")
    elif not path.exists() or not path.is_file():
      raise ResumeExecutionError(f"Missing required file: {path}")


def _crawl_config_from_manifest(manifest: dict[str, object], options: ResumeOptions, state_count: int) -> CrawlConfig:
  raw_config = manifest.get("config")
  if not isinstance(raw_config, dict):
    raise ResumeExecutionError("Resume manifest is missing config payload")

  original_max_states = int(raw_config.get("max_states") or 0)
  original_max_depth = int(raw_config.get("max_depth") or 0)
  raw_policy = manifest.get("policy")
  policy = raw_policy if isinstance(raw_policy, dict) else {}
  prioritize_action_candidates = policy.get(
    "prioritize_action_candidates",
    policy.get("prioritize_candidates", False),
  )
  cfg = CrawlConfig(
    max_states=max(original_max_states, state_count + options.max_new_states),
    max_depth=int(options.max_depth if options.max_depth is not None else original_max_depth),
    max_actions_per_state=int(raw_config.get("max_actions_per_state") or 0),
    traversal_strategy=str(raw_config.get("traversal_strategy") or "bfs"),  # type: ignore[arg-type]
    scope_policy=str(policy.get("scope_policy") or "same_origin"),  # type: ignore[arg-type]
    prioritize_action_candidates=bool(prioritize_action_candidates),
    enable_tile_screenshots=bool(raw_config.get("enable_tile_screenshots")),
    back_timeout_ms=int(options.back_timeout_ms if options.back_timeout_ms is not None else raw_config.get("back_timeout_ms") or 0),
    wait_timeout_ms=int(options.wait_timeout_ms if options.wait_timeout_ms is not None else raw_config.get("wait_timeout_ms") or 0),
  )
  return cfg


def _validate_config_and_policy(manifest: dict[str, object], cfg: CrawlConfig) -> None:
  raw_config = manifest.get("config")
  if not isinstance(raw_config, dict):
    raise ResumeExecutionError("Resume manifest config payload is not an object")
  current_payload = config_fingerprint_payload(cfg)["payload"]
  if not isinstance(current_payload, dict):
    raise ResumeExecutionError("Could not build effective config fingerprint")

  for key, original_value in raw_config.items():
    current_value = current_payload.get(key)
    if key in ALLOWED_CONFIG_INCREASES:
      if int(current_value or 0) < int(original_value or 0):
        raise ResumeExecutionError(f"Resume config decreases `{key}` from {original_value} to {current_value}")
      continue
    if current_value != original_value:
      raise ResumeExecutionError(f"Unsupported resume config change for `{key}`: {original_value!r} -> {current_value!r}")

  expected_policy = str(manifest.get("policy_fingerprint") or "")
  actual_policy = str(policy_fingerprint_payload(cfg)["fingerprint"])
  legacy_policy = str(_legacy_policy_fingerprint_payload(cfg)["fingerprint"])
  if not expected_policy or expected_policy not in {actual_policy, legacy_policy}:
    raise ResumeExecutionError("Resume policy fingerprint mismatch; refusing to mutate run")


def _state_id_number(state_id: str) -> int:
  match = STATE_ID_RE.match(state_id)
  if not match:
    return -1
  return int(match.group(1))


def _next_state_number(state_ids: Iterable[str]) -> int:
  values = [_state_id_number(state_id) for state_id in state_ids]
  return max(values, default=-1) + 1


def _load_graph(run_dir: Path) -> StateGraph:
  graph_payload = _load_json(run_dir / "graph.json")
  transitions_payload = _load_json(run_dir / "transitions.json")
  if not isinstance(graph_payload, dict):
    raise ResumeExecutionError("graph.json root is not an object")
  if not isinstance(transitions_payload, list):
    raise ResumeExecutionError("transitions.json root is not an array")
  nodes_payload = graph_payload.get("nodes")
  if not isinstance(nodes_payload, list):
    raise ResumeExecutionError("graph.json is missing nodes array")
  nodes: dict[str, dict[str, object]] = {}
  for raw_node in nodes_payload:
    if not isinstance(raw_node, dict):
      raise ResumeExecutionError("graph.json contains a non-object node")
    state_id = str(raw_node.get("state_id") or "")
    if not state_id:
      raise ResumeExecutionError("graph.json contains a node without state_id")
    nodes[state_id] = dict(raw_node)
  graph_edges = graph_payload.get("edges")
  if isinstance(graph_edges, list) and graph_edges != transitions_payload:
    raise ResumeExecutionError("graph.json edges and transitions.json do not match")
  metrics = graph_payload.get("metrics")
  return StateGraph(
    nodes=nodes,
    edges=list(transitions_payload),
    metrics=metrics if isinstance(metrics, dict) else {},
  )


def _validate_graph_and_state_folders(run_dir: Path, graph: StateGraph) -> None:
  states_dir = run_dir / "states"
  graph_state_ids = set(graph.nodes)
  folder_state_ids = {
    path.name
    for path in states_dir.iterdir()
    if path.is_dir() and STATE_ID_RE.match(path.name)
  }
  missing = sorted(graph_state_ids - folder_state_ids)
  orphaned = sorted(folder_state_ids - graph_state_ids)
  if missing:
    raise ResumeExecutionError(f"Graph references missing state folders: {', '.join(missing)}")
  if orphaned:
    raise ResumeExecutionError(f"Orphan state folders detected; refusing resume: {', '.join(orphaned)}")
  for state_id in sorted(graph_state_ids):
    accessibility_context_path = states_dir / state_id / "accessibility_context.json"
    legacy_accessibility_context_path = states_dir / state_id / "neutral_evidence.json"
    metadata_path = states_dir / state_id / "metadata.json"
    if (
      not accessibility_context_path.exists()
      and not legacy_accessibility_context_path.exists()
      and not (states_dir / state_id / "semantic_elements.json").exists()
    ):
      raise ResumeExecutionError(f"State is missing accessibility_context.json: {state_id}")
    if not metadata_path.exists():
      raise ResumeExecutionError(f"State is missing metadata.json: {state_id}")
  for index, edge in enumerate(graph.edges):
    if not isinstance(edge, dict):
      raise ResumeExecutionError(f"Transition {index} is not an object")
    src = str(edge.get("from") or "")
    dst = str(edge.get("to") or "")
    if src not in graph.nodes or dst not in graph.nodes:
      raise ResumeExecutionError(f"Transition {index} references an unknown endpoint: {src} -> {dst}")


def _validate_ledger(records: list[ActionLedgerRecord], graph: StateGraph) -> None:
  for record in records:
    if record.state_id not in graph.nodes:
      raise ResumeExecutionError(f"Ledger action references unknown state: {record.action_id}")
    if record.status == "attempted":
      raise ResumeExecutionError(f"Suspicious in-progress action detected: {record.action_id}")


def _pending_records(records: list[ActionLedgerRecord]) -> list[ActionLedgerRecord]:
  return sorted(
    (record for record in records if record.status == "pending"),
    key=lambda record: (record.state_id, record.action_id),
  )


def _populate_failure_diagnostics(summary: ResumeSummary, records: list[ActionLedgerRecord]) -> None:
  failed_records = [record for record in records if record.status == "failed"]
  stale_records = [record for record in records if record.status == "stale"]
  failed_reasons = Counter(
    record.failure_reason or "unspecified"
    for record in failed_records + stale_records
  )
  summary.failed_terminal_actions = len(failed_records)
  summary.stale_terminal_actions = len(stale_records)
  summary.states_with_failed_actions = sorted({record.state_id for record in failed_records})
  summary.overall_frontier_has_failed_actions = bool(failed_records)
  summary.failed_action_reasons = dict(sorted(failed_reasons.items()))
  summary.action_timeout_count = failed_reasons.get("action_timeout", 0)
  summary.overall_frontier_cleanly_exhausted = (
    summary.pending_after == 0
    and summary.failed_terminal_actions == 0
    and summary.stale_terminal_actions == 0
  )
  if summary.overall_frontier_has_pending:
    summary.completion_diagnostic = "frontier_has_pending"
  elif summary.failed_terminal_actions or summary.stale_terminal_actions:
    summary.completion_diagnostic = "frontier_exhausted_with_failures"
  else:
    summary.completion_diagnostic = "frontier_exhausted_clean"


def _known_state_map(graph: StateGraph) -> dict[str, str]:
  mapping: dict[str, str] = {}
  for state_id, node in graph.nodes.items():
    stable_key = str(node.get("stable_state_key") or "")
    if stable_key:
      mapping[stable_key] = state_id
  return mapping


def _attempted_actions_by_state(graph: StateGraph) -> dict[str, set[tuple[str, ...]]]:
  out: dict[str, set[tuple[str, ...]]] = {}
  for state_id, node in graph.nodes.items():
    raw_keys = node.get("attempted_action_keys")
    parsed: set[tuple[str, ...]] = set()
    if isinstance(raw_keys, list):
      for raw_key in raw_keys:
        if isinstance(raw_key, list):
          parsed.add(tuple(str(part) for part in raw_key))
    out[state_id] = parsed
  return out


def _hydrate_session(
  *,
  page: Page,
  run_dir: Path,
  start_url: str,
  cfg: CrawlConfig,
  graph: StateGraph,
  writer: ResumeArtifactWriter,
) -> CrawlSession:
  session = CrawlSession(page=page, start_url=start_url, run_dir=run_dir, cfg=cfg)
  session.graph = graph
  session.restorer.graph = graph
  session.resume_artifacts = writer
  session.state_registry.known_key_to_state = _known_state_map(graph)
  session.state_registry.attempted_actions_by_state_id = _attempted_actions_by_state(graph)
  session.state_registry.next_state_num = _next_state_number(graph.nodes)
  root_state_id = str(next(iter(graph.nodes), ""))
  session.root_state_id = root_state_id or None
  session.active_root_state_id = root_state_id or None
  return session


def _edge_matches(edge: dict[str, object], src: str, dst: str, action_meta: dict[str, object]) -> bool:
  return edge.get("from") == src and edge.get("to") == dst and edge.get("action") == action_meta


def _record_transition_if_new(session: CrawlSession, src: str, dst: str, action_meta: dict[str, object], *, discovered_new_state: bool) -> str:
  for index, edge in enumerate(session.graph.edges):
    if isinstance(edge, dict) and _edge_matches(edge, src, dst, action_meta):
      return f"transition_{index:04d}"
  transition_id = f"transition_{len(session.graph.edges):04d}"
  session.graph.add_edge(src, dst, action=action_meta)
  if discovered_new_state:
    session.graph.set_state_parent(dst, src, action_meta)
    session.state_recorder.set_state_metadata(
      dst,
      seed_root_state_id=session.state_recorder.seed_root_for_state(src),
    )
  return transition_id


def _record_terminal_if_state_done(session: CrawlSession, state_id: str) -> None:
  records = [record for record in session.resume_artifacts.records() if record.state_id == state_id]
  if not records:
    return
  if any(record.status == "pending" for record in records):
    return
  node = session.graph.nodes.get(state_id)
  if not isinstance(node, dict):
    return
  if str(node.get("expansion_stop_reason") or "") in {"", "action_budget_exhausted", "max_states"}:
    node["expansion_stop_reason"] = "no_candidates"


def _candidate_matches_record(candidate: ActionCandidate, record: ActionLedgerRecord) -> bool:
  descriptor = build_action_descriptor(candidate)
  descriptor_fingerprint = build_action_descriptor_fingerprint(
    route=record.route,
    url=record.url,
    action_descriptor=descriptor,
  )
  if descriptor_fingerprint and descriptor_fingerprint == record.action_descriptor_fingerprint:
    return True
  return descriptor == record.action_descriptor


def _select_pending_candidate(candidates: list[ActionCandidate], record: ActionLedgerRecord) -> tuple[int, ActionCandidate] | None:
  for index, candidate in enumerate(candidates):
    if _candidate_matches_record(candidate, record):
      return index, candidate
  return None


async def _discover_new_state_frontier(session: CrawlSession, state_id: str, depth: int) -> None:
  if depth >= session.cfg.max_depth:
    session.state_recorder.record_state_expansion_result(state_id, depth=depth, stop_reason="depth_limit")
    return
  candidates = await get_action_candidates(session.page, limit=_candidate_scan_limit(session.cfg))
  context = session._resume_state_context(state_id)
  session.resume_artifacts.record_discovered_actions(
    state_id=state_id,
    state_hash=context["state_hash"],
    route=context["route"],
    url=context["url"],
    candidates=candidates,
  )
  if not candidates:
    session.state_recorder.record_state_expansion_result(state_id, depth=depth, stop_reason="no_candidates")


async def _attempt_pending_action(
  session: CrawlSession,
  record: ActionLedgerRecord,
  *,
  summary: ResumeSummary,
) -> bool:
  state_id = record.state_id
  state_meta = session.graph.nodes.get(state_id, {})
  state_url = str(state_meta.get("url") or session.start_url)
  current_depth = int(state_meta.get("depth") or 0)
  if current_depth >= session.cfg.max_depth:
    return False
  if len(session.graph.nodes) >= session.cfg.max_states:
    return False

  session.active_root_state_id = session.state_recorder.seed_root_for_state(state_id)
  if not await session.restorer.restore_state(state_id, state_url):
    session.resume_artifacts.mark_action_id_status(
      record.action_id,
      status="failed",
      failure_reason="restore_failed_before_action",
    )
    summary.actions_failed += 1
    _record_terminal_if_state_done(session, state_id)
    return False

  candidates = await get_action_candidates(session.page, limit=_candidate_scan_limit(session.cfg))
  selected = _select_pending_candidate(candidates, record)
  if selected is None:
    session.resume_artifacts.mark_action_id_status(
      record.action_id,
      status="stale",
      failure_reason="candidate_not_found_after_restore",
    )
    summary.actions_stale += 1
    _record_terminal_if_state_done(session, state_id)
    return False

  selected_idx, candidate = selected
  if candidate.action_type == "click" and candidate.href:
    target_url = urljoin(session.page.url, candidate.href)
    if not session.in_scope(target_url):
      session.resume_artifacts.mark_action_id_status(
        record.action_id,
        status="skipped_policy",
        skip_reason="out_of_scope_pre",
      )
      _record_terminal_if_state_done(session, state_id)
      return False

  action_meta = _action_meta(candidate, selected_idx)
  context = session._resume_state_context(state_id)
  session.resume_artifacts.mark_action_attempted(
    state_id=state_id,
    state_hash=context["state_hash"],
    route=context["route"],
    url=context["url"],
    candidate=candidate,
  )
  summary.actions_attempted += 1

  before_dom_identity_hash = await rendered_dom_identity_hash_for_page(session.page)
  before_url = session.page.url
  try:
    ok = await perform_action(candidate, wait_timeout_ms=session.cfg.wait_timeout_ms)
  except ActionTimeout:
    ok = False
    failure_reason = "action_timeout"
  else:
    failure_reason = "action_failed"
  if not ok:
    session.resume_artifacts.mark_action_id_status(
      record.action_id,
      status="failed",
      failure_reason=failure_reason,
    )
    summary.actions_failed += 1
    _record_terminal_if_state_done(session, state_id)
    return False

  after_dom_identity_hash = await rendered_dom_identity_hash_for_page(session.page)
  after_url = session.page.url
  if not session.in_scope(after_url):
    session.resume_artifacts.mark_action_id_status(
      record.action_id,
      status="skipped_policy",
      skip_reason="out_of_scope_post",
    )
    _record_terminal_if_state_done(session, state_id)
    return False

  before_key = state_dedup_key(dom_identity_hash=before_dom_identity_hash, url=before_url)
  after_key = state_dedup_key(dom_identity_hash=after_dom_identity_hash, url=after_url)
  if before_key == after_key:
    session.resume_artifacts.mark_action_id_status(record.action_id, status="no_change")
    summary.actions_no_change += 1
    _record_terminal_if_state_done(session, state_id)
    return False

  discovered_new_state = False
  existing_state_id = session.state_registry.state_for_key(after_key)
  if existing_state_id is not None:
    next_state_id = existing_state_id
    if next_state_id == state_id:
      session.resume_artifacts.mark_action_id_status(
        record.action_id,
        status="no_change",
        target_state_id=next_state_id,
      )
      summary.actions_no_change += 1
      _record_terminal_if_state_done(session, state_id)
      return False
    summary.actions_existing_state += 1
  else:
    if len(session.graph.nodes) >= session.cfg.max_states:
      return False
    next_state_id = await session.state_recorder.save_new_state_from_action(
      current_state_id=state_id,
      current_depth=current_depth,
      action_meta=action_meta,
      active_root_state_id=session.active_root_state_id,
    )
    session.state_recorder.set_state_metadata(next_state_id, depth=current_depth + 1)
    discovered_new_state = True
    summary.actions_new_state += 1
    accessibility_context_path = session.run_dir / "states" / next_state_id / "accessibility_context.json"
    if not accessibility_context_path.exists():
      raise ResumeExecutionError(f"New resumed state is missing accessibility_context.json: {next_state_id}")

  transition_id = _record_transition_if_new(
    session,
    state_id,
    next_state_id,
    action_meta,
    discovered_new_state=discovered_new_state,
  )
  session.resume_artifacts.mark_action_id_status(
    record.action_id,
    status="new_state" if discovered_new_state else "existing_state",
    target_state_id=next_state_id,
    transition_id=transition_id,
  )
  _record_terminal_if_state_done(session, state_id)

  if discovered_new_state:
    await _discover_new_state_frontier(session, next_state_id, current_depth + 1)
  return discovered_new_state


def _persist_resume_outputs(run_dir: Path, session: CrawlSession, writer: ResumeArtifactWriter) -> None:
  timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
  graph_path = run_dir / "graph.json"
  transitions_path = run_dir / "transitions.json"
  _backup_file(graph_path, timestamp=timestamp)
  _backup_file(transitions_path, timestamp=timestamp)

  graph_payload = session.graph.to_dict()
  frontier_payload = writer.build_frontier(session.graph).to_dict()
  manifest_payload = writer.build_manifest(session.graph).to_dict()
  resume_capability = manifest_payload.get("resume_capability")
  if isinstance(resume_capability, dict):
    resume_capability["resume_execution_implemented"] = True
    resume_capability["append_in_place_resume_implemented"] = True

  _write_json_atomic(graph_path, graph_payload)
  _write_json_atomic(transitions_path, session.graph.edges)
  _write_json_atomic(run_dir / "crawl_resume" / "manifest.json", manifest_payload)
  _write_json_atomic(run_dir / "crawl_resume" / "frontier.json", frontier_payload)
  _write_jsonl_atomic(
    run_dir / "crawl_resume" / "action_ledger.jsonl",
    (record.to_dict() for record in writer.records()),
  )
  _validate_graph_and_state_folders(run_dir, session.graph)


async def resume_with_page(page: Page, options: ResumeOptions) -> ResumeSummary:
  run_dir = options.run_dir
  _validate_required_paths(run_dir)
  manifest_raw = _load_json(run_dir / "crawl_resume" / "manifest.json")
  if not isinstance(manifest_raw, dict):
    raise ResumeExecutionError("crawl_resume/manifest.json root is not an object")
  graph = _load_graph(run_dir)
  _validate_graph_and_state_folders(run_dir, graph)
  records = read_action_ledger_jsonl(run_dir / "crawl_resume" / "action_ledger.jsonl")
  _validate_ledger(records, graph)
  cfg = _crawl_config_from_manifest(manifest_raw, options, len(graph.nodes))
  _validate_config_and_policy(manifest_raw, cfg)

  start_url = str(manifest_raw.get("start_url") or "")
  if not start_url:
    raise ResumeExecutionError("Resume manifest is missing start_url")
  writer = ResumeArtifactWriter(run_dir=run_dir, run_id=str(manifest_raw.get("run_id") or run_dir.name), start_url=start_url, cfg=cfg)
  writer.created_at = str(manifest_raw.get("created_at") or writer.created_at)
  writer.load_existing_records(records)

  summary = ResumeSummary(
    run_dir=str(run_dir),
    status="running",
    started_at=utc_iso_now(),
    states_before=len(graph.nodes),
    states_after=len(graph.nodes),
    transitions_before=len(graph.edges),
    transitions_after=len(graph.edges),
    pending_before=len(_pending_records(writer.records())),
  )

  session = _hydrate_session(
    page=page,
    run_dir=run_dir,
    start_url=start_url,
    cfg=cfg,
    graph=graph,
    writer=writer,
  )

  with _resume_lock(run_dir):
    _append_event(
      run_dir,
      {
        "event": "resume_started",
        "created_at": summary.started_at,
        "max_new_states": options.max_new_states,
        "states_before": summary.states_before,
        "transitions_before": summary.transitions_before,
        "pending_before": summary.pending_before,
      },
    )
    new_states_added = 0
    processed: set[str] = set()
    initial_pending_action_ids = {
      record.action_id
      for record in _pending_records(writer.records())
    }
    while new_states_added < options.max_new_states:
      if len(session.graph.nodes) >= cfg.max_states:
        summary.completion_reason = "max_states"
        break
      pending = [
        record
        for record in _pending_records(writer.records())
        if record.action_id in initial_pending_action_ids and record.action_id not in processed
      ]
      if not pending:
        summary.completion_reason = "frontier_exhausted" if not initial_pending_action_ids else "initial_resume_frontier_exhausted"
        break
      record = pending[0]
      processed.add(record.action_id)
      added_state = await _attempt_pending_action(session, record, summary=summary)
      if added_state:
        new_states_added += 1
    if not summary.completion_reason:
      summary.completion_reason = "max_new_states"

    summary.states_after = len(session.graph.nodes)
    summary.transitions_after = len(session.graph.edges)
    pending_after_records = _pending_records(writer.records())
    summary.pending_after = len(pending_after_records)
    summary.initial_pending_attempted = len(processed)
    summary.newly_discovered_pending_after = sum(
      1
      for record in pending_after_records
      if record.action_id not in initial_pending_action_ids
    )
    summary.overall_frontier_has_pending = summary.pending_after > 0
    _populate_failure_diagnostics(summary, writer.records())
    summary.ended_at = utc_iso_now()
    summary.status = "success"
    _persist_resume_outputs(run_dir, session, writer)
    _append_event(
      run_dir,
      {
        "event": "resume_completed",
        "created_at": summary.ended_at,
        **summary.to_dict(),
      },
    )
  return summary


async def resume_crawl_run(options: ResumeOptions) -> ResumeSummary:
  manifest_raw = _load_json(options.run_dir / "crawl_resume" / "manifest.json")
  if not isinstance(manifest_raw, dict):
    raise ResumeExecutionError("crawl_resume/manifest.json root is not an object")
  start_url = str(manifest_raw.get("start_url") or "")
  if not start_url:
    raise ResumeExecutionError("Resume manifest is missing start_url")
  controller = BrowserController(headless=options.headless)
  await controller.start()
  try:
    await controller.goto(start_url)
    if controller.page is None:
      raise ResumeExecutionError("Browser did not provide a page")
    return await resume_with_page(controller.page, options)
  finally:
    await controller.stop()


__all__ = [
  "ResumeExecutionError",
  "ResumeOptions",
  "ResumeSummary",
  "resume_crawl_run",
  "resume_with_page",
]
