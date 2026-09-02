from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Awaitable, Callable, Sequence
from urllib.parse import urljoin

if TYPE_CHECKING:
  from playwright.async_api import Page
else:
  Page = Any

from ..graph.graph import StateGraph
from ..state.hashing import rendered_dom_identity_hash_for_page, state_dedup_key
from ..state.state_extractor import capture_state_artifacts
from .actions.selection import ActionSelectionPlanner
from .actions import ActionCandidate, get_action_candidates
from .crawl_config import CrawlConfig
from .metrics.recorder import CrawlMetricsRecorder
from .navigation.scope import CrawlScope
from .state_tracking.recorder import CrawlStateRecorder
from .state_tracking.registry import StateRegistry
from .priority import (
  ActionKey,
  _action_meta,
  _replay_candidate_scan_limit,
)
from .navigation.restore import StateRestorer, _best_effort_back, _navigate_to_url
from .resume.artifacts import ActionStatus, ResumeArtifactWriter
from .actions.execution import ActionTimeout, perform_action


@dataclass(frozen=True)
class _ActionExecutionResult:
  timed_out: bool
  succeeded: bool | None


class CrawlSession:
  def __init__(
    self,
    *,
    page: Page,
    start_url: str,
    run_dir: Path,
    cfg: CrawlConfig,
  ) -> None:
    self.page = page
    self.start_url = start_url
    self.run_dir = run_dir
    self.cfg = cfg

    self.graph = StateGraph()
    self.metrics_recorder = CrawlMetricsRecorder(cfg)
    self.state_registry = StateRegistry()
    self.state_recorder = CrawlStateRecorder(
      page=self.page,
      run_dir=self.run_dir,
      cfg=self.cfg,
      graph_getter=lambda: self.graph,
      state_registry=self.state_registry,
      metrics_recorder=self.metrics_recorder,
      capture_state_artifacts_fn=capture_state_artifacts,
    )
    self.action_selection = ActionSelectionPlanner(
      page=self.page,
      start_url=self.start_url,
      cfg=self.cfg,
      graph_getter=lambda: self.graph,
      in_scope=self.in_scope,
      metrics_recorder=self.metrics_recorder,
      state_recorder=self.state_recorder,
      get_action_candidates_fn=get_action_candidates,
    )
    self.root_state_id: str | None = None
    self.active_root_state_id: str | None = None
    self.scope = CrawlScope.from_start_url(start_url, cfg.scope_policy)
    self.resume_artifacts = ResumeArtifactWriter(
      run_dir=self.run_dir,
      run_id=self.run_dir.name,
      start_url=self.start_url,
      cfg=self.cfg,
    )
    # AccessGraph boundary: the crawler discovers states and writes raw
    # artifacts/graph data. Taxonomy-specific candidate generation belongs to
    # the later semantic analysis stage, not the live crawl loop.
    self.restorer = StateRestorer(
      page=self.page,
      graph=self.graph,
      start_url=self.start_url,
      back_timeout_ms=self.cfg.back_timeout_ms,
      replay_candidate_scan_limit=_replay_candidate_scan_limit(self.cfg),
      in_scope=self.in_scope,
      root_state_id_getter=lambda: self.active_root_state_id,
      increment_coverage=self.metrics_recorder.increment_coverage,
      record_replay_attempt_metrics=self.metrics_recorder.record_replay_attempt_metrics,
      record_replay_failure=self.metrics_recorder.record_replay_failure,
      get_action_candidates_fn=get_action_candidates,
      perform_action_fn=perform_action,
      action_timeout_type=ActionTimeout,
      navigate_to_url_fn=_navigate_to_url,
      best_effort_back_fn=_best_effort_back,
    )

  def _resume_state_context(self, state_id: str) -> dict[str, str]:
    return self.resume_artifacts.state_context(self.graph, state_id)

  def in_scope(self, url: str) -> bool:
    return self.scope.contains(url)

  async def _initialize_root_state(self) -> str:
    root_id = self.state_registry.next_state_id()
    self.root_state_id = root_id
    self.active_root_state_id = root_id
    await self.state_recorder.save_state(
      root_id,
      depth=0,
      parent_state=None,
      action_from_parent=None,
      active_root_state_id=root_id,
    )
    return root_id

  def _skip_out_of_scope_href_before_action(
    self,
    *,
    current_state_id: str,
    selected_candidate: ActionCandidate,
    selected_key: ActionKey,
    attempted_action_keys: set[ActionKey],
  ) -> bool:
    if selected_candidate.action_type != "click" or not selected_candidate.href:
      return False

    target_url = urljoin(self.page.url, selected_candidate.href)
    attempted_action_keys.add(selected_key)
    self.state_recorder.record_attempted_action(current_state_id, selected_key)
    if self.in_scope(target_url):
      return False

    self.metrics_recorder.increment_coverage("actions_skipped_out_of_scope_pre")
    return True

  async def _perform_selected_action(self, selected_candidate: ActionCandidate) -> _ActionExecutionResult:
    try:
      return _ActionExecutionResult(
        timed_out=False,
        succeeded=await perform_action(
          selected_candidate,
          wait_timeout_ms=self.cfg.wait_timeout_ms,
        ),
      )
    except ActionTimeout:
      self.metrics_recorder.increment_coverage("action_timeouts")
      return _ActionExecutionResult(timed_out=True, succeeded=None)

  async def _restore_after_action(
    self,
    *,
    current_url_for_back: str,
    restore_current_state: Callable[[], Awaitable[bool]] | None,
  ) -> bool:
    if restore_current_state is not None:
      return await restore_current_state()

    await _best_effort_back(self.page, current_url_for_back, self.cfg.back_timeout_ms)
    return True

  async def _restore_after_no_change_action(
    self,
    *,
    current_url_for_back: str,
    restore_current_state: Callable[[], Awaitable[bool]] | None,
  ) -> bool:
    if restore_current_state is not None:
      return await restore_current_state()

    await _best_effort_back(self.page, current_url_for_back, self.cfg.back_timeout_ms)
    return True

  def _record_action_status(
    self,
    *,
    current_state_id: str,
    resume_context: dict[str, str],
    selected_candidate: ActionCandidate,
    status: ActionStatus,
    target_state_id: str | None = None,
    transition_id: str | None = None,
    skip_reason: str | None = None,
    failure_reason: str | None = None,
  ) -> None:
    self.resume_artifacts.mark_action_status(
      state_id=current_state_id,
      state_hash=resume_context["state_hash"],
      route=resume_context["route"],
      url=resume_context["url"],
      candidate=selected_candidate,
      status=status,
      target_state_id=target_state_id,
      transition_id=transition_id,
      skip_reason=skip_reason,
      failure_reason=failure_reason,
    )

  def _record_failed_action(
    self,
    *,
    current_state_id: str,
    resume_context: dict[str, str],
    selected_candidate: ActionCandidate,
  ) -> None:
    self.metrics_recorder.increment_coverage("actions_failed")
    self._record_action_status(
      current_state_id=current_state_id,
      resume_context=resume_context,
      selected_candidate=selected_candidate,
      status="failed",
      failure_reason="action_failed",
    )

  def _record_out_of_scope_after_action(
    self,
    *,
    current_state_id: str,
    resume_context: dict[str, str],
    selected_candidate: ActionCandidate,
  ) -> None:
    self.metrics_recorder.increment_coverage("actions_skipped_out_of_scope_post")
    self._record_action_status(
      current_state_id=current_state_id,
      resume_context=resume_context,
      selected_candidate=selected_candidate,
      status="skipped_policy",
      skip_reason="out_of_scope_post",
    )

  def _record_no_state_change(
    self,
    *,
    current_state_id: str,
    resume_context: dict[str, str],
    selected_candidate: ActionCandidate,
    target_state_id: str | None = None,
  ) -> None:
    self.metrics_recorder.increment_coverage("actions_no_state_change")
    self._record_action_status(
      current_state_id=current_state_id,
      resume_context=resume_context,
      selected_candidate=selected_candidate,
      status="no_change",
      target_state_id=target_state_id,
    )

  async def _expand_state(
    self,
    current_state_id: str,
    current_depth: int,
    current_url_for_back: str,
    on_child_state: Callable[[str, int, str], Awaitable[None]],
    restore_current_state: Callable[[], Awaitable[bool]] | None = None,
    restore_current_state_after_no_change: Callable[[], Awaitable[bool]] | None = None,
  ) -> None:
    if current_depth >= self.cfg.max_depth:
      self.metrics_recorder.increment_stop("states_at_max_depth")
      self.metrics_recorder.record_stop_reason("depth_limit")
      self.state_recorder.record_state_expansion_result(current_state_id, depth=current_depth, stop_reason="depth_limit")
      return

    self.metrics_recorder.increment_stop("states_expanded")

    persisted_attempted_action_keys = set(self.state_registry.attempted_actions_for_state(current_state_id))
    attempted_action_keys: set[ActionKey] = set(persisted_attempted_action_keys)
    counted_previously_attempted_keys: set[ActionKey] = set()
    attempted_group_counts: dict[str, int] = {}
    attempted_strategy_counts: dict[str, int] = {}
    budget_used = 0
    stop_reason = "no_candidates"

    while budget_used < self.cfg.max_actions_per_state:
      if len(self.graph.nodes) >= self.cfg.max_states:
        self.metrics_recorder.increment_stop("states_at_max_states")
        stop_reason = "max_states"
        break

      candidates = await self.action_selection.get_candidates()
      resume_context = self._resume_state_context(current_state_id)
      self.resume_artifacts.record_discovered_actions(
        state_id=current_state_id,
        state_hash=resume_context["state_hash"],
        route=resume_context["route"],
        url=resume_context["url"],
        candidates=candidates,
      )
      self.action_selection.record_previously_attempted_candidates(
        candidates,
        persisted_attempted_action_keys,
        counted_previously_attempted_keys,
      )
      selection_policy = self.action_selection.selection_policy_for_state(
        current_state_id=current_state_id,
        candidates=candidates,
        attempted_group_counts=attempted_group_counts,
        attempted_strategy_counts=attempted_strategy_counts,
      )
      selected = self.action_selection.select_candidate_for_state(
        candidates=candidates,
        attempted_action_keys=attempted_action_keys,
        selection_policy=selection_policy,
      )
      if selected is None:
        stop_reason = "no_candidates"
        break

      selected_idx, selected_candidate, selected_key, priority_evaluation = selected
      resume_context = self._resume_state_context(current_state_id)
      priority_reason_flags: tuple[str, ...] = priority_evaluation.reason_flags if priority_evaluation is not None else ()
      action_meta = _action_meta(
        selected_candidate,
        selected_idx,
        priority_evaluation=priority_evaluation,
      )

      if self._skip_out_of_scope_href_before_action(
        current_state_id=current_state_id,
        selected_candidate=selected_candidate,
        selected_key=selected_key,
        attempted_action_keys=attempted_action_keys,
      ):
        self._record_action_status(
          current_state_id=current_state_id,
          resume_context=resume_context,
          selected_candidate=selected_candidate,
          status="skipped_policy",
          skip_reason="out_of_scope_pre",
        )
        continue

      before_dom_identity_hash = await rendered_dom_identity_hash_for_page(self.page)
      before_url = self.page.url

      self.action_selection.record_action_attempt(
        current_state_id=current_state_id,
        selected_candidate=selected_candidate,
        selected_key=selected_key,
        attempted_action_keys=attempted_action_keys,
        attempted_group_counts=attempted_group_counts,
        attempted_strategy_counts=attempted_strategy_counts,
        priority_evaluation=priority_evaluation,
        priority_reason_flags=priority_reason_flags,
      )
      self.resume_artifacts.mark_action_attempted(
        state_id=current_state_id,
        state_hash=resume_context["state_hash"],
        route=resume_context["route"],
        url=resume_context["url"],
        candidate=selected_candidate,
      )
      budget_used += 1
      result = await self._perform_selected_action(selected_candidate)
      if result.timed_out:
        self._record_action_status(
          current_state_id=current_state_id,
          resume_context=resume_context,
          selected_candidate=selected_candidate,
          status="failed",
          failure_reason="action_timeout",
        )
        continue

      if not result.succeeded:
        self._record_failed_action(
          current_state_id=current_state_id,
          resume_context=resume_context,
          selected_candidate=selected_candidate,
        )
        continue

      after_dom_identity_hash = await rendered_dom_identity_hash_for_page(self.page)
      after_url = self.page.url
      before_key = state_dedup_key(dom_identity_hash=before_dom_identity_hash, url=before_url)
      after_key = state_dedup_key(dom_identity_hash=after_dom_identity_hash, url=after_url)

      if not self.in_scope(after_url):
        self._record_out_of_scope_after_action(
          current_state_id=current_state_id,
          resume_context=resume_context,
          selected_candidate=selected_candidate,
        )
        if not await self._restore_after_action(
          current_url_for_back=current_url_for_back,
          restore_current_state=restore_current_state,
        ):
          stop_reason = "restore_failed"
          break
        continue

      if before_key == after_key:
        self._record_no_state_change(
          current_state_id=current_state_id,
          resume_context=resume_context,
          selected_candidate=selected_candidate,
        )
        if not await self._restore_after_no_change_action(
          current_url_for_back=current_url_for_back,
          restore_current_state=restore_current_state_after_no_change,
        ):
          stop_reason = "restore_failed"
          break
        continue

      discovered_new_state = False
      existing_state_id = self.state_registry.state_for_key(after_key)
      if existing_state_id is not None:
        next_state_id = existing_state_id
        if next_state_id == current_state_id:
          self._record_no_state_change(
            current_state_id=current_state_id,
            resume_context=resume_context,
            selected_candidate=selected_candidate,
            target_state_id=next_state_id,
          )
          if not await self._restore_after_no_change_action(
            current_url_for_back=current_url_for_back,
            restore_current_state=restore_current_state_after_no_change,
          ):
            stop_reason = "restore_failed"
            break
          continue
        self.metrics_recorder.increment_coverage("existing_state_hits")
        budget_used -= 1
      else:
        if len(self.graph.nodes) >= self.cfg.max_states:
          self.metrics_recorder.increment_stop("states_at_max_states")
          stop_reason = "max_states"
          break
        next_state_id = await self.state_recorder.save_new_state_from_action(
          current_state_id=current_state_id,
          current_depth=current_depth,
          action_meta=action_meta,
          active_root_state_id=self.active_root_state_id,
        )
        discovered_new_state = True

      transition_id = self.state_recorder.record_action_transition(
        current_state_id=current_state_id,
        next_state_id=next_state_id,
        action_meta=action_meta,
        discovered_new_state=discovered_new_state,
      )
      self._record_action_status(
        current_state_id=current_state_id,
        resume_context=resume_context,
        selected_candidate=selected_candidate,
        status="new_state" if discovered_new_state else "existing_state",
        target_state_id=next_state_id,
        transition_id=transition_id,
      )

      child_parent_url = self.page.url
      await on_child_state(next_state_id, current_depth + 1, child_parent_url)
      if not await self._restore_after_action(
        current_url_for_back=current_url_for_back,
        restore_current_state=restore_current_state,
      ):
        stop_reason = "restore_failed"
        break

    if budget_used >= self.cfg.max_actions_per_state:
      stop_reason = "action_budget_exhausted"
    self.metrics_recorder.record_stop_reason(stop_reason)
    self.state_recorder.record_state_expansion_result(current_state_id, depth=current_depth, stop_reason=stop_reason)

  async def _run_dfs(self, seed_state_ids: Sequence[str]) -> None:
    async def dfs(current_state_id: str, current_depth: int, current_url_for_back: str) -> None:
      self.active_root_state_id = self.state_recorder.seed_root_for_state(current_state_id)

      async def on_child(next_state_id: str, child_depth: int, child_parent_url: str) -> None:
        await dfs(next_state_id, child_depth, child_parent_url)

      async def restore_current_state() -> bool:
        return await self.restorer.restore_state_with_back_fallback(current_state_id, current_url_for_back)

      async def restore_current_state_after_no_change() -> bool:
        return await self.restorer.restore_state(current_state_id, current_url_for_back, force=True)

      await self._expand_state(
        current_state_id,
        current_depth,
        current_url_for_back,
        on_child,
        restore_current_state=restore_current_state,
        restore_current_state_after_no_change=restore_current_state_after_no_change,
      )

    for seed_state_id in seed_state_ids:
      seed_meta = self.graph.nodes.get(seed_state_id, {})
      seed_url = str(seed_meta.get("url") or self.start_url)
      if not self.in_scope(seed_url):
        continue
      await dfs(seed_state_id, 0, seed_url)

  async def _run_bfs(self, seed_state_ids: Sequence[str]) -> None:
    queue: deque[tuple[str, int]] = deque((seed_state_id, 0) for seed_state_id in seed_state_ids)
    queued: set[str] = set(seed_state_ids)
    expanded: set[str] = set()

    while queue:
      current_state_id, current_depth = queue.popleft()
      queued.discard(current_state_id)

      if current_state_id in expanded:
        continue
      expanded.add(current_state_id)

      if current_depth >= self.cfg.max_depth:
        self.metrics_recorder.increment_stop("states_at_max_depth")
        self.metrics_recorder.record_stop_reason("depth_limit")
        self.state_recorder.record_state_expansion_result(current_state_id, depth=current_depth, stop_reason="depth_limit")
        continue

      state_meta = self.graph.nodes.get(current_state_id, {})
      state_url = str(state_meta.get("url") or self.start_url)
      if not self.in_scope(state_url):
        continue
      self.active_root_state_id = self.state_recorder.seed_root_for_state(current_state_id)
      if not await self.restorer.restore_state(current_state_id, state_url):
        self.metrics_recorder.record_stop_reason("restore_failed")
        self.state_recorder.record_state_expansion_result(current_state_id, depth=current_depth, stop_reason="restore_failed")
        continue

      async def on_child(next_state_id: str, child_depth: int, _child_parent_url: str) -> None:
        if child_depth > self.cfg.max_depth:
          return
        if next_state_id in expanded or next_state_id in queued:
          return
        queue.append((next_state_id, child_depth))
        queued.add(next_state_id)

      async def restore_current_state() -> bool:
        return await self.restorer.restore_state(current_state_id, state_url)

      async def restore_current_state_after_no_change() -> bool:
        return await self.restorer.restore_state(current_state_id, state_url, force=True)

      await self._expand_state(
        current_state_id,
        current_depth,
        state_url,
        on_child,
        restore_current_state=restore_current_state,
        restore_current_state_after_no_change=restore_current_state_after_no_change,
      )

  async def crawl(self) -> StateGraph:
    root_id = await self._initialize_root_state()
    seed_state_ids = [root_id]

    if self.cfg.traversal_strategy == "dfs":
      await self._run_dfs(seed_state_ids)
    elif self.cfg.traversal_strategy == "bfs":
      await self._run_bfs(seed_state_ids)
    else:
      raise ValueError(f"Unsupported traversal strategy: {self.cfg.traversal_strategy}")

    self.metrics_recorder.finalize(self.graph)
    self.graph.metrics = self.metrics_recorder.metrics
    self.resume_artifacts.write_artifacts(self.graph)
    return self.graph


__all__ = ["CrawlSession"]
