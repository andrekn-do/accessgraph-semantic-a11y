from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Literal
from urllib.parse import urlparse

from ...graph.graph import StateGraph, state_node_dom_identity_hash
from ..actions import (
  BLOCKED_INPUT_TYPES,
  DEFAULT_CLICK_STRATEGIES,
  ActionCandidate,
)
from ..crawl_config import CrawlConfig

SCHEMA_VERSION = "1"

ActionStatus = Literal[
  "pending",
  "attempted",
  "skipped_policy",
  "new_state",
  "existing_state",
  "no_change",
  "failed",
  "stale",
]

TERMINAL_ACTION_STATUSES: set[str] = {
  "skipped_policy",
  "new_state",
  "existing_state",
  "no_change",
  "failed",
  "stale",
}

NON_TERMINAL_ACTION_STATUSES: set[str] = {"pending", "attempted"}

EXHAUSTED_STOP_REASONS = {"no_candidates"}
OUT_OF_BOUNDS_STOP_REASONS = {"depth_limit", "max_states"}
BLOCKED_STOP_REASONS = {"restore_failed"}


def utc_iso_now() -> str:
  return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _canonical_json(payload: object) -> str:
  return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sha256_payload(payload: object) -> str:
  return hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()


def _url_path(value: str) -> str:
  parsed = urlparse(value or "")
  path = parsed.path or "/"
  if parsed.query:
    return f"{path}?{parsed.query}"
  return path


def _json_safe(value: object) -> object:
  if isinstance(value, dict):
    return {str(key): _json_safe(child) for key, child in value.items()}
  if isinstance(value, (list, tuple, set)):
    return [_json_safe(child) for child in value]
  if isinstance(value, Path):
    return str(value)
  if isinstance(value, (str, int, float, bool)) or value is None:
    return value
  return str(value)


def _fingerprint_payload(payload: dict[str, object]) -> dict[str, object]:
  safe_payload = _json_safe(payload)
  if not isinstance(safe_payload, dict):
    raise ValueError("Fingerprint payload must normalize to a dictionary")
  return {
    "fingerprint": _sha256_payload(safe_payload),
    "payload": safe_payload,
  }


def config_fingerprint_payload(cfg: CrawlConfig) -> dict[str, object]:
  """Return a deterministic fingerprint for crawl bounds and mechanics."""
  return _fingerprint_payload(
    {
      "schema_version": SCHEMA_VERSION,
      "max_states": cfg.max_states,
      "max_depth": cfg.max_depth,
      "max_actions_per_state": cfg.max_actions_per_state,
      "traversal_strategy": cfg.traversal_strategy,
      "back_timeout_ms": cfg.back_timeout_ms,
      "wait_timeout_ms": cfg.wait_timeout_ms,
      "enable_tile_screenshots": cfg.enable_tile_screenshots,
    }
  )


def _policy_fingerprint_payload(cfg: CrawlConfig, *, priority_key: str) -> dict[str, object]:
  """Return a deterministic fingerprint for neutral crawl action policy."""
  return _fingerprint_payload(
    {
      "schema_version": SCHEMA_VERSION,
      "scope_policy": cfg.scope_policy,
      priority_key: cfg.prioritize_action_candidates,
      "state_identity": "rendered_dom_identity_hash_plus_canonical_url",
      "action_discovery_strategies": [
        {"name": strategy.name, "selector": strategy.selector}
        for strategy in DEFAULT_CLICK_STRATEGIES
      ],
      "blocked_input_types": sorted(BLOCKED_INPUT_TYPES),
      "supported_action_types": ["click", "select"],
      "destructive_action_policy": "skip_destructive_text_and_unsafe_form_submit",
      "semantic_judgment": "none",
    }
  )


def policy_fingerprint_payload(cfg: CrawlConfig) -> dict[str, object]:
  """Return a deterministic fingerprint for neutral crawl action policy."""
  return _policy_fingerprint_payload(cfg, priority_key="prioritize_action_candidates")


def _legacy_policy_fingerprint_payload(cfg: CrawlConfig) -> dict[str, object]:
  return _policy_fingerprint_payload(cfg, priority_key="prioritize_candidates")


def build_action_descriptor(candidate: ActionCandidate) -> dict[str, object]:
  """Capture neutral, composite action facts for future resume diagnostics."""
  descriptor: dict[str, object] = {
    "action_type": candidate.action_type,
    "strategy_name": candidate.strategy_name,
    "role": candidate.role,
    "inferred_role": candidate.inferred_role,
    "accessible_name": candidate.aria_label or candidate.label_text or candidate.text,
    "visible_text": candidate.text,
    "tag_name": candidate.tag_name,
    "href": candidate.href,
    "input_type": candidate.input_type,
    "button_type": candidate.button_type,
    "aria_label": candidate.aria_label,
    "label_text": candidate.label_text,
    "data_testid": candidate.data_testid,
    "stable_selector": candidate.selector,
    "dom_path": candidate.dom_path,
    "identity": candidate.identity,
    "nearby_heading": candidate.nearby_heading,
    "landmark_context": {
      "in_header": candidate.in_header,
      "in_nav": candidate.in_nav,
      "in_main": candidate.in_main,
      "in_footer": candidate.in_footer,
      "ancestor_roles": list(candidate.ancestor_roles),
      "ancestor_tags": list(candidate.ancestor_tags),
    },
  }
  return {key: value for key, value in descriptor.items() if value not in ("", None, [], {})}


def build_action_fingerprint(
  *,
  state_id: str,
  state_hash: str,
  route: str,
  url: str,
  action_descriptor: dict[str, object],
) -> str:
  return _sha256_payload(
    {
      "state_id": state_id,
      "state_hash": state_hash,
      "route": route,
      "url": url,
      "action_descriptor": _json_safe(action_descriptor),
    }
  )


def build_action_descriptor_fingerprint(
  *,
  route: str,
  url: str,
  action_descriptor: dict[str, object],
) -> str:
  """Build a state-independent fingerprint for cross-run diagnostics."""
  return _sha256_payload(
    {
      "route": route or "/",
      "url_path": _url_path(url),
      "action_descriptor": _json_safe(action_descriptor),
    }
  )


@dataclass
class ResumeManifest:
  schema_version: str
  run_id: str
  created_at: str
  start_url: str
  config_fingerprint: str
  policy_fingerprint: str
  config: dict[str, object]
  policy: dict[str, object]
  current_state_count: int = 0
  max_state_id: str | None = None
  ledger_summary: dict[str, object] = field(default_factory=dict)
  resume_capability: dict[str, object] = field(
    default_factory=lambda: {
      "action_ledger_persisted": True,
      "frontier_snapshot_persisted": True,
      "resume_execution_implemented": True,
      "append_in_place_resume_implemented": True,
    }
  )
  note: str = (
    "Resume artifacts support bounded append-in-place resume through the action ledger. "
    "Resume execution remains constrained by crawler policy and action stability."
  )

  def to_dict(self) -> dict[str, object]:
    return asdict(self)


@dataclass
class ActionLedgerRecord:
  schema_version: str
  run_id: str
  state_id: str
  state_hash: str
  route: str
  url: str
  action_id: str
  action_fingerprint: str
  action_descriptor_fingerprint: str
  action_descriptor: dict[str, object]
  discovered_at: str
  status: ActionStatus = "pending"
  last_attempted_at: str | None = None
  target_state_id: str | None = None
  transition_id: str | None = None
  skip_reason: str | None = None
  failure_reason: str | None = None
  retry_count: int = 0
  retry_limit: int = 1
  config_fingerprint: str = ""
  policy_fingerprint: str = ""

  def to_dict(self) -> dict[str, object]:
    payload = asdict(self)
    return {key: value for key, value in payload.items() if value is not None}

  @classmethod
  def from_dict(cls, payload: dict[str, object]) -> "ActionLedgerRecord":
    status = str(payload.get("status") or "pending")
    if status not in {
      "pending",
      "attempted",
      "skipped_policy",
      "new_state",
      "existing_state",
      "no_change",
      "failed",
      "stale",
    }:
      raise ValueError(f"Unsupported action ledger status: {status}")
    descriptor = payload.get("action_descriptor") or {}
    if not isinstance(descriptor, dict):
      raise ValueError("Action ledger record has non-object action_descriptor")
    return cls(
      schema_version=str(payload.get("schema_version") or SCHEMA_VERSION),
      run_id=str(payload.get("run_id") or ""),
      state_id=str(payload.get("state_id") or ""),
      state_hash=str(payload.get("state_hash") or ""),
      route=str(payload.get("route") or ""),
      url=str(payload.get("url") or ""),
      action_id=str(payload.get("action_id") or ""),
      action_fingerprint=str(payload.get("action_fingerprint") or ""),
      action_descriptor_fingerprint=str(payload.get("action_descriptor_fingerprint") or ""),
      action_descriptor=descriptor,
      discovered_at=str(payload.get("discovered_at") or ""),
      status=status,  # type: ignore[arg-type]
      last_attempted_at=str(payload["last_attempted_at"]) if payload.get("last_attempted_at") is not None else None,
      target_state_id=str(payload["target_state_id"]) if payload.get("target_state_id") is not None else None,
      transition_id=str(payload["transition_id"]) if payload.get("transition_id") is not None else None,
      skip_reason=str(payload["skip_reason"]) if payload.get("skip_reason") is not None else None,
      failure_reason=str(payload["failure_reason"]) if payload.get("failure_reason") is not None else None,
      retry_count=int(payload.get("retry_count") or 0),
      retry_limit=int(payload.get("retry_limit") or 1),
      config_fingerprint=str(payload.get("config_fingerprint") or ""),
      policy_fingerprint=str(payload.get("policy_fingerprint") or ""),
    )


@dataclass
class FrontierSnapshot:
  schema_version: str
  run_id: str
  generated_at: str
  open_states: list[str]
  exhausted_clean_states: list[str]
  exhausted_with_failures_states: list[str]
  exhausted_states: list[str]
  blocked_states: list[str]
  out_of_bounds_states: list[str]
  pending_action_refs: list[str]
  terminal_action_refs: list[str]
  failed_terminal_action_refs: list[str]
  stale_terminal_action_refs: list[str]
  state_details: list[dict[str, object]]
  status_counts: dict[str, int]
  state_status_counts: dict[str, int]
  skipped_policy_counts: dict[str, int]
  failed_counts: dict[str, int]
  failed_terminal_actions: int = 0
  stale_terminal_actions: int = 0
  states_with_failed_actions: list[str] = field(default_factory=list)
  states_with_unresolved_terminal_actions: list[str] = field(default_factory=list)
  overall_frontier_has_failed_actions: bool = False
  failed_action_reasons: dict[str, int] = field(default_factory=dict)
  action_timeout_count: int = 0
  note: str = (
    "Diagnostic frontier snapshot. Resume execution selects pending actions from the action ledger "
    "and regenerates this snapshot after attempts."
  )

  def to_dict(self) -> dict[str, object]:
    return asdict(self)


def summarize_ledger(records: Iterable[ActionLedgerRecord]) -> dict[str, object]:
  record_list = list(records)
  status_counts = Counter(record.status for record in record_list)
  skipped_policy_counts = Counter(
    record.skip_reason or "unspecified"
    for record in record_list
    if record.status == "skipped_policy"
  )
  failed_counts = Counter(
    record.failure_reason or "unspecified"
    for record in record_list
    if record.status in {"failed", "stale"}
  )
  return {
    "total_actions": len(record_list),
    "status_counts": dict(sorted(status_counts.items())),
    "pending_actions": sum(1 for record in record_list if record.status in NON_TERMINAL_ACTION_STATUSES),
    "terminal_actions": sum(1 for record in record_list if record.status in TERMINAL_ACTION_STATUSES),
    "failed_terminal_actions": sum(1 for record in record_list if record.status == "failed"),
    "stale_terminal_actions": sum(1 for record in record_list if record.status == "stale"),
    "skipped_policy_counts": dict(sorted(skipped_policy_counts.items())),
    "failed_counts": dict(sorted(failed_counts.items())),
    "action_timeout_count": failed_counts.get("action_timeout", 0),
  }


def write_json(path: Path, payload: dict[str, object]) -> None:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_jsonl(path: Path, rows: Iterable[dict[str, object]]) -> None:
  path.parent.mkdir(parents=True, exist_ok=True)
  lines = [json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows]
  path.write_text(("\n".join(lines) + "\n") if lines else "", encoding="utf-8")


def read_action_ledger_jsonl(path: Path) -> list[ActionLedgerRecord]:
  records: list[ActionLedgerRecord] = []
  for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
    if not line.strip():
      continue
    raw = json.loads(line)
    if not isinstance(raw, dict):
      raise ValueError(f"Action ledger row at {path}:{line_number} is not an object")
    records.append(ActionLedgerRecord.from_dict(raw))
  return records


class ResumeArtifactWriter:
  def __init__(
    self,
    *,
    run_dir: Path,
    run_id: str,
    start_url: str,
    cfg: CrawlConfig,
  ) -> None:
    self.run_dir = run_dir
    self.out_dir = run_dir / "crawl_resume"
    self.run_id = run_id
    self.start_url = start_url
    self.created_at = utc_iso_now()
    self.config_fingerprint_info = config_fingerprint_payload(cfg)
    self.policy_fingerprint_info = policy_fingerprint_payload(cfg)
    self.config_fingerprint = str(self.config_fingerprint_info["fingerprint"])
    self.policy_fingerprint = str(self.policy_fingerprint_info["fingerprint"])
    self._records_by_ref: dict[str, ActionLedgerRecord] = {}
    self._action_ids_by_ref: dict[str, str] = {}
    self._next_action_index_by_state: dict[str, int] = defaultdict(int)

  def load_existing_records(self, records: Iterable[ActionLedgerRecord]) -> None:
    self._records_by_ref.clear()
    self._action_ids_by_ref.clear()
    self._next_action_index_by_state.clear()
    for record in records:
      if not record.state_id or not record.action_fingerprint or not record.action_id:
        raise ValueError("Action ledger record is missing state_id, action_id, or action_fingerprint")
      action_ref = f"{record.state_id}:{record.action_fingerprint[:16]}"
      self._records_by_ref[action_ref] = record
      self._action_ids_by_ref[action_ref] = record.action_id
      action_suffix = record.action_id.rsplit("action_", 1)[-1]
      try:
        next_index = int(action_suffix) + 1
      except ValueError:
        next_index = self._next_action_index_by_state[record.state_id]
      self._next_action_index_by_state[record.state_id] = max(
        self._next_action_index_by_state[record.state_id],
        next_index,
      )

  def record_by_action_id(self, action_id: str) -> ActionLedgerRecord | None:
    for record in self._records_by_ref.values():
      if record.action_id == action_id:
        return record
    return None

  def mark_action_id_status(
    self,
    action_id: str,
    *,
    status: ActionStatus,
    target_state_id: str | None = None,
    transition_id: str | None = None,
    skip_reason: str | None = None,
    failure_reason: str | None = None,
  ) -> ActionLedgerRecord:
    record = self.record_by_action_id(action_id)
    if record is None:
      raise KeyError(f"No action ledger record found for {action_id}")
    record.status = status
    record.target_state_id = target_state_id
    record.transition_id = transition_id
    record.skip_reason = skip_reason
    record.failure_reason = failure_reason
    if record.last_attempted_at is None and status != "pending":
      record.last_attempted_at = utc_iso_now()
    return record

  def state_context(self, graph: StateGraph, state_id: str) -> dict[str, str]:
    node = graph.nodes.get(state_id, {})
    url = str(node.get("url") or "")
    route = str(node.get("route") or "") or "/"
    state_hash = state_node_dom_identity_hash(node)
    return {
      "state_hash": state_hash,
      "route": route,
      "url": url,
    }

  def _record_ref(
    self,
    *,
    state_id: str,
    state_hash: str,
    route: str,
    url: str,
    candidate: ActionCandidate,
  ) -> str:
    descriptor = build_action_descriptor(candidate)
    fingerprint = build_action_fingerprint(
      state_id=state_id,
      state_hash=state_hash,
      route=route,
      url=url,
      action_descriptor=descriptor,
    )
    return f"{state_id}:{fingerprint[:16]}"

  def _new_action_id(self, state_id: str) -> str:
    next_index = self._next_action_index_by_state[state_id]
    self._next_action_index_by_state[state_id] = next_index + 1
    return f"{state_id}:action_{next_index:04d}"

  def record_discovered_action(
    self,
    *,
    state_id: str,
    state_hash: str,
    route: str,
    url: str,
    candidate: ActionCandidate,
  ) -> ActionLedgerRecord:
    descriptor = build_action_descriptor(candidate)
    fingerprint = build_action_fingerprint(
      state_id=state_id,
      state_hash=state_hash,
      route=route,
      url=url,
      action_descriptor=descriptor,
    )
    descriptor_fingerprint = build_action_descriptor_fingerprint(
      route=route,
      url=url,
      action_descriptor=descriptor,
    )
    action_ref = f"{state_id}:{fingerprint[:16]}"
    existing = self._records_by_ref.get(action_ref)
    if existing is not None:
      return existing

    action_id = self._new_action_id(state_id)
    record = ActionLedgerRecord(
      schema_version=SCHEMA_VERSION,
      run_id=self.run_id,
      state_id=state_id,
      state_hash=state_hash,
      route=route,
      url=url,
      action_id=action_id,
      action_fingerprint=fingerprint,
      action_descriptor_fingerprint=descriptor_fingerprint,
      action_descriptor=descriptor,
      discovered_at=utc_iso_now(),
      config_fingerprint=self.config_fingerprint,
      policy_fingerprint=self.policy_fingerprint,
    )
    self._records_by_ref[action_ref] = record
    self._action_ids_by_ref[action_ref] = action_id
    return record

  def record_discovered_actions(
    self,
    *,
    state_id: str,
    state_hash: str,
    route: str,
    url: str,
    candidates: Iterable[ActionCandidate],
  ) -> None:
    for candidate in candidates:
      self.record_discovered_action(
        state_id=state_id,
        state_hash=state_hash,
        route=route,
        url=url,
        candidate=candidate,
      )

  def _record_for_candidate(
    self,
    *,
    state_id: str,
    state_hash: str,
    route: str,
    url: str,
    candidate: ActionCandidate,
  ) -> ActionLedgerRecord:
    return self.record_discovered_action(
      state_id=state_id,
      state_hash=state_hash,
      route=route,
      url=url,
      candidate=candidate,
    )

  def mark_action_attempted(
    self,
    *,
    state_id: str,
    state_hash: str,
    route: str,
    url: str,
    candidate: ActionCandidate,
  ) -> ActionLedgerRecord:
    record = self._record_for_candidate(
      state_id=state_id,
      state_hash=state_hash,
      route=route,
      url=url,
      candidate=candidate,
    )
    record.status = "attempted"
    record.last_attempted_at = utc_iso_now()
    return record

  def mark_action_status(
    self,
    *,
    state_id: str,
    state_hash: str,
    route: str,
    url: str,
    candidate: ActionCandidate,
    status: ActionStatus,
    target_state_id: str | None = None,
    transition_id: str | None = None,
    skip_reason: str | None = None,
    failure_reason: str | None = None,
  ) -> ActionLedgerRecord:
    record = self._record_for_candidate(
      state_id=state_id,
      state_hash=state_hash,
      route=route,
      url=url,
      candidate=candidate,
    )
    record.status = status
    record.target_state_id = target_state_id
    record.transition_id = transition_id
    record.skip_reason = skip_reason
    record.failure_reason = failure_reason
    if record.last_attempted_at is None and status != "pending":
      record.last_attempted_at = utc_iso_now()
    return record

  def records(self) -> list[ActionLedgerRecord]:
    return sorted(
      self._records_by_ref.values(),
      key=lambda record: (record.state_id, record.action_id),
    )

  def _max_state_id(self, graph: StateGraph) -> str | None:
    if not graph.nodes:
      return None
    return sorted(graph.nodes)[-1]

  def _state_statuses(self, graph: StateGraph) -> dict[str, str]:
    pending_by_state: dict[str, list[ActionLedgerRecord]] = defaultdict(list)
    failed_by_state: dict[str, list[ActionLedgerRecord]] = defaultdict(list)
    for record in self._records_by_ref.values():
      if record.status in NON_TERMINAL_ACTION_STATUSES:
        pending_by_state[record.state_id].append(record)
      elif record.status in {"failed", "stale"}:
        failed_by_state[record.state_id].append(record)

    statuses: dict[str, str] = {}
    for state_id, node in graph.nodes.items():
      if pending_by_state.get(state_id):
        statuses[state_id] = "open"
        continue

      stop_reason = str(node.get("expansion_stop_reason") or "")
      if stop_reason in EXHAUSTED_STOP_REASONS:
        statuses[state_id] = "exhausted_with_failures" if failed_by_state.get(state_id) else "exhausted_clean"
      elif stop_reason in OUT_OF_BOUNDS_STOP_REASONS:
        statuses[state_id] = "out_of_bounds"
      elif stop_reason in BLOCKED_STOP_REASONS:
        statuses[state_id] = "blocked"
      else:
        statuses[state_id] = "open"

    return statuses

  def _state_details(self, graph: StateGraph, state_statuses: dict[str, str]) -> list[dict[str, object]]:
    records_by_state: dict[str, list[ActionLedgerRecord]] = defaultdict(list)
    for record in self.records():
      records_by_state[record.state_id].append(record)

    details: list[dict[str, object]] = []
    for state_id in sorted(graph.nodes):
      node = graph.nodes.get(state_id, {})
      records = records_by_state.get(state_id, [])
      url = str(node.get("url") or "")
      route = str(node.get("route") or "") or _url_path(url)
      pending_action_count = sum(1 for record in records if record.status in NON_TERMINAL_ACTION_STATUSES)
      terminal_action_count = sum(1 for record in records if record.status in TERMINAL_ACTION_STATUSES)
      skipped_policy_count = sum(1 for record in records if record.status == "skipped_policy")
      failed_count = sum(1 for record in records if record.status == "failed")
      stale_count = sum(1 for record in records if record.status == "stale")
      failed_reasons = Counter(
        record.failure_reason or "unspecified"
        for record in records
        if record.status in {"failed", "stale"}
      )
      details.append(
        {
          "state_id": state_id,
          "route": route,
          "url": url,
          "depth": node.get("depth"),
          "status": state_statuses.get(state_id, "open"),
          "stop_reason": str(node.get("expansion_stop_reason") or ""),
          "pending_action_count": pending_action_count,
          "terminal_action_count": terminal_action_count,
          "skipped_policy_count": skipped_policy_count,
          "failed_count": failed_count,
          "stale_count": stale_count,
          "failed_action_reasons": dict(sorted(failed_reasons.items())),
          "total_discovered_action_count": len(records),
        }
      )
    return details

  def build_manifest(self, graph: StateGraph) -> ResumeManifest:
    summary = summarize_ledger(self.records())
    config_payload = self.config_fingerprint_info.get("payload", {})
    policy_payload = self.policy_fingerprint_info.get("payload", {})
    return ResumeManifest(
      schema_version=SCHEMA_VERSION,
      run_id=self.run_id,
      created_at=self.created_at,
      start_url=self.start_url,
      config_fingerprint=self.config_fingerprint,
      policy_fingerprint=self.policy_fingerprint,
      config=config_payload if isinstance(config_payload, dict) else {},
      policy=policy_payload if isinstance(policy_payload, dict) else {},
      current_state_count=len(graph.nodes),
      max_state_id=self._max_state_id(graph),
      ledger_summary=summary,
    )

  def build_frontier(self, graph: StateGraph) -> FrontierSnapshot:
    records = self.records()
    status_counts = Counter(record.status for record in records)
    state_statuses = self._state_statuses(graph)
    state_status_counts = Counter(state_statuses.values())
    state_details = self._state_details(graph, state_statuses)
    pending_refs = [
      record.action_id
      for record in records
      if record.status in NON_TERMINAL_ACTION_STATUSES
    ]
    terminal_refs = [
      record.action_id
      for record in records
      if record.status in TERMINAL_ACTION_STATUSES
    ]
    failed_terminal_refs = [
      record.action_id
      for record in records
      if record.status == "failed"
    ]
    stale_terminal_refs = [
      record.action_id
      for record in records
      if record.status == "stale"
    ]
    skipped_policy_counts = Counter(
      record.skip_reason or "unspecified"
      for record in records
      if record.status == "skipped_policy"
    )
    failed_counts = Counter(
      record.failure_reason or "unspecified"
      for record in records
      if record.status in {"failed", "stale"}
    )
    states_with_failed_actions = sorted({
      record.state_id
      for record in records
      if record.status == "failed"
    })
    states_with_unresolved_terminal_actions = sorted({
      record.state_id
      for record in records
      if record.status in {"failed", "stale"}
    })
    exhausted_clean_states = sorted(
      state_id
      for state_id, status in state_statuses.items()
      if status == "exhausted_clean"
    )
    exhausted_with_failures_states = sorted(
      state_id
      for state_id, status in state_statuses.items()
      if status == "exhausted_with_failures"
    )
    return FrontierSnapshot(
      schema_version=SCHEMA_VERSION,
      run_id=self.run_id,
      generated_at=utc_iso_now(),
      open_states=sorted(state_id for state_id, status in state_statuses.items() if status == "open"),
      exhausted_clean_states=exhausted_clean_states,
      exhausted_with_failures_states=exhausted_with_failures_states,
      exhausted_states=exhausted_clean_states + exhausted_with_failures_states,
      blocked_states=sorted(state_id for state_id, status in state_statuses.items() if status == "blocked"),
      out_of_bounds_states=sorted(state_id for state_id, status in state_statuses.items() if status == "out_of_bounds"),
      pending_action_refs=sorted(pending_refs),
      terminal_action_refs=sorted(terminal_refs),
      failed_terminal_action_refs=sorted(failed_terminal_refs),
      stale_terminal_action_refs=sorted(stale_terminal_refs),
      state_details=state_details,
      status_counts=dict(sorted(status_counts.items())),
      state_status_counts=dict(sorted(state_status_counts.items())),
      skipped_policy_counts=dict(sorted(skipped_policy_counts.items())),
      failed_counts=dict(sorted(failed_counts.items())),
      failed_terminal_actions=len(failed_terminal_refs),
      stale_terminal_actions=len(stale_terminal_refs),
      states_with_failed_actions=states_with_failed_actions,
      states_with_unresolved_terminal_actions=states_with_unresolved_terminal_actions,
      overall_frontier_has_failed_actions=bool(failed_terminal_refs),
      failed_action_reasons=dict(sorted(failed_counts.items())),
      action_timeout_count=failed_counts.get("action_timeout", 0),
    )

  def write_artifacts(self, graph: StateGraph) -> None:
    self.out_dir.mkdir(parents=True, exist_ok=True)
    manifest = self.build_manifest(graph)
    frontier = self.build_frontier(graph)
    write_json(self.out_dir / "manifest.json", manifest.to_dict())
    write_jsonl(
      self.out_dir / "action_ledger.jsonl",
      (record.to_dict() for record in self.records()),
    )
    write_json(self.out_dir / "frontier.json", frontier.to_dict())


__all__ = [
  "ActionLedgerRecord",
  "ActionStatus",
  "FrontierSnapshot",
  "ResumeArtifactWriter",
  "ResumeManifest",
  "TERMINAL_ACTION_STATUSES",
  "build_action_descriptor",
  "build_action_descriptor_fingerprint",
  "build_action_fingerprint",
  "config_fingerprint_payload",
  "policy_fingerprint_payload",
  "read_action_ledger_jsonl",
  "summarize_ledger",
  "write_json",
  "write_jsonl",
]
