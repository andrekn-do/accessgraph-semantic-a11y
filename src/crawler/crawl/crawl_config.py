from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

TraversalStrategy = Literal["dfs", "bfs"]
CrawlScopePolicy = Literal["any", "same_origin", "same_host", "same_domain"]


@dataclass
class CrawlConfig:
  max_states: int = 100
  max_depth: int = 5
  max_actions_per_state: int = 5
  back_timeout_ms: int = 10_000
  traversal_strategy: TraversalStrategy = "bfs"
  scope_policy: CrawlScopePolicy = "same_origin"
  prioritize_action_candidates: bool = False
  enable_tile_screenshots: bool = True
  wait_timeout_ms: int = 2_000


__all__ = ["CrawlConfig", "CrawlScopePolicy", "TraversalStrategy"]
