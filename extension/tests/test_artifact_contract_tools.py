from __future__ import annotations

import json
import hashlib
import shutil
import subprocess
import sys
import csv
from pathlib import Path

import pytest

import extension.tools.artifact_contracts as contracts
import extension.tools.artifact_isolation as isolation
import extension.tools.current_policy_validation as current_policy
import extension.tools.graph_references as graph_references
import extension.tools.validate_artifact_contracts as batch
from extension.tools.artifact_isolation import (
  ApprovedEffect,
  AuthoritativeMutation,
  Status,
  SubjectResolution,
  contract_from_dict,
)
from extension.tools.graph_references import (
  GraphReferenceError,
  load_graph_reference_recipes,
  validate_graph_reference,
)


PACKAGE = Path(__file__).resolve().parents[1] / "artifact_validation"
REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
ARCHIVE_ROOT = PACKAGE / "reference-archives"
REFERENCE_ROOT = ARCHIVE_ROOT / "clean-references-legacy-backfill-v1"
GROUP_1_REFERENCE_ROOT = REFERENCE_ROOT
GROUP_2_REFERENCE_ROOT = ARCHIVE_ROOT / "clean-references-graph-destination-fix-v2"
GROUP_3_REFERENCE_ROOT = ARCHIVE_ROOT / "clean-references-batch-c-group-3-v1"
GROUP_4_REFERENCE_ROOT = ARCHIVE_ROOT / "clean-references-batch-c-group-4-v1"
GROUP_5_REFERENCE_ROOT = ARCHIVE_ROOT / "clean-references-batch-c-group-5-v3"
INITIALIZED_REFERENCE_CASES = (
  (
    PACKAGE / "cp-sem-066-initialized-reference-recipes-v2.json",
    PACKAGE / "review-evidence" / "cp-sem-066" / "clean-references-v2",
    "course-cp-sem-066-initialized-step1-saved",
  ),
  (
    PACKAGE / "fp-sem-061-initialized-reference-recipes-v2.json",
    PACKAGE / "review-evidence" / "fp-sem-061" / "clean-references-v2",
    "finance-fp-sem-061-initialized-older-only",
  ),
)


def _write_clean_run(root: Path) -> Path:
  state = root / "states" / "state_0000"
  state.mkdir(parents=True)
  (root / "run_metadata.json").write_text(json.dumps({
    "app_name": "course-portal",
    "states": [{
      "state_id": "state_0000",
      "focused_state_name": "sample",
      "route": "/sample",
      "benchmark_state_id": "CP-S999",
    }],
  }), encoding="utf-8")
  (state / "metadata.json").write_text(json.dumps({
    "state_id": "state_0000",
    "route": "/sample",
    "focused_acquisition": {
      "focused_state_name": "sample",
      "benchmark_state_id": "CP-S999",
    },
  }), encoding="utf-8")
  (state / "dom.html").write_text(
    '<html><body><button data-testid="sample">Clean label</button></body></html>',
    encoding="utf-8",
  )
  return root


def _mutation(prop: str, value: object) -> AuthoritativeMutation:
  effect = ApprovedEffect("sample-case", "sample.subject", prop, value)
  return AuthoritativeMutation(
    "course-portal-sample-case",
    ("sample-case",),
    (effect,),
    ("sample",),
    (SubjectResolution("sample-case", "sample.subject", True, ("sample",)),),
  )


def _contract_data(case_id: str) -> dict:
  return {
    "schema_version": "artifact-isolation-contract-v1",
    "case_id": case_id,
    "application": "course-portal",
    "profile": f"course-portal-{case_id}",
    "effects": [{
      "seed_id": case_id,
      "subject_id": "sample.subject",
      "property": "text",
      "value": "Seeded",
    }],
    "mutation_targets": ["sample"],
    "states": [{
      "label": "sample",
      "clean_state": "sample",
      "seeded_state": "sample",
      "expected_route": "/sample",
      "expected_canonical_state": "CP-S999",
      "dom_differences": [],
      "ax_replacements": [],
    }],
  }


def _manifest_item(case_id: str, contract: str) -> dict:
  return {
    "case_id": case_id,
    "contract": contract,
    "clean_run": f"{case_id}/clean",
    "seeded_run": f"{case_id}/seeded",
  }


def _write_manifest_fixture(tmp_path: Path, case_ids: tuple[str, ...]) -> tuple[Path, dict[str, Path]]:
  contract_paths = {}
  items = []
  for case_id in case_ids:
    path = tmp_path / f"{case_id}.json"
    path.write_text(json.dumps(_contract_data(case_id)), encoding="utf-8")
    contract_paths[case_id] = path
    items.append(_manifest_item(case_id, path.name))
  manifest = tmp_path / "manifest.json"
  manifest.write_text(json.dumps({"cases": items}), encoding="utf-8")
  return manifest, contract_paths


def test_inventory_tracks_the_current_development_authoring_backlog() -> None:
  summary = contracts.build_inventory()["summary"]

  assert summary["case_count"] == 119
  assert summary["by_application"] == {"course-portal": 65, "finance-portal": 54}
  assert summary["by_graph_dependency"] == {"graph-dependent": 25, "state-local": 94}
  assert summary["by_draft_classification"] == {
    "generic-draft": 53,
    "manual-authoring": 66,
  }
  assert summary["by_target_availability"] == {"available": 119}


@pytest.mark.parametrize(("profile", "seed", "subject", "target", "property_name", "value"), [
  (
    "task-manager-tm-sem-101",
    "tm-sem-101",
    "taskManager.createDialog.saveButton",
    "create-task-dialog-save",
    "accessibleName",
    "Delete task",
  ),
  (
    "task-manager-tm-sem-102",
    "tm-sem-102",
    "taskManager.filters.activeLink",
    "filter-active",
    "accessibleName",
    "Completed tasks",
  ),
  (
    "task-manager-tm-sem-010",
    "tm-sem-010",
    "taskManager.completed.emptyIllustration",
    "empty-state-illustration",
    "alt",
    "No active tasks illustration",
  ),
  (
    "task-manager-tm-sem-107",
    "tm-sem-107",
    "taskManager.document",
    "document>html[0]",
    "lang",
    "fr",
  ),
  (
    "task-manager-tm-sem-109",
    "tm-sem-109",
    "taskManager.tasks.activePanel",
    "task-view-active",
    "accessibleName",
    "Completed tasks",
  ),
  (
    "task-manager-tm-sem-103",
    "tm-sem-103",
    "taskManager.tasks.outlineSlidesPriorityIcon",
    (
      "task-priority-icon-task-outline-slides",
      "task-task-outline-slides",
    ),
    "alt",
    "Shopping cart illustration",
  ),
  (
    "task-manager-tm-sem-112",
    "tm-sem-112",
    "taskManager.createDialog.titleError",
    "create-task-dialog-title-error",
    "textContent",
    "Enter a valid email address.",
  ),
  (
    "task-manager-tm-sem-014",
    "tm-sem-014",
    "taskManager.filters.navigation",
    "filter-nav",
    "accessibleName",
    "Completed tasks",
  ),
  (
    "task-manager-tm-sem-113",
    "tm-sem-113",
    "taskManager.tasks.outlineSlidesCompletionCheckbox",
    "task-complete-task-outline-slides",
    "accessibleName",
    "Delete Prepare slide outline",
  ),
  (
    "task-manager-tm-sem-005",
    "tm-sem-005",
    "taskManager.completed.emptyHeading",
    "empty-state-heading",
    "textContent",
    "No active tasks",
  ),
  (
    "task-manager-tm-sem-104",
    "tm-sem-104",
    "taskManager.editDialog.heading",
    "edit-task-dialog-title",
    "textContent",
    "Create task",
  ),
  (
    "task-manager-tm-sem-110",
    "tm-sem-110",
    "taskManager.filters.currentPageIndicator",
    ("filter-active", "filter-completed"),
    "ariaCurrentFilterId",
    "completed",
  ),
  (
    "task-manager-tm-sem-111",
    "tm-sem-111",
    "taskManager.editDialog.titleFieldLabel",
    "edit-task-dialog-title-label",
    "labelText",
    "New task title",
  ),
  (
    "task-manager-tm-sem-004",
    "tm-sem-004",
    "taskManager.createSuccessPage",
    "document-title",
    "documentTitle",
    "Completed tasks | Task Manager Benchmark",
  ),
  (
    "task-manager-tm-sem-006",
    "tm-sem-006",
    "taskManager.completed.emptyPage",
    "document-title",
    "documentTitle",
    "Delete Archive crawl notes | Task Manager Benchmark",
  ),
  (
    "task-manager-tm-sem-114",
    "tm-sem-114",
    "taskManager.tasks.allPanel",
    "task-view-all",
    "role",
    "search",
  ),
  (
    "task-manager-tm-sem-015",
    "tm-sem-015",
    "taskManager.deleteDialog.confirmButton",
    "delete-task-dialog-confirm",
    "labelText",
    "Save changes",
  ),
])
def test_task_manager_authoritative_mutation_is_resolved_generically(
  profile: str,
  seed: str,
  subject: str,
  target: str | tuple[str, ...],
  property_name: str,
  value: str,
) -> None:
  mutation = contracts._resolve_authoritative_mutation(
    "task-manager", profile, REPOSITORY_ROOT
  )

  assert mutation.profile == profile
  assert mutation.seeds == (seed,)
  assert mutation.targets == (target if isinstance(target, tuple) else (target,))
  assert [
    (effect.seed_id, effect.subject_id, effect.property, effect.value)
    for effect in mutation.effects
  ] == [(
    seed,
    subject,
    property_name,
    value,
  )]


@pytest.mark.parametrize(("profile", "subject", "property_name", "target"), [
  ("checkout-co-sem-012", "checkout.page.root", "lang", "document>html[0]"),
  ("checkout-co-sem-014", "checkout.page.root", "lang", "document>html[0]"),
  (
    "checkout-co-sem-107",
    "checkout.address.country",
    "label_text",
    "testid:address-form>div[0]>div[5]>label[0]>span[0]>#text[0]",
  ),
  (
    "checkout-co-sem-108",
    "checkout.address.deliveryInstructions",
    "label_text",
    "testid:address-form>div[0]>div[7]>label[0]>span[0]>#text[0]",
  ),
  (
    "checkout-co-sem-109",
    "checkout.address.city",
    "label_text",
    "testid:address-form>div[0]>div[3]>label[0]>span[0]>#text[0]",
  ),
])
def test_checkout_track_c_targets_resolve_to_exact_mutation_nodes(
  profile: str, subject: str, property_name: str, target: str,
) -> None:
  mutation = isolation._resolve_authoritative_mutation(
    "checkout-flow", profile, REPOSITORY_ROOT)

  assert mutation.targets == (target,)
  assert len(mutation.effects) == len(mutation.subject_resolutions) == 1
  assert mutation.effects[0].subject_id == subject
  assert mutation.effects[0].property == property_name
  assert mutation.subject_resolutions[0].targets == (target,)
  assert mutation.subject_resolutions[0].metadata_error is None


def test_booking_authoritative_mutation_is_resolved_generically() -> None:
  mutation = isolation._resolve_authoritative_mutation(
    "booking-scheduler", "booking-bs-sem-142", REPOSITORY_ROOT
  )

  assert mutation.profile == "booking-bs-sem-142"
  assert mutation.seeds == ("bs-sem-142",)
  assert mutation.targets == ("booking-progress",)
  assert [
    (effect.seed_id, effect.subject_id, effect.property, effect.value)
    for effect in mutation.effects
  ] == [(
    "bs-sem-142",
    "booking.progress.navigation",
    "accessibleName",
    "Help & policies",
  )]


def test_booking_service_region_mutation_is_resolved_generically() -> None:
  mutation = isolation._resolve_authoritative_mutation(
    "booking-scheduler", "booking-bs-sem-143", REPOSITORY_ROOT
  )

  assert mutation.profile == "booking-bs-sem-143"
  assert mutation.seeds == ("bs-sem-143",)
  assert mutation.targets == ("service-selection-region",)
  assert [
    (effect.seed_id, effect.subject_id, effect.property, effect.value)
    for effect in mutation.effects
  ] == [(
    "bs-sem-143",
    "booking.services.region",
    "accessibleName",
    "Current booking summary",
  )]


def test_booking_review_summary_mutation_is_resolved_generically() -> None:
  mutation = isolation._resolve_authoritative_mutation(
    "booking-scheduler", "booking-bs-sem-144", REPOSITORY_ROOT
  )

  assert mutation.profile == "booking-bs-sem-144"
  assert mutation.seeds == ("bs-sem-144",)
  assert mutation.targets == ("review-booking-summary-aside",)
  assert [
    (effect.seed_id, effect.subject_id, effect.property, effect.value)
    for effect in mutation.effects
  ] == [(
    "bs-sem-144",
    "booking.review.summaryAside",
    "accessibleName",
    "Customer details",
  )]


def test_booking_confirmation_provider_mutation_is_resolved_generically() -> None:
  mutation = isolation._resolve_authoritative_mutation(
    "booking-scheduler", "booking-bs-sem-145", REPOSITORY_ROOT
  )

  assert mutation.profile == "booking-bs-sem-145"
  assert mutation.seeds == ("bs-sem-145",)
  assert mutation.targets == ("confirmation-provider-summary",)
  assert [
    (effect.seed_id, effect.subject_id, effect.property, effect.value)
    for effect in mutation.effects
  ] == [(
    "bs-sem-145",
    "booking.confirmation.provider",
    "accessibleName",
    "Customer contact details",
  )]


def test_booking_help_document_title_mutation_uses_explicit_title_target() -> None:
  mutation = isolation._resolve_authoritative_mutation(
    "booking-scheduler", "booking-bs-sem-150", REPOSITORY_ROOT
  )

  assert mutation.profile == "booking-bs-sem-150"
  assert mutation.seeds == ("bs-sem-150",)
  assert mutation.targets == ("document-title",)
  assert [
    (effect.seed_id, effect.subject_id, effect.property, effect.value)
    for effect in mutation.effects
  ] == [(
    "bs-sem-150",
    "booking.page.help",
    "documentTitle",
    "Schedule appointment | Booking Scheduler Benchmark",
  )]


def test_booking_details_document_title_mutation_uses_explicit_title_target() -> None:
  mutation = isolation._resolve_authoritative_mutation(
    "booking-scheduler", "booking-bs-sem-147", REPOSITORY_ROOT
  )

  assert mutation.profile == "booking-bs-sem-147"
  assert mutation.seeds == ("bs-sem-147",)
  assert mutation.targets == ("document-title",)
  assert [
    (effect.seed_id, effect.subject_id, effect.property, effect.value)
    for effect in mutation.effects
  ] == [(
    "bs-sem-147",
    "booking.page.details",
    "documentTitle",
    "Help & policies | Booking Scheduler Benchmark",
  )]


def test_booking_review_document_title_mutation_uses_explicit_title_target() -> None:
  mutation = isolation._resolve_authoritative_mutation(
    "booking-scheduler", "booking-bs-sem-148", REPOSITORY_ROOT
  )

  assert mutation.profile == "booking-bs-sem-148"
  assert mutation.seeds == ("bs-sem-148",)
  assert mutation.targets == ("document-title",)
  assert [
    (effect.seed_id, effect.subject_id, effect.property, effect.value)
    for effect in mutation.effects
  ] == [(
    "bs-sem-148",
    "booking.page.review",
    "documentTitle",
    "Booking confirmed | Booking Scheduler Benchmark",
  )]


def test_booking_confirmation_document_title_mutation_uses_explicit_title_target() -> None:
  mutation = isolation._resolve_authoritative_mutation(
    "booking-scheduler", "booking-bs-sem-149", REPOSITORY_ROOT
  )

  assert mutation.profile == "booking-bs-sem-149"
  assert mutation.seeds == ("bs-sem-149",)
  assert mutation.targets == ("document-title",)
  assert [
    (effect.seed_id, effect.subject_id, effect.property, effect.value)
    for effect in mutation.effects
  ] == [(
    "bs-sem-149",
    "booking.page.confirmation",
    "documentTitle",
    "Confirm booking | Booking Scheduler Benchmark",
  )]


def test_checkout_task_manager_and_booking_extend_tracker_and_current_policy() -> None:
  tracker = REPOSITORY_ROOT / "extension/benchmarks/case-tracker-extension.csv"
  checkout_tracker = REPOSITORY_ROOT / "benchmarks/case-tracker.csv"
  plan = json.loads((
    PACKAGE / "current-policy-validation-plan.json"
  ).read_text(encoding="utf-8"))
  accepted = {
    item["case_id"] for item in current_policy.build_combined_manifest(plan)["cases"]
  }
  implemented_course_finance = batch.load_expected_case_ids(
    tracker,
    applications=frozenset({"course-portal", "finance-portal"}),
  )
  implemented_task_manager = batch.load_expected_case_ids(
    tracker, applications=frozenset({"task-manager"}))
  implemented_booking = batch.load_expected_case_ids(
    tracker, applications=frozenset({"booking-scheduler"}))
  implemented_checkout = batch.load_expected_case_ids(
    checkout_tracker, applications=frozenset({"checkout"}))

  assert len(batch.load_expected_case_ids(tracker)) == 179
  assert len(implemented_course_finance) == 129
  assert len(implemented_task_manager) == 17
  assert len(implemented_booking) == 33
  assert len(implemented_checkout) == 108
  assert all(case_id.startswith("tm-sem-") for case_id in implemented_task_manager)
  assert all(case_id.startswith("bs-sem-") for case_id in implemented_booking)
  assert all(case_id.startswith("co-sem-") for case_id in implemented_checkout)
  assert current_policy.CURRENT_POLICY_APPLICATIONS == frozenset({
    "booking-scheduler", "checkout-flow", "course-portal", "finance-portal",
    "task-manager",
  })
  active_checkout = accepted & implemented_checkout
  assert len(accepted) == 286
  assert len(active_checkout) == 107
  assert accepted == (
    implemented_course_finance | implemented_task_manager | implemented_booking
    | active_checkout)
  assert current_policy.load_current_policy_implemented_case_ids() == (
    accepted | implemented_checkout)


def test_direct_draft_accepts_relative_clean_run_and_uses_clean_dom(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
  clean = _write_clean_run(tmp_path / "clean")
  monkeypatch.chdir(tmp_path)
  monkeypatch.setattr(contracts, "REPOSITORY_ROOT", tmp_path)
  monkeypatch.setattr(
    contracts, "_resolve_authoritative_mutation",
    lambda *_args: _mutation("accessibleName", "Seeded name"),
  )

  draft = contracts.draft_state_local_contract(
    "course-portal", "sample-case", Path("clean"))

  assert draft["states"][0]["dom_differences"] == ({
    "path": "testid:sample",
    "kind": "attribute",
    "field": "aria-label",
    "clean": None,
    "seeded": "Seeded name",
  },)
  assert draft["draft_review"]["derived_from"]["clean_run"] == "clean"
  assert draft["draft_review"]["seeded_artifact_consulted"] is False
  assert clean.is_dir()


def test_unsupported_effect_is_marked_for_manual_authoring(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
  _write_clean_run(tmp_path / "clean")
  monkeypatch.setattr(contracts, "REPOSITORY_ROOT", tmp_path)
  monkeypatch.setattr(
    contracts, "_resolve_authoritative_mutation",
    lambda *_args: _mutation("activationTarget", "/other"),
  )

  draft = contracts.draft_state_local_contract(
    "course-portal", "sample-case", tmp_path / "clean")

  assert draft["states"][0]["dom_differences"] == ()
  assert draft["draft_review"]["status"] == "manual-review-required"
  assert draft["draft_review"]["unsupported_effects"][0]["reason"] == (
    "unsupported effect semantics"
  )


def test_packaged_contracts_and_manifests_are_loadable() -> None:
  approved = json.loads((PACKAGE / "approved-manifest.json").read_text(encoding="utf-8"))
  pilot = json.loads((PACKAGE / "pilot-manifest.json").read_text(encoding="utf-8"))
  batch_a = json.loads((PACKAGE / "batch-a-manifest.json").read_text(encoding="utf-8"))

  assert len(approved["cases"]) == 10
  assert len(pilot["cases"]) == 15
  assert len(batch_a["cases"]) == 34
  all_cases = approved["cases"] + pilot["cases"] + batch_a["cases"]
  assert len({item["case_id"] for item in all_cases}) == 59
  for manifest in (approved, pilot, batch_a):
    for item in manifest["cases"]:
      path = PACKAGE / item["contract"]
      parsed = contract_from_dict(json.loads(path.read_text(encoding="utf-8")))
      assert parsed.case_id == item["case_id"]


def test_fp_sem_044_revision_preserves_historical_contract_and_review_chain() -> None:
  historical_path = PACKAGE / "contracts" / "pilot-reviewed" / "fp-sem-044.json"
  active_path = PACKAGE / "contracts" / "pilot-revision-reviewed" / "fp-sem-044.json"
  review_path = PACKAGE / "fp-sem-044-contract-revision-review.json"
  revision_path = PACKAGE / "fp-sem-044-contract-revision.json"
  activation_path = PACKAGE / "fp-sem-044-contract-revision-activation-results.json"
  historical = json.loads(historical_path.read_text(encoding="utf-8"))
  active = json.loads(active_path.read_text(encoding="utf-8"))
  review = json.loads(review_path.read_text(encoding="utf-8"))
  revision = json.loads(revision_path.read_text(encoding="utf-8"))
  activation = json.loads(activation_path.read_text(encoding="utf-8"))
  pilot = json.loads((PACKAGE / "pilot-manifest.json").read_text(encoding="utf-8"))
  pilot_entry = next(item for item in pilot["cases"] if item["case_id"] == "fp-sem-044")

  assert hashlib.sha256(historical_path.read_bytes()).hexdigest() == (
    "47d3bb242e6fb69641b1463d87cf94db7571dae0cf5a4a5934b844d77cc0d19b")
  assert historical["effects"][0]["value"] == "transaction-currency"
  assert historical["states"][0]["dom_differences"][0]["seeded"] == (
    "transaction-currency")
  assert hashlib.sha256(active_path.read_bytes()).hexdigest() == (
    "ce9d517552cb27b1a5e27d6f064c1ff0448143909ae1589a33d6988b2b08cb04")
  assert active["effects"][0]["value"] == "cc-exp-year"
  assert active["states"][0]["dom_differences"][0] == {
    "path": "testid:amount",
    "kind": "attribute",
    "field": "autocomplete",
    "clean": "transaction-amount",
    "seeded": "cc-exp-year",
  }
  assert pilot_entry["contract"] == (
    "contracts/pilot-revision-reviewed/fp-sem-044.json")
  assert hashlib.sha256(review_path.read_bytes()).hexdigest() == (
    "83f1a11d0121a8529ca0c680c870e7482536bce465eb8fa8c672b45697de2641")
  assert review["review_marker"] == (
    "ACCESSGRAPH_EXTENSION_FP_SEM_044_CC_EXP_YEAR_REVISION_REVIEW_READY_5DCAB478")
  assert review["independent_review_verdict"] == "REVISION_APPROVED_FOR_ACTIVATION"
  assert review["activation"]["performed"] is False
  assert revision["original_sha256"] == hashlib.sha256(
    historical_path.read_bytes()).hexdigest()
  assert revision["active_sha256"] == hashlib.sha256(active_path.read_bytes()).hexdigest()
  assert revision["source_review_sha256"] == hashlib.sha256(review_path.read_bytes()).hexdigest()
  assert revision["production_selection"] == "independently-reviewed-revision"
  assert revision["activation_results"] == activation_path.name
  assert activation["revision_record"]["sha256"] == hashlib.sha256(
    revision_path.read_bytes()).hexdigest()
  assert activation["active_contract"]["sha256"] == hashlib.sha256(
    active_path.read_bytes()).hexdigest()
  assert activation["independent_review"]["sha256"] == hashlib.sha256(
    review_path.read_bytes()).hexdigest()
  assert activation["manifest_revision"]["active_sha256"] == hashlib.sha256(
    (PACKAGE / "pilot-manifest.json").read_bytes()).hexdigest()
  assert activation["historical_result"]["sha256"] == hashlib.sha256(
    (PACKAGE / "pilot-results.json").read_bytes()).hexdigest()
  assert activation["production_recovery"]["clean"]["result"] == "0/1"
  assert activation["production_recovery"]["seeded"]["result"] == "1/1"
  assert activation["artifact_validation"]["status_counts"] == {
    "PASS": 1,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 0,
  }
  assert activation["activation"] == {
    "performed": True,
    "production_selection": "independently-reviewed-revision",
    "historical_evidence_rewritten": False,
  }
  assert activation["verdict"] == "PASS"


def test_fp_sem_044_review_dependencies_have_durable_digest_pinned_copies() -> None:
  review = json.loads((
    PACKAGE / "fp-sem-044-contract-revision-review.json"
  ).read_text(encoding="utf-8"))
  activation = json.loads((
    PACKAGE / "fp-sem-044-contract-revision-activation-results.json"
  ).read_text(encoding="utf-8"))
  mapping = json.loads((
    PACKAGE / "review-evidence" / "fp-sem-044" / "evidence-map.json"
  ).read_text(encoding="utf-8"))

  expected = {
    review["reviewed_proposal"]["path"]: review["reviewed_proposal"]["sha256"],
    **{
      value["path"]: value["sha256"]
      for value in review["review_inputs"].values()
    },
    **{
      value["summary"]: value["sha256"]
      for value in activation["production_recovery"].values()
    },
  }
  entries = {item["original_path"]: item for item in mapping["entries"]}

  assert mapping["dependency_count"] == 11
  assert mapping["copied_dependency_count"] == 10
  assert len(entries) == 11
  assert set(entries) == set(expected)
  assert mapping["dependency_size_bytes"] == sum(
    item["size_bytes"] for item in entries.values())
  assert entries[review["reviewed_proposal"]["path"]]["retention"] == (
    "existing-durable-file")
  for original_path, expected_sha256 in expected.items():
    entry = entries[original_path]
    durable_path = REPOSITORY_ROOT / entry["durable_path"]
    assert durable_path.is_file()
    assert entry["expected_sha256"] == expected_sha256
    assert hashlib.sha256(durable_path.read_bytes()).hexdigest() == expected_sha256
    assert durable_path.stat().st_size == entry["size_bytes"]


def test_contract_schema_requires_unique_nonempty_mutation_targets() -> None:
  schema = json.loads((PACKAGE / "contract.schema.json").read_text(encoding="utf-8"))
  targets = schema["properties"]["mutation_targets"]

  assert targets["minItems"] == 1
  assert targets["uniqueItems"] is True
  assert targets["items"]["type"] == "string"
  assert targets["items"]["minLength"] == 1
  assert targets["items"]["pattern"] == ".*\\S.*"


@pytest.mark.parametrize(("case_id", "expected_targets", "expected_paths"), [
  ("fp-sem-010", {"show-filters", "filters-panel", "export-panel"}, {
    "testid:show-filters", "testid:filters-panel", "testid:export-panel",
  }),
  ("fp-sem-011", {"download-statement-menu"}, {
    "testid:download-menu-pdf",
    "testid:download-menu-csv",
    "testid:download-statement-menu>li[0]",
    "testid:download-statement-menu>li[1]",
    "testid:download-statement-menu>li[2]",
  }),
  ("fp-sem-012", {
    "spending-chart-caption", "spending-chart-image", "spending-legend",
  }, {
    "testid:spending-chart-caption>#text[0]",
    "testid:spending-chart-image",
    "testid:spending-legend>li[0]>#text[0]",
    "testid:spending-legend>li[2]>#text[0]",
    "testid:spending-legend>li[4]>#text[0]",
  }),
  ("fp-sem-038", {"amount-error", "error-summary-amount"}, {
    "testid:amount-error>#text[1]", "testid:error-summary-amount>#text[0]",
  }),
])
def test_batch_b_compound_contracts_enumerate_every_approved_consequence(
  case_id: str, expected_targets: set[str], expected_paths: set[str],
) -> None:
  path = PACKAGE / "contracts" / "batch-b-reviewed" / f"{case_id}.json"
  data = json.loads(path.read_text(encoding="utf-8"))

  assert set(data["mutation_targets"]) == expected_targets
  assert len(data["mutation_targets"]) == len(expected_targets)
  assert {item["path"] for item in data["states"][0]["dom_differences"]} == expected_paths
  assert data["draft_review"]["status"] == "review-pending"
  assert data["draft_review"]["unresolved_expectations"] == []


def test_fp_sem_011_contract_records_two_removals_and_three_insertions() -> None:
  path = PACKAGE / "contracts" / "batch-b-reviewed" / "fp-sem-011.json"
  differences = json.loads(path.read_text(encoding="utf-8"))["states"][0]["dom_differences"]

  removals = [item for item in differences if item["clean"] is not None and item["seeded"] is None]
  insertions = [item for item in differences if item["clean"] is None and item["seeded"] is not None]
  assert [item["clean"]["children"][0]["value"] for item in removals] == ["CSV", "PDF"]
  assert [item["seeded"]["children"][0]["value"] for item in insertions] == [
    "Freeze card", "Report card lost", "Order new card",
  ]


def test_batch_a_review_record_preserves_contract_digests() -> None:
  review = json.loads((PACKAGE / "batch-a-review.json").read_text(encoding="utf-8"))
  provenance = json.loads((
    PACKAGE / "batch-a-draft-provenance.json"
  ).read_text(encoding="utf-8"))

  assert review["verdict"] == "PASS"
  assert review["findings"] == []
  assert review["completion_marker"] == (
    "ACCESSGRAPH_EXTENSION_BATCH_A_INDEPENDENT_REVIEW_READY"
  )
  assert review["contract_count"] == 34

  provenance_hashes = {
    item["case_id"]: item["sha256"] for item in provenance["contracts"]
  }
  reviewed_hashes = {
    item["case_id"]: item["sha256"] for item in review["reviewed_contracts"]
  }
  assert reviewed_hashes == provenance_hashes
  for case_id, expected in reviewed_hashes.items():
    path = PACKAGE / "contracts" / "batch-a-reviewed" / f"{case_id}.json"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected


def test_batch_b_review_record_preserves_contract_digests() -> None:
  review = json.loads((PACKAGE / "batch-b-review.json").read_text(encoding="utf-8"))
  provenance = json.loads((
    PACKAGE / "batch-b-draft-provenance.json"
  ).read_text(encoding="utf-8"))

  assert review["verdict"] == "PASS"
  assert review["findings"] == []
  assert review["completion_marker"] == (
    "ACCESSGRAPH_EXTENSION_BATCH_B_INDEPENDENT_REVIEW_READY"
  )
  assert review["contract_count"] == 39

  provenance_hashes = {
    item["case_id"]: item["current_sha256"] for item in provenance["contracts"]
  }
  reviewed_hashes = {
    item["case_id"]: item["sha256"] for item in review["reviewed_contracts"]
  }
  assert reviewed_hashes == provenance_hashes
  for case_id, expected in reviewed_hashes.items():
    path = PACKAGE / "contracts" / "batch-b-reviewed" / f"{case_id}.json"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected


def test_batch_c_group_1_review_record_preserves_contract_digests() -> None:
  review = json.loads((
    PACKAGE / "batch-c-group-1-review.json"
  ).read_text(encoding="utf-8"))
  provenance = json.loads((
    PACKAGE / "batch-c-group-1-draft-provenance.json"
  ).read_text(encoding="utf-8"))

  assert review["verdict"] == "PASS"
  assert review["findings"] == []
  assert review["completion_marker"] == (
    "ACCESSGRAPH_EXTENSION_BATCH_C_GROUP_1_INDEPENDENT_REVIEW_READY"
  )
  assert review["contract_count"] == 4

  provenance_hashes = {
    item["case_id"]: item["current_sha256"] for item in provenance["contracts"]
  }
  reviewed_hashes = {
    item["case_id"]: item["sha256"] for item in review["reviewed_contracts"]
  }
  assert reviewed_hashes == provenance_hashes
  for case_id, expected in reviewed_hashes.items():
    path = PACKAGE / "contracts" / "batch-c-group-1-reviewed" / f"{case_id}.json"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected


def test_batch_c_group_2_reviewed_package_preserves_contract_digests() -> None:
  cohort = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-2.json")
  manifest = json.loads((
    PACKAGE / "batch-c-group-2-manifest.json"
  ).read_text(encoding="utf-8"))
  provenance = json.loads((
    PACKAGE / "batch-c-group-2-draft-provenance.json"
  ).read_text(encoding="utf-8"))
  results = json.loads((
    PACKAGE / "batch-c-group-2-results.json"
  ).read_text(encoding="utf-8"))
  review = json.loads((
    PACKAGE / "batch-c-group-2-review.json"
  ).read_text(encoding="utf-8"))

  manifest_ids = {item["case_id"] for item in manifest["cases"]}
  assert len(cohort) == 5
  assert manifest_ids == cohort
  assert set(results["cases"]) == cohort
  assert results["status_counts"] == {
    "PASS": 5,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 0,
    "NOT_APPLICABLE": 0,
  }
  assert results["review"]["status"] == "reviewed"
  assert results["review"]["completion_marker"] == (
    "ACCESSGRAPH_EXTENSION_GRAPH_DESTINATION_ISOLATION_REVIEW_READY")
  assert review["verdict"] == "PASS"
  assert review["findings"] == []
  assert review["completion_marker"] == (
    "ACCESSGRAPH_EXTENSION_GRAPH_DESTINATION_ISOLATION_REVIEW_READY")

  provenance_items = {item["case_id"]: item for item in provenance["contracts"]}
  reviewed_hashes = {item["case_id"]: item["sha256"] for item in review["reviewed_contracts"]}
  assert set(provenance_items) == cohort
  assert reviewed_hashes == {
    case_id: item["current_sha256"] for case_id, item in provenance_items.items()
  }
  for case_id, item in provenance_items.items():
    path = REPOSITORY_ROOT / item["contract"]
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    assert actual == item["current_sha256"]
    previous = item["initial_sha256"]
    for revision in item["revisions"]:
      assert revision["previous_sha256"] == previous
      previous = revision["revised_sha256"]
    assert previous == actual
    assert item["revisions"][-1]["seeded_values_copied"] is False


def test_batch_c_group_3_reviewed_package_preserves_contract_digests() -> None:
  cohort = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-3.json")
  manifest = json.loads((
    PACKAGE / "batch-c-group-3-manifest.json"
  ).read_text(encoding="utf-8"))
  provenance = json.loads((
    PACKAGE / "batch-c-group-3-draft-provenance.json"
  ).read_text(encoding="utf-8"))
  results = json.loads((
    PACKAGE / "batch-c-group-3-results.json"
  ).read_text(encoding="utf-8"))
  review = json.loads((
    PACKAGE / "batch-c-group-3-review.json"
  ).read_text(encoding="utf-8"))

  manifest_ids = {item["case_id"] for item in manifest["cases"]}
  assert len(cohort) == 4
  assert manifest_ids == cohort
  assert set(results["cases"]) == cohort
  assert results["status_counts"] == {
    "PASS": 4,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 0,
    "NOT_APPLICABLE": 0,
  }
  assert results["review"]["status"] == "reviewed"
  assert results["review"]["completion_marker"] == (
    "ACCESSGRAPH_EXTENSION_BATCH_C_GROUP_3_INDEPENDENT_REVIEW_READY")
  assert review["verdict"] == "PASS"
  assert review["findings"] == []
  assert review["completion_marker"] == (
    "ACCESSGRAPH_EXTENSION_BATCH_C_GROUP_3_INDEPENDENT_REVIEW_READY")

  provenance_items = {item["case_id"]: item for item in provenance["contracts"]}
  reviewed_hashes = {
    item["case_id"]: item["sha256"] for item in review["reviewed_contracts"]
  }
  assert set(provenance_items) == cohort
  assert reviewed_hashes == {
    case_id: item["current_sha256"] for case_id, item in provenance_items.items()
  }
  for case_id, item in provenance_items.items():
    path = REPOSITORY_ROOT / item["contract"]
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    assert actual == item["current_sha256"]
    previous = item["initial_sha256"]
    for revision in item["revisions"]:
      assert revision["previous_sha256"] == previous
      previous = revision["revised_sha256"]
    assert previous == actual
    assert item["revisions"][-1]["seeded_values_copied"] is False


def test_batch_c_group_4_partial_promotion_preserves_clean_first_provenance() -> None:
  cohort = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-4.json")
  manifest = json.loads((
    PACKAGE / "batch-c-group-4-manifest.json"
  ).read_text(encoding="utf-8"))
  provenance = json.loads((
    PACKAGE / "batch-c-group-4-draft-provenance.json"
  ).read_text(encoding="utf-8"))
  results = json.loads((
    PACKAGE / "batch-c-group-4-results.json"
  ).read_text(encoding="utf-8"))
  review = json.loads((
    PACKAGE / "batch-c-group-4-review.json"
  ).read_text(encoding="utf-8"))
  reviewed = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-4-reviewed.json")
  insufficient = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-4-insufficient.json")
  reviewed_results = json.loads((
    PACKAGE / "batch-c-group-4-reviewed-results.json"
  ).read_text(encoding="utf-8"))
  insufficient_results = json.loads((
    PACKAGE / "batch-c-group-4-insufficient-results.json"
  ).read_text(encoding="utf-8"))

  assert len(cohort) == 5
  assert {item["case_id"] for item in manifest["cases"]} == cohort
  assert set(results["cases"]) == cohort
  assert reviewed == {"cp-sem-068", "cp-sem-071", "cp-sem-072"}
  assert insufficient == {"cp-sem-066", "cp-sem-067"}
  assert reviewed.isdisjoint(insufficient)
  assert reviewed | insufficient == cohort
  assert set(reviewed_results["cases"]) == reviewed
  assert reviewed_results["status_counts"] == {
    "PASS": 3, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 0, "NOT_APPLICABLE": 0,
  }
  assert set(insufficient_results["cases"]) == insufficient
  assert insufficient_results["status_counts"] == {
    "PASS": 0, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 2, "NOT_APPLICABLE": 0,
  }
  assert results["status_counts"] == {
    "PASS": 3,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 2,
    "NOT_APPLICABLE": 0,
  }
  assert provenance["clean_first"] is True
  assert provenance["prior_planning_seeded_artifacts_reviewed"] is True
  assert len(provenance["contracts"]) == 5
  for item in provenance["contracts"]:
    path = REPOSITORY_ROOT / item["contract"]
    initial = REPOSITORY_ROOT / item["initial_contract_copy"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == item["current_sha256"]
    assert hashlib.sha256(initial.read_bytes()).hexdigest() == item["initial_sha256"]
    previous = item["initial_sha256"]
    for revision in item["revisions"]:
      assert revision["previous_sha256"] == previous
      assert revision["seeded_values_copied"] is False
      previous = revision["revised_sha256"]
    assert previous == item["current_sha256"]
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == "PASS_WITH_EXCEPTIONS"
  assert review["completion_marker"] == (
    "ACCESSGRAPH_EXTENSION_BATCH_C_GROUP_4_REVIEW_READY")
  reviewed_hashes = {
    item["case_id"]: item["sha256"] for item in review["reviewed_contracts"]
  }
  assert set(reviewed_hashes) == reviewed
  for case_id, expected in reviewed_hashes.items():
    path = PACKAGE / "contracts" / "batch-c-group-4-reviewed" / f"{case_id}.json"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
  assert {item["case_id"] for item in review["exceptions"]} == insufficient
  assert all(item["status"] == "INSUFFICIENT_EVIDENCE"
             for item in review["exceptions"])


def test_pilot_contains_two_reviewed_graph_contracts() -> None:
  for case_id in ("cp-sem-014", "fp-sem-028"):
    data = json.loads((
      PACKAGE / "contracts" / "pilot-reviewed" / f"{case_id}.json"
    ).read_text(encoding="utf-8"))
    transition = data["transition"]
    assert transition["destinations_equivalent"] is False
    assert transition["clean_invariant"]["dom_facts"]
    assert transition["clean_invariant"]["ax_fragments"]
    assert transition["seeded_invariant"]["dom_facts"]
    assert transition["seeded_invariant"]["ax_fragments"]
    assert data["draft_review"]["seeded_artifact_consulted_for_expectations"] is False


def test_expected_cohorts_are_independent_and_authoritative() -> None:
  approved = batch.load_expected_case_ids(PACKAGE / "cohorts" / "approved.json")
  pilot = batch.load_expected_case_ids(PACKAGE / "cohorts" / "pilot-reviewed.json")
  batch_a = batch.load_expected_case_ids(PACKAGE / "cohorts" / "batch-a.json")
  batch_b = batch.load_expected_case_ids(PACKAGE / "cohorts" / "batch-b.json")
  batch_c_group_1 = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-1.json")
  batch_c_group_2 = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-2.json")
  batch_c_group_3 = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-3.json")
  batch_c_group_4 = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-4.json")
  batch_c_group_4_reviewed = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-4-reviewed.json")
  batch_c_group_4_insufficient = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-4-insufficient.json")
  batch_c_group_5 = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-5.json")
  batch_c_group_5_reviewed = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-5-reviewed.json")
  batch_c_group_5_insufficient = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-5-insufficient.json")
  implemented_course_finance = batch.load_expected_case_ids(
    REPOSITORY_ROOT / "extension" / "benchmarks" / "case-tracker-extension.csv",
    applications=frozenset({"course-portal", "finance-portal"}),
  )

  assert len(approved) == 10
  assert len(pilot) == 15
  assert len(batch_a) == 34
  assert len(batch_b) == 39
  assert len(batch_c_group_1) == 4
  assert len(batch_c_group_2) == 5
  assert len(batch_c_group_3) == 4
  assert len(batch_c_group_4) == 5
  assert len(batch_c_group_4_reviewed) == 3
  assert len(batch_c_group_4_insufficient) == 2
  assert len(batch_c_group_5) == 5
  assert batch_c_group_5_reviewed == {"fp-sem-062"}
  assert len(batch_c_group_5_insufficient) == 4
  assert batch_c_group_4_reviewed.isdisjoint(batch_c_group_4_insufficient)
  assert batch_c_group_4_reviewed | batch_c_group_4_insufficient == batch_c_group_4
  assert batch_c_group_5_reviewed.isdisjoint(batch_c_group_5_insufficient)
  assert batch_c_group_5_reviewed | batch_c_group_5_insufficient == batch_c_group_5
  assert approved.isdisjoint(pilot)
  assert approved.isdisjoint(batch_a)
  assert approved.isdisjoint(batch_b)
  assert approved.isdisjoint(batch_c_group_1)
  assert pilot.isdisjoint(batch_a)
  assert pilot.isdisjoint(batch_b)
  assert pilot.isdisjoint(batch_c_group_1)
  assert batch_a.isdisjoint(batch_b)
  assert batch_a.isdisjoint(batch_c_group_1)
  assert batch_b.isdisjoint(batch_c_group_1)
  for cohort in (approved, pilot, batch_a, batch_b, batch_c_group_1):
    assert cohort.isdisjoint(batch_c_group_2)
  for cohort in (approved, pilot, batch_a, batch_b, batch_c_group_1,
                 batch_c_group_2):
    assert cohort.isdisjoint(batch_c_group_3)
  for cohort in (approved, pilot, batch_a, batch_b, batch_c_group_1,
                 batch_c_group_2, batch_c_group_3):
    assert cohort.isdisjoint(batch_c_group_4)
  for cohort in (approved, pilot, batch_a, batch_b, batch_c_group_1,
                 batch_c_group_2, batch_c_group_3, batch_c_group_4):
    assert cohort.isdisjoint(batch_c_group_5)
  assert len(implemented_course_finance) == 129
  completed = (approved | pilot | batch_a | batch_b | batch_c_group_1
               | batch_c_group_2 | batch_c_group_3 | batch_c_group_4_reviewed
               | batch_c_group_5_reviewed)
  assert len(completed) == 115

  authored = completed | batch_c_group_4_insufficient | batch_c_group_5_insufficient
  assert len(authored) == 121
  accepted_policy = authored
  assert completed <= accepted_policy
  assert accepted_policy < implemented_course_finance
  assert implemented_course_finance - accepted_policy == {
    "cp-sem-010", "cp-sem-077", "fp-sem-024", "fp-sem-033", "fp-sem-036",
    "fp-sem-065",
    "fp-sem-039", "fp-sem-069",
  }

  remaining = json.loads((
    PACKAGE / "remaining-after-batch-c-group-3.json"
  ).read_text(encoding="utf-8"))
  remaining_ids = {item["case_id"] for item in remaining["cases"]}
  assert len(remaining_ids) == 10
  assert {item["graph_dependency"] for item in remaining["cases"]} == {"graph-dependent"}
  prior_completed = completed - batch_c_group_4_reviewed - batch_c_group_5_reviewed
  assert len(prior_completed) == 111
  assert prior_completed.isdisjoint(remaining_ids)
  assert prior_completed | remaining_ids == accepted_policy
  assert batch_c_group_4 <= remaining_ids

  remaining_after_group_4 = json.loads((
    PACKAGE / "remaining-after-batch-c-group-4.json"
  ).read_text(encoding="utf-8"))
  group_5_ids = {item["case_id"] for item in remaining_after_group_4["cases"]}
  assert len(group_5_ids) == 5
  assert remaining_after_group_4["summary"]["completed_contract_count"] == 114
  assert remaining_after_group_4["summary"]["authored_contract_count"] == 116
  assert remaining_after_group_4["summary"]["reviewed_contract_count"] == 114
  assert remaining_after_group_4["summary"]["review_pending_contract_count"] == 2
  authored_before_group_5 = (
    completed - batch_c_group_5_reviewed | batch_c_group_4_insufficient)
  assert len(authored_before_group_5) == 116
  assert authored_before_group_5.isdisjoint(group_5_ids)
  assert authored_before_group_5 | group_5_ids == accepted_policy


def test_batch_c_group_5_package_tracks_all_final_finance_cases() -> None:
  expected = {"fp-sem-058", "fp-sem-059", "fp-sem-061", "fp-sem-062", "fp-sem-063"}
  cohort = batch.load_expected_case_ids(PACKAGE / "cohorts" / "batch-c-group-5.json")
  manifest = json.loads((
    PACKAGE / "batch-c-group-5-manifest.json"
  ).read_text(encoding="utf-8"))
  provenance = json.loads((
    PACKAGE / "batch-c-group-5-draft-provenance.json"
  ).read_text(encoding="utf-8"))
  results = json.loads((
    PACKAGE / "batch-c-group-5-results.json"
  ).read_text(encoding="utf-8"))
  review = json.loads((
    PACKAGE / "batch-c-group-5-review.json"
  ).read_text(encoding="utf-8"))
  reviewed = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-5-reviewed.json")
  insufficient = batch.load_expected_case_ids(
    PACKAGE / "cohorts" / "batch-c-group-5-insufficient.json")
  reviewed_results = json.loads((
    PACKAGE / "batch-c-group-5-reviewed-results.json"
  ).read_text(encoding="utf-8"))
  insufficient_results = json.loads((
    PACKAGE / "batch-c-group-5-insufficient-results.json"
  ).read_text(encoding="utf-8"))
  remaining = json.loads((
    PACKAGE / "remaining-case-inventory.json"
  ).read_text(encoding="utf-8"))

  assert cohort == expected
  assert {item["case_id"] for item in manifest["cases"]} == expected
  assert {item["case_id"] for item in provenance["contracts"]} == expected
  assert results["status_counts"] == {
    "PASS": 1,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 4,
    "NOT_APPLICABLE": 0,
  }
  assert results["cases"]["fp-sem-062"] == "PASS"
  assert reviewed == {"fp-sem-062"}
  assert insufficient == expected - reviewed
  assert set(reviewed_results["cases"]) == reviewed
  assert reviewed_results["status_counts"] == {
    "PASS": 1, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 0, "NOT_APPLICABLE": 0,
  }
  assert set(insufficient_results["cases"]) == insufficient
  assert insufficient_results["status_counts"] == {
    "PASS": 0, "FAIL": 0, "INSUFFICIENT_EVIDENCE": 4, "NOT_APPLICABLE": 0,
  }
  assert review["verdict"] == "PASS"
  assert review["source_review_verdict"] == "PASS_WITH_EXCEPTIONS"
  assert review["completion_marker"] == (
    "ACCESSGRAPH_EXTENSION_BATCH_C_GROUP_5_REVIEW_READY")
  assert review["reviewed_contracts"] == [{
    "case_id": "fp-sem-062",
    "sha256": "8305fb978df92db63265a9678d08837bbfcf6e638b3059c77335ba3378f6b0f7",
  }]
  assert {item["case_id"] for item in review["exceptions"]} == insufficient
  assert all(item["status"] == "INSUFFICIENT_EVIDENCE"
             for item in review["exceptions"])
  assert remaining["summary"]["case_count"] == 0
  assert remaining["summary"]["reviewed_contract_count"] == 280
  assert remaining["summary"]["completed_contract_count"] == 280
  assert remaining["summary"]["authored_contract_count"] == 286
  assert remaining["summary"]["review_pending_contract_count"] == 6
  assert remaining["cases"] == []

  for item in provenance["contracts"]:
    current = REPOSITORY_ROOT / item["contract"]
    initial = REPOSITORY_ROOT / item["initial_contract_copy"]
    assert hashlib.sha256(current.read_bytes()).hexdigest() == item["current_sha256"]
    assert hashlib.sha256(initial.read_bytes()).hexdigest() == item["initial_sha256"]
    previous = item["initial_sha256"]
    for revision in item["revisions"]:
      assert revision["previous_sha256"] == previous
      previous = revision["revised_sha256"]
    assert previous == item["current_sha256"]


def test_reviewed_current_policy_status_is_explicit() -> None:
  status = json.loads((
    PACKAGE / "reviewed-current-policy-status.json"
  ).read_text(encoding="utf-8"))
  assert status["reviewed_contract_count"] == 280
  assert status["status_counts"] == {
    "PASS": 279,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 1,
    "NOT_APPLICABLE": 0,
  }
  assert status["state_local"] == {"contract_count": 251, "PASS": 251}
  assert set(status["graph_dependent"]["reference_backfill_required"]) == {
    "fp-sem-029",
  }
  assert status["graph_dependent"]["contract_count"] == 29
  assert status["graph_dependent"]["PASS"] == 28
  assert status["legacy_graph_backfill"]["PASS"] == 6
  assert status["legacy_graph_backfill"]["insufficient_cases"] == ["cp-sem-014"]
  assert status["historical_review_records_preserved"] is True


def test_implemented_current_policy_status_reconciles_all_253_cases() -> None:
  status = json.loads((
    PACKAGE / "implemented-current-policy-status.json"
  ).read_text(encoding="utf-8"))
  assert status["implemented_case_count"] == 286
  assert status["coverage"] == {
    "reviewed_contracts": 280,
    "review_pending_contracts": 6,
    "uncontracted_cases": 0,
  }
  assert status["status_counts"] == {
    "PASS": 284,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 2,
    "UNCONTRACTED": 0,
  }
  assert set(status["insufficient_evidence"]) == {
    "fp-sem-029", "fp-sem-063",
  }
  assert set(status["review_pending"]) == {
    "cp-sem-066", "cp-sem-067",
    "fp-sem-058", "fp-sem-059", "fp-sem-061", "fp-sem-063",
  }
  assert status["uncontracted"] == []


def test_current_policy_plan_selects_one_active_contract_for_every_case() -> None:
  plan = json.loads((
    PACKAGE / "current-policy-validation-plan.json"
  ).read_text(encoding="utf-8"))
  manifest = current_policy.build_combined_manifest(plan)
  cases = manifest["cases"]
  by_id = {item["case_id"]: item for item in cases}

  assert len(cases) == 286
  assert len(by_id) == 286
  assert by_id["cp-sem-014"]["contract"] == (
    "contracts/transformed-reference-reviewed/cp-sem-014.json")
  assert by_id["fp-sem-044"]["contract"] == (
    "contracts/pilot-revision-reviewed/fp-sem-044.json")
  assert by_id["cp-sem-061"]["destination_references"] == {
    "clean": "course-cp-sem-061-clean-statistics",
    "seeded": "course-cp-sem-061-seeded-visual-design",
  }
  assert by_id["fp-sem-027"]["destination_references"] == {
    "clean": "finance-fp-sem-027-clean-accounts",
    "seeded": "finance-fp-sem-027-seeded-statements",
  }
  assert by_id["cp-sem-066"]["destination_references"] == {
    "clean": "course-cp-sem-066-natural-step2",
    "seeded": "course-cp-sem-066-initialized-step1-saved",
  }
  assert by_id["fp-sem-061"]["destination_references"] == {
    "clean": "finance-fp-sem-061-natural-six",
    "seeded": "finance-fp-sem-061-initialized-older-only",
  }
  assert by_id["fp-sem-069"] == {
    "case_id": "fp-sem-069",
    "contract": "contracts/finance-fp-sem-069-reviewed/fp-sem-069.json",
    "clean_run": "versioned-observed-runs/fp-sem-069-v1/fp-sem-069/clean",
    "seeded_run": "versioned-observed-runs/fp-sem-069-v1/fp-sem-069/seeded",
  }
  assert by_id["fp-sem-033"] == {
    "case_id": "fp-sem-033",
    "contract": "contracts/finance-fp-sem-033-reviewed/fp-sem-033.json",
    "clean_run": "versioned-observed-runs/finance-three-case-v1/fp-sem-033/clean",
    "seeded_run": "versioned-observed-runs/finance-three-case-v1/fp-sem-033/seeded",
  }
  assert by_id["fp-sem-065"] == {
    "case_id": "fp-sem-065",
    "contract": "contracts/finance-fp-sem-065-reviewed/fp-sem-065.json",
    "clean_run": "versioned-observed-runs/finance-three-case-v1/fp-sem-065/clean",
    "seeded_run": "versioned-observed-runs/finance-three-case-v1/fp-sem-065/seeded",
  }
  assert by_id["fp-sem-024"] == {
    "case_id": "fp-sem-024",
    "contract": "contracts/finance-fp-sem-024-reviewed/fp-sem-024.json",
    "clean_run": "versioned-observed-runs/finance-three-case-v1/fp-sem-024/clean",
    "seeded_run": "versioned-observed-runs/finance-three-case-v1/fp-sem-024/seeded",
  }
  assert by_id["fp-sem-036"] == {
    "case_id": "fp-sem-036",
    "contract": "contracts/finance-fp-sem-036-reviewed/fp-sem-036.json",
    "clean_run": "versioned-observed-runs/four-case-v1/fp-sem-036/clean",
    "seeded_run": "versioned-observed-runs/four-case-v1/fp-sem-036/seeded",
  }
  assert by_id["fp-sem-039"] == {
    "case_id": "fp-sem-039",
    "contract": "contracts/finance-fp-sem-039-reviewed/fp-sem-039.json",
    "clean_run": "versioned-observed-runs/four-case-v1/fp-sem-039/clean",
    "seeded_run": "versioned-observed-runs/four-case-v1/fp-sem-039/seeded",
  }
  assert by_id["cp-sem-077"] == {
    "case_id": "cp-sem-077",
    "contract": "contracts/course-cp-sem-077-reviewed/cp-sem-077.json",
    "clean_run": "versioned-observed-runs/four-case-v1/cp-sem-077/clean",
    "seeded_run": "versioned-observed-runs/four-case-v1/cp-sem-077/seeded",
  }
  assert by_id["cp-sem-010"] == {
    "case_id": "cp-sem-010",
    "contract": "contracts/course-cp-sem-010-reviewed/cp-sem-010.json",
    "clean_run": "versioned-observed-runs/four-case-v1/cp-sem-010/clean",
    "seeded_run": "versioned-observed-runs/four-case-v1/cp-sem-010/seeded",
  }
  assert {
    item["case_id"] for item in cases if item.get("transformed_references")
  } == {"cp-sem-014", "cp-sem-067", "fp-sem-058", "fp-sem-059"}
  preclassified = current_policy.load_preclassified_insufficient_evidence(
    plan, manifest)
  assert set(preclassified) == {"fp-sem-029"}


def test_fp_sem_061_initialized_references_require_exact_human_authorization(
  tmp_path: Path,
) -> None:
  plan = json.loads((
    PACKAGE / "current-policy-validation-plan.json"
  ).read_text(encoding="utf-8"))
  manifest = current_policy.build_combined_manifest(plan)
  source = next(
    item for item in plan["reference_sources"]
    if item["recipe_file"].endswith("fp-sem-061-initialized-reference-recipes-v2.json")
  )
  approval = PACKAGE / "fp-sem-061-frozen-source-reference-human-approval-v2.json"
  assert source["authorization"] == {
    "record": "extension/artifact_validation/fp-sem-061-frozen-source-reference-human-approval-v2.json",
    "sha256": hashlib.sha256(approval.read_bytes()).hexdigest(),
  }

  reference_root, recipes = current_policy.prepare_reference_bundle(
    plan, manifest, tmp_path / "valid")
  assert (reference_root / "finance-fp-sem-061-natural-six").is_dir()
  assert (reference_root / "finance-fp-sem-061-initialized-older-only").is_dir()
  assert recipes.is_file()

  for mutation, message in (
    ("missing", "require exact authorization"),
    ("digest", "authorization digest changed"),
    ("reference", "authorization set is inconsistent"),
  ):
    changed = json.loads(json.dumps(plan))
    changed_source = next(
      item for item in changed["reference_sources"]
      if item["recipe_file"].endswith("fp-sem-061-initialized-reference-recipes-v2.json")
    )
    if mutation == "missing":
      changed_source.pop("authorization")
    elif mutation == "digest":
      changed_source["authorization"]["sha256"] = "0" * 64
    else:
      changed_source["references"]["finance-fp-sem-061-initialized-older-only"] = "0" * 64
    with pytest.raises(batch.ManifestIntegrityError, match=message):
      current_policy.prepare_reference_bundle(
        changed, manifest, tmp_path / mutation)


def test_fp_sem_061_authorization_semantics_are_enforced(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
  plan = json.loads((
    PACKAGE / "current-policy-validation-plan.json"
  ).read_text(encoding="utf-8"))
  manifest = current_policy.build_combined_manifest(plan)
  approval_path = (
    PACKAGE / "fp-sem-061-frozen-source-reference-human-approval-v2.json"
  ).resolve()
  read_json = current_policy._read_json

  for mutation, message in (
    ("initializer-digest", "initializer digest changed"),
    ("seeded-profile", "decision is inconsistent"),
    ("mutation-enabled", "provenance is inconsistent"),
  ):
    def altered(path: Path, *, selected: str = mutation):
      data = json.loads(json.dumps(read_json(path)))
      if path.resolve() != approval_path:
        return data
      if selected == "initializer-digest":
        data["decision"]["initializer"]["sha256"] = "0" * 64
      elif selected == "seeded-profile":
        data["decision"]["profile"] = "finance-portal-fp-sem-061"
      else:
        data["references"][1]["seeded_mutations_activated"] = True
      return data

    monkeypatch.setattr(current_policy, "_read_json", altered)
    with pytest.raises(batch.ManifestIntegrityError, match=message):
      current_policy.prepare_reference_bundle(
        plan, manifest, tmp_path / mutation)


def test_cp_sem_066_initialized_references_require_exact_human_authorization(
  tmp_path: Path,
) -> None:
  plan = json.loads((
    PACKAGE / "current-policy-validation-plan.json"
  ).read_text(encoding="utf-8"))
  manifest = current_policy.build_combined_manifest(plan)
  source = next(
    item for item in plan["reference_sources"]
    if item["recipe_file"].endswith("cp-sem-066-initialized-reference-recipes-v2.json")
  )
  approval = PACKAGE / "cp-sem-066-frozen-source-reference-human-approval-v2.json"
  assert source["authorization"] == {
    "record": "extension/artifact_validation/cp-sem-066-frozen-source-reference-human-approval-v2.json",
    "sha256": hashlib.sha256(approval.read_bytes()).hexdigest(),
  }

  reference_root, recipes = current_policy.prepare_reference_bundle(
    plan, manifest, tmp_path / "valid")
  assert (reference_root / "course-cp-sem-066-natural-step2").is_dir()
  assert (reference_root / "course-cp-sem-066-initialized-step1-saved").is_dir()
  assert recipes.is_file()

  for mutation, message in (
    ("missing", "require exact authorization"),
    ("digest", "authorization digest changed"),
    ("reference", "authorization set is inconsistent"),
  ):
    changed = json.loads(json.dumps(plan))
    changed_source = next(
      item for item in changed["reference_sources"]
      if item["recipe_file"].endswith("cp-sem-066-initialized-reference-recipes-v2.json")
    )
    if mutation == "missing":
      changed_source.pop("authorization")
    elif mutation == "digest":
      changed_source["authorization"]["sha256"] = "0" * 64
    else:
      changed_source["references"]["course-cp-sem-066-initialized-step1-saved"] = (
        "0" * 64)
    with pytest.raises(batch.ManifestIntegrityError, match=message):
      current_policy.prepare_reference_bundle(
        changed, manifest, tmp_path / f"cp-sem-066-{mutation}")


def test_cp_sem_066_authorization_semantics_are_enforced(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
  plan = json.loads((
    PACKAGE / "current-policy-validation-plan.json"
  ).read_text(encoding="utf-8"))
  manifest = current_policy.build_combined_manifest(plan)
  approval_path = (
    PACKAGE / "cp-sem-066-frozen-source-reference-human-approval-v2.json"
  ).resolve()
  read_json = current_policy._read_json

  for mutation, message in (
    ("initializer-digest", "initializer digest changed"),
    ("seeded-profile", "decision is inconsistent"),
    ("mutation-enabled", "provenance is inconsistent"),
  ):
    def altered(path: Path, *, selected: str = mutation):
      data = json.loads(json.dumps(read_json(path)))
      if path.resolve() != approval_path:
        return data
      if selected == "initializer-digest":
        data["decision"]["initializer"]["sha256"] = "0" * 64
      elif selected == "seeded-profile":
        data["decision"]["profile"] = "course-portal-cp-sem-066"
      else:
        data["references"][1]["seeded_mutations_activated"] = True
      return data

    monkeypatch.setattr(current_policy, "_read_json", altered)
    with pytest.raises(batch.ManifestIntegrityError, match=message):
      current_policy.prepare_reference_bundle(
        plan, manifest, tmp_path / f"cp-sem-066-{mutation}")


@pytest.mark.parametrize("current_head", ["a" * 40, "b" * 40])
def test_initialized_source_compatibility_depends_on_content_not_head(
  current_head: str,
) -> None:
  captured = {
    "repository_head": "a" * 40,
    "source_root": "extension/apps/course-portal",
    "file_count": 27,
    "sha256": "c" * 64,
  }
  current = {**captured, "repository_head": current_head}

  assert graph_references._application_source_compatibility_errors(
    captured, current) == []


@pytest.mark.parametrize(
  ("recipe_path", "reference_root", "reference_id"),
  INITIALIZED_REFERENCE_CASES,
)
def test_packaged_initialized_reference_accepts_compatible_integrated_head(
  recipe_path: Path, reference_root: Path, reference_id: str,
) -> None:
  recipes = load_graph_reference_recipes(recipe_path)
  recipe = recipes[reference_id]
  capture = json.loads((
    reference_root / reference_id / "reference_capture.json"
  ).read_text(encoding="utf-8"))
  captured_revision = capture["clean_state_initialization"][
    "application_source_revision"]
  current_revision = graph_references._application_source_revision(
    recipe["application"])
  contract_data = json.loads(recipe["_contract_path"].read_text(encoding="utf-8"))

  assert captured_revision["repository_head"] == (
    "5de33b9820616884f77c1fe31fc630918e850b24")
  assert captured_revision["repository_head"] != current_revision["repository_head"]
  assert {
    key: captured_revision[key] for key in ("source_root", "file_count", "sha256")
  } == {
    key: current_revision[key] for key in ("source_root", "file_count", "sha256")
  }
  result = validate_graph_reference(
    recipes, reference_id, reference_root, contract_from_dict(contract_data),
    contract_data, require_contract_declaration=False)

  assert result["status"] == Status.PASS.value, result
  assert result["provenance"]["status"] == Status.PASS.value


@pytest.mark.parametrize("field", ["source_root", "file_count", "sha256"])
def test_initialized_reference_rejects_changed_current_application_source(
  monkeypatch: pytest.MonkeyPatch, field: str,
) -> None:
  recipe_path, reference_root, reference_id = INITIALIZED_REFERENCE_CASES[0]
  recipes = load_graph_reference_recipes(recipe_path)
  recipe = recipes[reference_id]
  contract_data = json.loads(recipe["_contract_path"].read_text(encoding="utf-8"))
  current = graph_references._application_source_revision(recipe["application"])
  changed = dict(current)
  changed[field] = {
    "source_root": "extension/apps/other",
    "file_count": current["file_count"] + 1,
    "sha256": "0" * 64,
  }[field]
  monkeypatch.setattr(
    graph_references, "_application_source_revision", lambda _application: changed)

  result = validate_graph_reference(
    recipes, reference_id, reference_root, contract_from_dict(contract_data),
    contract_data, require_contract_declaration=False)

  assert result["status"] == Status.FAIL.value
  assert any(field in error for error in result["provenance"]["errors"])


def test_application_source_digest_covers_clean_initializer_source(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
  app_root = tmp_path / "extension" / "apps" / "course-portal"
  initializer = app_root / "src" / "validation" / "cleanInitialState.js"
  initializer.parent.mkdir(parents=True)
  initializer.write_text("export const state = true;\n", encoding="utf-8")
  for name in ("index.html", "package.json", "package-lock.json", "vite.config.js"):
    (app_root / name).write_text(f"{name}\n", encoding="utf-8")
  monkeypatch.setattr(graph_references, "REPOSITORY_ROOT", tmp_path)
  monkeypatch.setattr(
    graph_references.subprocess,
    "run",
    lambda *_args, **_kwargs: subprocess.CompletedProcess(
      _args[0], 0, stdout="a" * 40 + "\n"),
  )
  before = graph_references._application_source_revision("course-portal")

  initializer.write_text("export const state = false;\n", encoding="utf-8")
  after = graph_references._application_source_revision("course-portal")

  assert before["file_count"] == after["file_count"]
  assert before["sha256"] != after["sha256"]


@pytest.mark.parametrize(
  "mutation",
  ["missing-source", "altered-source-digest", "invalid-head", "extra-source-field"],
)
def test_initialized_reference_rejects_untrustworthy_captured_source_provenance(
  tmp_path: Path, mutation: str,
) -> None:
  recipe_path, source_root, reference_id = INITIALIZED_REFERENCE_CASES[0]
  copied_root = tmp_path / mutation
  shutil.copytree(source_root / reference_id, copied_root / reference_id)
  capture_path = copied_root / reference_id / "reference_capture.json"
  capture = json.loads(capture_path.read_text(encoding="utf-8"))
  initialization = capture["clean_state_initialization"]
  if mutation == "missing-source":
    initialization.pop("application_source_revision")
  elif mutation == "altered-source-digest":
    initialization["application_source_revision"]["sha256"] = "0" * 64
  elif mutation == "invalid-head":
    initialization["application_source_revision"]["repository_head"] = "not-a-commit"
  else:
    initialization["application_source_revision"]["unexpected"] = True
  capture_path.write_text(json.dumps(capture), encoding="utf-8")
  recipes = load_graph_reference_recipes(recipe_path)
  recipe = recipes[reference_id]
  contract_data = json.loads(recipe["_contract_path"].read_text(encoding="utf-8"))

  result = validate_graph_reference(
    recipes, reference_id, copied_root, contract_from_dict(contract_data),
    contract_data, require_contract_declaration=False)

  assert result["status"] == Status.FAIL.value
  assert result["provenance"]["status"] == Status.FAIL.value


def test_current_policy_rejects_substituted_initialized_reference(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
  plan = json.loads((
    PACKAGE / "current-policy-validation-plan.json"
  ).read_text(encoding="utf-8"))
  manifest = current_policy.build_combined_manifest(plan)
  tree_sha256 = current_policy.tree_sha256

  def substituted(path: Path) -> str:
    if path.name == "course-cp-sem-066-initialized-step1-saved":
      return "0" * 64
    return tree_sha256(path)

  monkeypatch.setattr(current_policy, "tree_sha256", substituted)

  with pytest.raises(batch.ManifestIntegrityError, match="reference source digest changed"):
    current_policy.prepare_reference_bundle(plan, manifest, tmp_path / "substituted")


def test_current_policy_plan_rejects_duplicate_active_cases() -> None:
  plan = json.loads((
    PACKAGE / "current-policy-validation-plan.json"
  ).read_text(encoding="utf-8"))
  plan["active_manifests"].append("approved-manifest.json")

  with pytest.raises(batch.ManifestIntegrityError, match="duplicate active case"):
    current_policy.build_combined_manifest(plan)


def _cli_summary(
  case_count: int, *, failing: bool = False, insufficient: int = 2,
) -> dict:
  cases = {f"case-{index:03d}": Status.PASS.value for index in range(case_count)}
  for index in range(case_count - insufficient, case_count):
    cases[f"case-{index:03d}"] = Status.INSUFFICIENT_EVIDENCE.value
  if failing:
    cases["case-000"] = Status.FAIL.value
  return {
    "case_count": case_count,
    "executed_case_count": case_count,
    "preclassified_insufficient_evidence": {},
    "status_counts": {
      Status.PASS.value: case_count - insufficient - int(failing),
      Status.FAIL.value: int(failing),
      Status.INSUFFICIENT_EVIDENCE.value: insufficient,
      Status.NOT_APPLICABLE.value: 0,
    },
    "cases": cases,
  }


@pytest.mark.parametrize("case_count", [122, 125, 129, 146, 179, 206, 233])
def test_current_policy_cli_accepts_complete_valid_cohorts(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case_count: int,
) -> None:
  summary = _cli_summary(case_count)
  expected = frozenset(summary["cases"])
  monkeypatch.setattr(current_policy, "_selected_case_ids", lambda _path: expected)
  monkeypatch.setattr(
    current_policy, "run_current_policy_validation", lambda *_args: summary)
  monkeypatch.setattr(sys, "argv", [
    "current-policy-validation", "--output-root", str(tmp_path / "output")])

  with pytest.raises(SystemExit) as exc:
    current_policy.main()

  assert exc.value.code == 0


@pytest.mark.parametrize("mutation", ["missing", "invalid-status", "fail"])
def test_current_policy_cli_rejects_incomplete_or_invalid_results(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mutation: str,
) -> None:
  summary = _cli_summary(125, failing=mutation == "fail")
  expected = frozenset(summary["cases"])
  if mutation == "missing":
    summary["cases"].pop("case-124")
  elif mutation == "invalid-status":
    summary["cases"]["case-124"] = "UNKNOWN"
  monkeypatch.setattr(current_policy, "_selected_case_ids", lambda _path: expected)
  monkeypatch.setattr(
    current_policy, "run_current_policy_validation", lambda *_args: summary)
  monkeypatch.setattr(sys, "argv", [
    "current-policy-validation", "--output-root", str(tmp_path / "output")])

  with pytest.raises(SystemExit) as exc:
    current_policy.main()

  assert exc.value.code == 1


def test_current_policy_cli_rejects_duplicate_selected_case(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
  def reject_duplicate(_path: Path) -> frozenset[str]:
    raise batch.ManifestIntegrityError(
      "duplicate active case across manifests: case-000")

  monkeypatch.setattr(current_policy, "_selected_case_ids", reject_duplicate)
  monkeypatch.setattr(sys, "argv", [
    "current-policy-validation", "--output-root", str(tmp_path / "output")])

  with pytest.raises(SystemExit) as exc:
    current_policy.main()

  assert exc.value.code == 2


def test_current_policy_materializes_only_authorized_transformed_references(
  tmp_path: Path,
) -> None:
  plan = json.loads((
    PACKAGE / "current-policy-validation-plan.json"
  ).read_text(encoding="utf-8"))
  manifest = current_policy.build_combined_manifest(plan)
  bundle = current_policy.prepare_transformed_reference_bundle(
    plan, manifest, tmp_path / "valid")
  assert bundle is not None
  _requirements, _approval, _source, output = bundle
  assert {path.name for path in output.iterdir()} == {
    "cp-sem-014-sorted-newest-label",
    "cp-sem-067-collapse-status",
    "fp-sem-058-email-status",
    "fp-sem-059-reset-status",
  }

  tampered = json.loads(json.dumps(manifest))
  entry = next(item for item in tampered["cases"] if item["case_id"] == "cp-sem-067")
  entry["transformed_references"]["seeded"] = "unauthorized-transformation"
  with pytest.raises(
    batch.ManifestIntegrityError,
    match="authorization set contradicts active manifests",
  ):
    current_policy.prepare_transformed_reference_bundle(
      plan, tampered, tmp_path / "unauthorized")


def test_graph_requirements_cover_the_authoritative_inventory() -> None:
  requirements = batch.load_graph_validation_requirements()

  assert len(requirements) == 35
  assert sum(item["application"] == "booking-scheduler"
             for item in requirements.values()) == 2
  assert sum(item["application"] == "course-portal" for item in requirements.values()) == 14
  assert sum(item["application"] == "finance-portal" for item in requirements.values()) == 13
  assert sum(item["application"] == "task-manager" for item in requirements.values()) == 1
  assert sum(item["application"] == "checkout-flow" for item in requirements.values()) == 5
  assert sum(item["strategy"] == "independent_clean_reference"
             for item in requirements.values()) == 10
  assert sum(item["strategy"] == "paired_transition_invariants"
             for item in requirements.values()) == 20
  assert sum(item["strategy"] == "transformed_clean_reference"
             for item in requirements.values()) == 4
  assert sum(item["strategy"] == "review_required"
             for item in requirements.values()) == 1
  assert {item["destination_relation"] for item in requirements.values()} == {
    "different", "equivalent",
  }
  task_manager = requirements["tm-sem-015"]
  assert task_manager["strategy"] == "paired_transition_invariants"
  assert task_manager["source"] == {
    "clean_state": "state_0000",
    "seeded_state": "state_0000",
    "route": "/tasks/completed",
    "canonical_state": "TM-S11",
  }
  assert task_manager["clean_destination"]["trigger"]["accessible_name"] == "Delete"
  assert task_manager["seeded_destination"]["trigger"]["accessible_name"] == "Save changes"
  assert task_manager["clean_destination"]["canonical_state"] == "TM-S13"
  assert task_manager["seeded_destination"]["canonical_state"] == "TM-S13"


def test_graph_requirements_cannot_omit_an_authoritative_case(tmp_path: Path) -> None:
  data = json.loads((
    PACKAGE / "graph-validation-requirements.json"
  ).read_text(encoding="utf-8"))
  data["cases"] = [item for item in data["cases"] if item["case_id"] != "cp-sem-014"]
  changed = tmp_path / "graph-requirements.json"
  changed.write_text(json.dumps(data), encoding="utf-8")

  with pytest.raises(batch.ManifestIntegrityError, match="do not match authoritative tracker"):
    batch.load_graph_validation_requirements(changed)


def test_tracker_cohort_rejects_foreign_implemented_application(tmp_path: Path) -> None:
  tracker = REPOSITORY_ROOT / "extension" / "benchmarks" / "case-tracker-extension.csv"
  with tracker.open(encoding="utf-8-sig", newline="") as handle:
    reader = csv.DictReader(handle)
    rows = list(reader)
    fieldnames = reader.fieldnames
  assert fieldnames is not None
  foreign = dict(rows[0])
  foreign.update({"case_id": "co-sem-999", "app": "checkout", "status": "implemented"})
  changed = tmp_path / "tracker.csv"
  with changed.open("w", encoding="utf-8", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows([*rows, foreign])

  with pytest.raises(batch.ManifestIntegrityError, match="unsupported app"):
    batch.load_expected_case_ids(changed)


@pytest.mark.parametrize(("case_id", "application"), [
  ("fp-sem-999", "course-portal"),
  ("cp-sem-999", "task-manager"),
  ("bs-sem-999", "task-manager"),
  ("tm-sem-999", "booking-scheduler"),
])
def test_tracker_cohort_rejects_contradictory_application_prefix(
  tmp_path: Path, case_id: str, application: str,
) -> None:
  tracker = REPOSITORY_ROOT / "extension" / "benchmarks" / "case-tracker-extension.csv"
  with tracker.open(encoding="utf-8-sig", newline="") as handle:
    reader = csv.DictReader(handle)
    rows = list(reader)
    fieldnames = reader.fieldnames
  assert fieldnames is not None
  contradictory = dict(rows[0])
  contradictory.update({"case_id": case_id, "app": application, "status": "implemented"})
  changed = tmp_path / "tracker.csv"
  with changed.open("w", encoding="utf-8", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows([*rows, contradictory])

  with pytest.raises(batch.ManifestIntegrityError, match="contradicts app"):
    batch.load_expected_case_ids(changed)


def test_tracker_cohort_rejects_duplicate_id_across_statuses(tmp_path: Path) -> None:
  tracker = REPOSITORY_ROOT / "extension" / "benchmarks" / "case-tracker-extension.csv"
  with tracker.open(encoding="utf-8-sig", newline="") as handle:
    reader = csv.DictReader(handle)
    rows = list(reader)
    fieldnames = reader.fieldnames
  assert fieldnames is not None
  duplicate = dict(rows[0])
  duplicate["status"] = "planned"
  changed = tmp_path / "tracker.csv"
  with changed.open("w", encoding="utf-8", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows([*rows, duplicate])

  with pytest.raises(batch.ManifestIntegrityError, match="duplicate case ids"):
    batch.load_expected_case_ids(changed)


def test_manifest_integrity_accepts_exact_expected_cohort(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
  manifest, _ = _write_manifest_fixture(tmp_path, ("cp-sem-901", "cp-sem-902"))
  monkeypatch.setattr(batch, "validate_case", lambda _clean, _seeded, contract, *_args: {
    "case_id": contract.case_id,
    "overall_status": Status.PASS.value,
  })

  summary = batch.validate_manifest(
    manifest, tmp_path, {"cp-sem-901", "cp-sem-902"})

  assert summary["case_count"] == 2
  assert summary["status_counts"][Status.PASS.value] == 2
  assert summary["cases"] == {"cp-sem-901": "PASS", "cp-sem-902": "PASS"}


def test_manifest_integrity_rejects_empty_manifest(tmp_path: Path) -> None:
  manifest = tmp_path / "manifest.json"
  manifest.write_text('{"cases": []}', encoding="utf-8")

  with pytest.raises(batch.ManifestIntegrityError, match="nonempty cases array"):
    batch.validate_manifest(manifest, tmp_path, {"cp-sem-901"})


def test_manifest_integrity_rejects_duplicate_case_ids(tmp_path: Path) -> None:
  manifest, paths = _write_manifest_fixture(tmp_path, ("cp-sem-901",))
  data = json.loads(manifest.read_text(encoding="utf-8"))
  data["cases"].append(_manifest_item("cp-sem-901", paths["cp-sem-901"].name))
  manifest.write_text(json.dumps(data), encoding="utf-8")

  with pytest.raises(batch.ManifestIntegrityError, match="duplicate manifest case id"):
    batch.validate_manifest(manifest, tmp_path, {"cp-sem-901"})


def test_manifest_integrity_rejects_duplicate_contract_files(tmp_path: Path) -> None:
  manifest, paths = _write_manifest_fixture(tmp_path, ("cp-sem-901",))
  data = json.loads(manifest.read_text(encoding="utf-8"))
  data["cases"].append(_manifest_item("cp-sem-902", paths["cp-sem-901"].name))
  manifest.write_text(json.dumps(data), encoding="utf-8")

  with pytest.raises(batch.ManifestIntegrityError, match="duplicate contract-file reference"):
    batch.validate_manifest(manifest, tmp_path, {"cp-sem-901", "cp-sem-902"})


def test_manifest_integrity_rejects_mislabeled_contract(tmp_path: Path) -> None:
  manifest, paths = _write_manifest_fixture(tmp_path, ("cp-sem-901",))
  data = json.loads(manifest.read_text(encoding="utf-8"))
  data["cases"][0] = _manifest_item("cp-sem-902", paths["cp-sem-901"].name)
  manifest.write_text(json.dumps(data), encoding="utf-8")

  with pytest.raises(batch.ManifestIntegrityError, match="does not match contract case id"):
    batch.validate_manifest(manifest, tmp_path, {"cp-sem-902"})


def test_manifest_integrity_rejects_duplicate_loaded_contract_ids(tmp_path: Path) -> None:
  first = tmp_path / "first.json"
  second = tmp_path / "second.json"
  first.write_text(json.dumps(_contract_data("cp-sem-901")), encoding="utf-8")
  second.write_text(json.dumps(_contract_data("cp-sem-901")), encoding="utf-8")
  manifest = tmp_path / "manifest.json"
  manifest.write_text(json.dumps({
    "cases": [
      _manifest_item("cp-sem-901", first.name),
      _manifest_item("cp-sem-902", second.name),
    ],
  }), encoding="utf-8")

  with pytest.raises(batch.ManifestIntegrityError, match="duplicate loaded contract case id"):
    batch.validate_manifest(manifest, tmp_path, {"cp-sem-901", "cp-sem-902"})


@pytest.mark.parametrize(
  ("expected", "match"),
  [
    ({"cp-sem-901", "cp-sem-902"}, "missing expected cases: cp-sem-902"),
    ({"cp-sem-902"}, "missing expected cases: cp-sem-902; unexpected cases: cp-sem-901"),
  ],
)
def test_manifest_integrity_requires_exact_expected_set(
  tmp_path: Path, expected: set[str], match: str,
) -> None:
  manifest, _ = _write_manifest_fixture(tmp_path, ("cp-sem-901",))

  with pytest.raises(batch.ManifestIntegrityError, match=match):
    batch.validate_manifest(manifest, tmp_path, expected)


def test_manifest_integrity_rejects_missing_contract_path(tmp_path: Path) -> None:
  manifest = tmp_path / "manifest.json"
  manifest.write_text(json.dumps({
    "cases": [_manifest_item("cp-sem-901", "missing.json")],
  }), encoding="utf-8")

  with pytest.raises(batch.ManifestIntegrityError, match="missing or invalid contract path"):
    batch.validate_manifest(manifest, tmp_path, {"cp-sem-901"})


def test_manifest_cli_returns_nonzero_for_integrity_error(tmp_path: Path) -> None:
  manifest = tmp_path / "manifest.json"
  manifest.write_text('{"cases": []}', encoding="utf-8")
  cohort = tmp_path / "cohort.json"
  cohort.write_text(json.dumps({"case_ids": ["cp-sem-901"]}), encoding="utf-8")

  result = subprocess.run(
    [
      sys.executable, "-m", "extension.tools.validate_artifact_contracts",
      "--manifest", str(manifest),
      "--expected-cohort", str(cohort),
      "--artifact-root", str(tmp_path),
    ],
    cwd=REPOSITORY_ROOT,
    capture_output=True,
    text=True,
    check=False,
    timeout=30,
  )

  assert result.returncode != 0
  assert "manifest must contain a nonempty cases array" in result.stderr


def _mutated_independent_reference_pilot_manifest(
  tmp_path: Path, *, remove_reference: bool = False,
  remove_declaration: bool = False, remove_transition: bool = False,
) -> Path:
  data = json.loads((PACKAGE / "pilot-manifest.json").read_text(encoding="utf-8"))
  data["cases"] = [
    item for item in data["cases"] if item["case_id"] == "fp-sem-028"
  ]
  for item in data["cases"]:
    item["contract"] = str((PACKAGE / item["contract"]).resolve())
    if item["case_id"] == "fp-sem-028":
      contract = json.loads(Path(item["contract"]).read_text(encoding="utf-8"))
      if remove_reference:
        item.pop("graph_reference", None)
      if remove_declaration:
        contract["draft_review"].pop("independent_clean_reference", None)
      if remove_transition:
        contract.pop("transition", None)
      changed_contract = tmp_path / "fp-sem-028.json"
      changed_contract.write_text(json.dumps(contract), encoding="utf-8")
      item["contract"] = str(changed_contract)
  manifest = tmp_path / "pilot.json"
  manifest.write_text(json.dumps(data), encoding="utf-8")
  return manifest


def test_required_graph_reference_cannot_be_omitted_from_manifest(tmp_path: Path) -> None:
  manifest = _mutated_independent_reference_pilot_manifest(
    tmp_path, remove_reference=True)

  with pytest.raises(
    batch.ManifestIntegrityError, match="graph_reference required by authoritative requirements",
  ):
    batch.validate_manifest(
      manifest,
      REPOSITORY_ROOT / ".validation-artifacts",
      {"fp-sem-028"},
    )


@pytest.mark.parametrize(
  ("changes", "message"),
  [
    ({"remove_declaration": True}, "lacks its authoritative independent clean reference"),
    ({"remove_transition": True}, "requires source, transition, and destination validation"),
    (
      {"remove_reference": True, "remove_declaration": True, "remove_transition": True},
      "requires source, transition, and destination validation",
    ),
  ],
)
def test_graph_requirement_cannot_be_downgraded_by_contract_or_manifest(
  tmp_path: Path, changes: dict, message: str,
) -> None:
  manifest = _mutated_independent_reference_pilot_manifest(tmp_path, **changes)

  with pytest.raises(batch.ManifestIntegrityError, match=message):
    batch.validate_manifest(
      manifest,
      REPOSITORY_ROOT / ".validation-artifacts",
      {"fp-sem-028"},
    )


def test_unreviewed_graph_strategy_cannot_execute(tmp_path: Path) -> None:
  source = json.loads((
    PACKAGE / "contracts" / "batch-c-group-1-reviewed" / "fp-sem-029.json"
  ).read_text(encoding="utf-8"))
  source["case_id"] = "fp-sem-058"
  source["profile"] = "finance-portal-fp-sem-058"
  source.pop("draft_review", None)
  contract = tmp_path / "fp-sem-058.json"
  contract.write_text(json.dumps(source), encoding="utf-8")
  manifest = tmp_path / "manifest.json"
  manifest.write_text(json.dumps({
    "cases": [_manifest_item("fp-sem-058", contract.name)],
  }), encoding="utf-8")

  requirements = json.loads((
    PACKAGE / "graph-validation-requirements.json"
  ).read_text(encoding="utf-8"))
  pending = {"fp-sem-058", "fp-sem-059", "fp-sem-061", "fp-sem-062", "fp-sem-063"}
  # Rebuild the five inventory records explicitly so the authoritative loader
  # sees a coherent historical review-required cohort.
  for index, item in enumerate(requirements["cases"]):
    case_id = item["case_id"]
    if case_id in pending:
      requirements["cases"][index] = {
        "case_id": case_id,
        "application": "finance-portal",
        "destination_relation": "different",
        "strategy": "review_required",
        "inventory_membership": "remaining",
      }
  requirement_path = tmp_path / "requirements.json"
  requirement_path.write_text(json.dumps(requirements), encoding="utf-8")

  with pytest.raises(batch.ManifestIntegrityError, match="requires a reviewed destination strategy"):
    batch.validate_manifest(
      manifest, tmp_path, {"fp-sem-058"},
      graph_requirements_path=requirement_path,
      graph_inventory_path=PACKAGE / "remaining-after-batch-c-group-4.json",
    )


@pytest.mark.parametrize(
  ("mutation", "message"),
  [
    ("source", "source identity contradicts authoritative requirements"),
    ("destination", "seeded destination contradicts authoritative requirements"),
    ("trigger", "clean destination contradicts authoritative requirements"),
    ("url", "clean destination contradicts authoritative requirements"),
  ],
)
def test_graph_contract_identity_cannot_be_redirected(
  tmp_path: Path, mutation: str, message: str,
) -> None:
  data = json.loads((PACKAGE / "pilot-manifest.json").read_text(encoding="utf-8"))
  for item in data["cases"]:
    item["contract"] = str((PACKAGE / item["contract"]).resolve())
    if item["case_id"] != "cp-sem-014":
      continue
    contract = json.loads(Path(item["contract"]).read_text(encoding="utf-8"))
    contract["draft_review"].pop("independent_clean_reference", None)
    if mutation == "source":
      contract["states"][0]["expected_route"] = "/help"
    elif mutation == "destination":
      contract["transition"]["seeded"]["expected_route"] = "/help"
    elif mutation == "url":
      contract["transition"]["clean"]["expected_url"] = "/catalog?sort=highest"
    else:
      contract["transition"]["clean"]["trigger"]["text"] = "Highest rated"
    changed_contract = tmp_path / "cp-sem-014.json"
    changed_contract.write_text(json.dumps(contract), encoding="utf-8")
    item["contract"] = str(changed_contract)
  manifest = tmp_path / "pilot.json"
  manifest.write_text(json.dumps(data), encoding="utf-8")

  with pytest.raises(batch.ManifestIntegrityError, match=message):
    batch.validate_manifest(
      manifest,
      REPOSITORY_ROOT / ".validation-artifacts",
      batch.load_expected_case_ids(PACKAGE / "cohorts" / "pilot-reviewed.json"),
    )


def test_graph_reference_recipe_cannot_be_substituted_for_another_case(
  tmp_path: Path,
) -> None:
  data = json.loads((PACKAGE / "pilot-manifest.json").read_text(encoding="utf-8"))
  data["cases"] = [
    item for item in data["cases"] if item["case_id"] == "fp-sem-028"
  ]
  for item in data["cases"]:
    item["contract"] = str((PACKAGE / item["contract"]).resolve())
    if item["case_id"] == "fp-sem-028":
      item["graph_reference"] = "course-highest-rated"
  manifest = tmp_path / "pilot.json"
  manifest.write_text(json.dumps(data), encoding="utf-8")

  with pytest.raises(batch.ManifestIntegrityError, match="must be 'finance-page-2'"):
    batch.validate_manifest(
      manifest,
      REPOSITORY_ROOT / ".validation-artifacts",
      {"fp-sem-028"},
    )


@pytest.mark.parametrize("mutation", ["missing", "swapped"])
def test_group_2_destination_reference_bindings_are_authoritative(
  tmp_path: Path, mutation: str,
) -> None:
  data = json.loads((
    PACKAGE / "batch-c-group-2-manifest.json"
  ).read_text(encoding="utf-8"))
  for item in data["cases"]:
    item["contract"] = str((PACKAGE / item["contract"]).resolve())
    if item["case_id"] != "cp-sem-062":
      continue
    if mutation == "missing":
      item.pop("destination_references")
    else:
      references = item["destination_references"]
      references["clean"], references["seeded"] = references["seeded"], references["clean"]
  manifest = tmp_path / "group-2.json"
  manifest.write_text(json.dumps(data), encoding="utf-8")

  with pytest.raises(
    batch.ManifestIntegrityError,
    match="destination_references for cp-sem-062 contradict authoritative requirements",
  ):
    batch.validate_manifest(
      manifest,
      REPOSITORY_ROOT / ".validation-artifacts",
      batch.load_expected_case_ids(PACKAGE / "cohorts" / "batch-c-group-2.json"),
    )


def test_packaged_graph_references_validate_against_reviewed_invariants() -> None:
  recipes = load_graph_reference_recipes(PACKAGE / "graph-reference-recipes.json")

  references = (
    ("finance-page-2", REFERENCE_ROOT),
    ("finance-amount-40", GROUP_1_REFERENCE_ROOT),
    ("course-leave-confirmed", GROUP_1_REFERENCE_ROOT),
  ) + tuple(
    (reference_id, GROUP_2_REFERENCE_ROOT)
    for reference_id in (
      "course-cp-sem-062-clean-lesson-1",
      "course-cp-sem-062-seeded-lesson-3",
      "course-cp-sem-063-clean-fees",
      "course-cp-sem-063-seeded-help",
      "course-cp-sem-064-clean-design",
      "course-category-data",
      "course-cp-sem-069-clean-quiz",
      "course-cp-sem-069-seeded-lesson-2",
      "course-cp-sem-070-clean-lesson-4",
      "course-cp-sem-070-seeded-lesson-2",
    )
  )

  for reference_id, reference_root in references:
    recipe = recipes[reference_id]
    contract = contract_from_dict(json.loads(
      recipe["_contract_path"].read_text(encoding="utf-8")))
    result = validate_graph_reference(recipes, reference_id, reference_root, contract)
    assert result["status"] == Status.PASS.value, result


def test_graph_reference_recipe_rejects_seeded_profile(tmp_path: Path) -> None:
  data = json.loads((PACKAGE / "graph-reference-recipes.json").read_text(encoding="utf-8"))
  data["recipes"][0]["clean_profile"] = "course-portal-cp-sem-014"
  path = tmp_path / "recipes.json"
  path.write_text(json.dumps(data), encoding="utf-8")

  with pytest.raises(GraphReferenceError, match="must use clean profile"):
    load_graph_reference_recipes(path)


@pytest.mark.parametrize(
  ("field", "message"),
  [
    ("case_id", "duplicate graph-reference recipe case"),
    ("output_subdir", "duplicate graph-reference output directory"),
  ],
)
def test_graph_reference_recipes_reject_conflicting_identity(
  tmp_path: Path, field: str, message: str,
) -> None:
  data = json.loads((PACKAGE / "graph-reference-recipes.json").read_text(encoding="utf-8"))
  data["recipes"][1][field] = data["recipes"][0][field]
  for recipe in data["recipes"]:
    recipe["contract"] = str((PACKAGE / recipe["contract"]).resolve())
  path = tmp_path / "recipes.json"
  path.write_text(json.dumps(data), encoding="utf-8")

  with pytest.raises(GraphReferenceError, match=message):
    load_graph_reference_recipes(path)


def test_missing_graph_reference_is_insufficient() -> None:
  recipes = load_graph_reference_recipes(PACKAGE / "graph-reference-recipes.json")
  recipe = recipes["course-highest-rated"]
  contract = contract_from_dict(json.loads(
    recipe["_contract_path"].read_text(encoding="utf-8")))

  result = validate_graph_reference(
    recipes, "course-highest-rated", Path("missing-reference-root"), contract)

  assert result["status"] == Status.INSUFFICIENT_EVIDENCE.value


def test_stale_graph_reference_route_fails(tmp_path: Path) -> None:
  recipes = load_graph_reference_recipes(PACKAGE / "graph-reference-recipes.json")
  source = REFERENCE_ROOT / "finance-page-2"
  copied = tmp_path / "finance-page-2"
  shutil.copytree(source, copied)
  metadata_path = copied / "states" / "state_0001" / "metadata.json"
  metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
  metadata["route"] = "/accounts"
  metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
  recipe = recipes["finance-page-2"]
  contract = contract_from_dict(json.loads(
    recipe["_contract_path"].read_text(encoding="utf-8")))

  result = validate_graph_reference(recipes, "finance-page-2", tmp_path, contract)

  assert result["status"] == Status.FAIL.value


@pytest.mark.parametrize(
  "mutation",
  [
    {"profile": "finance-portal-fp-sem-028", "seeded_mutations_activated": True},
    {"reference_id": "finance-page-2", "case_id": "fp-sem-027"},
  ],
)
def test_graph_reference_rejects_contradictory_provenance(
  tmp_path: Path, mutation: dict,
) -> None:
  recipes = load_graph_reference_recipes(PACKAGE / "graph-reference-recipes.json")
  copied = tmp_path / "finance-page-2"
  shutil.copytree(REFERENCE_ROOT / "finance-page-2", copied)
  provenance_path = copied / "reference_capture.json"
  provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
  provenance.update(mutation)
  provenance_path.write_text(json.dumps(provenance), encoding="utf-8")
  recipe = recipes["finance-page-2"]
  contract = contract_from_dict(json.loads(
    recipe["_contract_path"].read_text(encoding="utf-8")))

  result = validate_graph_reference(recipes, "finance-page-2", tmp_path, contract)

  assert result["status"] == Status.FAIL.value
  assert result["provenance"]["status"] == Status.FAIL.value


def test_graph_reference_rejects_wrong_source_identity(tmp_path: Path) -> None:
  recipes = load_graph_reference_recipes(PACKAGE / "graph-reference-recipes.json")
  copied = tmp_path / "finance-page-2"
  shutil.copytree(REFERENCE_ROOT / "finance-page-2", copied)
  metadata_path = copied / "states" / "state_0000" / "metadata.json"
  metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
  metadata["route"] = "/help"
  metadata["focused_acquisition"]["benchmark_state_id"] = "FP-S006"
  metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
  recipe = recipes["finance-page-2"]
  contract = contract_from_dict(json.loads(
    recipe["_contract_path"].read_text(encoding="utf-8")))

  result = validate_graph_reference(recipes, "finance-page-2", tmp_path, contract)

  assert result["status"] == Status.FAIL.value
  assert result["source_identity"]["status"] == Status.FAIL.value


def _copy_group_3_recipe_package(tmp_path: Path) -> Path:
  data = json.loads((
    PACKAGE / "batch-c-group-3-graph-reference-recipes.json"
  ).read_text(encoding="utf-8"))
  for recipe in data["recipes"]:
    recipe["contract"] = str((PACKAGE / recipe["contract"]).resolve())
  fixtures = tmp_path / "fixtures"
  fixtures.mkdir()
  shutil.copy2(
    PACKAGE / "fixtures" / "finance-insurance-partner.html",
    fixtures / "finance-insurance-partner.html",
  )
  path = tmp_path / "recipes.json"
  path.write_text(json.dumps(data), encoding="utf-8")
  return path


@pytest.mark.parametrize(
  ("mutation", "message"),
  [
    ("missing-declaration", "requires offline_https_response"),
    ("missing-fixture", "fixture does not exist"),
    ("hash-mismatch", "fixture hash"),
    ("wrong-host", "must equal destination.url"),
    ("http", "absolute HTTPS URL"),
    ("unexpected-field", "must contain exactly"),
  ],
)
def test_offline_https_recipe_rejects_untrustworthy_declarations(
  tmp_path: Path, mutation: str, message: str,
) -> None:
  path = _copy_group_3_recipe_package(tmp_path)
  data = json.loads(path.read_text(encoding="utf-8"))
  recipe = next(
    item for item in data["recipes"]
    if item["reference_id"] == "finance-fp-sem-057-clean-partner")
  offline = recipe["offline_https_response"]
  if mutation == "missing-declaration":
    recipe.pop("offline_https_response")
  elif mutation == "missing-fixture":
    offline["fixture"] = "fixtures/missing.html"
  elif mutation == "hash-mismatch":
    offline["sha256"] = "0" * 64
  elif mutation == "wrong-host":
    offline["url"] = "https://wrong.example/"
  elif mutation == "http":
    offline["url"] = "http://insurance.fennick-partner.example/"
    recipe["destination"]["url"] = offline["url"]
    recipe["trigger"]["href"] = offline["url"]
  else:
    offline["redirect"] = True
  path.write_text(json.dumps(data), encoding="utf-8")

  with pytest.raises(GraphReferenceError, match=message):
    load_graph_reference_recipes(path)


def test_offline_https_reference_provenance_requires_fixture_hash(tmp_path: Path) -> None:
  recipes = load_graph_reference_recipes(
    PACKAGE / "batch-c-group-3-graph-reference-recipes.json")
  reference_id = "finance-fp-sem-057-clean-partner"
  copied = tmp_path / reference_id
  shutil.copytree(GROUP_3_REFERENCE_ROOT / reference_id, copied)
  provenance_path = copied / "reference_capture.json"
  provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
  provenance["offline_https_response"]["sha256"] = "0" * 64
  provenance_path.write_text(json.dumps(provenance), encoding="utf-8")
  recipe = recipes[reference_id]
  contract_data = json.loads(recipe["_contract_path"].read_text(encoding="utf-8"))

  result = validate_graph_reference(
    recipes, reference_id, tmp_path, contract_from_dict(contract_data),
    contract_data, require_contract_declaration=False)

  assert result["status"] == Status.FAIL.value
  assert result["provenance"]["status"] == Status.FAIL.value


def test_all_group_3_graph_references_validate() -> None:
  recipes = load_graph_reference_recipes(
    PACKAGE / "batch-c-group-3-graph-reference-recipes.json")
  assert len(recipes) == 8
  for reference_id, recipe in recipes.items():
    contract_data = json.loads(recipe["_contract_path"].read_text(encoding="utf-8"))
    result = validate_graph_reference(
      recipes, reference_id, GROUP_3_REFERENCE_ROOT,
      contract_from_dict(contract_data), contract_data,
      require_contract_declaration=False,
    )
    assert result["status"] == Status.PASS.value, result


def test_all_group_4_available_graph_references_validate() -> None:
  recipes = load_graph_reference_recipes(
    PACKAGE / "batch-c-group-4-graph-reference-recipes.json")
  assert len(recipes) == 6
  for reference_id, recipe in recipes.items():
    contract_data = json.loads(recipe["_contract_path"].read_text(encoding="utf-8"))
    result = validate_graph_reference(
      recipes, reference_id, GROUP_4_REFERENCE_ROOT,
      contract_from_dict(contract_data), contract_data,
      require_contract_declaration=False,
    )
    assert result["status"] == Status.PASS.value, result


def test_all_group_5_available_graph_references_validate() -> None:
  recipes = load_graph_reference_recipes(
    PACKAGE / "batch-c-group-5-graph-reference-recipes.json")
  assert set(recipes) == {
    "finance-fp-sem-062-clean-rename",
    "finance-fp-sem-062-seeded-close",
  }
  for reference_id, recipe in recipes.items():
    contract_data = json.loads(recipe["_contract_path"].read_text(encoding="utf-8"))
    result = validate_graph_reference(
      recipes, reference_id, GROUP_5_REFERENCE_ROOT,
      contract_from_dict(contract_data), contract_data,
      require_contract_declaration=False,
    )
    assert result["status"] == Status.PASS.value, result


def test_authoritative_absolute_url_cannot_be_downgraded_by_contract(
  tmp_path: Path,
) -> None:
  contract_data = json.loads((
    PACKAGE / "contracts" / "batch-c-group-3-reviewed" / "fp-sem-057.json"
  ).read_text(encoding="utf-8"))
  contract_data["transition"]["clean"]["expected_url"] = "/"
  contract_path = tmp_path / "fp-sem-057.json"
  contract_path.write_text(json.dumps(contract_data), encoding="utf-8")
  manifest_data = json.loads((
    PACKAGE / "batch-c-group-3-manifest.json"
  ).read_text(encoding="utf-8"))
  for item in manifest_data["cases"]:
    item["contract"] = (
      str(contract_path) if item["case_id"] == "fp-sem-057"
      else str((PACKAGE / item["contract"]).resolve()))
  manifest_path = tmp_path / "manifest.json"
  manifest_path.write_text(json.dumps(manifest_data), encoding="utf-8")

  with pytest.raises(
    batch.ManifestIntegrityError,
    match="clean destination contradicts authoritative requirements",
  ):
    batch.validate_manifest(
      manifest_path,
      REPOSITORY_ROOT / ".validation-artifacts",
      batch.load_expected_case_ids(PACKAGE / "cohorts" / "batch-c-group-3.json"),
    )
