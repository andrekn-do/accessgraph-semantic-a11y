from __future__ import annotations

import asyncio

import pytest

from scripts.benchmarks.case_metadata import (
  BenchmarkCase,
  ExecutableConfiguration,
  load_executable_configurations,
  load_tracker_cases,
  resolve_case,
)
from scripts.benchmarks.explorer.session import (
  BenchmarkExplorerSession,
  CaseNotLaunchableError,
  LaunchError,
  SessionStatus,
  UnsupportedAppError,
)


async def _fake_runner(benchmark_case, skip_build, stop_event, on_ready, logger):
  on_ready(
    SessionStatus(
      state="running",
      case_id=benchmark_case.case_id,
      profile=benchmark_case.executable_profile,
      url=f"http://127.0.0.1:4000/{benchmark_case.case_id}",
    )
  )
  while not stop_event.is_set():
    await asyncio.sleep(0.01)


def _planned_non_launchable_case_id() -> str:
  executable_case_ids = set(load_executable_configurations())
  for case_id, row in load_tracker_cases().items():
    if row["status"] == "planned" and case_id not in executable_case_ids:
      return case_id
  raise AssertionError("Expected at least one planned non-launchable case")


def test_session_starts_and_stops_case():
  session = BenchmarkExplorerSession(skip_build=True, variant_runner=_fake_runner)

  status = session.open_case(resolve_case("co-sem-052"))

  assert status.state == "running"
  assert status.case_id == "co-sem-052"
  assert status.profile == "checkout-co-sem-052"
  assert session.stop().state == "idle"


def test_session_replaces_active_case():
  stopped_cases: list[str] = []

  async def fake_runner(benchmark_case, skip_build, stop_event, on_ready, logger):
    try:
      await _fake_runner(benchmark_case, skip_build, stop_event, on_ready, logger)
    finally:
      stopped_cases.append(benchmark_case.case_id)

  session = BenchmarkExplorerSession(skip_build=True, variant_runner=fake_runner)

  first = session.open_case(resolve_case("co-sem-052"))
  second = session.open_case(resolve_case("co-sem-047"))

  assert first.case_id == "co-sem-052"
  assert second.case_id == "co-sem-047"
  assert stopped_cases == ["co-sem-052"]
  assert session.shutdown().state == "idle"
  assert stopped_cases == ["co-sem-052", "co-sem-047"]


def test_session_rejects_planned_case():
  session = BenchmarkExplorerSession(skip_build=True, variant_runner=_fake_runner)

  with pytest.raises(CaseNotLaunchableError):
    session.open_case(resolve_case(_planned_non_launchable_case_id()))


def test_session_rejects_unsupported_app():
  benchmark_case = BenchmarkCase(
    case_id="bs-sem-001",
    violation_type="link-text-mismatch",
    app="booking",
    status="implemented",
    short_description="Booking fixture",
    pattern="fixture",
    tier="hard",
    baseline="Correct baseline.",
    mutation="Incorrect mutation.",
    why_unambiguous="The app is unsupported by the launcher.",
    interaction_path="Initial state",
    evidence_state="initial",
    notes="",
    executable_configuration=ExecutableConfiguration(
      configuration_id="booking-bs-sem-001",
      app="booking-flow",
      seed_ids=("bs-sem-001",),
      status="implemented",
    ),
  )
  session = BenchmarkExplorerSession(skip_build=True, variant_runner=_fake_runner)

  with pytest.raises(UnsupportedAppError):
    session.open_case(benchmark_case)


def test_session_records_launch_failure_and_can_stop_after_error():
  async def failing_runner(benchmark_case, skip_build, stop_event, on_ready, logger):
    raise RuntimeError("launch failed")

  session = BenchmarkExplorerSession(skip_build=True, variant_runner=failing_runner)

  with pytest.raises(LaunchError, match="launch failed"):
    session.open_case(resolve_case("co-sem-052"))

  error_status = session.status()
  assert error_status.state == "error"
  assert error_status.case_id == "co-sem-052"
  assert error_status.message == "launch failed"
  assert session.stop().state == "idle"


def test_session_passes_controlled_support_case_to_runner():
  opened_cases: list[str] = []

  async def fake_runner(benchmark_case, skip_build, stop_event, on_ready, logger):
    opened_cases.append(benchmark_case.case_id)
    await _fake_runner(benchmark_case, skip_build, stop_event, on_ready, logger)

  session = BenchmarkExplorerSession(skip_build=True, variant_runner=fake_runner)

  status = session.open_case(resolve_case("co-sem-027"))

  assert status.case_id == "co-sem-027"
  assert opened_cases == ["co-sem-027"]
  assert session.shutdown().state == "idle"
