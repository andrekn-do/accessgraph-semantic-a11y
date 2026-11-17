from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.analysis.evaluation.benchmark_registry import load_benchmark_registry


REPO_ROOT = Path(__file__).resolve().parents[2]
CASE_TRACKER = REPO_ROOT / "benchmarks" / "case-tracker.csv"
BENCHMARK_REGISTRY = (
  REPO_ROOT / "benchmarks" / "registry" / "benchmark-case-registry.json"
)
EXTENSION_CASE_TRACKER = (
  REPO_ROOT / "extension" / "benchmarks" / "case-tracker-extension.csv"
)
COURSE_REGISTRY = (
  REPO_ROOT / "extension" / "registry" / "course-portal"
  / "benchmark-case-registry.json"
)
FINANCE_REGISTRY = (
  REPO_ROOT / "extension" / "registry" / "finance-portal"
  / "benchmark-case-registry.json"
)
TASK_MANAGER_REGISTRY = (
  REPO_ROOT / "extension" / "registry" / "task-manager"
  / "benchmark-case-registry.json"
)

TRACKER_PATHS = (CASE_TRACKER, EXTENSION_CASE_TRACKER)
APP_REGISTRY_PATHS = {
  "checkout": BENCHMARK_REGISTRY,
  "booking-scheduler": BENCHMARK_REGISTRY,
  "course-portal": COURSE_REGISTRY,
  "finance-portal": FINANCE_REGISTRY,
  "task-manager": TASK_MANAGER_REGISTRY,
}
APP_CLEAN_PROFILES: dict[str, str | None] = {
  "checkout": "checkout-clean-v1",
  "booking-scheduler": "booking-clean",
  "course-portal": "course-portal-clean",
  "finance-portal": "finance-portal-clean",
  "task-manager": None,
}

LAUNCHABLE_STATUSES = frozenset({"implemented", "accepted"})
TRACKER_APP_TO_REGISTRY_APP = {
  "checkout": "checkout-flow",
}

TRACKER_FIELDS = (
  "case_id",
  "violation_type",
  "app",
  "short_description",
  "pattern",
  "tier",
  "baseline",
  "mutation",
  "why_unambiguous",
  "interaction_path",
  "evidence_state",
  "status",
  "notes",
)


class CaseMetadataError(Exception):
  """Base error for expected benchmark metadata issues."""


class UnknownBenchmarkCaseError(CaseMetadataError):
  def __init__(self, case_id: str, available_case_ids: list[str]) -> None:
    self.case_id = case_id
    self.available_case_ids = available_case_ids
    super().__init__(f"Unknown benchmark case: {case_id}")


class CaseConfigurationError(CaseMetadataError):
  """Raised when tracker and registry metadata disagree."""


@dataclass(frozen=True)
class ExecutableConfiguration:
  configuration_id: str
  app: str
  seed_ids: tuple[str, ...]
  status: str


@dataclass(frozen=True)
class ExpectedStateMetadata:
  routes: tuple[str, ...] = ()
  canonical_state_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class BenchmarkCase:
  case_id: str
  violation_type: str
  app: str
  status: str
  short_description: str
  pattern: str
  tier: str
  baseline: str
  mutation: str
  why_unambiguous: str
  interaction_path: str
  evidence_state: str
  notes: str
  executable_configuration: ExecutableConfiguration | None = None
  clean_profile: str | None = None
  clean_profile_configured: bool = False
  expected_routes: tuple[str, ...] = ()
  expected_state_ids: tuple[str, ...] = ()

  @property
  def executable_profile(self) -> str | None:
    if self.executable_configuration is None:
      return None
    return self.executable_configuration.configuration_id

  @property
  def registry_app(self) -> str | None:
    if self.executable_configuration is None:
      return None
    return self.executable_configuration.app

  @property
  def initial_route(self) -> str | None:
    if len(self.expected_routes) != 1:
      return None
    return self.expected_routes[0]

  @property
  def canonical_state_id(self) -> str | None:
    if len(self.expected_state_ids) != 1:
      return None
    return self.expected_state_ids[0]

  @property
  def is_launchable(self) -> bool:
    return (
      self.status in LAUNCHABLE_STATUSES
      and self.executable_configuration is not None
    )


def resolve_case(
  case_id: str,
  *,
  tracker_path: Path | None = None,
  registry_path: Path | None = None,
) -> BenchmarkCase:
  tracker_rows = load_tracker_cases(tracker_path)
  row = tracker_rows.get(case_id)
  if row is None:
    raise UnknownBenchmarkCaseError(case_id, sorted(tracker_rows))

  selected_registry = registry_path or APP_REGISTRY_PATHS.get(row["app"])
  configurations = (
    load_executable_configurations(selected_registry)
    if selected_registry is not None
    else {}
  )
  expected_states = (
    load_expected_case_states(selected_registry)
    if selected_registry is not None
    else {}
  )
  return _build_benchmark_case(
    row,
    executable_configuration=configurations.get(case_id),
    expected_state=expected_states.get(case_id, ExpectedStateMetadata()),
  )


def load_benchmark_cases() -> dict[str, BenchmarkCase]:
  tracker_rows = load_tracker_cases()
  configurations = load_executable_configurations()
  expected_states = load_expected_case_states()
  return {
    case_id: _build_benchmark_case(
      row,
      executable_configuration=configurations.get(case_id),
      expected_state=expected_states.get(case_id, ExpectedStateMetadata()),
    )
    for case_id, row in tracker_rows.items()
  }


def _build_benchmark_case(
  row: dict[str, str],
  *,
  executable_configuration: ExecutableConfiguration | None,
  expected_state: ExpectedStateMetadata,
) -> BenchmarkCase:
  case_id = row["case_id"]
  if executable_configuration is not None:
    _validate_tracker_registry_consistency(
      case_id=case_id,
      tracker_app=row["app"],
      executable_configuration=executable_configuration,
    )

  return BenchmarkCase(
    case_id=row["case_id"],
    violation_type=row["violation_type"],
    app=row["app"],
    status=row["status"],
    short_description=row["short_description"],
    pattern=row["pattern"],
    tier=row["tier"],
    baseline=row["baseline"],
    mutation=row["mutation"],
    why_unambiguous=row["why_unambiguous"],
    interaction_path=row["interaction_path"],
    evidence_state=row["evidence_state"],
    notes=row["notes"],
    executable_configuration=executable_configuration,
    clean_profile=APP_CLEAN_PROFILES.get(row["app"]),
    clean_profile_configured=row["app"] in APP_CLEAN_PROFILES,
    expected_routes=expected_state.routes,
    expected_state_ids=expected_state.canonical_state_ids,
  )


def load_tracker_cases(
  path: Path | None = None,
  *,
  tracker_paths: tuple[Path, ...] | None = None,
) -> dict[str, dict[str, str]]:
  if path is not None and tracker_paths is not None:
    raise ValueError("Use path or tracker_paths, not both.")
  selected_paths = tracker_paths or ((path,) if path is not None else TRACKER_PATHS)
  rows: dict[str, dict[str, str]] = {}
  owners: dict[str, Path] = {}
  for tracker_path in selected_paths:
    for case_id, row in _load_tracker_file(tracker_path).items():
      existing_owner = owners.get(case_id)
      if existing_owner is not None:
        raise CaseMetadataError(
          f"Duplicate benchmark case ID {case_id} in trackers "
          f"{existing_owner} and {tracker_path}"
        )
      rows[case_id] = row
      owners[case_id] = tracker_path
  return rows


def _load_tracker_file(path: Path) -> dict[str, dict[str, str]]:
  with path.open("r", encoding="utf-8", newline="") as handle:
    reader = csv.DictReader(handle)
    fieldnames = set(reader.fieldnames or [])
    missing = [field for field in TRACKER_FIELDS if field not in fieldnames]
    if missing:
      raise CaseMetadataError(
        f"Tracker is missing required columns in {path}: {', '.join(missing)}"
      )

    rows: dict[str, dict[str, str]] = {}
    for row in reader:
      case_id = (row.get("case_id") or "").strip()
      if not case_id:
        raise CaseMetadataError(f"Tracker row without case_id in {path}")
      if case_id in rows:
        raise CaseMetadataError(f"Duplicate benchmark case ID in tracker: {case_id}")
      rows[case_id] = {
        field: (row.get(field) or "").strip()
        for field in TRACKER_FIELDS
      }
  return rows


def load_executable_configurations(
  path: Path | None = None,
) -> dict[str, ExecutableConfiguration]:
  by_case_id: dict[str, ExecutableConfiguration] = {}
  for registry_path in _selected_registry_paths(path):
    registry = _read_registry(registry_path)
    configurations = registry.get("seeded_configurations")
    if not isinstance(configurations, list):
      raise CaseMetadataError(
        f"Registry has no seeded_configurations list: {registry_path}"
      )
    for raw_configuration in configurations:
      if not isinstance(raw_configuration, dict):
        continue
      configuration = _parse_configuration(raw_configuration)
      for seed_id in configuration.seed_ids:
        existing = by_case_id.get(seed_id)
        if existing is not None:
          raise CaseConfigurationError(
            "Multiple registry seeded configurations include "
            f"{seed_id}: {existing.configuration_id}, "
            f"{configuration.configuration_id}"
          )
        by_case_id[seed_id] = configuration
  return by_case_id


def load_expected_case_routes(
  path: Path | None = None,
) -> dict[str, tuple[str, ...]]:
  return {
    case_id: metadata.routes
    for case_id, metadata in load_expected_case_states(path).items()
    if metadata.routes
  }


def load_expected_case_state_ids(
  path: Path | None = None,
) -> dict[str, tuple[str, ...]]:
  return {
    case_id: metadata.canonical_state_ids
    for case_id, metadata in load_expected_case_states(path).items()
    if metadata.canonical_state_ids
  }


def load_expected_case_states(
  path: Path | None = None,
) -> dict[str, ExpectedStateMetadata]:
  states_by_case_id: dict[str, ExpectedStateMetadata] = {}
  for registry_path in _selected_registry_paths(path):
    registry = _read_registry(registry_path)
    variants = registry.get("variants")
    if not isinstance(variants, list):
      continue
    raw_route_state_ids = registry.get("benchmark_state_ids_by_route")
    route_state_ids = (
      raw_route_state_ids if isinstance(raw_route_state_ids, dict) else {}
    )
    for raw_variant in variants:
      parsed = _parse_expected_state(raw_variant, route_state_ids)
      if parsed is None:
        continue
      case_id, metadata = parsed
      existing = states_by_case_id.get(case_id)
      if existing is not None and existing != metadata:
        raise CaseConfigurationError(
          f"Multiple registries define different expected states for {case_id}."
        )
      states_by_case_id[case_id] = metadata
  return states_by_case_id


def _selected_registry_paths(path: Path | None) -> tuple[Path, ...]:
  if path is not None:
    return (path,)
  return tuple(dict.fromkeys(APP_REGISTRY_PATHS.values()))


def _parse_expected_state(
  raw_variant: object,
  route_state_ids: dict[str, Any],
) -> tuple[str, ExpectedStateMetadata] | None:
  if not isinstance(raw_variant, dict):
    return None
  case_id = raw_variant.get("variant_id")
  expected_state = raw_variant.get("expected_state")
  if not isinstance(case_id, str) or not isinstance(expected_state, dict):
    return None
  raw_routes = expected_state.get("routes")
  routes = tuple(
    route for route in (raw_routes if isinstance(raw_routes, list) else [])
    if isinstance(route, str) and route.startswith("/")
  )
  raw_state_ids = expected_state.get("benchmark_state_ids")
  state_ids = tuple(
    state_id
    for state_id in (raw_state_ids if isinstance(raw_state_ids, list) else [])
    if isinstance(state_id, str) and state_id
  )
  if not state_ids and routes:
    state_ids = tuple(
      state_id
      for route in routes
      if isinstance((state_id := route_state_ids.get(route)), str)
      and state_id
    )
  if not routes and not state_ids:
    return None
  return case_id, ExpectedStateMetadata(
    routes=routes,
    canonical_state_ids=state_ids,
  )


def _parse_configuration(data: dict[str, Any]) -> ExecutableConfiguration:
  configuration_id = data.get("configuration_id")
  app = data.get("app")
  seed_ids = data.get("seed_ids")
  status = data.get("status")
  if (
    not isinstance(configuration_id, str)
    or not configuration_id
    or not isinstance(app, str)
    or not app
    or not isinstance(seed_ids, list)
  ):
    raise CaseConfigurationError(
      "Registry seeded configuration is missing configuration_id, app, or seed_ids."
    )
  parsed_seed_ids = tuple(str(seed_id) for seed_id in seed_ids if str(seed_id))
  if not parsed_seed_ids:
    raise CaseConfigurationError(
      f"Registry seeded configuration {configuration_id!r} has no seed_ids."
    )
  return ExecutableConfiguration(
    configuration_id=configuration_id,
    app=app,
    seed_ids=parsed_seed_ids,
    status=str(status or ""),
  )


def _read_registry(path: Path) -> dict[str, Any]:
  try:
    return load_benchmark_registry(path)
  except (OSError, ValueError) as exc:
    raise CaseMetadataError(f"Registry could not be loaded: {path}") from exc


def _validate_tracker_registry_consistency(
  *,
  case_id: str,
  tracker_app: str,
  executable_configuration: ExecutableConfiguration,
) -> None:
  expected_registry_app = TRACKER_APP_TO_REGISTRY_APP.get(tracker_app, tracker_app)
  if executable_configuration.app != expected_registry_app:
    raise CaseConfigurationError(
      f"Case {case_id} tracker app {tracker_app!r} maps to "
      f"{expected_registry_app!r}, but registry configuration "
      f"{executable_configuration.configuration_id!r} uses "
      f"{executable_configuration.app!r}."
    )
