"""Inventory, draft, and serialise artifact-isolation contracts.

Drafting is deliberately conservative: it reads authoritative mutation metadata
and one clean artifact only. Unsupported or ambiguous effects are reported for
manual authoring; seeded artifacts are never consulted by this module.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from typing import Any

from src.analysis.evaluation.benchmark_registry import load_benchmark_registry

from extension.tools.artifact_isolation import (
  ApprovedEffect,
  DomDifference,
  IsolationContract,
  StateContract,
  _Node,
  _Text,
  _index_dom,
  _read_json,
  _resolve_authoritative_mutation,
  _resolve_state,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SUPPORTED_APPLICATIONS = ("course-portal", "finance-portal", "task-manager")
LEGACY_INVENTORY_APPLICATIONS = ("course-portal", "finance-portal")
TRACKER = REPOSITORY_ROOT / "extension" / "benchmarks" / "case-tracker-extension.csv"
CONTRACT_ROOT = REPOSITORY_ROOT / "extension" / "artifact_validation" / "contracts"

DIRECT_ATTRIBUTE_EFFECTS = {
  "accessibleName": "aria-label",
  "alt": "alt",
  "ariaChecked": "aria-checked",
  "ariaExpanded": "aria-expanded",
  "autocomplete": "autocomplete",
  "href": "href",
  "lang": "lang",
  "src": "src",
}
AX_REVIEW_PROPERTIES = {"accessibleName", "alt", "ariaChecked", "ariaExpanded", "text"}

PROPERTY_CLASS = {
  **{name: "direct-dom-attribute" for name in DIRECT_ATTRIBUTE_EFFECTS},
  "text": "direct-dom-text",
  "title": "document-title",
  "headerIds": "compound-table-relationship",
  "rowHeaderId": "compound-table-relationship",
  "rowHeaderSource": "compound-table-relationship",
  "columnHeaderId": "compound-table-relationship",
  "id": "identity-changing-dom-attribute",
  "labelText": "label-and-accessible-name",
  "labelledBy": "accessibility-relationship",
  "trackSrc": "media-track-source",
}


def _tracker_rows() -> list[dict[str, str]]:
  with TRACKER.open(encoding="utf-8-sig", newline="") as handle:
    return list(csv.DictReader(handle))


def _variants(
  applications: tuple[str, ...] = LEGACY_INVENTORY_APPLICATIONS,
) -> dict[str, dict[str, Any]]:
  variants: dict[str, dict[str, Any]] = {}
  for application in applications:
    registry = load_benchmark_registry(
      REPOSITORY_ROOT / "extension" / "registry" / application
      / "benchmark-case-registry.json")
    variants.update({item["variant_id"]: item for item in registry["variants"]})
  return variants


def _contracted_case_ids() -> set[str]:
  # The remaining-case inventory is measured from the ten independently
  # approved baseline contracts. Pilot contracts remain part of the development
  # authoring backlog until they receive the same approval.
  approved = CONTRACT_ROOT / "approved"
  return {path.stem for path in approved.glob("*.json")}


def build_inventory() -> dict[str, Any]:
  variants = _variants()
  contracted = _contracted_case_ids()
  records = []
  for row in _tracker_rows():
    if (
      row["app"] not in LEGACY_INVENTORY_APPLICATIONS
      or row["status"] != "implemented"
      or row["case_id"] in contracted
    ):
      continue
    case_id, application = row["case_id"], row["app"]
    mutation = _resolve_authoritative_mutation(
      application, f"{application}-{case_id}", REPOSITORY_ROOT)
    graph = variants[case_id].get("graph_context_needed") == "required"
    properties = [effect.property for effect in mutation.effects]
    classes = [PROPERTY_CLASS.get(prop, "behavioral-or-structural") for prop in properties]
    unresolved = [asdict(item) for item in mutation.subject_resolutions
                  if not item.subject_exists or not item.targets or item.metadata_error]
    draftable = (
      not graph
      and not unresolved
      and all(prop in DIRECT_ATTRIBUTE_EFFECTS or prop == "text" for prop in properties)
    )
    records.append({
      "case_id": case_id,
      "application": application,
      "taxonomy": row["violation_type"],
      "effect_properties": properties,
      "effect_classes": classes,
      "effect_count": len(mutation.effects),
      "affected_subjects": sorted({effect.subject_id for effect in mutation.effects}),
      "affected_subject_count": len({effect.subject_id for effect in mutation.effects}),
      "graph_dependency": "graph-dependent" if graph else "state-local",
      "stable_targets": list(mutation.targets),
      "stable_target_available": not unresolved and bool(mutation.targets),
      "unresolved_subjects": unresolved,
      "required_dom_transformations": classes,
      "required_ax_review": any(prop in AX_REVIEW_PROPERTIES for prop in properties),
      "destination_invariants": "required" if graph else "not-applicable",
      "draft_classification": "generic-draft" if draftable else "manual-authoring",
    })

  summary = {
    "case_count": len(records),
    "by_application": dict(sorted(Counter(item["application"] for item in records).items())),
    "by_taxonomy": dict(sorted(Counter(item["taxonomy"] for item in records).items())),
    "by_effect_property": dict(sorted(Counter(
      prop for item in records for prop in item["effect_properties"]).items())),
    "by_affected_subject_count": {
      str(key): value for key, value in sorted(Counter(
        item["affected_subject_count"] for item in records).items())
    },
    "by_graph_dependency": dict(sorted(Counter(
      item["graph_dependency"] for item in records).items())),
    "by_target_availability": dict(sorted(Counter(
      "available" if item["stable_target_available"] else "missing"
      for item in records).items())),
    "by_draft_classification": dict(sorted(Counter(
      item["draft_classification"] for item in records).items())),
  }
  return {"schema_version": "artifact-contract-inventory-v1", "summary": summary,
          "cases": records}


def contract_to_dict(contract: IsolationContract) -> dict[str, Any]:
  return asdict(contract)


def _effect_value(value: Any) -> str | None:
  if isinstance(value, bool):
    return str(value).lower()
  if isinstance(value, (str, int, float)):
    return str(value)
  return None


def _direct_text(node: _Node) -> _Text | None:
  meaningful = [item for item in node.children
                if isinstance(item, _Text) and item.value.strip()]
  return meaningful[0] if len(meaningful) == 1 else None


def draft_state_local_contract(application: str, case_id: str, clean_run: Path,
                               state_selector: str | None = None) -> dict[str, Any]:
  """Draft a direct-effect contract from authoritative metadata and clean evidence."""
  clean_run = clean_run.resolve()
  profile = f"{application}-{case_id}"
  mutation = _resolve_authoritative_mutation(application, profile, REPOSITORY_ROOT)
  if mutation.seeds != (case_id,):
    raise ValueError(f"profile {profile!r} is not an independent single-seed profile")
  run_metadata = _read_json(clean_run / "run_metadata.json")
  if state_selector is None:
    states = run_metadata.get("states", [])
    if len(states) != 1:
      raise ValueError("state selector is required when the clean run has multiple states")
    state_selector = states[0]["state_id"]
  state_dir, state_meta = _resolve_state(clean_run, state_selector)
  dom_path = state_dir / "dom.html"
  indexed, parse_errors = _index_dom(dom_path.read_text(encoding="utf-8"))
  if parse_errors:
    raise ValueError(f"clean DOM identity is ambiguous: {parse_errors}")

  differences: list[DomDifference] = []
  unsupported: list[dict[str, Any]] = []
  for effect, resolution in zip(mutation.effects, mutation.subject_resolutions, strict=True):
    if (not resolution.subject_exists or not resolution.targets
        or resolution.metadata_error):
      unsupported.append({"effect": asdict(effect), "reason": "unresolved subject identity"})
      continue
    if len(resolution.targets) != 1:
      unsupported.append({
        "effect": asdict(effect),
        "reason": "direct drafting does not support multi-target effect semantics",
      })
      continue
    node = indexed.get(f"testid:{resolution.targets[0]}")
    if not isinstance(node, _Node):
      unsupported.append({"effect": asdict(effect), "reason": "target absent from clean DOM"})
      continue
    seeded_value = _effect_value(effect.value)
    if effect.property in DIRECT_ATTRIBUTE_EFFECTS and seeded_value is not None:
      attribute = DIRECT_ATTRIBUTE_EFFECTS[effect.property]
      differences.append(DomDifference(
        node.key, "attribute", attribute, node.attrs.get(attribute), seeded_value))
    elif effect.property == "text" and seeded_value is not None:
      text = _direct_text(node)
      if text is None:
        unsupported.append({
          "effect": asdict(effect),
          "reason": "target does not have exactly one nonempty direct text node",
        })
      else:
        differences.append(DomDifference(
          text.key, "text", "value", text.value, seeded_value))
    else:
      unsupported.append({"effect": asdict(effect), "reason": "unsupported effect semantics"})

  contract = IsolationContract(
    case_id=case_id,
    application=application,
    profile=profile,
    effects=mutation.effects,
    mutation_targets=mutation.targets,
    states=(StateContract(
      label=state_meta.get("focused_state_name") or state_dir.name,
      clean_state=state_selector,
      seeded_state=state_selector,
      expected_route=state_meta.get("route"),
      expected_canonical_state=state_meta.get("benchmark_state_id"),
      dom_differences=tuple(differences),
    ),),
  )
  return {
    "schema_version": "artifact-isolation-contract-v1",
    **contract_to_dict(contract),
    "draft_review": {
      "status": "manual-review-required" if unsupported or any(
        effect.property in AX_REVIEW_PROPERTIES for effect in mutation.effects) else "dom-draft-complete",
      "derived_from": {
        "authoritative_profile": profile,
        "clean_run": str(clean_run.relative_to(REPOSITORY_ROOT)),
        "clean_state": state_selector,
      },
      "seeded_artifact_consulted": False,
      "ax_review_required": any(
        effect.property in AX_REVIEW_PROPERTIES for effect in mutation.effects),
      "unsupported_effects": unsupported,
    },
  }


def _write_json(path: Path, value: Any) -> None:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
  parser = argparse.ArgumentParser(description=__doc__)
  subparsers = parser.add_subparsers(dest="command", required=True)
  inventory = subparsers.add_parser("inventory")
  inventory.add_argument("--json", type=Path)
  draft = subparsers.add_parser("draft")
  draft.add_argument("--application", required=True,
                     choices=SUPPORTED_APPLICATIONS)
  draft.add_argument("--case-id", required=True)
  draft.add_argument("--clean-run", required=True, type=Path)
  draft.add_argument("--state")
  draft.add_argument("--json", type=Path)
  args = parser.parse_args()
  if args.command == "inventory":
    result = build_inventory()
  else:
    result = draft_state_local_contract(
      args.application, args.case_id, args.clean_run, args.state)
  if args.json:
    _write_json(args.json, result)
  print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
  main()
