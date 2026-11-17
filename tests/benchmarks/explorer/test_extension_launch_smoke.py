from __future__ import annotations

import asyncio
import os
import threading
import time
from urllib.error import URLError
from urllib.request import urlopen

import pytest

from extension.scripts.finance_portal.spa_process import open_finance_spa
from scripts.benchmarks.case_metadata import resolve_case
from scripts.benchmarks.explorer.session import BenchmarkExplorerSession, LaunchError


pytestmark = pytest.mark.skipif(
  not os.environ.get("ACCESSGRAPH_EXPLORER_BROWSER_TESTS"),
  reason="Set ACCESSGRAPH_EXPLORER_BROWSER_TESTS=1 for real SPA launch tests.",
)


@pytest.mark.parametrize(
  ("case_id", "expected_profile", "expected_path"),
  [
    ("cp-sem-027", "course-portal-cp-sem-027", "/catalog"),
    ("fp-sem-012", "finance-portal-fp-sem-012", "/accounts"),
  ],
)
def test_extension_spa_launches_and_stops(
  case_id,
  expected_profile,
  expected_path,
):
  session = BenchmarkExplorerSession(skip_build=True, headless=True)
  status = session.open_case(resolve_case(case_id))
  try:
    assert status.state == "running"
    assert status.profile == expected_profile
    assert status.mode == "seeded"
    assert status.url is not None and status.url.endswith(expected_path)
  finally:
    session.stop()

  _assert_server_stopped(status.url)


def test_task_manager_seeded_and_null_clean_profiles_launch_same_state():
  session = BenchmarkExplorerSession(skip_build=True, headless=True)
  benchmark_case = resolve_case("tm-sem-101")

  seeded = session.open_case(benchmark_case, mode="seeded")
  assert seeded.state == "running"
  assert seeded.profile == "task-manager-tm-sem-101"
  assert seeded.mode == "seeded"
  assert seeded.url is not None and seeded.url.endswith("/tasks")

  clean = session.open_case(benchmark_case, mode="clean")
  try:
    assert clean.state == "running"
    assert clean.profile is None
    assert clean.mode == "clean"
    assert clean.url is not None and clean.url.endswith("/tasks")
  finally:
    session.stop()

  _assert_server_stopped(clean.url)


def test_startup_timeout_retains_finance_spa_ownership_until_cleanup():
  spa_started = threading.Event()
  spa_url: list[str] = []

  async def blocked_finance_startup(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    with open_finance_spa(build=False) as spa:
      spa_url.append(spa.base_url)
      spa_started.set()
      await asyncio.sleep(0.25)

  session = BenchmarkExplorerSession(
    skip_build=True,
    headless=True,
    startup_timeout=0.01,
    shutdown_timeout=0.01,
    variant_runner=blocked_finance_startup,
  )

  with pytest.raises(LaunchError, match="Cleanup is still in progress"):
    session.open_case(resolve_case("fp-sem-001"))

  active = session._active
  assert active is not None and active.thread.is_alive()
  assert session.status().state == "cleanup_pending"
  assert spa_started.wait(timeout=5)
  with urlopen(spa_url[0], timeout=1) as response:
    assert response.status == 200

  assert active.done_event.wait(timeout=5)
  active.thread.join(timeout=1)
  assert session._active is None
  assert session.status().state == "idle"
  _assert_server_stopped(spa_url[0])


def _assert_server_stopped(url: str | None) -> None:
  assert url is not None
  deadline = time.monotonic() + 5
  while time.monotonic() < deadline:
    try:
      with urlopen(url, timeout=0.25):
        time.sleep(0.05)
    except (OSError, URLError):
      return
  raise AssertionError(f"SPA server remained reachable after Explorer stop: {url}")
