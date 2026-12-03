"""Acquire and verify independent clean graph-destination references."""
from __future__ import annotations

import asyncio
import hashlib
import json
import subprocess
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator
from urllib.parse import urlsplit

from extension.tools.artifact_isolation import (
  DestinationInvariant,
  DomFact,
  IsolationContract,
  Status,
  TransitionSide,
  contract_from_dict,
  normalized_url_identity,
  url_matches_expected,
  validate_destination_reference,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
COURSE_CLEAN_PROFILE = "course-portal-clean"
FINANCE_CLEAN_PROFILE = "finance-portal-clean"
CHECKOUT_CLEAN_PROFILE = "checkout-clean-v1"
CHECKOUT_LEGACY_WINDOWS_RUNNER_PATH = r"scripts\benchmarks\checkout\runner.py"
SUPPORTED_CLEAN_PROFILES = {
  "course-portal": COURSE_CLEAN_PROFILE,
  "finance-portal": FINANCE_CLEAN_PROFILE,
  "checkout-flow": CHECKOUT_CLEAN_PROFILE,
}

APPLICATION_SOURCE_REVISION_FIELDS = {
  "repository_head", "source_root", "file_count", "sha256",
}


def _canonical_json_sha256(value: Any) -> str:
  encoded = json.dumps(
    value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
  return hashlib.sha256(encoded).hexdigest()


def _application_source_revision(application: str) -> dict[str, Any]:
  """Identify the app source used to render an initialized clean reference."""
  app_root = REPOSITORY_ROOT / "extension" / "apps" / application
  if not app_root.is_dir():
    raise GraphReferenceError(f"application source directory does not exist: {app_root}")
  files = [
    path for path in (
      app_root / "index.html",
      app_root / "package.json",
      app_root / "package-lock.json",
      app_root / "vite.config.js",
    ) if path.is_file()
  ]
  files.extend(path for path in (app_root / "src").rglob("*") if path.is_file())
  files = sorted(set(files), key=lambda path: path.relative_to(app_root).as_posix())
  digest = hashlib.sha256()
  for path in files:
    relative = path.relative_to(app_root).as_posix().encode("utf-8")
    digest.update(relative)
    digest.update(b"\0")
    digest.update(path.read_bytes())
    digest.update(b"\0")
  try:
    repository_head = subprocess.run(
      ["git", "rev-parse", "HEAD"], cwd=REPOSITORY_ROOT,
      check=True, capture_output=True, text=True,
    ).stdout.strip()
  except (OSError, subprocess.CalledProcessError) as exc:
    raise GraphReferenceError(f"could not resolve application source revision: {exc}") from exc
  return {
    "repository_head": repository_head,
    "source_root": app_root.relative_to(REPOSITORY_ROOT).as_posix(),
    "file_count": len(files),
    "sha256": digest.hexdigest(),
  }


def _application_source_compatibility_errors(
  captured: Any, current: dict[str, Any],
) -> list[str]:
  """Compare source content while retaining the capture HEAD as history."""
  if not isinstance(captured, dict):
    return ["provenance application_source_revision is missing or invalid"]
  if set(captured) != APPLICATION_SOURCE_REVISION_FIELDS:
    return [
      "provenance application_source_revision must contain exactly "
      + ", ".join(sorted(APPLICATION_SOURCE_REVISION_FIELDS))
    ]
  repository_head = captured["repository_head"]
  if (not isinstance(repository_head, str) or len(repository_head) != 40
      or any(character not in "0123456789abcdef" for character in repository_head)):
    return ["provenance application_source_revision repository_head is invalid"]
  errors = []
  for field in ("source_root", "file_count", "sha256"):
    if captured[field] != current[field]:
      errors.append(
        f"provenance application_source_revision {field} "
        f"{captured[field]!r} != {current[field]!r}")
  return errors


class GraphReferenceError(ValueError):
  """Raised when a recipe or clean reference is unsafe or inconsistent."""


def _checkout_preview_url_matches(
  observed: str,
  expected: str,
  *,
  verified_preview_origin: str,
) -> bool:
  """Match one Checkout page URL while allowing only the historical preview port."""
  observed_identity = normalized_url_identity(observed)
  expected_identity = normalized_url_identity(expected)
  preview_identity = normalized_url_identity(verified_preview_origin)
  if preview_identity[0] != "absolute" or preview_identity[4:] != ("/", "", ""):
    raise ValueError("verified Checkout preview origin must be an absolute origin URL")
  if observed_identity[0] != "absolute":
    return False
  if observed_identity[1:4] != preview_identity[1:4]:
    return False
  if expected_identity[0] == "absolute":
    if expected_identity[1:3] != preview_identity[1:3]:
      return False
  return observed_identity[4:] == expected_identity[4:]


def _read_json(path: Path) -> dict[str, Any]:
  return json.loads(path.read_text(encoding="utf-8"))


def _required_string(data: dict[str, Any], key: str, label: str) -> str:
  value = data.get(key)
  if not isinstance(value, str) or not value.strip():
    raise GraphReferenceError(f"{label}.{key} must be a nonempty string")
  return value.strip()


def _required_object(data: dict[str, Any], key: str, label: str) -> dict[str, Any]:
  value = data.get(key)
  if not isinstance(value, dict):
    raise GraphReferenceError(f"{label}.{key} must be an object")
  return value


def _canonical_state(data: dict[str, Any], key: str, label: str) -> str | None:
  if key not in data:
    raise GraphReferenceError(f"{label}.{key} must be present")
  value = data[key]
  if value is None or value == "":
    return None
  if not isinstance(value, str) or not value.strip():
    raise GraphReferenceError(f"{label}.{key} must be a string or null")
  return value.strip()


def _safe_relative_path(value: str, label: str) -> Path:
  path = Path(value)
  if path.is_absolute() or not path.parts or ".." in path.parts:
    raise GraphReferenceError(f"{label} must be a safe relative path")
  return path


def _offline_https_response(
  item: dict[str, Any], recipe_path: Path, destination: dict[str, Any],
  trigger: dict[str, Any], label: str, application: str,
) -> dict[str, Any] | None:
  destination_url = destination.get("url")
  destination_identity = (
    normalized_url_identity(destination_url) if destination_url is not None else None)
  raw = item.get("offline_https_response")
  checkout_local_http = (
    application == "checkout-flow"
    and destination_identity is not None
    and destination_identity[:3] == ("absolute", "http", "127.0.0.1")
  )
  if (destination_identity is not None
      and destination_identity[0] == "absolute"
      and raw is None
      and not checkout_local_http):
    raise GraphReferenceError(
      f"{label} absolute destination URL requires offline_https_response")
  if raw is None:
    return None
  if not isinstance(raw, dict):
    raise GraphReferenceError(f"{label}.offline_https_response must be an object")
  expected_keys = {"url", "fixture", "content_type", "sha256"}
  if set(raw) != expected_keys:
    raise GraphReferenceError(
      f"{label}.offline_https_response must contain exactly "
      + ", ".join(sorted(expected_keys)))

  url = _required_string(raw, "url", f"{label}.offline_https_response")
  identity = normalized_url_identity(url)
  if identity[0] != "absolute" or identity[1] != "https":
    raise GraphReferenceError(
      f"{label}.offline_https_response.url must be an absolute HTTPS URL")
  if destination_url is None or not url_matches_expected(url, destination_url):
    raise GraphReferenceError(
      f"{label}.offline_https_response.url must equal destination.url")
  trigger_href = trigger.get("href")
  if not isinstance(trigger_href, str) or not url_matches_expected(trigger_href, url):
    raise GraphReferenceError(
      f"{label}.offline_https_response.url must equal trigger.href")

  fixture_value = _required_string(raw, "fixture", f"{label}.offline_https_response")
  fixture_relative = _safe_relative_path(
    fixture_value, f"{label}.offline_https_response.fixture")
  fixture_path = (recipe_path.parent / fixture_relative).resolve()
  try:
    fixture_path.relative_to(recipe_path.parent)
  except ValueError as exc:
    raise GraphReferenceError(
      f"{label}.offline_https_response.fixture escapes the recipe directory") from exc
  if not fixture_path.is_file():
    raise GraphReferenceError(
      f"{label}.offline_https_response.fixture does not exist: {fixture_path}")
  try:
    body = fixture_path.read_text(encoding="utf-8")
  except (OSError, UnicodeDecodeError) as exc:
    raise GraphReferenceError(
      f"{label}.offline_https_response.fixture is not valid UTF-8: {exc}") from exc
  content_type = _required_string(
    raw, "content_type", f"{label}.offline_https_response")
  if content_type != "text/html":
    raise GraphReferenceError(
      f"{label}.offline_https_response.content_type must be 'text/html'")
  declared_hash = _required_string(raw, "sha256", f"{label}.offline_https_response").casefold()
  if len(declared_hash) != 64 or any(character not in "0123456789abcdef" for character in declared_hash):
    raise GraphReferenceError(
      f"{label}.offline_https_response.sha256 must be a lowercase SHA-256 digest")
  observed_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
  if observed_hash != declared_hash:
    raise GraphReferenceError(
      f"{label}.offline_https_response fixture hash {observed_hash} != {declared_hash}")
  hostname = identity[2]
  authority_host = f"[{hostname}]" if ":" in hostname else hostname
  default_port = 443
  authority = (
    authority_host if identity[3] == default_port
    else f"{authority_host}:{identity[3]}")
  return {
    "url": url,
    "route_pattern": f"https://{authority}/**",
    "fixture": fixture_relative.as_posix(),
    "fixture_path": fixture_path,
    "content_type": content_type,
    "sha256": declared_hash,
    "body": body,
  }


def load_graph_reference_recipes(
  path: Path, *, resolution_root: Path | None = None,
) -> dict[str, dict[str, Any]]:
  """Load and structurally validate source-controlled clean-reference recipes."""
  try:
    recipe_path = path.resolve(strict=True)
    data = _read_json(recipe_path)
  except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError) as exc:
    raise GraphReferenceError(f"invalid graph-reference recipe file {path}: {exc}") from exc
  recipe_root = (
    resolution_root.resolve(strict=True) if resolution_root is not None
    else recipe_path.parent)
  items = data.get("recipes") if isinstance(data, dict) else None
  if not isinstance(items, list) or not items:
    raise GraphReferenceError("graph-reference recipe file must contain a nonempty recipes array")
  recipes: dict[str, dict[str, Any]] = {}
  case_sides: set[tuple[str, str]] = set()
  output_subdirs: set[Path] = set()
  for index, item in enumerate(items):
    label = f"recipe {index}"
    if not isinstance(item, dict):
      raise GraphReferenceError(f"{label} must be an object")
    reference_id = _required_string(item, "reference_id", label)
    if reference_id in recipes:
      raise GraphReferenceError(f"duplicate graph-reference recipe id: {reference_id}")
    application = _required_string(item, "application", label)
    clean_profile = _required_string(item, "clean_profile", label)
    if SUPPORTED_CLEAN_PROFILES.get(application) != clean_profile:
      raise GraphReferenceError(
        f"{label} must use clean profile {SUPPORTED_CLEAN_PROFILES.get(application)!r}")
    initial_state = item.get("initial_state")
    if initial_state is not None:
      if not isinstance(initial_state, dict):
        raise GraphReferenceError(f"{label}.initial_state must be an object")
      if application == "checkout-flow":
        raise GraphReferenceError(
          f"{label}.initial_state is not permitted for Checkout clean-reference capture")
    case_id = _required_string(item, "case_id", label)
    side = _required_string(item, "contract_invariant", label)
    if side not in {"clean", "seeded"}:
      raise GraphReferenceError(f"{label}.contract_invariant must be clean or seeded")
    case_side = (case_id, side)
    if case_side in case_sides:
      raise GraphReferenceError(
        f"duplicate graph-reference recipe case side: {case_id} {side}")
    case_sides.add(case_side)
    if not isinstance(item.get("requires_contract_declaration", True), bool):
      raise GraphReferenceError(
        f"{label}.requires_contract_declaration must be boolean")
    contract_value = _required_string(item, "contract", label)
    contract_path = (recipe_root / contract_value).resolve()
    if not contract_path.is_file():
      raise GraphReferenceError(f"{label} contract does not exist: {contract_path}")
    output_subdir = _safe_relative_path(
      _required_string(item, "output_subdir", label), f"{label}.output_subdir")
    if output_subdir in output_subdirs:
      raise GraphReferenceError(
        f"duplicate graph-reference output directory: {output_subdir}")
    output_subdirs.add(output_subdir)
    source = _required_object(item, "source", label)
    destination = _required_object(item, "destination", label)
    trigger = _required_object(item, "trigger", label)
    for key in ("runner_state", "focused_state", "route", "canonical_state", "h1"):
      _required_string(source, key, f"{label}.source")
    if application == "checkout-flow":
      from scripts.benchmarks.checkout.runner import CHECKOUT_REFERENCE_SOURCE_ACTIONS
      if source["runner_state"] not in CHECKOUT_REFERENCE_SOURCE_ACTIONS:
        raise GraphReferenceError(
          f"{label}.source.runner_state is not a supported Checkout "
          "clean-reference source state")
    for key in ("focused_state", "route", "h1"):
      _required_string(destination, key, f"{label}.destination")
    _canonical_state(destination, "canonical_state", f"{label}.destination")
    if destination.get("url") is not None:
      _required_string(destination, "url", f"{label}.destination")
    for key in ("text", "action_text"):
      _required_string(trigger, key, f"{label}.trigger")
    _action_selector(trigger)
    try:
      offline_response = _offline_https_response(
        item, recipe_root / recipe_path.name, destination, trigger, label, application)
    except ValueError as exc:
      raise GraphReferenceError(f"{label} has invalid URL identity: {exc}") from exc
    reference_invariant = _required_object(item, "reference_invariant", label)
    if not isinstance(reference_invariant.get("dom_facts"), list) or not reference_invariant["dom_facts"]:
      raise GraphReferenceError(f"{label}.reference_invariant.dom_facts must be nonempty")
    if not isinstance(reference_invariant.get("ax_fragments"), list) or not reference_invariant["ax_fragments"]:
      raise GraphReferenceError(f"{label}.reference_invariant.ax_fragments must be nonempty")
    source_invariant = _required_object(item, "source_invariant", label)
    if not isinstance(source_invariant.get("dom_facts"), list) or not source_invariant["dom_facts"]:
      raise GraphReferenceError(f"{label}.source_invariant.dom_facts must be nonempty")
    if not isinstance(source_invariant.get("ax_fragments"), list) or not source_invariant["ax_fragments"]:
      raise GraphReferenceError(f"{label}.source_invariant.ax_fragments must be nonempty")
    binding = _required_object(item, "contract_binding", label)
    if not isinstance(binding.get("dom_fact_paths"), list) or not binding["dom_fact_paths"]:
      raise GraphReferenceError(f"{label}.contract_binding.dom_fact_paths must be nonempty")
    if not isinstance(binding.get("ax_fragments"), list) or not binding["ax_fragments"]:
      raise GraphReferenceError(f"{label}.contract_binding.ax_fragments must be nonempty")
    recipe = dict(item)
    recipe["_contract_path"] = contract_path
    if offline_response is not None:
      recipe["_offline_https_response"] = offline_response
    recipes[reference_id] = recipe
  return recipes


def _reference_run_path(root: Path, recipe: dict[str, Any]) -> Path:
  root = root.resolve()
  relative = _safe_relative_path(recipe["output_subdir"], "output_subdir")
  run = (root / relative).resolve()
  try:
    run.relative_to(root)
  except ValueError as exc:
    raise GraphReferenceError(f"reference output escapes configured root: {run}") from exc
  return run


def _combined_status(*statuses: str) -> str:
  if Status.FAIL.value in statuses:
    return Status.FAIL.value
  if Status.INSUFFICIENT_EVIDENCE.value in statuses:
    return Status.INSUFFICIENT_EVIDENCE.value
  return Status.PASS.value


def _is_lower_hex(value: Any, length: int) -> bool:
  return (
    isinstance(value, str)
    and len(value) == length
    and all(character in "0123456789abcdef" for character in value)
  )


def _checkout_reference_provenance_errors(
  captured: Any,
  recipe: dict[str, Any],
) -> list[str]:
  from scripts.benchmarks.checkout.runner import (
    CHECKOUT_RUNNER_REPOSITORY_PATH,
    CHECKOUT_REFERENCE_SOURCE_ACTIONS,
    CONTROLLED_SUPPORT_ORIGIN,
    TARGETED_CLEAN_FROZEN_SOURCE,
    checkout_reference_requires_controlled_support,
  )

  if not isinstance(captured, dict):
    return ["provenance checkout_reference_acquisition is missing or invalid"]
  expected_fields = {
    "application_profile", "contract_invariant", "source_runner_state",
    "executed_actions", "reached_route", "controlled_support_origin",
    "source_and_tooling", "verified_preview_origin", "actual_source_url",
    "actual_destination_url", "destination_origin_role",
  }
  errors = []
  if set(captured) != expected_fields:
    errors.append(
      "provenance checkout_reference_acquisition fields are incomplete or unexpected")
  expected_values = {
    "application_profile": CHECKOUT_CLEAN_PROFILE,
    "contract_invariant": recipe["contract_invariant"],
    "source_runner_state": recipe["source"]["runner_state"],
    "executed_actions": list(CHECKOUT_REFERENCE_SOURCE_ACTIONS[
      recipe["source"]["runner_state"]]),
    "reached_route": recipe["source"]["route"],
    "controlled_support_origin": (
      CONTROLLED_SUPPORT_ORIGIN
      if checkout_reference_requires_controlled_support(recipe)
      else None
    ),
  }
  for key, value in expected_values.items():
    if captured.get(key) != value:
      errors.append(
        f"provenance checkout_reference_acquisition {key} "
        f"{captured.get(key)!r} != {value!r}")

  preview_origin = captured.get("verified_preview_origin")
  actual_source_url = captured.get("actual_source_url")
  actual_destination_url = captured.get("actual_destination_url")
  requires_support = checkout_reference_requires_controlled_support(recipe)
  expected_role = "controlled_support" if requires_support else "checkout_preview"
  if captured.get("destination_origin_role") != expected_role:
    errors.append(
      "provenance checkout_reference_acquisition destination_origin_role "
      f"{captured.get('destination_origin_role')!r} != {expected_role!r}")
  try:
    if not _checkout_preview_url_matches(
      actual_source_url,
      recipe["source"].get("url", recipe["source"]["route"]),
      verified_preview_origin=preview_origin,
    ):
      errors.append("provenance Checkout source URL is outside the verified preview origin")
  except (TypeError, ValueError) as exc:
    errors.append(f"provenance Checkout source URL identity is invalid: {exc}")
  destination_requirement = recipe["destination"].get("url")
  if destination_requirement is None:
    destination_requirement = recipe["destination"]["route"]
  try:
    destination_matches = (
      url_matches_expected(actual_destination_url, destination_requirement)
      if requires_support
      else _checkout_preview_url_matches(
        actual_destination_url,
        destination_requirement,
        verified_preview_origin=preview_origin,
      )
    )
  except (TypeError, ValueError) as exc:
    errors.append(f"provenance Checkout destination URL identity is invalid: {exc}")
  else:
    if not destination_matches:
      errors.append(
        "provenance Checkout destination URL does not satisfy its declared origin and route")

  source_and_tooling = captured.get("source_and_tooling")
  if not isinstance(source_and_tooling, dict):
    errors.append("provenance Checkout source_and_tooling is missing or invalid")
    return errors
  if source_and_tooling.get("reviewed_frozen_application_source") != (
    TARGETED_CLEAN_FROZEN_SOURCE
  ):
    errors.append("provenance Checkout frozen application identity is incorrect")
  if source_and_tooling.get("reviewed_application_content_match") is not True:
    errors.append("provenance Checkout application content was not verified")

  application_source = source_and_tooling.get("application_source")
  if not isinstance(application_source, dict):
    errors.append("provenance Checkout application_source is missing or invalid")
  else:
    expected_source = {
      "checkout_subtree": TARGETED_CLEAN_FROZEN_SOURCE["checkout_subtree"],
      "tracked_file_count": TARGETED_CLEAN_FROZEN_SOURCE["tracked_file_count"],
      "canonical_content_sha256": (
        TARGETED_CLEAN_FROZEN_SOURCE["canonical_content_sha256"]),
      "checkout_lockfile_sha256": TARGETED_CLEAN_FROZEN_SOURCE["lockfile_sha256"],
      "checkout_source_worktree_clean": True,
    }
    for key, value in expected_source.items():
      if application_source.get(key) != value:
        errors.append(
          f"provenance Checkout application_source {key} "
          f"{application_source.get(key)!r} != {value!r}")
    for key in ("repository_commit", "repository_tree", "checkout_subtree"):
      if not _is_lower_hex(application_source.get(key), 40):
        errors.append(f"provenance Checkout application_source {key} is invalid")
    if not isinstance(application_source.get("exact_frozen_repository_match"), bool):
      errors.append(
        "provenance Checkout application_source exact_frozen_repository_match is invalid")
    for key in ("repository_root", "checkout_source_root"):
      if not isinstance(application_source.get(key), str) or not application_source[key]:
        errors.append(f"provenance Checkout application_source {key} is invalid")

  tooling = source_and_tooling.get("tooling")
  if not isinstance(tooling, dict):
    errors.append("provenance Checkout tooling is missing or invalid")
  else:
    if tooling.get("runner_path") not in {
      CHECKOUT_RUNNER_REPOSITORY_PATH,
      CHECKOUT_LEGACY_WINDOWS_RUNNER_PATH,
    }:
      errors.append("provenance Checkout runner path is incorrect")
    if not _is_lower_hex(tooling.get("repository_commit"), 40):
      errors.append("provenance Checkout tooling repository_commit is invalid")
    if not _is_lower_hex(tooling.get("repository_tree"), 40):
      errors.append("provenance Checkout tooling repository_tree is invalid")
    if not _is_lower_hex(tooling.get("runner_sha256"), 64):
      errors.append("provenance Checkout runner_sha256 is invalid")
    if not isinstance(tooling.get("repository_root"), str) or not tooling["repository_root"]:
      errors.append("provenance Checkout tooling repository_root is invalid")
  return errors


def _validate_reference_provenance(run: Path, recipe: dict[str, Any]) -> dict[str, Any]:
  required = [
    run / "reference_capture.json",
    run / "run_metadata.json",
    run / "graph.json",
    run / "transitions.json",
  ]
  missing = [str(path) for path in required if not path.is_file()]
  if missing:
    return {"status": Status.INSUFFICIENT_EVIDENCE.value,
            "errors": ["missing required clean-reference artifacts"], "missing": missing}
  try:
    capture = _read_json(run / "reference_capture.json")
    metadata = _read_json(run / "run_metadata.json")
  except (json.JSONDecodeError, UnicodeDecodeError, TypeError) as exc:
    return {"status": Status.INSUFFICIENT_EVIDENCE.value,
            "errors": [f"invalid clean-reference provenance: {exc}"]}

  required_capture = {
    "reference_id", "case_id", "application", "profile", "source",
    "destination", "trigger", "seeded_mutations_activated",
  }
  absent = sorted(required_capture - capture.keys())
  if absent:
    return {"status": Status.INSUFFICIENT_EVIDENCE.value,
            "errors": [f"clean-reference provenance lacks: {', '.join(absent)}"]}
  expected_destination = {
    "focused_state": recipe["destination"]["focused_state"],
    "route": recipe["destination"]["route"],
    "canonical_state": recipe["destination"]["canonical_state"],
  }
  if "url" in recipe["destination"]:
    expected_destination["url"] = recipe["destination"]["url"]
  expected = {
    "schema_version": (
      "clean-graph-reference-capture-v2"
      if recipe.get("initial_state") is not None
      else "clean-graph-reference-capture-v1"
    ),
    "reference_id": recipe["reference_id"],
    "case_id": recipe["case_id"],
    "application": recipe["application"],
    "profile": recipe["clean_profile"],
    "source": {
      "focused_state": recipe["source"]["focused_state"],
      "route": recipe["source"]["route"],
      "canonical_state": recipe["source"]["canonical_state"],
    },
    "destination": expected_destination,
    "trigger": recipe["trigger"],
    "seeded_mutations_activated": False,
  }
  if recipe["application"] == "checkout-flow":
    expected["contract_invariant"] = recipe["contract_invariant"]
  expected_initialization = None
  if recipe.get("initial_state") is not None:
    expected_initialization = {
      "requested": recipe["initial_state"],
      "normalized": recipe["initial_state"],
      "sha256": _canonical_json_sha256(recipe["initial_state"]),
      "applied_route": recipe["destination"]["route"],
      "applied_canonical_state": recipe["destination"]["canonical_state"],
    }
  if recipe["destination"].get("actions"):
    expected["destination_actions"] = recipe["destination"]["actions"]
  offline_response = recipe.get("_offline_https_response")
  if offline_response is not None:
    expected["offline_https_response"] = {
      "url": offline_response["url"],
      "fixture": offline_response["fixture"],
      "content_type": offline_response["content_type"],
      "sha256": offline_response["sha256"],
      "request_count": 1,
      "unexpected_request_count": 0,
      "fulfilled_locally": True,
    }
  errors = [
    f"provenance {key} {capture.get(key)!r} != {value!r}"
    for key, value in expected.items() if capture.get(key) != value
  ]
  if expected_initialization is not None:
    captured_initialization = capture.get("clean_state_initialization")
    if not isinstance(captured_initialization, dict):
      errors.append("provenance clean_state_initialization is missing or invalid")
    else:
      expected_keys = set(expected_initialization) | {"application_source_revision"}
      if set(captured_initialization) != expected_keys:
        errors.append(
          "provenance clean_state_initialization fields are incomplete or unexpected")
      for key, value in expected_initialization.items():
        if captured_initialization.get(key) != value:
          errors.append(
            f"provenance clean_state_initialization {key} "
            f"{captured_initialization.get(key)!r} != {value!r}")
      errors.extend(_application_source_compatibility_errors(
        captured_initialization.get("application_source_revision"),
        _application_source_revision(recipe["application"]),
      ))
  if offline_response is None and "offline_https_response" in capture:
    errors.append("provenance contains an undeclared offline HTTPS response")
  if recipe["application"] == "checkout-flow":
    errors.extend(_checkout_reference_provenance_errors(
      capture.get("checkout_reference_acquisition"), recipe))
  if metadata.get("app_name") != recipe["application"]:
    errors.append(
      f"run metadata app {metadata.get('app_name')!r} != {recipe['application']!r}")
  if metadata.get("benchmark_name") != f"clean-reference-{recipe['reference_id']}":
    errors.append("run metadata benchmark name does not identify the recipe")
  if metadata.get("source_script") != "extension/tools/capture_graph_references.py":
    errors.append("run metadata source script is not the packaged clean-reference tool")
  if metadata.get("state_count") != 2 or metadata.get("transition_count") != 1:
    errors.append("clean-reference run must contain exactly two states and one transition")
  return {
    "status": Status.FAIL.value if errors else Status.PASS.value,
    "errors": errors,
    "capture": str(run / "reference_capture.json"),
    "run_metadata": str(run / "run_metadata.json"),
  }


def validate_graph_reference(recipes: dict[str, dict[str, Any]], reference_id: str,
                             reference_root: Path, contract: IsolationContract,
                             _contract_data: dict[str, Any] | None = None,
                             *, require_contract_declaration: bool | None = None) -> dict[str, Any]:
  """Validate one regenerated clean reference against an approved invariant."""
  recipe = recipes.get(reference_id)
  if recipe is None:
    raise GraphReferenceError(f"unknown graph-reference recipe: {reference_id}")
  if recipe["case_id"] != contract.case_id:
    raise GraphReferenceError(
      f"recipe {reference_id} belongs to {recipe['case_id']}, not {contract.case_id}")
  if recipe["application"] != contract.application:
    raise GraphReferenceError(
      f"recipe {reference_id} application does not match contract {contract.case_id}")
  if contract.transition is None:
    raise GraphReferenceError(f"contract {contract.case_id} has no graph transition")
  if _contract_data is None:
    _contract_data = _read_json(recipe["_contract_path"])
  if require_contract_declaration is None:
    require_contract_declaration = recipe.get("requires_contract_declaration", True)
  draft_review = (_contract_data or {}).get("draft_review", {})
  declared_reference = (
    draft_review.get("independent_clean_reference")
    if isinstance(draft_review, dict) else None
  )
  expected_declared_reference = (
    Path(".validation-artifacts") / "clean-references" / recipe["output_subdir"])
  if (require_contract_declaration
      and (not isinstance(declared_reference, str)
           or Path(declared_reference).as_posix() != expected_declared_reference.as_posix())):
    raise GraphReferenceError(
      f"contract {contract.case_id} does not declare recipe {reference_id}'s reviewed reference")
  side_name = recipe["contract_invariant"]
  approved_side = getattr(contract.transition, side_name)
  approved_invariant = getattr(contract.transition, f"{side_name}_invariant")
  if approved_invariant is None:
    raise GraphReferenceError(
      f"contract {contract.case_id} has no approved {side_name} destination invariant")
  destination = recipe["destination"]
  run = _reference_run_path(reference_root, recipe)
  provenance = _validate_reference_provenance(run, recipe)
  checkout_acquisition: dict[str, Any] = {}
  if recipe["application"] == "checkout-flow" and provenance["status"] == Status.PASS.value:
    checkout_acquisition = _read_json(run / "reference_capture.json").get(
      "checkout_reference_acquisition", {})
  if destination["route"] != approved_side.expected_route:
    raise GraphReferenceError(
      f"recipe {reference_id} route differs from the approved {side_name} destination")
  if _canonical_state(destination, "canonical_state", "destination") != approved_side.expected_canonical_state:
    raise GraphReferenceError(
      f"recipe {reference_id} canonical state differs from the approved {side_name} destination")
  recipe_url = destination.get("url")
  reference_expected_url = recipe_url
  if recipe["application"] == "checkout-flow":
    from scripts.benchmarks.checkout.runner import (
      checkout_reference_requires_controlled_support,
    )
    requires_support = checkout_reference_requires_controlled_support(recipe)
    if requires_support:
      url_matches_contract = recipe_url == approved_side.expected_url
    elif recipe_url == approved_side.expected_url:
      url_matches_contract = True
    else:
      actual_url = checkout_acquisition.get("actual_destination_url")
      preview_origin = checkout_acquisition.get("verified_preview_origin")
      try:
        url_matches_contract = (
          actual_url == recipe_url
          and _checkout_preview_url_matches(
            actual_url,
            approved_side.expected_url,
            verified_preview_origin=preview_origin,
          )
        )
      except (TypeError, ValueError):
        url_matches_contract = False
    if checkout_acquisition and not requires_support:
      actual_url = checkout_acquisition["actual_destination_url"]
      try:
        actual_matches_contract = _checkout_preview_url_matches(
          actual_url,
          approved_side.expected_url,
          verified_preview_origin=checkout_acquisition["verified_preview_origin"],
        )
      except (TypeError, ValueError):
        actual_matches_contract = False
      if not actual_matches_contract:
        url_matches_contract = False
      else:
        reference_expected_url = actual_url
  else:
    url_matches_contract = recipe_url == approved_side.expected_url
  if not url_matches_contract:
    raise GraphReferenceError(
      f"recipe {reference_id} URL differs from the approved {side_name} destination")
  trigger = recipe["trigger"]
  expected_trigger = {"text": trigger["text"]}
  if trigger.get("data_testid") is not None:
    expected_trigger["data_testid"] = trigger["data_testid"]
  if trigger.get("selector") is not None:
    expected_trigger["selector"] = trigger["selector"]
  if trigger.get("href") is not None:
    expected_trigger["href"] = trigger["href"]
  reference_side = TransitionSide(
    destination_state=destination["focused_state"],
    expected_route=destination["route"],
    expected_canonical_state=_canonical_state(destination, "canonical_state", "destination"),
    trigger=expected_trigger,
    expected_url=reference_expected_url,
  )
  raw_reference_invariant = recipe["reference_invariant"]
  try:
    reference_invariant = DestinationInvariant(
      state=destination["focused_state"],
      dom_facts=tuple(DomFact(**fact) for fact in raw_reference_invariant["dom_facts"]),
      ax_fragments=tuple(raw_reference_invariant["ax_fragments"]),
    )
  except (KeyError, TypeError) as exc:
    raise GraphReferenceError(f"invalid reference invariant for {reference_id}: {exc}") from exc
  raw_source_invariant = recipe["source_invariant"]
  try:
    source_invariant = DestinationInvariant(
      state=recipe["source"]["focused_state"],
      dom_facts=tuple(DomFact(**fact) for fact in raw_source_invariant["dom_facts"]),
      ax_fragments=tuple(raw_source_invariant["ax_fragments"]),
    )
  except (KeyError, TypeError) as exc:
    raise GraphReferenceError(f"invalid source invariant for {reference_id}: {exc}") from exc

  reference_dom = {(fact.path, fact.field, json.dumps(fact.value, sort_keys=True))
                   for fact in reference_invariant.dom_facts}
  approved_dom = {(fact.path, fact.field, json.dumps(fact.value, sort_keys=True))
                  for fact in approved_invariant.dom_facts}
  binding_errors = []
  for path in recipe["contract_binding"]["dom_fact_paths"]:
    shared = [fact for fact in reference_dom & approved_dom if fact[0] == path]
    if len(shared) != 1:
      binding_errors.append(
        f"contract binding path {path!r} is not one identical unique DOM fact")
  for fragment in recipe["contract_binding"]["ax_fragments"]:
    if fragment not in reference_invariant.ax_fragments:
      binding_errors.append(f"reference invariant lacks bound AX fragment {fragment!r}")
    if fragment not in approved_invariant.ax_fragments:
      binding_errors.append(f"approved invariant lacks bound AX fragment {fragment!r}")
  if binding_errors:
    raise GraphReferenceError(
      f"graph-reference recipe {reference_id} does not bind to its approved invariant: "
      + "; ".join(binding_errors))
  result = validate_destination_reference(
    run,
    recipe["source"]["focused_state"],
    reference_side,
    reference_invariant,
    source_expected_route=recipe["source"]["route"],
    source_expected_canonical_state=recipe["source"]["canonical_state"],
    source_invariant=source_invariant,
  )
  return {
    "reference_id": reference_id,
    "run": str(run),
    "destination_state": destination["focused_state"],
    **result,
    "status": _combined_status(provenance["status"], result["status"]),
    "provenance": provenance,
  }


def _action_selector(action: dict[str, Any]) -> str:
  selector = action.get("selector")
  data_testid = action.get("data_testid")
  if selector is not None and data_testid is not None:
    raise GraphReferenceError(
      "clean-reference action must use either selector or data_testid, not both")
  if selector is None and data_testid is not None:
    if not isinstance(data_testid, str) or not data_testid.strip():
      raise GraphReferenceError("clean-reference action data_testid must be a nonempty string")
    selector = f'[data-testid="{data_testid.strip()}"]'
  if not isinstance(selector, str) or not selector.strip():
    raise GraphReferenceError(
      f"clean-reference action requires a selector or data_testid: {action!r}")
  return selector.strip()


async def _unique_action_locator(page, action: dict[str, Any]):
  selector = _action_selector(action)
  locator = page.locator(selector)
  count = await locator.count()
  if count != 1:
    raise GraphReferenceError(
      f"clean-reference action target {selector!r} matched {count}, expected 1")
  return locator


async def _assert_action_expectation(page, expectation: object) -> None:
  if expectation is None:
    return
  if not isinstance(expectation, dict):
    raise GraphReferenceError("clean-reference action expect must be an object")
  supported = {
    "selector", "data_testid", "visible", "value", "checked",
    "text", "text_contains", "attribute",
  }
  unknown = sorted(set(expectation) - supported)
  if unknown:
    raise GraphReferenceError(
      f"unsupported action expectation keys: {', '.join(unknown)}")
  checks = {"visible", "value", "checked", "text", "text_contains", "attribute"}
  if not checks & expectation.keys():
    raise GraphReferenceError("clean-reference action expect requires a supported condition")
  locator = await _unique_action_locator(page, expectation)
  if "visible" in expectation:
    expected = expectation["visible"]
    if not isinstance(expected, bool) or await locator.is_visible() != expected:
      raise GraphReferenceError(f"action expectation visibility did not match: {expectation!r}")
  if "value" in expectation:
    if not isinstance(expectation["value"], str):
      raise GraphReferenceError("action expectation value must be a string")
    actual = await locator.input_value()
    if actual != expectation["value"]:
      raise GraphReferenceError(
        f"action expectation value {actual!r} != {expectation['value']!r}")
  if "checked" in expectation:
    expected = expectation["checked"]
    if not isinstance(expected, bool) or await locator.is_checked() != expected:
      raise GraphReferenceError(f"action expectation checked state did not match: {expectation!r}")
  if "text" in expectation:
    if not isinstance(expectation["text"], str):
      raise GraphReferenceError("action expectation text must be a string")
    actual = (await locator.inner_text()).strip()
    if actual != expectation["text"]:
      raise GraphReferenceError(
        f"action expectation text {actual!r} != {expectation['text']!r}")
  if "text_contains" in expectation:
    actual = (await locator.inner_text()).strip()
    expected = expectation["text_contains"]
    if not isinstance(expected, str) or expected not in actual:
      raise GraphReferenceError(
        f"action expectation text {actual!r} does not contain {expected!r}")
  if "attribute" in expectation:
    attribute = expectation["attribute"]
    if not isinstance(attribute, dict):
      raise GraphReferenceError("action expectation attribute must be an object")
    unknown_attribute = sorted(set(attribute) - {"name", "value"})
    if unknown_attribute:
      raise GraphReferenceError(
        f"unsupported action expectation attribute keys: {', '.join(unknown_attribute)}")
    name = _required_string(attribute, "name", "action expectation attribute")
    if not isinstance(attribute.get("value"), str):
      raise GraphReferenceError("action expectation attribute.value must be a string")
    actual = await locator.get_attribute(name)
    if actual != attribute.get("value"):
      raise GraphReferenceError(
        f"action expectation attribute {name} {actual!r} != {attribute.get('value')!r}")


async def apply_declared_actions(page, actions: object) -> None:
  """Execute the bounded setup vocabulary used by clean-reference recipes."""
  if not isinstance(actions, list):
    raise GraphReferenceError("clean-reference actions must be an array")
  for action in actions:
    if not isinstance(action, dict):
      raise GraphReferenceError(f"clean-reference action must be an object: {action!r}")
    kind = action.get("type")
    if kind not in {"click", "fill", "select_option", "check"}:
      raise GraphReferenceError(f"unsupported clean-reference action: {action!r}")
    locator = await _unique_action_locator(page, action)
    if kind == "click":
      await locator.click()
    elif kind == "fill":
      value = _required_string(action, "value", "fill action")
      await locator.fill(value)
      if await locator.input_value() != value:
        raise GraphReferenceError("fill action did not establish its declared value")
    elif kind == "select_option":
      value = _required_string(action, "value", "select_option action")
      selected = await locator.select_option(value=value)
      if selected != [value] or await locator.input_value() != value:
        raise GraphReferenceError("select_option action did not establish its declared value")
    else:
      checked = action.get("checked", True)
      if not isinstance(checked, bool):
        raise GraphReferenceError("check action checked value must be boolean")
      if checked:
        await locator.check()
      else:
        await locator.uncheck()
      if await locator.is_checked() != checked:
        raise GraphReferenceError("check action did not establish its declared state")
    await _assert_action_expectation(page, action.get("expect"))


async def _apply_waits(page, waits: list[dict[str, Any]]) -> None:
  for wait in waits:
    kind = wait.get("type")
    if kind == "url_contains":
      value = _required_string(wait, "value", "wait")
      await page.wait_for_url(lambda url, value=value: value in str(url))
    elif kind == "selector_state":
      selector = _required_string(wait, "selector", "wait")
      state = _required_string(wait, "state", "wait")
      await page.locator(selector).wait_for(state=state)
    else:
      raise GraphReferenceError(f"unsupported clean-reference wait: {wait!r}")


async def _assert_page_identity(
  page, expected: dict[str, Any], label: str, *, base_url: str,
  checkout_preview_origin: bool = False,
) -> None:
  route = urlsplit(page.url).path
  if route != expected["route"]:
    raise GraphReferenceError(f"{label} route {route!r} != {expected['route']!r}")
  h1 = (await page.locator("main h1").inner_text()).strip()
  if h1 != expected["h1"]:
    raise GraphReferenceError(f"{label} h1 {h1!r} != {expected['h1']!r}")
  expected_url = expected.get("url")
  if checkout_preview_origin:
    expected_url = expected_url or expected["route"]
  if expected_url is not None:
    try:
      matches_url = (
        _checkout_preview_url_matches(
          page.url, expected_url, verified_preview_origin=base_url)
        if checkout_preview_origin
        else url_matches_expected(page.url, expected_url, base_url=base_url)
      )
    except ValueError as exc:
      raise GraphReferenceError(f"{label} has invalid URL identity: {exc}") from exc
    if not matches_url:
      raise GraphReferenceError(
        f"{label} URL {page.url!r} != {expected_url!r}")


async def install_offline_https_response(page, recipe: dict[str, Any]) -> dict[str, Any] | None:
  """Install one exact, locally fulfilled HTTPS response declared by a clean recipe."""
  offline_response = recipe.get("_offline_https_response")
  if offline_response is None:
    return None
  state: dict[str, Any] = {
    "request_count": 0,
    "requested_urls": [],
    "unexpected_urls": [],
  }

  async def fulfill(route) -> None:
    request_url = route.request.url
    if not url_matches_expected(request_url, offline_response["url"]):
      state["unexpected_urls"].append(request_url)
      await route.abort()
      return
    state["request_count"] += 1
    state["requested_urls"].append(request_url)
    await route.fulfill(
      status=200,
      content_type=offline_response["content_type"],
      body=offline_response["body"],
    )

  await page.route(offline_response["route_pattern"], fulfill)
  return state


async def _assert_destination_dom(page, assertions: list[dict[str, Any]]) -> None:
  for assertion in assertions:
    selector = _required_string(assertion, "selector", "destination DOM assertion")
    locator = page.locator(selector)
    count = await locator.count()
    expected_count = assertion.get("count", 1)
    if count != expected_count:
      raise GraphReferenceError(
        f"destination selector {selector!r} matched {count}, expected {expected_count}")
    if "text" in assertion:
      actual = (await locator.inner_text()).strip()
      if actual != assertion["text"]:
        raise GraphReferenceError(
          f"destination text for {selector!r} is {actual!r}, expected {assertion['text']!r}")
    if "attribute" in assertion:
      attribute = _required_string(assertion, "attribute", "destination DOM assertion")
      actual = await locator.get_attribute(attribute)
      if actual != assertion.get("value"):
        raise GraphReferenceError(
          f"destination attribute {selector!r}.{attribute} is {actual!r}, "
          f"expected {assertion.get('value')!r}")


@asynccontextmanager
async def _open_clean_run(browser, base_url: str,
                          recipe: dict[str, Any], *,
                          checkout_application_source: Any = None,
                          controlled_support_origin: str | None = None) -> AsyncIterator[Any]:
  if recipe["application"] == "course-portal":
    from extension.scripts.course_portal.runner import open_course_portal_run
    context = open_course_portal_run(
      browser, base_url=base_url, profile=recipe["clean_profile"],
      target_state=recipe["source"]["runner_state"],
      initial_state=recipe.get("initial_state"))
  elif recipe["application"] == "finance-portal":
    from extension.scripts.finance_portal.runner import open_finance_run
    context = open_finance_run(
      browser, base_url=base_url, profile=recipe["clean_profile"],
      target_state=recipe["source"]["runner_state"],
      initial_state=recipe.get("initial_state"))
  elif recipe["application"] == "checkout-flow":
    from scripts.benchmarks.checkout.runner import open_checkout_run
    context = open_checkout_run(
      browser, base_url=base_url, profile=recipe["clean_profile"],
      target_state=recipe["source"]["runner_state"],
      initial_state=recipe.get("initial_state"),
      application_source=checkout_application_source,
      controlled_support_origin=controlled_support_origin)
  else:
    raise GraphReferenceError(f"unsupported application: {recipe['application']}")
  async with context as run:
    yield run


def _build_reference_capture(
  recipe: dict[str, Any],
  run: Any,
  offline_state: dict[str, Any] | None,
  *,
  actual_source_url: str,
  actual_destination_url: str,
) -> dict[str, Any]:
  source = recipe["source"]
  destination = recipe["destination"]
  captured_destination = {
    "focused_state": destination["focused_state"],
    "route": destination["route"],
    "canonical_state": destination["canonical_state"],
  }
  if "url" in destination:
    captured_destination["url"] = destination["url"]
  capture_provenance = {
    "schema_version": (
      "clean-graph-reference-capture-v2"
      if recipe.get("initial_state") is not None
      else "clean-graph-reference-capture-v1"
    ),
    "reference_id": recipe["reference_id"],
    "case_id": recipe["case_id"],
    "application": recipe["application"],
    "profile": recipe["clean_profile"],
    "source": {
      "focused_state": source["focused_state"],
      "route": source["route"],
      "canonical_state": source["canonical_state"],
    },
    "destination": captured_destination,
    "trigger": recipe["trigger"],
    "seeded_mutations_activated": False,
  }
  if recipe["application"] == "checkout-flow":
    from scripts.benchmarks.checkout.runner import (
      checkout_reference_requires_controlled_support,
    )
    requires_support = checkout_reference_requires_controlled_support(recipe)
    capture_provenance["contract_invariant"] = recipe["contract_invariant"]
    capture_provenance["checkout_reference_acquisition"] = {
      "application_profile": recipe["clean_profile"],
      "contract_invariant": recipe["contract_invariant"],
      "source_runner_state": source["runner_state"],
      "executed_actions": list(run.executed_actions),
      "reached_route": run.reached_route,
      "controlled_support_origin": run.controlled_support_origin,
      "verified_preview_origin": run.verified_preview_origin,
      "actual_source_url": actual_source_url,
      "actual_destination_url": actual_destination_url,
      "destination_origin_role": (
        "controlled_support" if requires_support else "checkout_preview"),
      "source_and_tooling": run.source_and_tooling,
    }
  if recipe.get("initial_state") is not None:
    capture_provenance["clean_state_initialization"] = {
      "requested": run.requested_initial_state,
      "normalized": run.normalized_initial_state,
      "sha256": _canonical_json_sha256(run.normalized_initial_state),
      "application_source_revision": _application_source_revision(recipe["application"]),
      "applied_route": destination["route"],
      "applied_canonical_state": destination["canonical_state"],
    }
  if destination.get("actions"):
    capture_provenance["destination_actions"] = destination["actions"]
  offline_response = recipe.get("_offline_https_response")
  if offline_response is not None:
    capture_provenance["offline_https_response"] = {
      "url": offline_response["url"],
      "fixture": offline_response["fixture"],
      "content_type": offline_response["content_type"],
      "sha256": offline_response["sha256"],
      "request_count": offline_state["request_count"],
      "unexpected_request_count": len(offline_state["unexpected_urls"]),
      "fulfilled_locally": True,
    }
  return capture_provenance


def _write_reference_capture(
  run_dir: Path,
  recipe: dict[str, Any],
  run: Any,
  offline_state: dict[str, Any] | None,
  *,
  actual_source_url: str,
  actual_destination_url: str,
) -> Path:
  path = run_dir / "reference_capture.json"
  path.write_text(
    json.dumps(
      _build_reference_capture(
        recipe, run, offline_state,
        actual_source_url=actual_source_url,
        actual_destination_url=actual_destination_url,
      ),
      indent=2,
      ensure_ascii=False,
    ) + "\n",
    encoding="utf-8",
  )
  return path


async def _capture_recipe(browser, base_url: str, output_root: Path,
                          recipe: dict[str, Any], *,
                          checkout_application_source: Any = None,
                          controlled_support_origin: str | None = None) -> Path:
  from src.crawler.state.focused_run import (
    FocusedRunRecorder,
    FocusedStateSpec,
    capture_focused_transition_trigger,
  )

  run_dir = _reference_run_path(output_root, recipe)
  if run_dir.exists():
    raise GraphReferenceError(
      f"reference output already exists; choose a fresh output root: {run_dir}")
  source, destination, trigger_recipe = recipe["source"], recipe["destination"], recipe["trigger"]
  checkout_preview_source = recipe["application"] == "checkout-flow"
  checkout_preview_destination = checkout_preview_source
  if checkout_preview_source:
    from scripts.benchmarks.checkout.runner import (
      checkout_reference_requires_controlled_support,
    )
    checkout_preview_destination = not checkout_reference_requires_controlled_support(recipe)
  async with _open_clean_run(
    browser, base_url, recipe,
    checkout_application_source=checkout_application_source,
    controlled_support_origin=controlled_support_origin,
  ) as run:
    offline_state = await install_offline_https_response(run.page, recipe)
    await apply_declared_actions(run.page, source.get("pre_actions", []))
    await _assert_page_identity(
      run.page, source, "source", base_url=base_url,
      checkout_preview_origin=checkout_preview_source)
    actual_source_url = run.page.url
    recorder = FocusedRunRecorder(
      run_dir=run_dir,
      app_name=recipe["application"],
      benchmark_name=f"clean-reference-{recipe['reference_id']}",
      source_script="extension/tools/capture_graph_references.py",
    )
    trigger_selector = _action_selector(trigger_recipe)
    source_record = await recorder.capture_page_state(
      run.page,
      FocusedStateSpec(
        benchmark_state_id=source["canonical_state"],
        focused_state_name=source["focused_state"],
        action_path=source.get("action_path", [f"open {source['runner_state']}"]),
        key_validated_selectors=[trigger_selector],
      ),
    )
    target = run.page.locator(trigger_selector)
    if await target.count() != 1:
      raise GraphReferenceError(f"transition trigger is not unique: {trigger_selector}")
    observed_text = (await target.inner_text()).strip()
    if observed_text != trigger_recipe["text"]:
      raise GraphReferenceError(
        f"transition trigger text {observed_text!r} != {trigger_recipe['text']!r}")
    trigger = await capture_focused_transition_trigger(
      target, action_type="click", selector=trigger_selector)
    await target.click()
    await _apply_waits(run.page, destination.get("waits", []))
    await _assert_page_identity(
      run.page, destination, "destination", base_url=base_url,
      checkout_preview_origin=checkout_preview_destination)
    await apply_declared_actions(run.page, destination.get("actions", []))
    if offline_state is not None and offline_state["request_count"] != 1:
      raise GraphReferenceError(
        "offline HTTPS response must be activated exactly once; observed "
        f"{offline_state['request_count']} requests")
    if offline_state is not None and offline_state["unexpected_urls"]:
      raise GraphReferenceError(
        "offline HTTPS fixture requested undeclared same-origin resources: "
        + ", ".join(offline_state["unexpected_urls"]))
    await _assert_destination_dom(run.page, destination.get("dom_assertions", []))
    actual_destination_url = run.page.url
    await recorder.capture_page_state(
      run.page,
      FocusedStateSpec(
        benchmark_state_id=destination["canonical_state"] or "",
        focused_state_name=destination["focused_state"],
        action_path=[trigger_recipe["action_text"]],
        key_validated_selectors=[],
        parent_focused_state_name=source["focused_state"],
        transition_text=trigger_recipe["action_text"],
        transition_trigger=trigger,
      ),
    )
    recorder.write_run_artifacts()
  _write_reference_capture(
    run_dir, recipe, run, offline_state,
    actual_source_url=actual_source_url,
    actual_destination_url=actual_destination_url,
  )
  return run_dir


async def _capture_application(recipes: list[dict[str, Any]], base_url: str,
                               output_root: Path, *,
                               checkout_application_source: Any = None,
                               controlled_support_origin: str | None = None) -> None:
  from playwright.async_api import async_playwright
  async with async_playwright() as manager:
    browser = await manager.chromium.launch(headless=True)
    try:
      for recipe in recipes:
        recipe_support_origin = controlled_support_origin
        if recipe["application"] == "checkout-flow":
          from scripts.benchmarks.checkout.runner import (
            checkout_reference_requires_controlled_support,
          )
          if not checkout_reference_requires_controlled_support(recipe):
            recipe_support_origin = None
        await _capture_recipe(
          browser, base_url, output_root, recipe,
          checkout_application_source=checkout_application_source,
          controlled_support_origin=recipe_support_origin)
    finally:
      await browser.close()


def capture_graph_references(recipes: dict[str, dict[str, Any]], output_root: Path,
                             reference_ids: list[str]) -> dict[str, dict[str, Any]]:
  """Capture selected recipes and verify them against their reviewed contracts."""
  selected = []
  for reference_id in reference_ids:
    if reference_id not in recipes:
      raise GraphReferenceError(f"unknown graph-reference recipe: {reference_id}")
    selected.append(recipes[reference_id])
  if len(set(reference_ids)) != len(reference_ids):
    raise GraphReferenceError("reference ids must be unique")
  output_root = output_root.resolve()
  output_root.mkdir(parents=True, exist_ok=True)
  by_app: dict[str, list[dict[str, Any]]] = {
    "course-portal": [],
    "finance-portal": [],
    "checkout-flow": [],
  }
  for recipe in selected:
    by_app[recipe["application"]].append(recipe)

  if by_app["course-portal"]:
    from extension.scripts.course_portal.spa_process import open_course_portal_spa
    with open_course_portal_spa() as server:
      asyncio.run(_capture_application(by_app["course-portal"], server.base_url, output_root))
  if by_app["finance-portal"]:
    from extension.scripts.finance_portal.spa_process import open_finance_spa
    with open_finance_spa() as server:
      asyncio.run(_capture_application(by_app["finance-portal"], server.base_url, output_root))
  if by_app["checkout-flow"]:
    from scripts.benchmarks.checkout.runner import (
      checkout_reference_requires_controlled_support,
      open_checkout_reference_spa,
    )
    require_controlled_support = any(
      checkout_reference_requires_controlled_support(recipe)
      for recipe in by_app["checkout-flow"]
    )
    with open_checkout_reference_spa(
      require_controlled_support=require_controlled_support,
    ) as server:
      asyncio.run(_capture_application(
        by_app["checkout-flow"], server.base_url, output_root,
        checkout_application_source=server.application_source,
        controlled_support_origin=server.controlled_support_origin))

  results = {}
  for recipe in selected:
    contract_data = _read_json(recipe["_contract_path"])
    contract = contract_from_dict(contract_data)
    result = validate_graph_reference(
      recipes, recipe["reference_id"], output_root, contract, contract_data)
    if result["status"] != Status.PASS.value:
      raise GraphReferenceError(
        f"regenerated reference {recipe['reference_id']} did not validate: {result}")
    results[recipe["reference_id"]] = result
  return results
