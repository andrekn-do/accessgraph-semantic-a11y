from __future__ import annotations

import asyncio
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest

from scripts.benchmarks.case_metadata import (
  BenchmarkCase,
  CaseConfigurationError,
  ExecutableConfiguration,
  LAUNCHABLE_STATUSES,
  load_tracker_cases,
  resolve_case,
)
from scripts.benchmarks.explorer.session import (
  BenchmarkExplorerSession,
  booking_target_state,
  CaseNotLaunchableError,
  course_target_state,
  finance_target_state,
  InvalidLaunchModeError,
  LaunchError,
  profile_for_mode,
  SessionStatus,
  task_manager_target_state,
  UnsupportedAppError,
)


async def _fake_runner(
  benchmark_case,
  profile,
  skip_build,
  headless,
  stop_event,
  on_ready,
  logger,
):
  on_ready(
    SessionStatus(
      state="running",
      case_id=benchmark_case.case_id,
      profile=profile,
      url=f"http://127.0.0.1:4000/{benchmark_case.case_id}",
    )
  )
  while not stop_event.is_set():
    await asyncio.sleep(0.01)


def test_session_starts_and_stops_case():
  session = BenchmarkExplorerSession(skip_build=True, variant_runner=_fake_runner)

  status = session.open_case(resolve_case("co-sem-052"))

  assert status.state == "running"
  assert status.case_id == "co-sem-052"
  assert status.profile == "checkout-co-sem-052"
  assert session.stop().state == "idle"


def test_session_replaces_active_case():
  stopped_cases: list[str] = []

  async def fake_runner(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    try:
      await _fake_runner(
        benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
      )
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


def test_session_replaces_clean_mode_with_seeded_mode():
  opened_profiles: list[str] = []

  async def mode_runner(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    opened_profiles.append(profile)
    await _fake_runner(
      benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
    )

  session = BenchmarkExplorerSession(skip_build=True, variant_runner=mode_runner)
  clean = session.open_case(resolve_case("cp-sem-001"), mode="clean")
  seeded = session.open_case(resolve_case("cp-sem-001"), mode="seeded")

  assert clean.mode == "clean"
  assert seeded.mode == "seeded"
  assert opened_profiles == ["course-portal-clean", "course-portal-cp-sem-001"]
  assert session.shutdown().state == "idle"


def test_session_replaces_task_manager_clean_seeded_clean_and_other_app():
  opened: list[tuple[str, str | None]] = []
  stopped: list[tuple[str, str | None]] = []

  async def mode_runner(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    item = (benchmark_case.app, profile)
    opened.append(item)
    try:
      await _fake_runner(
        benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
      )
    finally:
      stopped.append(item)

  session = BenchmarkExplorerSession(skip_build=True, variant_runner=mode_runner)
  task_case = resolve_case("tm-sem-101")

  assert session.open_case(task_case, mode="clean").profile is None
  assert session.open_case(task_case, mode="seeded").profile == (
    "task-manager-tm-sem-101"
  )
  assert session.open_case(task_case, mode="clean").profile is None
  assert session.open_case(resolve_case("cp-sem-001")).case_id == "cp-sem-001"

  assert opened == [
    ("task-manager", None),
    ("task-manager", "task-manager-tm-sem-101"),
    ("task-manager", None),
    ("course-portal", "course-portal-cp-sem-001"),
  ]
  assert stopped == opened[:3]
  assert session.shutdown().state == "idle"
  assert stopped == opened


def test_concurrent_open_requests_never_overlap_active_runners():
  counter_lock = threading.Lock()
  active_runners = 0
  maximum_active_runners = 0

  async def counted_runner(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    nonlocal active_runners, maximum_active_runners
    with counter_lock:
      active_runners += 1
      maximum_active_runners = max(maximum_active_runners, active_runners)
    try:
      await _fake_runner(
        benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
      )
    finally:
      with counter_lock:
        active_runners -= 1

  session = BenchmarkExplorerSession(skip_build=True, variant_runner=counted_runner)
  with ThreadPoolExecutor(max_workers=2) as executor:
    futures = [
      executor.submit(session.open_case, resolve_case("cp-sem-001")),
      executor.submit(session.open_case, resolve_case("fp-sem-001")),
    ]
    statuses = [future.result(timeout=10) for future in futures]

  assert {status.case_id for status in statuses} <= {"cp-sem-001", "fp-sem-001"}
  assert maximum_active_runners == 1
  assert session.shutdown().state == "idle"


def test_concurrent_stop_waits_for_in_progress_replacement():
  runner_lock = threading.Lock()
  active_runners = 0
  maximum_active_runners = 0
  runner_calls = 0
  replacement_started = threading.Event()
  allow_replacement_ready = threading.Event()

  async def controlled_runner(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    nonlocal active_runners, maximum_active_runners, runner_calls
    with runner_lock:
      runner_calls += 1
      call = runner_calls
      active_runners += 1
      maximum_active_runners = max(maximum_active_runners, active_runners)
    try:
      if call == 2:
        replacement_started.set()
        while not allow_replacement_ready.is_set():
          await asyncio.sleep(0.005)
      await _fake_runner(
        benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
      )
    finally:
      with runner_lock:
        active_runners -= 1

  session = BenchmarkExplorerSession(
    skip_build=True,
    variant_runner=controlled_runner,
  )
  session.open_case(resolve_case("cp-sem-001"))

  with ThreadPoolExecutor(max_workers=2) as executor:
    opened = executor.submit(session.open_case, resolve_case("fp-sem-001"))
    assert replacement_started.wait(timeout=1)
    stopped = executor.submit(session.stop)
    time.sleep(0.05)
    assert not stopped.done()
    allow_replacement_ready.set()
    assert opened.result(timeout=2).case_id == "fp-sem-001"
    assert stopped.result(timeout=2).state == "idle"

  assert maximum_active_runners == 1
  assert active_runners == 0


def test_session_dispatches_all_supported_apps_to_app_runners():
  opened_apps: list[str] = []

  async def app_runner(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    opened_apps.append(benchmark_case.app)
    await _fake_runner(
      benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
    )

  session = BenchmarkExplorerSession(
    skip_build=True,
    variant_runners={
      "checkout": app_runner,
      "booking-scheduler": app_runner,
      "course-portal": app_runner,
      "finance-portal": app_runner,
      "task-manager": app_runner,
    },
  )

  session.open_case(resolve_case("co-sem-052"))
  session.open_case(resolve_case("bs-sem-155"))
  session.open_case(resolve_case("cp-sem-001"))
  session.open_case(resolve_case("fp-sem-001"))
  status = session.open_case(resolve_case("tm-sem-101"))

  assert opened_apps == [
    "checkout",
    "booking-scheduler",
    "course-portal",
    "finance-portal",
    "task-manager",
  ]
  assert status.case_id == "tm-sem-101"
  assert status.profile == "task-manager-tm-sem-101"
  assert session.shutdown().state == "idle"


def test_session_switches_course_to_finance_and_back_without_overlap():
  stopped_apps: list[str] = []

  async def app_runner(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    try:
      await _fake_runner(
        benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
      )
    finally:
      stopped_apps.append(benchmark_case.app)

  session = BenchmarkExplorerSession(skip_build=True, variant_runner=app_runner)

  session.open_case(resolve_case("cp-sem-001"))
  session.open_case(resolve_case("fp-sem-001"))
  status = session.open_case(resolve_case("cp-sem-002"))

  assert stopped_apps == ["course-portal", "finance-portal"]
  assert status.case_id == "cp-sem-002"
  assert session.shutdown().state == "idle"
  assert stopped_apps == ["course-portal", "finance-portal", "course-portal"]


@pytest.mark.parametrize(
  ("case_id", "target_state"),
  [
    ("bs-sem-116", "services"),
    ("bs-sem-112", "schedule"),
    ("bs-sem-132", "schedule"),
    ("bs-sem-151", "details"),
    ("bs-sem-133", "review"),
    ("bs-sem-134", "help"),
    ("bs-sem-136", "schedule"),
    ("bs-sem-137", "review"),
    ("bs-sem-141", "services"),
    ("bs-sem-142", "schedule"),
    ("bs-sem-143", "services"),
    ("bs-sem-144", "review"),
    ("bs-sem-145", "confirmation"),
    ("bs-sem-148", "review"),
    ("bs-sem-150", "help"),
    ("bs-sem-162", "review"),
    ("bs-sem-160", "confirmation"),
    ("bs-sem-155", "help"),
  ],
)
def test_booking_cases_resolve_registry_route_to_functional_state(
  case_id,
  target_state,
):
  assert booking_target_state(resolve_case(case_id)) == target_state


def test_all_implemented_booking_cases_have_supported_functional_states():
  booking_case_ids = [
    case_id
    for case_id, row in load_tracker_cases().items()
    if row["app"] == "booking-scheduler"
    and row["status"] in LAUNCHABLE_STATUSES
  ]

  assert len(booking_case_ids) == 50
  assert {
    booking_target_state(resolve_case(case_id))
    for case_id in booking_case_ids
  } == {"services", "schedule", "details", "review", "confirmation", "help"}


def test_all_implemented_course_cases_have_supported_functional_states():
  case_ids = [
    case_id
    for case_id, row in load_tracker_cases().items()
    if row["app"] == "course-portal"
    and row["status"] in LAUNCHABLE_STATUSES
  ]

  assert len(case_ids) == 70
  assert len({course_target_state(resolve_case(case_id)) for case_id in case_ids}) == 10


def test_all_implemented_finance_cases_have_supported_canonical_states():
  case_ids = [
    case_id
    for case_id, row in load_tracker_cases().items()
    if row["app"] == "finance-portal"
    and row["status"] in LAUNCHABLE_STATUSES
  ]

  assert len(case_ids) == 59
  assert len({finance_target_state(resolve_case(case_id)) for case_id in case_ids}) == 10
  assert finance_target_state(resolve_case("fp-sem-007")) == "transactions"
  assert finance_target_state(resolve_case("fp-sem-048")) == "transactions-page-2"


def test_all_task_manager_cases_resolve_canonical_state_not_route_alone():
  expected = {
    "tm-sem-101": "create-validation",
    "tm-sem-102": "active-before-completion",
    "tm-sem-010": "completed-empty",
    "tm-sem-107": "create-success",
    "tm-sem-109": "active-before-completion",
    "tm-sem-103": "create-success",
    "tm-sem-112": "create-validation",
    "tm-sem-014": "active",
    "tm-sem-113": "all",
    "tm-sem-005": "completed-empty",
    "tm-sem-104": "edit-dialog",
    "tm-sem-110": "active",
    "tm-sem-111": "edit-dialog",
    "tm-sem-004": "create-success",
    "tm-sem-006": "completed-empty",
    "tm-sem-114": "create-success",
    "tm-sem-015": "delete-dialog",
  }

  assert {
    case_id: task_manager_target_state(resolve_case(case_id))
    for case_id in expected
  } == expected
  assert task_manager_target_state(replace(
    resolve_case("tm-sem-102"),
    expected_state_ids=("TM-S10",),
  )) == "active-after-completion"


def test_course_state_resolution_rejects_conflicting_canonical_state():
  benchmark_case = replace(
    resolve_case("cp-sem-001"),
    expected_state_ids=("CP-S999",),
  )

  with pytest.raises(CaseConfigurationError, match="conflicts with canonical state"):
    course_target_state(benchmark_case)


@pytest.mark.parametrize(
  "benchmark_case",
  [
    replace(resolve_case("fp-sem-007"), expected_state_ids=()),
    replace(resolve_case("fp-sem-048"), expected_routes=("/accounts",)),
  ],
)
def test_finance_state_resolution_rejects_missing_or_conflicting_identity(
  benchmark_case,
):
  with pytest.raises(CaseConfigurationError):
    finance_target_state(benchmark_case)


@pytest.mark.parametrize(
  "benchmark_case",
  [
    replace(resolve_case("tm-sem-101"), expected_state_ids=()),
    replace(resolve_case("tm-sem-101"), expected_state_ids=("TM-S999",)),
    replace(resolve_case("tm-sem-101"), expected_routes=("/tasks/active",)),
  ],
)
def test_task_manager_state_resolution_rejects_missing_or_conflicting_identity(
  benchmark_case,
):
  with pytest.raises(CaseConfigurationError):
    task_manager_target_state(benchmark_case)


@pytest.mark.parametrize(
  ("case_id", "clean_profile"),
  [
    ("co-sem-052", "checkout-clean-v1"),
    ("bs-sem-155", "booking-clean"),
    ("cp-sem-001", "course-portal-clean"),
    ("fp-sem-001", "finance-portal-clean"),
    ("tm-sem-101", None),
  ],
)
def test_profile_mode_resolves_authoritative_profiles(case_id, clean_profile):
  benchmark_case = resolve_case(case_id)

  assert profile_for_mode(benchmark_case, "seeded") == benchmark_case.executable_profile
  assert profile_for_mode(benchmark_case, "clean") == clean_profile


def test_missing_clean_profile_configuration_is_rejected():
  benchmark_case = replace(
    resolve_case("tm-sem-101"),
    clean_profile_configured=False,
  )

  with pytest.raises(CaseConfigurationError, match="no clean benchmark profile"):
    profile_for_mode(benchmark_case, "clean")


def test_invalid_launch_mode_is_rejected():
  with pytest.raises(InvalidLaunchModeError, match="Unsupported launch mode"):
    profile_for_mode(resolve_case("cp-sem-001"), "arbitrary-profile")


def test_clean_null_profile_remains_explicit_in_session_payload():
  payload = SessionStatus(
    state="running",
    case_id="tm-sem-101",
    profile=None,
    mode="clean",
    url="http://127.0.0.1:4000/tasks",
  ).to_dict()

  assert "profile" in payload
  assert payload["profile"] is None


def test_session_rejects_planned_case(planned_benchmark_case):
  session = BenchmarkExplorerSession(skip_build=True, variant_runner=_fake_runner)

  with pytest.raises(CaseNotLaunchableError):
    session.open_case(planned_benchmark_case)


def test_session_rejects_unsupported_app():
  benchmark_case = BenchmarkCase(
    case_id="unsupported-sem-001",
    violation_type="link-text-mismatch",
    app="unsupported-spa",
    status="implemented",
    short_description="Booking fixture",
    pattern="fixture",
    tier="hard",
    baseline="Correct baseline.",
    mutation="Incorrect mutation.",
    why_unambiguous="The application source is unavailable.",
    interaction_path="Initial state",
    evidence_state="initial",
    notes="",
    executable_configuration=ExecutableConfiguration(
      configuration_id="unsupported-sem-001",
      app="unsupported-spa",
      seed_ids=("unsupported-sem-001",),
      status="implemented",
    ),
    clean_profile="unsupported-clean",
    clean_profile_configured=True,
  )
  session = BenchmarkExplorerSession(skip_build=True, variant_runner=_fake_runner)

  with pytest.raises(UnsupportedAppError):
    session.open_case(benchmark_case)


def test_booking_case_without_registry_route_reports_configuration_error():
  benchmark_case = BenchmarkCase(
    case_id="bs-sem-900",
    violation_type="link-text-mismatch",
    app="booking-scheduler",
    status="implemented",
    short_description="Booking fixture",
    pattern="fixture",
    tier="hard",
    baseline="Correct baseline.",
    mutation="Incorrect mutation.",
    why_unambiguous="Route metadata is required for faithful state setup.",
    interaction_path="Initial state",
    evidence_state="initial",
    notes="",
    executable_configuration=ExecutableConfiguration(
      configuration_id="booking-bs-sem-900",
      app="booking-scheduler",
      seed_ids=("bs-sem-900",),
      status="implemented",
    ),
  )

  with pytest.raises(CaseConfigurationError, match="exactly one expected route"):
    booking_target_state(benchmark_case)

  session = BenchmarkExplorerSession(skip_build=True)
  with pytest.raises(LaunchError, match="exactly one expected route"):
    session.open_case(benchmark_case)
  assert session.status().state == "error"
  assert session.stop().state == "idle"


def test_session_records_launch_failure_and_can_stop_after_error():
  async def failing_runner(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    raise RuntimeError("launch failed")

  session = BenchmarkExplorerSession(skip_build=True, variant_runner=failing_runner)

  with pytest.raises(LaunchError, match="launch failed"):
    session.open_case(resolve_case("co-sem-052"))

  error_status = session.status()
  assert error_status.state == "error"
  assert error_status.case_id == "co-sem-052"
  assert error_status.message == "launch failed"
  assert session.stop().state == "idle"


def test_session_clears_active_reference_when_running_variant_fails():
  allow_failure = threading.Event()

  async def failing_after_ready_runner(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    on_ready(
      SessionStatus(
        state="running",
        case_id=benchmark_case.case_id,
        profile=profile,
        url="http://127.0.0.1:4000/failure",
      )
    )
    while not allow_failure.is_set():
      await asyncio.sleep(0.01)
    raise RuntimeError("runner stopped unexpectedly")

  session = BenchmarkExplorerSession(
    skip_build=True,
    variant_runner=failing_after_ready_runner,
  )

  assert session.open_case(resolve_case("fp-sem-001")).state == "running"
  allow_failure.set()
  deadline = time.monotonic() + 1
  while session.status().state != "error" and time.monotonic() < deadline:
    time.sleep(0.01)

  assert session.status().state == "error"
  assert session._active is None
  assert session.stop().state == "idle"


def test_session_startup_timeout_stops_unready_runner_and_clears_active_session():
  async def unready_runner(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    while not stop_event.is_set():
      await asyncio.sleep(0.01)

  session = BenchmarkExplorerSession(
    skip_build=True,
    startup_timeout=0.02,
    shutdown_timeout=1,
    variant_runner=unready_runner,
  )

  with pytest.raises(LaunchError, match="Timed out starting"):
    session.open_case(resolve_case("cp-sem-001"))

  assert session.status().state == "idle"
  assert session.stop().state == "idle"


def test_noncooperative_startup_timeout_retains_ownership_until_cleanup_finishes():
  runner_calls = 0
  late_ready_attempted = threading.Event()

  async def noncooperative_runner(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    nonlocal runner_calls
    runner_calls += 1
    if runner_calls == 1:
      await asyncio.sleep(0.25)
      on_ready(
        SessionStatus(
          state="running",
          case_id=benchmark_case.case_id,
          profile=profile,
          url="http://127.0.0.1:4000/late-ready",
        )
      )
      late_ready_attempted.set()
      return
    on_ready(
      SessionStatus(
        state="running",
        case_id=benchmark_case.case_id,
        profile=profile,
        url="http://127.0.0.1:4000/recovered",
      )
    )
    await asyncio.to_thread(stop_event.wait)

  session = BenchmarkExplorerSession(
    skip_build=True,
    startup_timeout=0.01,
    shutdown_timeout=0.01,
    variant_runner=noncooperative_runner,
  )

  with pytest.raises(LaunchError, match="Cleanup is still in progress"):
    session.open_case(resolve_case("fp-sem-001"))

  active = session._active
  assert active is not None
  assert active.thread.is_alive()
  assert active.stop_event.is_set()
  assert session.status().state == "cleanup_pending"

  with pytest.raises(LaunchError, match="Cleanup is still in progress"):
    session.stop()
  with pytest.raises(LaunchError, match="Cleanup is still in progress"):
    session.stop()
  with pytest.raises(LaunchError, match="Cleanup is still in progress"):
    session.open_case(resolve_case("cp-sem-001"))
  assert runner_calls == 1

  assert active.done_event.wait(timeout=1)
  active.thread.join(timeout=1)
  assert late_ready_attempted.is_set()
  assert not active.thread.is_alive()
  assert session._active is None
  assert session.status().state == "idle"

  assert session.open_case(resolve_case("cp-sem-001")).state == "running"
  assert runner_calls == 2
  assert session.stop().state == "idle"


def test_startup_timeout_before_resource_creation_prevents_late_creation():
  created_resources: list[str] = []

  async def delayed_creation_runner(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    await asyncio.sleep(0.05)
    if stop_event.is_set():
      return
    created_resources.append(benchmark_case.case_id)

  session = BenchmarkExplorerSession(
    skip_build=True,
    startup_timeout=0.01,
    shutdown_timeout=0.01,
    variant_runner=delayed_creation_runner,
  )

  with pytest.raises(LaunchError, match="Cleanup is still in progress"):
    session.open_case(resolve_case("cp-sem-001"))
  active = session._active
  assert active is not None
  assert active.done_event.wait(timeout=1)
  active.thread.join(timeout=1)

  assert created_resources == []
  assert session._active is None
  assert session.status().state == "idle"


def test_startup_timeout_preserves_owned_process_until_runner_cleans_it():
  owned_process: subprocess.Popen[str] | None = None
  owned_started = threading.Event()
  unrelated_process = subprocess.Popen(
    [sys.executable, "-c", "import time; time.sleep(30)"],
    text=True,
  )

  async def process_owning_runner(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    nonlocal owned_process
    owned_process = subprocess.Popen(
      [sys.executable, "-c", "import time; time.sleep(30)"],
      text=True,
    )
    owned_started.set()
    try:
      await asyncio.sleep(0.25)
    finally:
      owned_process.terminate()
      try:
        owned_process.wait(timeout=2)
      except subprocess.TimeoutExpired:
        owned_process.kill()
        owned_process.wait(timeout=2)

  session = BenchmarkExplorerSession(
    skip_build=True,
    startup_timeout=0.01,
    shutdown_timeout=0.01,
    variant_runner=process_owning_runner,
  )
  try:
    with pytest.raises(LaunchError, match="Cleanup is still in progress"):
      session.open_case(resolve_case("fp-sem-001"))
    assert owned_started.wait(timeout=1)
    assert owned_process is not None and owned_process.poll() is None
    assert unrelated_process.poll() is None
    active = session._active
    assert active is not None
    assert active.done_event.wait(timeout=1)
    active.thread.join(timeout=1)
    assert owned_process.poll() is not None
    assert unrelated_process.poll() is None
    assert session._active is None
    assert session.status().state == "idle"
  finally:
    if owned_process is not None and owned_process.poll() is None:
      owned_process.kill()
      owned_process.wait(timeout=2)
    if unrelated_process.poll() is None:
      unrelated_process.kill()
      unrelated_process.wait(timeout=2)


def test_session_passes_controlled_support_case_to_runner():
  opened_cases: list[str] = []

  async def fake_runner(
    benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
  ):
    opened_cases.append(benchmark_case.case_id)
    await _fake_runner(
      benchmark_case, profile, skip_build, headless, stop_event, on_ready, logger
    )

  session = BenchmarkExplorerSession(skip_build=True, variant_runner=fake_runner)

  status = session.open_case(resolve_case("co-sem-027"))

  assert status.case_id == "co-sem-027"
  assert opened_cases == ["co-sem-027"]
  assert session.shutdown().state == "idle"
