from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

import extension.tools.validate_artifact_contracts as batch
from extension.tools.artifact_isolation import Status, contract_from_dict
from extension.tools.transformed_references import (
  APPROVAL_SCHEMA_VERSION,
  SCHEMA_VERSION,
  TransformedReferenceError,
  approval_record_sha256,
  apply_ax_transformations,
  apply_dom_transformations,
  build_transformed_reference,
  compute_expected_digests,
  load_transformation_authorizations,
  recipe_sha256,
  requirements_sha256,
  tree_sha256,
  validate_transformed_reference,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
PACKAGE = REPOSITORY_ROOT / "extension" / "artifact_validation"


def _write_json(path: Path, value: object) -> None:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _case_spec(case_id: str) -> dict:
  if case_id == "cp-sem-014":
    return {
      "application": "course-portal",
      "profile": "course-portal-clean",
      "source_association": {
        "source": {
          "focused_state": "catalog-sort-open",
          "route": "/catalog",
          "canonical_state": "CP-S001",
        },
        "trigger": {
          "data_testid": "sort-option-rating",
          "text": "Highest rated",
          "action_text": "activate Highest rated",
        },
        "destination": {
          "focused_state": "catalog-highest-rated",
          "route": "/catalog",
          "canonical_state": "CP-S001",
        },
      },
      "target_association": {
        "source": {
          "focused_state": "catalog-sort-open",
          "route": "/catalog",
          "canonical_state": "CP-S001",
        },
        "trigger": {"data_testid": "sort-option-newest", "text": "Newest first"},
        "destination": {
          "focused_state": "catalog-sorted",
          "route": "/catalog",
          "canonical_state": "CP-S001",
        },
      },
      "source_dom": (
        '<html><body><main data-testid="route-catalog">'
        '<p data-testid="sort-summary">Sorted by: Highest rated</p>'
        '<article data-testid="course-card-statistics">Statistics for Research</article>'
        '</main></body></html>'
      ),
      "source_ax": (
        '- main:\n'
        '  - paragraph: "Sorted by: Highest rated"\n'
        '  - article: Statistics for Research'
      ),
      "dom_transformations": [{
        "operation": "replace_text",
        "target_path": "testid:sort-summary>#text[0]",
        "before": "Sorted by: Highest rated",
        "after": "Sorted by: Newest first",
      }],
      "ax_transformations": [{
        "operation": "replace_line",
        "before": '  - paragraph: "Sorted by: Highest rated"',
        "after": '  - paragraph: "Sorted by: Newest first"',
      }],
      "expected_text": "Sorted by: Newest first",
      "contract": PACKAGE / "contracts" / "pilot-reviewed" / "cp-sem-014.json",
    }
  if case_id == "fp-sem-058":
    return {
      "application": "finance-portal",
      "profile": "finance-portal-clean",
      "source_association": {
        "source": {
          "focused_state": "profile",
          "route": "/profile",
          "canonical_state": "FP-S007",
        },
        "trigger": {
          "data_testid": "open-security-panel",
          "text": "Two-step verification",
          "action_text": "open two-step verification",
        },
        "destination": {
          "focused_state": "profile-empty-status",
          "route": "/profile",
          "canonical_state": "FP-S007",
          "url": "/profile",
        },
      },
      "target_association": {
        "source": {
          "focused_state": "profile",
          "route": "/profile",
          "canonical_state": "FP-S007",
        },
        "trigger": {
          "data_testid": "send-code-sms",
          "text": "Send code by SMS",
          "accessible_name": "Send code by SMS",
        },
        "destination": {
          "focused_state": "profile-destination",
          "route": "/profile",
          "canonical_state": "FP-S007",
          "url": "/profile",
        },
      },
      "source_dom": (
        '<html><body><main data-testid="route-profile">'
        '<h1>Profile</h1><section aria-labelledby="language-heading">'
        '<h2 id="language-heading">Language</h2>'
        '<p role="status" data-testid="language-status"></p></section>'
        '<section aria-labelledby="two-step-heading">'
        '<h2 id="two-step-heading">Two-step verification</h2>'
        '<p>We send a 6-digit code to your phone number ending 21.</p>'
        '<button data-testid="send-code-sms">Send code by SMS</button>'
        '<p role="status" data-testid="code-status"></p>'
        '<label for="one-time-code">One-time code</label>'
        '<p id="one-time-code-hint">Enter the 6 digits from the SMS.</p>'
        '<input id="one-time-code"><button>Verify code</button></section>'
        '</main></body></html>'
      ),
      "source_ax": (
        '- main "Profile":\n'
        '  - heading "Profile" [level=1]\n'
        '  - region "Language":\n'
        '    - heading "Language" [level=2]\n'
        '    - status\n'
        '  - region "Two-step verification":\n'
        '    - heading "Two-step verification" [level=2]\n'
        '    - paragraph: We send a 6-digit code to your phone number ending 21.\n'
        '    - button "Send code by SMS"\n'
        '    - status\n'
        '    - text: One-time code\n'
        '    - paragraph: Enter the 6 digits from the SMS.\n'
        '    - textbox "One-time code"\n'
        '    - button "Verify code"'
      ),
      "dom_transformations": [{
        "operation": "insert_text",
        "target_path": "testid:code-status",
        "before": None,
        "after": "Code sent to your email address.",
      }],
      "ax_transformations": [{
        "operation": "replace_line_in_context",
        "before": [
          '  - region "Two-step verification":',
          '    - heading "Two-step verification" [level=2]',
          '    - paragraph: We send a 6-digit code to your phone number ending 21.',
          '    - button "Send code by SMS"',
          '    - status',
          '    - text: One-time code',
          '    - paragraph: Enter the 6 digits from the SMS.',
          '    - textbox "One-time code"',
          '    - button "Verify code"',
        ],
        "after": [
          '  - region "Two-step verification":',
          '    - heading "Two-step verification" [level=2]',
          '    - paragraph: We send a 6-digit code to your phone number ending 21.',
          '    - button "Send code by SMS"',
          '    - status: Code sent to your email address.',
          '    - text: One-time code',
          '    - paragraph: Enter the 6 digits from the SMS.',
          '    - textbox "One-time code"',
          '    - button "Verify code"',
        ],
      }],
      "expected_text": "Code sent to your email address.",
      "contract": (
        PACKAGE / "contracts" / "batch-c-group-5-review-pending" / "fp-sem-058.json"
      ),
    }
  raise AssertionError(case_id)


def _write_natural_reference(root: Path, case_id: str, spec: dict) -> Path:
  run = root / f"{case_id}-natural"
  source_state = "state_0000"
  destination_state = "state_0001"
  source_identity = spec["source_association"]["source"]
  destination_identity = spec["source_association"]["destination"]
  trigger = spec["source_association"]["trigger"]
  source_url = f"http://127.0.0.1:4173{source_identity['route']}"
  destination_url = f"http://127.0.0.1:4173{destination_identity['route']}"

  for state_id, identity, dom, ax in (
    (source_state, source_identity, '<html><body><main>Source</main></body></html>', '- main: Source'),
    (destination_state, destination_identity, spec["source_dom"], spec["source_ax"]),
  ):
    state_dir = run / "states" / state_id
    state_dir.mkdir(parents=True, exist_ok=True)
    url = source_url if state_id == source_state else destination_url
    _write_json(state_dir / "metadata.json", {
      "state_id": state_id,
      "url": url,
      "route": identity["route"],
      "html_hash": "source-html-hash",
      "dom_identity_hash": "source-dom-identity",
      "focused_acquisition": {
        "focused_state_name": identity["focused_state"],
        "benchmark_state_id": identity["canonical_state"],
      },
    })
    (state_dir / "dom.html").write_text(dom, encoding="utf-8")
    _write_json(state_dir / "aria_snapshot.json", {"raw": ax})

  states = [
    {
      "state_id": source_state,
      "benchmark_state_id": source_identity["canonical_state"],
      "focused_state_name": source_identity["focused_state"],
      "route": source_identity["route"],
      "parent_state_id": None,
    },
    {
      "state_id": destination_state,
      "benchmark_state_id": destination_identity["canonical_state"],
      "focused_state_name": destination_identity["focused_state"],
      "route": destination_identity["route"],
      "parent_state_id": source_state,
    },
  ]
  _write_json(run / "run_metadata.json", {
    "schema_version": "1",
    "run_id": run.name,
    "run_dir": str(run),
    "app_name": spec["application"],
    "benchmark_name": f"clean-reference-{case_id}-natural",
    "source_script": "extension/tools/capture_graph_references.py",
    "state_count": 2,
    "transition_count": 1,
    "states": states,
  })
  primary_trigger = {key: value for key, value in trigger.items() if key != "action_text"}
  transition = {
    "from": source_state,
    "to": destination_state,
    "action": {
      "type": "focused_script_step",
      "text": trigger.get("action_text", trigger.get("text")),
      "primary_trigger": primary_trigger,
    },
  }
  _write_json(run / "graph.json", {
    "start_state": source_state,
    "states": [source_state, destination_state],
    "nodes": [
      {
        "state_id": source_state,
        "url": source_url,
        "route": source_identity["route"],
        "benchmark_state_id": source_identity["canonical_state"],
        "focused_state_name": source_identity["focused_state"],
      },
      {
        "state_id": destination_state,
        "url": destination_url,
        "route": destination_identity["route"],
        "benchmark_state_id": destination_identity["canonical_state"],
        "focused_state_name": destination_identity["focused_state"],
      },
    ],
    "edges": [transition],
  })
  _write_json(run / "transitions.json", [transition])
  _write_json(run / "reference_capture.json", {
    "schema_version": "clean-graph-reference-capture-v1",
    "reference_id": f"{case_id}-natural",
    "case_id": case_id,
    "application": spec["application"],
    "profile": spec["profile"],
    "source": source_identity,
    "destination": destination_identity,
    "trigger": trigger,
    "seeded_mutations_activated": False,
  })
  return run


def _authorization(case_id: str, source_root: Path, spec: dict) -> dict:
  run = _write_natural_reference(source_root, case_id, spec)
  item = {
    "transformation_id": f"{case_id}-test-transformed",
    "recipe_version": 1,
    "case_id": case_id,
    "application": spec["application"],
    "contract_invariant": "seeded",
    "output_subdir": f"{case_id}-derived",
    "source_reference": {
      "reference_id": f"{case_id}-natural",
      "run_subdir": run.name,
      "destination_state": spec["source_association"]["destination"]["focused_state"],
      "tree_sha256": tree_sha256(run),
      "clean_profile": spec["profile"],
      "seeded_mutations_activated": False,
    },
    "source_association": spec["source_association"],
    "target_association": spec["target_association"],
    "consequences": [{
      "consequence_id": "primary-semantic-change",
      "dom": spec["dom_transformations"][0],
      "accessibility": {
        "mode": "transform",
        "association": {
          "basis": "independent_review",
          "dom_target_path": spec["dom_transformations"][0]["target_path"],
          "reviewed_context": "The reviewed AX operation is the accessibility consequence of this DOM target.",
        },
        "operations": spec["ax_transformations"],
      },
    }],
    "authoritative_evidence": [
      "Approved tracker semantics",
      "Independent clean capture and exact text transformation",
    ],
    "expected": {
      "dom_sha256": "0" * 64,
      "ax_sha256": "0" * 64,
      "reference_digest": "0" * 64,
    },
  }
  item["expected"] = compute_expected_digests(item, source_root)
  return item


def _write_requirements(path: Path, items: list[dict], *, status: str = "test-only") -> Path:
  _write_json(path, {
    "schema_version": SCHEMA_VERSION,
    "review_status": status,
    "review_marker": "DISPOSABLE_TRANSFORMED_REFERENCE_TEST_FIXTURE",
    "authorizations": items,
  })
  return path


def _write_approval(path: Path, requirements: Path, items: list[dict]) -> Path:
  _write_json(path, {
    "schema_version": APPROVAL_SCHEMA_VERSION,
    "approval_id": "independent-test-review",
    "review_status": "independently-reviewed",
    "review_marker": "INDEPENDENT_TEST_REVIEW_COMPLETE",
    "requirements_sha256": requirements_sha256(requirements),
    "authorizations": [{
      "transformation_id": item["transformation_id"],
      "case_id": item["case_id"],
      "application": item["application"],
      "contract_invariant": item["contract_invariant"],
      "source_reference_id": item["source_reference"]["reference_id"],
      "source_tree_sha256": item["source_reference"]["tree_sha256"],
      "recipe_sha256": recipe_sha256(item),
    } for item in items],
  })
  return path


def _prepared(tmp_path: Path, case_id: str):
  source_root = tmp_path / "sources"
  output_root = tmp_path / "derived"
  spec = _case_spec(case_id)
  item = _authorization(case_id, source_root, spec)
  requirements = _write_requirements(tmp_path / "requirements.json", [item])
  loaded = load_transformation_authorizations(requirements, allow_test_only=True)
  return spec, item, loaded, source_root, output_root, requirements


def _replace_fp58_source_dom(
  item: dict, source_root: Path, before: str, after: str,
) -> dict:
  changed = copy.deepcopy(item)
  run = source_root / "fp-sem-058-natural"
  dom_path = run / "states" / "state_0001" / "dom.html"
  dom = dom_path.read_text(encoding="utf-8")
  assert before in dom
  dom_path.write_text(dom.replace(before, after, 1), encoding="utf-8")
  changed["source_reference"]["tree_sha256"] = tree_sha256(run)
  return changed


@pytest.mark.parametrize("case_id", ["cp-sem-014", "fp-sem-058"])
def test_disposable_representative_transform_builds_and_binds_exactly(
  tmp_path: Path, case_id: str,
) -> None:
  spec, item, loaded, source_root, output_root, _requirements = _prepared(tmp_path, case_id)
  result = build_transformed_reference(
    loaded, item["transformation_id"], source_root, output_root)
  contract = contract_from_dict(json.loads(spec["contract"].read_text(encoding="utf-8")))
  checked = validate_transformed_reference(
    loaded, item["transformation_id"], source_root, output_root, contract, "seeded")

  assert result["status"] == Status.PASS.value
  assert checked["status"] == Status.PASS.value
  assert result["destination_state"] == spec["target_association"]["destination"]["focused_state"]
  run = Path(result["run"])
  state = run / "states" / "state_0001"
  assert spec["expected_text"] in (state / "dom.html").read_text(encoding="utf-8")
  assert spec["expected_text"] in json.loads(
    (state / "aria_snapshot.json").read_text(encoding="utf-8"))["raw"]
  provenance = json.loads((run / "transformed_reference.json").read_text(encoding="utf-8"))
  assert provenance["reference_kind"] == "transformed_clean_reference"
  assert provenance["derived"] is True
  assert provenance["seeded_mutations_activated"] is False
  assert provenance["source_association"] == spec["source_association"]
  assert provenance["target_association"] == spec["target_association"]
  assert provenance["result"]["reference_digest"] == item["expected"]["reference_digest"]
  run_metadata = json.loads((run / "run_metadata.json").read_text(encoding="utf-8"))
  assert run_metadata["states"][1]["focused_state_name"] == (
    spec["target_association"]["destination"]["focused_state"])


def test_test_only_and_contract_local_authorization_are_not_accepted(tmp_path: Path) -> None:
  _spec, _item, _loaded, _source, _output, requirements = _prepared(
    tmp_path, "cp-sem-014")
  with pytest.raises(TransformedReferenceError, match="test-only.*not approved"):
    load_transformation_authorizations(requirements)

  contract = json.loads(
    (PACKAGE / "contracts" / "pilot-reviewed" / "cp-sem-014.json").read_text(
      encoding="utf-8"))
  contract["draft_review"]["transformed_clean_reference"] = "self-authorized"
  assert "transformed_clean_reference" not in json.loads(
    requirements.read_text(encoding="utf-8"))

  contract_path = tmp_path / "self-authorizing-contract.json"
  _write_json(contract_path, {
    "schema_version": "artifact-isolation-contract-v1",
    "case_id": "cp-sem-901",
    "application": "course-portal",
    "profile": "course-portal-cp-sem-901",
    "effects": [{
      "seed_id": "cp-sem-901", "subject_id": "sample", "property": "text",
      "value": "Seeded",
    }],
    "mutation_targets": ["sample"],
    "states": [{
      "label": "source", "clean_state": "source", "seeded_state": "source",
      "expected_route": "/sample", "expected_canonical_state": "CP-S999",
      "dom_differences": [], "ax_replacements": [],
    }],
    "draft_review": {"transformed_clean_reference": "self-authorized"},
  })
  manifest = tmp_path / "self-authorizing-manifest.json"
  _write_json(manifest, {"cases": [{
    "case_id": "cp-sem-901",
    "contract": contract_path.name,
    "clean_run": "clean",
    "seeded_run": "seeded",
    "transformed_references": {"seeded": "self-authorized"},
  }]})
  with pytest.raises(batch.ManifestIntegrityError, match="not authoritative"):
    batch._load_manifest_entries(manifest, {"cp-sem-901"}, {})


def test_self_declared_approval_and_recipe_changes_after_review_are_rejected(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "cp-sem-014")
  arbitrary = copy.deepcopy(item)
  arbitrary["consequences"][0]["dom"]["after"] = "Author-selected value"
  arbitrary["consequences"][0]["accessibility"]["operations"][0] = {
    "operation": "replace_line",
    "before": "  - article: Statistics for Research",
    "after": "  - article: Unrelated changed article",
  }
  arbitrary["authoritative_evidence"] = ["Recipe author asserts approval"]
  arbitrary["expected"] = compute_expected_digests(arbitrary, source_root)
  requirements = _write_requirements(
    tmp_path / "self-approved.json", [arbitrary], status="approved")

  with pytest.raises(TransformedReferenceError, match="separate reviewed approval"):
    load_transformation_authorizations(requirements)

  approval = _write_approval(tmp_path / "review.json", requirements, [arbitrary])
  changed_document = json.loads(requirements.read_text(encoding="utf-8"))
  changed_document["authorizations"][0]["authoritative_evidence"] = [
    "Changed after independent review"]
  _write_json(requirements, changed_document)
  with pytest.raises(TransformedReferenceError, match="reviewed document"):
    load_transformation_authorizations(requirements, approval)


def test_contract_binding_requires_exact_target_focused_state(tmp_path: Path) -> None:
  spec, item, _loaded, source_root, output_root, _requirements = _prepared(
    tmp_path, "cp-sem-014")
  changed = copy.deepcopy(item)
  changed["target_association"]["destination"]["focused_state"] = (
    "wrong-same-route-destination")
  changed["expected"] = compute_expected_digests(changed, source_root)
  requirements = _write_requirements(tmp_path / "wrong-focused.json", [changed])
  loaded = load_transformation_authorizations(requirements, allow_test_only=True)
  build_transformed_reference(
    loaded, changed["transformation_id"], source_root, output_root)
  contract = contract_from_dict(json.loads(spec["contract"].read_text(encoding="utf-8")))
  with pytest.raises(TransformedReferenceError, match="destination identity"):
    validate_transformed_reference(
      loaded, changed["transformation_id"], source_root, output_root, contract, "seeded")


def test_missing_derived_focused_state_metadata_fails(tmp_path: Path) -> None:
  _spec, item, loaded, source_root, output_root, _requirements = _prepared(
    tmp_path, "cp-sem-014")
  built = build_transformed_reference(
    loaded, item["transformation_id"], source_root, output_root)
  run = Path(built["run"])
  state_metadata_path = run / "states" / "state_0001" / "metadata.json"
  state_metadata = json.loads(state_metadata_path.read_text(encoding="utf-8"))
  state_metadata["focused_acquisition"].pop("focused_state_name")
  _write_json(state_metadata_path, state_metadata)
  result = validate_transformed_reference(
    loaded, item["transformation_id"], source_root, output_root)
  assert result["status"] == Status.FAIL.value
  assert any("identity" in error for error in result["errors"])


def test_consequence_association_rejects_missing_mismatched_and_extra_ax(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, _source, _output, _requirements = _prepared(
    tmp_path, "cp-sem-014")

  missing = copy.deepcopy(item)
  missing["consequences"][0]["accessibility"]["operations"] = []
  path = _write_requirements(tmp_path / "missing-ax.json", [missing])
  with pytest.raises(TransformedReferenceError, match="operations must be nonempty"):
    load_transformation_authorizations(path, allow_test_only=True)

  mismatched = copy.deepcopy(item)
  mismatched["consequences"][0]["accessibility"]["association"][
    "dom_target_path"] = "testid:unrelated"
  path = _write_requirements(tmp_path / "mismatched-ax.json", [mismatched])
  with pytest.raises(TransformedReferenceError, match="different DOM target"):
    load_transformation_authorizations(path, allow_test_only=True)

  extra = copy.deepcopy(item)
  extra["ax_transformations"] = [{
    "operation": "replace_line", "before": "unreviewed", "after": "extra",
  }]
  path = _write_requirements(tmp_path / "extra-ax.json", [extra])
  with pytest.raises(TransformedReferenceError, match="invalid keys"):
    load_transformation_authorizations(path, allow_test_only=True)


def test_incorrect_ax_context_does_not_build(tmp_path: Path) -> None:
  _spec, item, _loaded, source_root, output_root, _requirements = _prepared(
    tmp_path, "cp-sem-014")
  changed = copy.deepcopy(item)
  changed["consequences"][0]["accessibility"]["operations"][0]["before"] = (
    "  - paragraph: missing context")
  requirements = _write_requirements(tmp_path / "wrong-ax-context.json", [changed])
  loaded = load_transformation_authorizations(requirements, allow_test_only=True)
  with pytest.raises(TransformedReferenceError, match="expected one exact line, found 0"):
    build_transformed_reference(
      loaded, changed["transformation_id"], source_root, output_root)
  result = validate_transformed_reference(
    loaded, changed["transformation_id"], source_root, output_root)
  assert result["status"] == Status.INSUFFICIENT_EVIDENCE.value


def test_explicit_reviewed_dom_only_consequence_preserves_ax(tmp_path: Path) -> None:
  _spec, item, _loaded, source_root, output_root, _requirements = _prepared(
    tmp_path, "cp-sem-014")
  changed = copy.deepcopy(item)
  changed["consequences"][0]["accessibility"] = {
    "mode": "unchanged",
    "reviewed_justification": "This synthetic DOM text is intentionally absent from AX.",
  }
  changed["expected"] = compute_expected_digests(changed, source_root)
  requirements = _write_requirements(tmp_path / "dom-only.json", [changed])
  loaded = load_transformation_authorizations(requirements, allow_test_only=True)
  built = build_transformed_reference(
    loaded, changed["transformation_id"], source_root, output_root)
  result = validate_transformed_reference(
    loaded, changed["transformation_id"], source_root, output_root)
  assert built["status"] == Status.PASS.value
  assert result["status"] == Status.PASS.value


def test_multiple_explicit_consequences_are_applied_as_reviewed(tmp_path: Path) -> None:
  _spec, item, _loaded, source_root, output_root, _requirements = _prepared(
    tmp_path, "cp-sem-014")
  changed = copy.deepcopy(item)
  changed["consequences"].append({
    "consequence_id": "course-title-change",
    "dom": {
      "operation": "replace_text",
      "target_path": "testid:course-card-statistics>#text[0]",
      "before": "Statistics for Research",
      "after": "Reviewed Statistics title",
    },
    "accessibility": {
      "mode": "transform",
      "association": {
        "basis": "independent_review",
        "dom_target_path": "testid:course-card-statistics>#text[0]",
        "reviewed_context": "The article AX line exposes the same reviewed course title.",
      },
      "operations": [{
        "operation": "replace_line",
        "before": "  - article: Statistics for Research",
        "after": "  - article: Reviewed Statistics title",
      }],
    },
  })
  changed["expected"] = compute_expected_digests(changed, source_root)
  requirements = _write_requirements(tmp_path / "multiple.json", [changed])
  loaded = load_transformation_authorizations(requirements, allow_test_only=True)
  build_transformed_reference(
    loaded, changed["transformation_id"], source_root, output_root)
  result = validate_transformed_reference(
    loaded, changed["transformation_id"], source_root, output_root)
  assert result["status"] == Status.PASS.value


def test_derived_reference_tree_is_portable_across_output_roots(tmp_path: Path) -> None:
  _spec, item, loaded, source_root, _output_root, _requirements = _prepared(
    tmp_path, "cp-sem-014")
  first = build_transformed_reference(
    loaded, item["transformation_id"], source_root, tmp_path / "first-root")
  second = build_transformed_reference(
    loaded, item["transformation_id"], source_root, tmp_path / "second-root")
  assert tree_sha256(Path(first["run"])) == tree_sha256(Path(second["run"]))


@pytest.mark.parametrize(("field", "value", "message"), [
  ("clean_profile", "course-portal-cp-sem-014", "must use clean profile"),
  ("seeded_mutations_activated", True, "mutations inactive"),
])
def test_loader_rejects_seeded_or_nonclean_sources(
  tmp_path: Path, field: str, value: object, message: str,
) -> None:
  _spec, item, _loaded, _source, _output, _requirements = _prepared(
    tmp_path, "cp-sem-014")
  changed = copy.deepcopy(item)
  changed["source_reference"][field] = value
  path = _write_requirements(tmp_path / f"invalid-{field}.json", [changed])
  with pytest.raises(TransformedReferenceError, match=message):
    load_transformation_authorizations(path, allow_test_only=True)


def test_wrong_source_digest_and_wrong_expected_digest_fail(tmp_path: Path) -> None:
  _spec, item, _loaded, source_root, output_root, _requirements = _prepared(
    tmp_path, "cp-sem-014")
  changed = copy.deepcopy(item)
  changed["source_reference"]["tree_sha256"] = "1" * 64
  path = _write_requirements(tmp_path / "wrong-source.json", [changed])
  loaded = load_transformation_authorizations(path, allow_test_only=True)
  with pytest.raises(TransformedReferenceError, match="source reference tree digest"):
    build_transformed_reference(loaded, changed["transformation_id"], source_root, output_root)

  changed = copy.deepcopy(item)
  changed["expected"]["dom_sha256"] = "2" * 64
  path = _write_requirements(tmp_path / "wrong-result.json", [changed])
  loaded = load_transformation_authorizations(path, allow_test_only=True)
  with pytest.raises(TransformedReferenceError, match="reviewed expectations"):
    build_transformed_reference(loaded, changed["transformation_id"], source_root, output_root)


def test_source_provenance_must_keep_mutations_inactive(tmp_path: Path) -> None:
  _spec, item, _loaded, source_root, output_root, _requirements = _prepared(
    tmp_path, "cp-sem-014")
  capture_path = source_root / item["source_reference"]["run_subdir"] / "reference_capture.json"
  capture = json.loads(capture_path.read_text(encoding="utf-8"))
  capture["seeded_mutations_activated"] = True
  _write_json(capture_path, capture)
  item["source_reference"]["tree_sha256"] = tree_sha256(capture_path.parent)
  path = _write_requirements(tmp_path / "active-mutation.json", [item])
  loaded = load_transformation_authorizations(path, allow_test_only=True)
  with pytest.raises(TransformedReferenceError, match="source provenance"):
    build_transformed_reference(loaded, item["transformation_id"], source_root, output_root)


def test_source_transition_must_originate_at_authorized_state(tmp_path: Path) -> None:
  _spec, item, _loaded, source_root, output_root, _requirements = _prepared(
    tmp_path, "cp-sem-014")
  run = source_root / item["source_reference"]["run_subdir"]
  transitions = json.loads((run / "transitions.json").read_text(encoding="utf-8"))
  transitions[0]["from"] = "state_0001"
  _write_json(run / "transitions.json", transitions)
  item["source_reference"]["tree_sha256"] = tree_sha256(run)
  path = _write_requirements(tmp_path / "wrong-transition-source.json", [item])
  loaded = load_transformation_authorizations(path, allow_test_only=True)
  with pytest.raises(TransformedReferenceError, match="does not originate"):
    build_transformed_reference(loaded, item["transformation_id"], source_root, output_root)


def test_contract_binding_rejects_a_redirected_target_trigger(tmp_path: Path) -> None:
  spec, item, loaded, source_root, output_root, _requirements = _prepared(
    tmp_path, "cp-sem-014")
  build_transformed_reference(
    loaded, item["transformation_id"], source_root, output_root)
  redirected = copy.deepcopy(loaded)
  redirected[item["transformation_id"]]["target_association"]["trigger"]["text"] = "Other"
  contract = contract_from_dict(json.loads(spec["contract"].read_text(encoding="utf-8")))
  with pytest.raises(TransformedReferenceError, match="contradicts the contract"):
    validate_transformed_reference(
      redirected, item["transformation_id"], source_root, output_root, contract, "seeded")


def test_dom_operations_reject_unknown_ambiguous_missing_and_wrong_before(tmp_path: Path) -> None:
  _spec, item, _loaded, _source, _output, _requirements = _prepared(
    tmp_path, "cp-sem-014")
  changed = copy.deepcopy(item)
  changed["consequences"][0]["dom"]["operation"] = "set_attribute"
  path = _write_requirements(tmp_path / "unknown-operation.json", [changed])
  with pytest.raises(TransformedReferenceError, match="replace_text or insert_text"):
    load_transformation_authorizations(path, allow_test_only=True)

  with pytest.raises(TransformedReferenceError, match="ambiguous identities"):
    apply_dom_transformations(
      '<main><p data-testid="same">One</p><p data-testid="same">Two</p></main>',
      [{"operation": "replace_text", "target_path": "testid:same>#text[0]",
        "before": "One", "after": "Changed"}],
    )
  with pytest.raises(TransformedReferenceError, match="target is missing"):
    apply_dom_transformations(
      "<main><p>One</p></main>",
      [{"operation": "replace_text", "target_path": "id:missing>#text[0]",
        "before": "One", "after": "Changed"}],
    )
  with pytest.raises(TransformedReferenceError, match="before text does not match"):
    apply_dom_transformations(
      '<main><p data-testid="target">One</p></main>',
      [{"operation": "replace_text", "target_path": "testid:target>#text[0]",
        "before": "Other", "after": "Changed"}],
    )


def test_ax_operations_reject_missing_and_ambiguous_context() -> None:
  replacement = [{"operation": "replace_line", "before": "  - status: Old", "after": "  - status: New"}]
  with pytest.raises(TransformedReferenceError, match="found 0"):
    apply_ax_transformations("- main:\n  - status: Different", replacement)
  with pytest.raises(TransformedReferenceError, match="found 2"):
    apply_ax_transformations(
      "- main:\n  - status: Old\n  - status: Old", replacement)

  insertion = [{
    "operation": "insert_line",
    "before": ["- main:", "  - heading: Profile"],
    "after": ["- main:", "  - heading: Profile", "  - status: Added"],
  }]
  with pytest.raises(TransformedReferenceError, match="found 2"):
    apply_ax_transformations(
      "- main:\n  - heading: Profile\n- main:\n  - heading: Profile", insertion)


def test_contextual_ax_replacement_changes_only_the_unique_intended_line() -> None:
  replacement = [{
    "operation": "replace_line_in_context",
    "before": [
      '  - region "Two-step verification":',
      '    - button "Send code by SMS"',
      "    - status",
      "    - text: One-time code",
      '    - button "Verify code"',
    ],
    "after": [
      '  - region "Two-step verification":',
      '    - button "Send code by SMS"',
      "    - status: Code sent to your email address.",
      "    - text: One-time code",
      '    - button "Verify code"',
    ],
  }]
  source = (
    '- main "Profile":\n'
    '  - region "Language":\n'
    '    - status\n'
    '  - region "Two-step verification":\n'
    '    - button "Send code by SMS"\n'
    '    - status\n'
    '    - text: One-time code\n'
    '    - button "Verify code"\n'
    '  - region "Statement delivery":\n'
    '    - status'
  )

  result = apply_ax_transformations(source, replacement)

  assert result.splitlines() == [
    '- main "Profile":',
    '  - region "Language":',
    '    - status',
    '  - region "Two-step verification":',
    '    - button "Send code by SMS"',
    '    - status: Code sent to your email address.',
    '    - text: One-time code',
    '    - button "Verify code"',
    '  - region "Statement delivery":',
    '    - status',
  ]
  assert len(result.splitlines()) == len(source.splitlines())


@pytest.mark.parametrize(
  ("source", "match_count"),
  [
    (
      '- main:\n  - region "Two-step verification":\n'
      '    - button "Send code by SMS"\n    - status\n'
      '    - text: Different control\n    - button "Verify code"',
      0,
    ),
    (
      '- main:\n  - region "Two-step verification":\n'
      '    - button "Send code by SMS"\n    - status\n'
      '    - text: One-time code\n    - button "Verify code"\n'
      '  - region "Two-step verification":\n'
      '    - button "Send code by SMS"\n    - status\n'
      '    - text: One-time code\n    - button "Verify code"',
      2,
    ),
    (
      '- main:\n  - region "Different region":\n'
      '    - button "Send code by SMS"\n    - status\n'
      '    - text: One-time code\n    - button "Verify code"',
      0,
    ),
    (
      '- main:\n  - region "Two-step verification":\n'
      '    - status\n    - button "Send code by SMS"\n'
      '    - text: One-time code\n    - button "Verify code"',
      0,
    ),
  ],
)
def test_contextual_ax_replacement_rejects_missing_or_duplicate_context(
  source: str, match_count: int,
) -> None:
  operation = [{
    "operation": "replace_line_in_context",
    "before": [
      '  - region "Two-step verification":',
      '    - button "Send code by SMS"',
      "    - status",
      "    - text: One-time code",
      '    - button "Verify code"',
    ],
    "after": [
      '  - region "Two-step verification":',
      '    - button "Send code by SMS"',
      "    - status: Code sent to your email address.",
      "    - text: One-time code",
      '    - button "Verify code"',
    ],
  }]
  with pytest.raises(
    TransformedReferenceError,
    match=rf"expected one exact context, found {match_count}",
  ):
    apply_ax_transformations(source, operation)


@pytest.mark.parametrize(
  ("before", "after", "message"),
  [
    (
      ["before", "target", "after"],
      ["before", "changed target"],
      "equal before/after blocks",
    ),
    (
      ["before", "target", "after"],
      ["changed before", "changed target", "after"],
      "change exactly one AX line",
    ),
    (
      ["before", "target", "after"],
      ["changed before", "target", "after"],
      "preserve surrounding AX lines",
    ),
    (
      ["before", "target", "after"],
      ["before", "target", "after"],
      "change exactly one AX line",
    ),
    (
      ["before", "target\ncontinued", "after"],
      ["before", "changed", "after"],
      "complete AX lines",
    ),
  ],
)
def test_contextual_ax_replacement_rejects_malformed_or_broad_changes(
  tmp_path: Path, before: list[str], after: list[str], message: str,
) -> None:
  _spec, item, _loaded, _source, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  changed = copy.deepcopy(item)
  changed["consequences"][0]["accessibility"]["operations"] = [{
    "operation": "replace_line_in_context",
    "before": before,
    "after": after,
  }]
  path = _write_requirements(tmp_path / "invalid-context.json", [changed])
  with pytest.raises(TransformedReferenceError, match=message):
    load_transformation_authorizations(path, allow_test_only=True)


def test_contextual_ax_replacement_requires_separate_reviewed_approval(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, _source, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  requirements = _write_requirements(
    tmp_path / "unapproved-context.json", [item], status="approved")

  with pytest.raises(TransformedReferenceError, match="separate reviewed approval"):
    load_transformation_authorizations(requirements)


@pytest.mark.parametrize(
  ("changed_index", "changed_after", "message"),
  [
    (
      1,
      '    - heading "Unrelated replacement" [level=2]',
      "empty AX status node",
    ),
    (
      1,
      '    - article "Code sent to your email address."',
      "empty AX status node",
    ),
    (
      4,
      "    - alert: Code sent to your email address.",
      "must equal the inserted DOM text",
    ),
    (
      4,
      "    - status: Different text",
      "must equal the inserted DOM text",
    ),
  ],
)
def test_contextual_ax_replacement_rejects_unrelated_role_or_text(
  tmp_path: Path, changed_index: int, changed_after: str, message: str,
) -> None:
  _spec, item, _loaded, _source, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  changed = copy.deepcopy(item)
  operation = changed["consequences"][0]["accessibility"]["operations"][0]
  operation["after"] = operation["before"].copy()
  operation["after"][changed_index] = changed_after
  path = _write_requirements(tmp_path / "unrelated-ax.json", [changed])
  with pytest.raises(TransformedReferenceError, match=message):
    load_transformation_authorizations(path, allow_test_only=True)


def test_contextual_ax_replacement_rejects_status_from_another_region(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  changed = copy.deepcopy(item)
  changed["consequences"][0]["accessibility"]["operations"] = [{
    "operation": "replace_line_in_context",
    "before": [
      '  - region "Language":',
      '    - heading "Language" [level=2]',
      "    - status",
    ],
    "after": [
      '  - region "Language":',
      '    - heading "Language" [level=2]',
      "    - status: Code sent to your email address.",
    ],
  }]
  with pytest.raises(
    TransformedReferenceError,
    match="does not identify the target's labelled DOM region",
  ):
    compute_expected_digests(changed, source_root)


def test_contextual_ax_replacement_rejects_ambiguous_dom_status_region(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  run = source_root / "fp-sem-058-natural"
  dom_path = run / "states" / "state_0001" / "dom.html"
  dom = dom_path.read_text(encoding="utf-8").replace(
    '<label for="one-time-code">',
    '<div><p role="status" data-testid="other-two-step-status"></p></div>'
    '<label for="one-time-code">',
  )
  dom_path.write_text(dom, encoding="utf-8")
  changed = copy.deepcopy(item)
  changed["source_reference"]["tree_sha256"] = tree_sha256(run)
  with pytest.raises(
    TransformedReferenceError,
    match="not unique within its labelled region",
  ):
    compute_expected_digests(changed, source_root)


def test_contextual_ax_replacement_rejects_duplicate_named_dom_region(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  run = source_root / "fp-sem-058-natural"
  dom_path = run / "states" / "state_0001" / "dom.html"
  dom = dom_path.read_text(encoding="utf-8").replace(
    '<section aria-labelledby="two-step-heading">',
    '<section aria-label="Two-step verification"><p>Other settings</p></section>'
    '<section aria-labelledby="two-step-heading">',
  )
  dom_path.write_text(dom, encoding="utf-8")
  changed = copy.deepcopy(item)
  changed["source_reference"]["tree_sha256"] = tree_sha256(run)
  with pytest.raises(
    TransformedReferenceError,
    match="target DOM region name is not globally unique",
  ):
    compute_expected_digests(changed, source_root)


def test_contextual_ax_replacement_rejects_hidden_target_with_bogus_output(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  changed = _replace_fp58_source_dom(
    item,
    source_root,
    '<p role="status" data-testid="code-status"></p>',
    '<p role="status" data-testid="code-status" hidden></p>'
    '<output role="bogus">Other result</output>',
  )

  with pytest.raises(
    TransformedReferenceError,
    match="DOM status target is hidden by an HTML hidden attribute",
  ):
    compute_expected_digests(changed, source_root)


def test_contextual_ax_replacement_rejects_bogus_output_role(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  changed = _replace_fp58_source_dom(
    item,
    source_root,
    '<p role="status" data-testid="code-status"></p>',
    '<p role="status" data-testid="code-status"></p>'
    '<output role="bogus">Other result</output>',
  )

  with pytest.raises(
    TransformedReferenceError,
    match="output has an unsupported explicit role override",
  ):
    compute_expected_digests(changed, source_root)


@pytest.mark.parametrize(
  ("replacement", "message"),
  [
    (
      '<p role="status" data-testid="code-status" hidden></p>',
      "hidden by an HTML hidden attribute",
    ),
    (
      '<div hidden><p role="status" data-testid="code-status"></p></div>',
      "hidden by an HTML hidden attribute",
    ),
    (
      '<p role="status" data-testid="code-status" aria-hidden="true"></p>',
      "excluded by aria-hidden",
    ),
    (
      '<div aria-hidden="true">'
      '<p role="status" data-testid="code-status"></p></div>',
      "excluded by aria-hidden",
    ),
    (
      '<p role="status" data-testid="code-status" '
      'style="display: none !important"></p>',
      "hidden by an inline style",
    ),
    (
      '<div style="visibility: collapse">'
      '<p role="status" data-testid="code-status"></p></div>',
      "hidden by an inline style",
    ),
  ],
)
def test_contextual_ax_replacement_rejects_hidden_dom_status_target(
  tmp_path: Path, replacement: str, message: str,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  changed = _replace_fp58_source_dom(
    item,
    source_root,
    '<p role="status" data-testid="code-status"></p>',
    replacement,
  )

  with pytest.raises(TransformedReferenceError, match=message):
    compute_expected_digests(changed, source_root)


@pytest.mark.parametrize("role", ["note status", "status bogus"])
def test_contextual_ax_replacement_rejects_multiple_output_role_tokens(
  tmp_path: Path, role: str,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  changed = _replace_fp58_source_dom(
    item,
    source_root,
    '<p role="status" data-testid="code-status"></p>',
    '<p role="status" data-testid="code-status"></p>'
    f'<output role="{role}">Other result</output>',
  )

  with pytest.raises(
    TransformedReferenceError,
    match="output has an unsupported explicit role override",
  ):
    compute_expected_digests(changed, source_root)


def test_contextual_ax_replacement_counts_explicit_output_status(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  changed = _replace_fp58_source_dom(
    item,
    source_root,
    '<p role="status" data-testid="code-status"></p>',
    '<p role="status" data-testid="code-status"></p>'
    '<output role="status">Other result</output>',
  )

  with pytest.raises(
    TransformedReferenceError,
    match="DOM status target is not unique within its labelled region",
  ):
    compute_expected_digests(changed, source_root)


def test_contextual_ax_replacement_rejects_implicit_output_status(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  run = source_root / "fp-sem-058-natural"
  state = run / "states" / "state_0001"
  dom_path = state / "dom.html"
  dom = dom_path.read_text(encoding="utf-8").replace(
    '<button data-testid="send-code-sms">Send code by SMS</button>',
    '<button data-testid="send-code-sms">Send code by SMS</button>'
    '<p>Other calculated result</p><output data-testid="other-output"></output>',
  )
  dom_path.write_text(dom, encoding="utf-8")
  ax_path = state / "aria_snapshot.json"
  ax = json.loads(ax_path.read_text(encoding="utf-8"))
  ax["raw"] = ax["raw"].replace(
    '    - button "Send code by SMS"\n    - status\n',
    '    - button "Send code by SMS"\n'
    '    - paragraph: Other calculated result\n'
    '    - status\n'
    '    - status\n',
    1,
  )
  _write_json(ax_path, ax)
  changed = copy.deepcopy(item)
  changed["source_reference"]["tree_sha256"] = tree_sha256(run)
  changed["consequences"][0]["accessibility"]["operations"] = [{
    "operation": "replace_line_in_context",
    "before": [
      '  - region "Two-step verification":',
      '    - heading "Two-step verification" [level=2]',
      '    - paragraph: We send a 6-digit code to your phone number ending 21.',
      '    - button "Send code by SMS"',
      '    - paragraph: Other calculated result',
      '    - status',
      '    - status',
      '    - text: One-time code',
      '    - paragraph: Enter the 6 digits from the SMS.',
      '    - textbox "One-time code"',
      '    - button "Verify code"',
    ],
    "after": [
      '  - region "Two-step verification":',
      '    - heading "Two-step verification" [level=2]',
      '    - paragraph: We send a 6-digit code to your phone number ending 21.',
      '    - button "Send code by SMS"',
      '    - paragraph: Other calculated result',
      '    - status: Code sent to your email address.',
      '    - status',
      '    - text: One-time code',
      '    - paragraph: Enter the 6 digits from the SMS.',
      '    - textbox "One-time code"',
      '    - button "Verify code"',
    ],
  }]
  with pytest.raises(
    TransformedReferenceError,
    match="DOM status target is not unique within its labelled region",
  ):
    compute_expected_digests(changed, source_root)


def test_contextual_ax_replacement_rejects_second_ax_status_in_region(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  run = source_root / "fp-sem-058-natural"
  ax_path = run / "states" / "state_0001" / "aria_snapshot.json"
  ax = json.loads(ax_path.read_text(encoding="utf-8"))
  ax["raw"] = ax["raw"].replace(
    '    - button "Verify code"',
    '    - button "Verify code"\n    - status',
    1,
  )
  _write_json(ax_path, ax)
  changed = copy.deepcopy(item)
  changed["source_reference"]["tree_sha256"] = tree_sha256(run)
  with pytest.raises(
    TransformedReferenceError,
    match="AX target region does not contain exactly one status node",
  ):
    compute_expected_digests(changed, source_root)


def test_contextual_ax_replacement_respects_output_role_override(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, source_root, output_root, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  run = source_root / "fp-sem-058-natural"
  state = run / "states" / "state_0001"
  dom_path = state / "dom.html"
  dom = dom_path.read_text(encoding="utf-8").replace(
    '<button>Verify code</button></section>',
    '<button>Verify code</button><output role="note">Other note</output></section>',
  )
  dom_path.write_text(dom, encoding="utf-8")
  ax_path = state / "aria_snapshot.json"
  ax = json.loads(ax_path.read_text(encoding="utf-8"))
  ax["raw"] = ax["raw"].replace(
    '    - button "Verify code"',
    '    - button "Verify code"\n    - note: Other note',
    1,
  )
  _write_json(ax_path, ax)
  changed = copy.deepcopy(item)
  changed["source_reference"]["tree_sha256"] = tree_sha256(run)
  changed["expected"] = compute_expected_digests(changed, source_root)
  requirements = _write_requirements(tmp_path / "output-role-override.json", [changed])
  loaded = load_transformation_authorizations(requirements, allow_test_only=True)
  result = build_transformed_reference(
    loaded, changed["transformation_id"], source_root, output_root)
  assert result["status"] == Status.PASS.value


def test_contextual_ax_replacement_rejects_duplicate_named_ax_region(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  run = source_root / "fp-sem-058-natural"
  ax_path = run / "states" / "state_0001" / "aria_snapshot.json"
  ax = json.loads(ax_path.read_text(encoding="utf-8"))
  ax["raw"] = ax["raw"].replace(
    '  - region "Two-step verification":\n',
    '  - region "Two-step verification":\n'
    '    - heading "Two-step verification" [level=2]\n'
    '    - paragraph: Other settings\n'
    '  - region "Two-step verification":\n',
    1,
  )
  _write_json(ax_path, ax)
  changed = copy.deepcopy(item)
  changed["source_reference"]["tree_sha256"] = tree_sha256(run)
  with pytest.raises(
    TransformedReferenceError,
    match="target AX region name is not globally unique",
  ):
    compute_expected_digests(changed, source_root)


def test_contextual_ax_replacement_rejects_nested_same_named_region(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  run = source_root / "fp-sem-058-natural"
  dom_path = run / "states" / "state_0001" / "dom.html"
  dom = dom_path.read_text(encoding="utf-8").replace(
    '<p role="status" data-testid="code-status"></p>',
    '<section aria-label="Two-step verification">'
    '<p role="status" data-testid="code-status"></p></section>',
  )
  dom_path.write_text(dom, encoding="utf-8")
  changed = copy.deepcopy(item)
  changed["source_reference"]["tree_sha256"] = tree_sha256(run)
  with pytest.raises(
    TransformedReferenceError,
    match="target DOM region name is not globally unique",
  ):
    compute_expected_digests(changed, source_root)


def test_contextual_ax_replacement_rejects_unresolved_region_name(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  run = source_root / "fp-sem-058-natural"
  dom_path = run / "states" / "state_0001" / "dom.html"
  dom = dom_path.read_text(encoding="utf-8").replace(
    'aria-labelledby="two-step-heading"',
    'aria-labelledby="missing-two-step-heading"',
  )
  dom_path.write_text(dom, encoding="utf-8")
  changed = copy.deepcopy(item)
  changed["source_reference"]["tree_sha256"] = tree_sha256(run)
  with pytest.raises(
    TransformedReferenceError,
    match="unresolved aria-labelledby evidence",
  ):
    compute_expected_digests(changed, source_root)


def test_contextual_ax_replacement_rejects_other_same_named_region_status(
  tmp_path: Path,
) -> None:
  _spec, item, _loaded, source_root, _output, _requirements = _prepared(
    tmp_path, "fp-sem-058")
  run = source_root / "fp-sem-058-natural"
  state = run / "states" / "state_0001"
  dom_path = state / "dom.html"
  dom = dom_path.read_text(encoding="utf-8").replace(
    '<section aria-labelledby="two-step-heading">',
    '<section aria-labelledby="other-two-step-heading">'
    '<h2 id="other-two-step-heading">Two-step verification</h2>'
    '<p>Unrelated settings.</p>'
    '<p role="status" data-testid="other-status"></p>'
    '<a href="/other">Other action</a></section>'
    '<section aria-labelledby="two-step-heading">',
  )
  dom_path.write_text(dom, encoding="utf-8")
  ax_path = state / "aria_snapshot.json"
  ax = json.loads(ax_path.read_text(encoding="utf-8"))
  ax["raw"] = ax["raw"].replace(
    '  - region "Two-step verification":\n',
    '  - region "Two-step verification":\n'
    '    - heading "Two-step verification" [level=2]\n'
    '    - paragraph: Unrelated settings.\n'
    '    - status\n'
    '    - link "Other action":\n'
    '      - /url: /other\n'
    '  - region "Two-step verification":\n',
    1,
  )
  _write_json(ax_path, ax)
  changed = copy.deepcopy(item)
  changed["source_reference"]["tree_sha256"] = tree_sha256(run)
  changed["consequences"][0]["accessibility"]["operations"] = [{
    "operation": "replace_line_in_context",
    "before": [
      '  - region "Two-step verification":',
      '    - heading "Two-step verification" [level=2]',
      '    - paragraph: Unrelated settings.',
      '    - status',
      '    - link "Other action":',
      '      - /url: /other',
    ],
    "after": [
      '  - region "Two-step verification":',
      '    - heading "Two-step verification" [level=2]',
      '    - paragraph: Unrelated settings.',
      '    - status: Code sent to your email address.',
      '    - link "Other action":',
      '      - /url: /other',
    ],
  }]
  with pytest.raises(
    TransformedReferenceError,
    match="target DOM region name is not globally unique",
  ):
    compute_expected_digests(changed, source_root)


@pytest.mark.parametrize("artifact", ["dom", "ax", "provenance"])
def test_tampered_derived_artifacts_and_provenance_fail(
  tmp_path: Path, artifact: str,
) -> None:
  _spec, item, loaded, source_root, output_root, _requirements = _prepared(
    tmp_path, "cp-sem-014")
  built = build_transformed_reference(
    loaded, item["transformation_id"], source_root, output_root)
  run = Path(built["run"])
  if artifact == "dom":
    path = run / "states" / "state_0001" / "dom.html"
    path.write_text(path.read_text(encoding="utf-8") + "<p>tampered</p>", encoding="utf-8")
  elif artifact == "ax":
    path = run / "states" / "state_0001" / "aria_snapshot.json"
    value = json.loads(path.read_text(encoding="utf-8"))
    value["raw"] += "\n  - paragraph: tampered"
    _write_json(path, value)
  else:
    path = run / "transformed_reference.json"
    value = json.loads(path.read_text(encoding="utf-8"))
    value["target_association"]["destination"]["route"] = "/wrong"
    _write_json(path, value)
  result = validate_transformed_reference(
    loaded, item["transformation_id"], source_root, output_root)
  assert result["status"] == Status.FAIL.value


def test_requirements_loader_supports_external_transformed_strategy(tmp_path: Path) -> None:
  requirement = {
    "case_id": "cp-sem-901",
    "application": "course-portal",
    "destination_relation": "different",
    "strategy": "transformed_clean_reference",
    "source": {
      "clean_state": "source", "seeded_state": "source",
      "route": "/sample", "canonical_state": "CP-S999",
    },
    "clean_destination": {
      "state": "result", "route": "/sample", "canonical_state": "CP-S999",
      "trigger": {"data_testid": "action", "text": "Action"},
    },
    "seeded_destination": {
      "state": "result", "route": "/sample", "canonical_state": "CP-S999",
      "trigger": {"data_testid": "action", "text": "Action"},
    },
    "inventory_membership": "contracted",
    "destination_references": {
      "clean": "natural-clean", "seeded": "derived-seeded",
    },
    "transformed_references": {"seeded": "derived-seeded"},
    "transformed_approval": {
      "approval_id": "reviewed-example",
      "approval_record_sha256": "a" * 64,
    },
  }
  requirements = tmp_path / "graph-requirements.json"
  _write_json(requirements, {"cases": [requirement]})
  tracker = tmp_path / "tracker.csv"
  tracker.write_text(
    "case_id,status,app,notes\n"
    "cp-sem-901,implemented,course-portal,graph-context: required\n",
    encoding="utf-8",
  )
  inventory = tmp_path / "inventory.json"
  _write_json(inventory, {"cases": []})

  loaded = batch.load_graph_validation_requirements(requirements, tracker, inventory)
  assert loaded["cp-sem-901"]["strategy"] == "transformed_clean_reference"
  assert loaded["cp-sem-901"]["transformed_references"] == {"seeded": "derived-seeded"}


def test_manifest_resolves_only_the_externally_authorized_transformed_side(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
  spec, item, _loaded, source_root, output_root, _test_requirements = _prepared(
    tmp_path, "cp-sem-014")
  approved_requirements = _write_requirements(
    tmp_path / "approved-transformations.json", [item], status="approved")
  approval = _write_approval(
    tmp_path / "independent-review.json", approved_requirements, [item])
  authorizations = load_transformation_authorizations(approved_requirements, approval)
  build_transformed_reference(
    authorizations, item["transformation_id"], source_root, output_root)

  contract_data = json.loads(spec["contract"].read_text(encoding="utf-8"))
  contract_data["draft_review"].pop("independent_clean_reference")
  contract_path = tmp_path / "cp-sem-014.json"
  _write_json(contract_path, contract_data)
  manifest = tmp_path / "manifest.json"
  _write_json(manifest, {"cases": [{
    "case_id": "cp-sem-014",
    "contract": contract_path.name,
    "clean_run": "observed/clean",
    "seeded_run": "observed/seeded",
    "destination_references": {
      "clean": "natural-clean",
      "seeded": item["transformation_id"],
    },
    "transformed_references": {"seeded": item["transformation_id"]},
  }]})
  graph_requirement = {
    "case_id": "cp-sem-014",
    "application": "course-portal",
    "destination_relation": "different",
    "strategy": "transformed_clean_reference",
    "source": {
      "clean_state": "catalog-sort-open",
      "seeded_state": "catalog-sort-open",
      "route": "/catalog",
      "canonical_state": "CP-S001",
    },
    "clean_destination": {
      "state": "catalog-sorted", "route": "/catalog", "canonical_state": "CP-S001",
      "trigger": {"data_testid": "sort-option-newest", "text": "Newest first"},
    },
    "seeded_destination": {
      "state": "catalog-sorted", "route": "/catalog", "canonical_state": "CP-S001",
      "trigger": {"data_testid": "sort-option-newest", "text": "Newest first"},
    },
    "inventory_membership": "contracted",
    "destination_references": {
      "clean": "natural-clean",
      "seeded": item["transformation_id"],
    },
    "transformed_references": {"seeded": item["transformation_id"]},
    "transformed_approval": {
      "approval_id": "independent-test-review",
      "approval_record_sha256": approval_record_sha256(approval),
    },
  }
  graph_requirements = tmp_path / "graph-requirements.json"
  _write_json(graph_requirements, {"cases": [graph_requirement]})
  tracker = tmp_path / "tracker.csv"
  tracker.write_text(
    "case_id,status,app,notes\n"
    "cp-sem-014,implemented,course-portal,graph-context: required\n",
    encoding="utf-8",
  )
  inventory = tmp_path / "inventory.json"
  _write_json(inventory, {"cases": []})
  natural_run = tmp_path / "natural-clean"
  natural_run.mkdir()
  captured: dict = {}

  monkeypatch.setattr(
    batch, "load_graph_reference_recipes",
    lambda _path, **_kwargs: {"natural-clean": {}},
  )
  monkeypatch.setattr(batch, "validate_graph_reference", lambda *_args, **_kwargs: {
    "reference_id": "natural-clean",
    "run": str(natural_run),
    "destination_state": "catalog-sorted",
    "status": Status.PASS.value,
  })

  def fake_validate_case(_clean, _seeded, _contract, references):
    captured.update(references)
    return {"overall_status": Status.PASS.value}

  monkeypatch.setattr(batch, "validate_case", fake_validate_case)
  summary = batch.validate_manifest(
    manifest, tmp_path, {"cp-sem-014"},
    graph_reference_root=tmp_path,
    graph_recipes_path=tmp_path / "natural-recipes.json",
    graph_requirements_path=graph_requirements,
    tracker_path=tracker,
    graph_inventory_path=inventory,
    transformed_requirements_path=approved_requirements,
    transformed_approval_path=approval,
    transformed_reference_root=output_root,
    transformed_source_root=source_root,
  )

  assert summary["status_counts"][Status.PASS.value] == 1
  assert set(captured) == {"clean", "seeded"}
  assert captured["clean"].run == natural_run
  assert captured["seeded"].run == output_root / item["output_subdir"]

  approval.write_text(approval.read_text(encoding="utf-8") + "\n", encoding="utf-8")
  with pytest.raises(batch.ManifestIntegrityError, match="approval contradicts"):
    batch.validate_manifest(
      manifest, tmp_path, {"cp-sem-014"},
      graph_reference_root=tmp_path,
      graph_recipes_path=tmp_path / "natural-recipes.json",
      graph_requirements_path=graph_requirements,
      tracker_path=tracker,
      graph_inventory_path=inventory,
      transformed_requirements_path=approved_requirements,
      transformed_approval_path=approval,
      transformed_reference_root=output_root,
      transformed_source_root=source_root,
    )


def test_packaged_three_case_human_approval_activates_exact_reviewed_scope() -> None:
  requirements = PACKAGE / "transformed-reference-three-case-requirements.json"
  approval = PACKAGE / "transformed-reference-three-case-approval.json"
  authorizations = load_transformation_authorizations(requirements, approval)
  assert set(authorizations) == {
    "proposal-cp-sem-014-sorted-newest-label",
    "proposal-cp-sem-067-collapse-status",
    "proposal-fp-sem-059-reset-status",
  }
  assert approval_record_sha256(approval) == (
    "aa5284b70b1acb49c7c2711b5d10ccf9d4c07f2dcd42944ba4083640c2bef2e7")
  assert requirements_sha256(requirements) == (
    "4316d8013884f5b36e72190c039bf4d7a24b3e853ebd4521a3816960f1644513")

  pending = PACKAGE / "transformed-reference-three-case-approval-pending.json"
  assert approval_record_sha256(pending) == (
    "92fb53ee36e62c78306d25e92228e96eeb13f99049e25a3ddabbd248070ff8a3")
  with pytest.raises(
    TransformedReferenceError,
    match="has not completed independent review",
  ):
    load_transformation_authorizations(requirements, pending)

  decision = json.loads((
    PACKAGE / "transformed-reference-three-case-human-approval.json"
  ).read_text(encoding="utf-8"))
  assert decision["decision_date"] == "2026-11-13"
  assert decision["decision_source"] == "explicit-user-decisions-in-this-conversation"
  assert {item["case_id"] for item in decision["decisions"]} == {
    "cp-sem-014", "cp-sem-067", "fp-sem-059",
  }
  assert all(item["decision"] == "approved" for item in decision["decisions"])
  assert decision["approval_record"]["sha256"] == approval_record_sha256(approval)
  assert decision["historical_pending_record"]["sha256"] == (
    approval_record_sha256(pending))
  assert decision["technical_review"]["signoff_packet_sha256"] == hashlib.sha256((
    PACKAGE / "transformed-reference-three-case-authorization-review.json"
  ).read_bytes()).hexdigest()
  activation = json.loads((
    PACKAGE / "transformed-reference-three-case-activation-results.json"
  ).read_text(encoding="utf-8"))
  assert activation["validation"]["status_counts"] == {
    "PASS": 116,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 5,
    "NOT_APPLICABLE": 0,
  }
  assert activation["authorized_case_results"]["cp-sem-014"]["status"] == "PASS"
  assert activation["authorized_case_results"]["cp-sem-067"]["status"] == "PASS"
  assert activation["authorized_case_results"]["fp-sem-059"]["status"] == "PASS"


def test_fp_sem_058_human_approval_activates_exact_reviewed_reference() -> None:
  requirements = PACKAGE / "transformed-reference-four-case-requirements.json"
  approval = PACKAGE / "transformed-reference-four-case-approval.json"
  authorizations = load_transformation_authorizations(requirements, approval)

  assert set(authorizations) == {
    "proposal-cp-sem-014-sorted-newest-label",
    "proposal-cp-sem-067-collapse-status",
    "proposal-fp-sem-058-email-status",
    "proposal-fp-sem-059-reset-status",
  }
  assert requirements_sha256(requirements) == (
    "f5bc7488fe2a7d80338bdba113e08e7935e754edc56c190d93935e2e307bd81e")
  assert approval_record_sha256(approval) == (
    "8dda8b7da871b21bbb5016e3616bfabbb8bf21b7cceadb894d5fe5bb2880f738")

  authorization = authorizations["proposal-fp-sem-058-email-status"]
  assert recipe_sha256(authorization) == (
    "551934d058ec061f5c1762c0ae63463454fa5b3e9c6b10cca1fed95ec5c4180a")
  assert authorization["expected"] == {
    "dom_sha256": "aaac440ae71c3d66f648b27cbe4bc8ebab72121693b931d1c04be7f50d79d16d",
    "ax_sha256": "9d807aec3b5f0489af42146dbfbfc105300554f3fe610953281432289aeb1fa8",
    "reference_digest": "901e539b5b4db21e83e4b0a2e57a397ae64f96cf8831453512c9875998b582bf",
  }

  human = json.loads((
    PACKAGE / "transformed-reference-fp-sem-058-human-approval.json"
  ).read_text(encoding="utf-8"))
  assert human["decision_date"] == "2026-11-13"
  assert human["decision_source"] == "explicit-user-decision-in-this-conversation"
  assert human["explicit_decision"] == (
    "I approve the exact independently reviewed fp-sem-058 transformed clean reference.")
  assert human["decision"]["case_id"] == "fp-sem-058"
  assert human["decision"]["decision"] == "approved"
  assert human["excluded_cases"].startswith("No other exceptional case")
  assert human["approval_record"]["sha256"] == approval_record_sha256(approval)
  assert human["carried_forward_approvals"]["approval_record_sha256"] == (
    "aa5284b70b1acb49c7c2711b5d10ccf9d4c07f2dcd42944ba4083640c2bef2e7")

  activation = json.loads((
    PACKAGE / "transformed-reference-fp-sem-058-activation-results.json"
  ).read_text(encoding="utf-8"))
  assert activation["validation"]["status_counts"] == {
    "PASS": 117,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 4,
    "NOT_APPLICABLE": 0,
  }
  assert activation["authorized_case_results"]["fp-sem-058"]["status"] == "PASS"
  assert activation["remaining_insufficient_evidence"] == [
    "cp-sem-066", "fp-sem-029", "fp-sem-061", "fp-sem-063",
  ]


def test_packaged_case_statuses_and_reviewed_contract_bytes_are_preserved() -> None:
  current = json.loads((PACKAGE / "implemented-current-policy-status.json").read_text(
    encoding="utf-8"))
  assert current["status_counts"] == {
    "PASS": 119,
    "FAIL": 0,
    "INSUFFICIENT_EVIDENCE": 2,
    "UNCONTRACTED": 0,
  }
  assert "cp-sem-014" not in current["insufficient_evidence"]
  assert "cp-sem-067" not in current["insufficient_evidence"]
  assert "fp-sem-058" not in current["insufficient_evidence"]
  assert "fp-sem-059" not in current["insufficient_evidence"]
  original = PACKAGE / "contracts" / "pilot-reviewed" / "cp-sem-014.json"
  assert hashlib.sha256(original.read_bytes()).hexdigest() == (
    "c6ba2b08844d3486595be2f24a1823cae7c0f1f12f0008dbe24f76b0aaabc3ca")
  active = PACKAGE / "contracts" / "transformed-reference-reviewed" / "cp-sem-014.json"
  assert hashlib.sha256(active.read_bytes()).hexdigest() == (
    "4357f7d5d6b625abcafc365681b1d2e14e1cfdfb7ca1d77b6b3a1109535f56a5")
  revision = json.loads((
    PACKAGE / "transformed-reference-three-case-contract-revision.json"
  ).read_text(encoding="utf-8"))
  assert revision["review_status"] == "independently-reviewed"
  assert revision["active_contract"] == (
    "contracts/transformed-reference-reviewed/cp-sem-014.json")
  assert revision["independent_review_verdict"] == "REVISION_APPROVED_FOR_ACTIVATION"


def test_packaged_three_case_signoff_packet_is_truthful_and_exact() -> None:
  packet = json.loads((
    PACKAGE / "transformed-reference-three-case-authorization-review.json"
  ).read_text(encoding="utf-8"))

  assert packet["review_status"] == "pending-independent-review"
  assert packet["formal_authorization_established"] is False
  assert packet["proposed_approval"]["sha256"] == (
    "92fb53ee36e62c78306d25e92228e96eeb13f99049e25a3ddabbd248070ff8a3")
  assert {item["case_id"] for item in packet["authorizations_requiring_signoff"]} == {
    "cp-sem-014", "cp-sem-067", "fp-sem-059",
  }
  cp_sem_014 = next(item for item in packet["authorizations_requiring_signoff"]
                    if item["case_id"] == "cp-sem-014")
  assert cp_sem_014["active_contract"] == (
    "contracts/pilot-reviewed/cp-sem-014.json")
  assert cp_sem_014["pending_contract_revision"] == (
    "contracts/transformed-reference-review-pending/cp-sem-014.json")
