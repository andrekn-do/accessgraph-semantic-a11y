from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
  from playwright.async_api import Page
else:
  Page = Any

from ..graph.graph import StateGraph
from .crawl_config import CrawlConfig
from .crawl_session import CrawlSession


async def run_crawl(
  page: Page,
  start_url: str,
  run_dir: Path,
  cfg: CrawlConfig,
) -> StateGraph:
  """
  Run one bounded crawler session and return the discovered state graph.
  """
  session = CrawlSession(
    page=page,
    start_url=start_url,
    run_dir=run_dir,
    cfg=cfg,
  )
  return await session.crawl()


__all__ = ["CrawlConfig", "run_crawl"]
