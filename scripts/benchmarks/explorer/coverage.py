from __future__ import annotations

import csv
import io
import json
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping

from extension.tools.current_policy_validation import (
  DEFAULT_PLAN,
  build_combined_manifest,
)
from scripts.benchmarks.case_metadata import (
  APP_REGISTRY_PATHS,
  REPO_ROOT,
  CaseMetadataError,
  load_tracker_cases,
)
from src.analysis.evaluation.benchmark_registry import load_benchmark_registry


TAXONOMY_PATH = REPO_ROOT / "SEMANTIC_VIOLATION_TAXONOMY.json"
IMPLEMENTED_STATUSES = frozenset({"implemented", "accepted"})
TRACKER_STATUSES = frozenset({
  "implemented", "accepted", "planned", "blocked", "rejected",
})
PREFERRED_APP_ORDER = (
  "checkout",
  "booking-scheduler",
  "task-manager",
  "course-portal",
  "finance-portal",
)
ALLOWED_APPLICATIONS = frozenset(APP_REGISTRY_PATHS)
APP_ORDER = tuple(
  app for app in PREFERRED_APP_ORDER if app in ALLOWED_APPLICATIONS
) + tuple(sorted(ALLOWED_APPLICATIONS - frozenset(PREFERRED_APP_ORDER)))
APP_LABELS = {
  "checkout": "Checkout",
  "booking-scheduler": "Booking Scheduler",
  "task-manager": "Task Manager",
  "course-portal": "Course Portal",
  "finance-portal": "Finance Portal",
}
STATUS_ORDER = ("implemented", "planned", "blocked", "rejected")
GRAPH_CONTEXT_VALUES = frozenset({
  "not_required",
  "helpful_not_required",
  "required",
  "required_destination_state_evidence",
})
GRAPH_REQUIRED_VALUES = frozenset({
  "required", "required_destination_state_evidence",
})


class CoverageDataError(ValueError):
  """Raised when authoritative coverage inputs cannot be reconciled."""


def load_coverage_payload() -> dict[str, Any]:
  try:
    tracker_rows = load_tracker_cases()
  except (CaseMetadataError, OSError, UnicodeDecodeError) as exc:
    raise CoverageDataError(
      "Benchmark tracker metadata could not be validated."
    ) from exc
  taxonomy = _read_taxonomy(TAXONOMY_PATH)
  accepted_case_ids = load_accepted_current_policy_case_ids()
  graph_context = load_graph_context_by_case()
  return build_coverage_payload(
    tracker_rows,
    taxonomy,
    accepted_case_ids,
    graph_context,
  )


def load_accepted_current_policy_case_ids() -> frozenset[str]:
  try:
    plan = json.loads(DEFAULT_PLAN.read_text(encoding="utf-8"))
    manifest = build_combined_manifest(plan)
  except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
    raise CoverageDataError(
      "Accepted current-policy metadata could not be validated."
    ) from exc
  return frozenset(item["case_id"] for item in manifest["cases"])


def load_graph_context_by_case() -> dict[str, str]:
  result: dict[str, str] = {}
  for registry_path in dict.fromkeys(APP_REGISTRY_PATHS.values()):
    try:
      registry = load_benchmark_registry(registry_path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
      source = registry_path.relative_to(REPO_ROOT).as_posix()
      raise CoverageDataError(
        f"Benchmark registry metadata could not be validated: {source}."
      ) from exc
    for variant in registry.get("variants", []):
      if not isinstance(variant, dict):
        continue
      case_id = variant.get("variant_id")
      if not isinstance(case_id, str) or not case_id:
        continue
      if "graph_context_needed" not in variant:
        continue
      graph_context = variant["graph_context_needed"]
      _validate_graph_context_value(case_id, graph_context)
      existing = result.get(case_id)
      if existing is not None and existing != graph_context:
        raise CoverageDataError(
          f"Conflicting graph-context values for {case_id}: "
          f"{existing!r} and {graph_context!r}."
        )
      result[case_id] = graph_context
  return result


def build_coverage_payload(
  tracker_rows: Mapping[str, Mapping[str, str]],
  taxonomy: Iterable[Mapping[str, Any] | str],
  accepted_case_ids: Iterable[str],
  graph_context_by_case: Mapping[str, str],
) -> dict[str, Any]:
  rows = [dict(row) for row in tracker_rows.values()]
  taxonomy_entries = _normalize_taxonomy(taxonomy)
  taxonomy_names = [entry["violation_type"] for entry in taxonomy_entries]
  accepted = frozenset(accepted_case_ids)

  _validate_tracker_rows(rows, taxonomy_names)
  row_ids = {row.get("case_id", "") for row in rows}
  if len(row_ids) != len(rows):
    raise CoverageDataError("Tracker coverage input contains duplicate case IDs.")
  rows_by_id = {row["case_id"]: row for row in rows}

  unknown_accepted = sorted(accepted - row_ids)
  if unknown_accepted:
    raise CoverageDataError(
      "Accepted current-policy cases are absent from the trackers: "
      f"{unknown_accepted}."
    )
  nonimplemented_accepted = sorted(
    case_id for case_id in accepted
    if rows_by_id[case_id].get("status") not in IMPLEMENTED_STATUSES
  )
  if nonimplemented_accepted:
    raise CoverageDataError(
      "Accepted current-policy cases are not implemented: "
      f"{nonimplemented_accepted}."
    )

  _validate_graph_context(graph_context_by_case)
  app_names = list(APP_ORDER)
  status_counts = Counter(row.get("status", "") for row in rows)
  implemented_rows = [
    row for row in rows if row.get("status") in IMPLEMENTED_STATUSES
  ]

  applications = []
  for app in app_names:
    app_rows = [row for row in rows if row.get("app") == app]
    app_counts = Counter(row.get("status", "") for row in app_rows)
    applications.append({
      "app": app,
      "label": APP_LABELS.get(app, app),
      "designs": len(app_rows),
      "implemented": sum(
        app_counts.get(status, 0) for status in IMPLEMENTED_STATUSES
      ),
      **{
        status: app_counts.get(status, 0)
        for status in STATUS_ORDER if status != "implemented"
      },
      "accepted_current_policy": sum(
        row.get("case_id") in accepted for row in app_rows
      ),
    })

  taxonomy_rows = []
  for entry in taxonomy_entries:
    violation_type = entry["violation_type"]
    family_rows = [
      row for row in rows if row.get("violation_type") == violation_type
    ]
    family_counts = Counter(row.get("status", "") for row in family_rows)
    taxonomy_rows.append({
      **entry,
      "designs": len(family_rows),
      "implemented": sum(
        family_counts.get(status, 0) for status in IMPLEMENTED_STATUSES
      ),
      **{
        status: family_counts.get(status, 0)
        for status in STATUS_ORDER if status != "implemented"
      },
      "accepted_current_policy": sum(
        row.get("case_id") in accepted for row in family_rows
      ),
    })

  matrices = {
    "implemented": _build_matrix(
      rows,
      taxonomy_entries,
      app_names,
      lambda row: row.get("status") in IMPLEMENTED_STATUSES,
    ),
    "accepted": _build_matrix(
      rows,
      taxonomy_entries,
      app_names,
      lambda row: row.get("case_id") in accepted,
    ),
  }

  interaction = Counter(row.get("evidence_state", "") for row in implemented_rows)
  missing_interaction = sorted(
    row["case_id"] for row in implemented_rows
    if row.get("evidence_state") not in {"initial", "post_interaction"}
  )
  missing_graph = sorted(
    row["case_id"] for row in implemented_rows
    if row["case_id"] not in graph_context_by_case
  )
  graph_required = sum(
    graph_context_by_case.get(row["case_id"]) in GRAPH_REQUIRED_VALUES
    for row in implemented_rows
  )

  payload = {
    "summary": {
      "designs": len(rows),
      "implemented": len(implemented_rows),
      "planned": status_counts.get("planned", 0),
      "blocked": status_counts.get("blocked", 0),
      "rejected": status_counts.get("rejected", 0),
      "taxonomy_families": len(taxonomy_entries),
      "applications": len(app_names),
      "accepted_current_policy": len(accepted),
    },
    "applications": applications,
    "taxonomy": taxonomy_rows,
    "matrix": matrices,
    "interaction": {
      "available": not missing_interaction,
      "initial": interaction.get("initial", 0),
      "post_interaction": interaction.get("post_interaction", 0),
      "missing_case_ids": missing_interaction,
    },
    "graph_context": {
      "available": not missing_graph,
      "required": graph_required,
      "not_required": len(implemented_rows) - graph_required - len(missing_graph),
      "missing_case_ids": missing_graph,
    },
    "accepted_case_ids": sorted(accepted),
    "sources": {
      "trackers": [
        "benchmarks/case-tracker.csv",
        "extension/benchmarks/case-tracker-extension.csv",
      ],
      "taxonomy": "SEMANTIC_VIOLATION_TAXONOMY.json",
      "accepted_policy": str(DEFAULT_PLAN.relative_to(REPO_ROOT)).replace("\\", "/"),
      "registries": sorted({
        str(path.relative_to(REPO_ROOT)).replace("\\", "/")
        for path in APP_REGISTRY_PATHS.values()
      }),
    },
  }
  _validate_reconciliation(payload)
  return payload


def coverage_csv(payload: Mapping[str, Any], report: str) -> str:
  buffer = io.StringIO(newline="")
  if report == "applications":
    fields = (
      "app", "label", "designs", "implemented", "planned", "blocked",
      "rejected", "accepted_current_policy",
    )
    rows = payload["applications"]
  elif report == "taxonomy":
    fields = (
      "violation_type", "guidelines", "impact", "designs", "implemented",
      "planned", "blocked", "rejected", "accepted_current_policy",
    )
    rows = payload["taxonomy"]
  else:
    raise CoverageDataError(f"Unknown coverage CSV report: {report}")
  writer = csv.DictWriter(buffer, fieldnames=fields, extrasaction="ignore")
  writer.writeheader()
  writer.writerows(rows)
  return buffer.getvalue()


def _read_taxonomy(path: Path) -> list[dict[str, Any]]:
  try:
    value = json.loads(path.read_text(encoding="utf-8"))
  except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
    raise CoverageDataError(
      "Semantic violation taxonomy metadata could not be validated."
    ) from exc
  if not isinstance(value, list):
    raise CoverageDataError("Semantic violation taxonomy must be a list.")
  if not all(isinstance(item, dict) for item in value):
    raise CoverageDataError("Every taxonomy entry must be an object.")
  return value


def _normalize_taxonomy(
  taxonomy: Iterable[Mapping[str, Any] | str],
) -> list[dict[str, Any]]:
  result = []
  seen = set()
  for item in taxonomy:
    if isinstance(item, str):
      entry = {"violation_type": item, "guidelines": "", "impact": ""}
    elif isinstance(item, Mapping):
      name = item.get("violation_type") or item.get("violation_name")
      entry = {
        "violation_type": name,
        "guidelines": item.get("guidelines", ""),
        "impact": item.get("impact", ""),
      }
    else:
      raise CoverageDataError("Every taxonomy entry must be an object or name.")
    name = entry["violation_type"]
    if not isinstance(name, str) or not name:
      raise CoverageDataError("Taxonomy entry is missing a violation type.")
    if name in seen:
      raise CoverageDataError(f"Duplicate taxonomy family: {name}")
    seen.add(name)
    result.append(entry)
  return result


def _build_matrix(
  rows: list[dict[str, str]],
  taxonomy: list[dict[str, Any]],
  app_names: list[str],
  include: Any,
) -> dict[str, Any]:
  matrix_rows = []
  for entry in taxonomy:
    violation_type = entry["violation_type"]
    cells = []
    for app in app_names:
      case_ids = sorted(
        row["case_id"] for row in rows
        if row.get("violation_type") == violation_type
        and row.get("app") == app
        and include(row)
      )
      cells.append({"app": app, "count": len(case_ids), "case_ids": case_ids})
    matrix_rows.append({"violation_type": violation_type, "cells": cells})
  return {
    "apps": [
      {"app": app, "label": APP_LABELS.get(app, app)} for app in app_names
    ],
    "rows": matrix_rows,
  }


def _validate_tracker_rows(
  rows: list[dict[str, str]],
  taxonomy_names: list[str],
) -> None:
  allowed_taxonomy = frozenset(taxonomy_names)
  for row in rows:
    case_id = row.get("case_id", "")
    if not case_id:
      raise CoverageDataError("Tracker coverage input contains a row without case_id.")
    status = row.get("status", "")
    if status not in TRACKER_STATUSES:
      raise CoverageDataError(
        f"Case {case_id} has invalid status {status!r}."
      )
    app = row.get("app", "")
    if app not in ALLOWED_APPLICATIONS:
      raise CoverageDataError(
        f"Case {case_id} has invalid application {app!r}."
      )
    violation_type = row.get("violation_type", "")
    if violation_type not in allowed_taxonomy:
      raise CoverageDataError(
        f"Case {case_id} has invalid taxonomy family {violation_type!r}."
      )


def _validate_graph_context(graph_context_by_case: Mapping[str, str]) -> None:
  for case_id, value in graph_context_by_case.items():
    _validate_graph_context_value(case_id, value)


def _validate_graph_context_value(case_id: str, value: object) -> None:
  if not isinstance(value, str) or value not in GRAPH_CONTEXT_VALUES:
    raise CoverageDataError(
      f"Case {case_id} has invalid graph_context_needed value {value!r}."
    )


def _validate_reconciliation(payload: Mapping[str, Any]) -> None:
  summary = payload["summary"]
  designs = summary["designs"]
  expected_status_total = sum(summary[status] for status in STATUS_ORDER)
  _require_equal("status totals", expected_status_total, designs)

  applications = payload["applications"]
  taxonomy = payload["taxonomy"]
  for dimension, values in (
    ("application", applications),
    ("taxonomy", taxonomy),
  ):
    _require_equal(
      f"{dimension} design totals",
      sum(item["designs"] for item in values),
      designs,
    )
    for status in STATUS_ORDER:
      _require_equal(
        f"{dimension} {status} totals",
        sum(item[status] for item in values),
        summary[status],
      )
    _require_equal(
      f"{dimension} accepted-policy totals",
      sum(item["accepted_current_policy"] for item in values),
      summary["accepted_current_policy"],
    )

  for measure, expected in (
    ("implemented", summary["implemented"]),
    ("accepted", summary["accepted_current_policy"]),
  ):
    matrix_total = sum(
      cell["count"]
      for row in payload["matrix"][measure]["rows"]
      for cell in row["cells"]
    )
    _require_equal(f"{measure} matrix total", matrix_total, expected)


def _require_equal(label: str, actual: int, expected: int) -> None:
  if actual != expected:
    raise CoverageDataError(
      f"Coverage {label} do not reconcile: {actual} != {expected}."
    )
