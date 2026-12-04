from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

import extension.tools.artifact_isolation as artifact_isolation
from extension.tools.artifact_isolation import (
  ApprovedEffect,
  AuthoritativeMutation,
  AxReplacement,
  DestinationReference,
  DestinationInvariant,
  DomDifference,
  DomFact,
  IsolationContract,
  StateContract,
  Status,
  SubjectResolution,
  TransitionContract,
  TransitionSide,
  validate_case,
)


@pytest.fixture(autouse=True)
def _authoritative_profiles(monkeypatch):
  production_resolver = artifact_isolation._resolve_authoritative_mutation
  effects = {
    "course-portal-sample-name": (
      ApprovedEffect("sample-name", "sample.save", "accessibleName", "Submit"), ("save",)),
    "finance-portal-sample-image": (
      ApprovedEffect("sample-image", "accounts.chart", "alt", "Income chart"), ("chart",)),
    "finance-portal-sample-graph": (
      ApprovedEffect("sample-graph", "transactions.breadcrumb", "activationTarget", "/statements"),
      ("breadcrumb",)),
    "finance-portal-sample-equivalent-graph": (
      ApprovedEffect("sample-equivalent-graph", "transactions.breadcrumb", "action", "refresh"),
      ("breadcrumb",)),
  }

  def resolve(application, profile, repository_root):
    if profile not in effects:
      return production_resolver(application, profile, repository_root)
    effect, targets = effects[profile]
    resolutions = (SubjectResolution(
      effect.seed_id, effect.subject_id, True, targets),)
    return AuthoritativeMutation(
      profile, (effect.seed_id,), (effect,), targets, resolutions)

  monkeypatch.setattr(artifact_isolation, "_resolve_authoritative_mutation", resolve)


def _write_run(root: Path, states: list[dict], edges: list[dict] | None = None,
               app_name: str = "course-portal") -> Path:
  root.mkdir(parents=True)
  manifest = []
  for index, state in enumerate(states):
    state_id = f"state_{index:04d}"
    state_dir = root / "states" / state_id
    state_dir.mkdir(parents=True)
    (state_dir / "dom.html").write_text(state["html"], encoding="utf-8")
    if state.get("ax") is not None:
      (state_dir / "aria_snapshot.json").write_text(
        json.dumps({"raw": state["ax"]}), encoding="utf-8")
    metadata = {
      "state_id": state_id,
      "url": state.get("url", f"http://example.test{state['route']}"),
      "route": state["route"],
      "aria_snapshot": {"status": "ok", "path": "aria_snapshot.json"},
      "focused_acquisition": {
        "benchmark_state_id": state["canonical"],
        "focused_state_name": state["name"],
      },
    }
    (state_dir / "metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
    manifest.append({
      "state_id": state_id,
      "benchmark_state_id": state["canonical"],
      "focused_state_name": state["name"],
      "route": state["route"],
    })
  (root / "run_metadata.json").write_text(
    json.dumps({"app_name": app_name, "states": manifest}), encoding="utf-8")
  if edges is not None:
    (root / "graph.json").write_text(json.dumps({"edges": edges}), encoding="utf-8")
  return root


def _state(name: str, html: str, ax: str | None, route="/page", canonical="CP-S001",
           url: str | None = None) -> dict:
  return {"name": name, "html": html, "ax": ax, "route": route,
          "canonical": canonical, "url": url or f"http://example.test{route}"}


def _name_contract(application="course-portal") -> IsolationContract:
  return IsolationContract(
    case_id="sample-name",
    application=application,
    profile=f"{application}-sample-name",
    effects=(ApprovedEffect("sample-name", "sample.save", "accessibleName", "Submit"),),
    mutation_targets=("save",),
    states=(StateContract(
      label="source",
      clean_state="source",
      seeded_state="source",
      expected_route="/page",
      expected_canonical_state="CP-S001",
      dom_differences=(DomDifference("testid:save", "attribute", "aria-label", None, "Submit"),),
      ax_replacements=(AxReplacement('  - button "Save"', '  - button "Submit"'),),
    ),),
  )


def _name_runs(tmp_path: Path, *, seeded_html: str | None = None,
               seeded_ax: str | None = None) -> tuple[Path, Path]:
  clean_html = '<html><body><main><button data-testid="save">Save</button></main></body></html>'
  clean_ax = '- main:\n  - button "Save"'
  seeded_html = seeded_html or (
    '<html><body><main><button data-testid="save" aria-label="Submit">Save</button></main></body></html>')
  if seeded_ax is None:
    seeded_ax = '- main:\n  - button "Submit"'
  clean = _write_run(tmp_path / "clean", [_state("source", clean_html, clean_ax)])
  seeded = _write_run(tmp_path / "seeded", [_state("source", seeded_html, seeded_ax)])
  return clean, seeded


def test_legitimate_approved_dom_and_ax_change_passes(tmp_path: Path) -> None:
  clean, seeded = _name_runs(tmp_path)

  report = validate_case(clean, seeded, _name_contract())

  assert report["overall_status"] == Status.PASS.value
  assert json.loads(json.dumps(report))["dom_isolation_result"]["status"] == Status.PASS.value
  assert report["states_compared"][0]["dom"]["actual_differences"] == [
    DomDifference("testid:save", "attribute", "aria-label", None, "Submit").to_dict()
  ]


def test_unrelated_accessible_name_change_is_rejected(tmp_path: Path) -> None:
  seeded_html = (
    '<html><body><nav aria-label="Secondary"></nav><main>'
    '<button data-testid="save" aria-label="Submit">Save</button></main></body></html>')
  seeded_ax = '- navigation "Secondary"\n- main:\n  - button "Submit"'
  clean, seeded = _name_runs(tmp_path, seeded_html=seeded_html, seeded_ax=seeded_ax)

  report = validate_case(clean, seeded, _name_contract())

  assert report["overall_status"] == Status.FAIL.value
  assert report["states_compared"][0]["dom"]["unexpected_differences"]
  assert report["states_compared"][0]["ax"]["unexpected_differences"]


def test_extra_aria_state_inside_target_is_not_exempted(tmp_path: Path) -> None:
  seeded_html = (
    '<html><body><main><button data-testid="save" aria-label="Submit" '
    'aria-expanded="true">Save</button></main></body></html>')
  clean, seeded = _name_runs(tmp_path, seeded_html=seeded_html,
                             seeded_ax='- main:\n  - button "Submit" [expanded]')

  report = validate_case(clean, seeded, _name_contract())

  assert report["overall_status"] == Status.FAIL.value
  unexpected = report["states_compared"][0]["dom"]["unexpected_differences"]
  assert any(item["field"] == "aria-expanded" for item in unexpected)


def test_structural_change_outside_target_is_rejected(tmp_path: Path) -> None:
  seeded_html = (
    '<html><body><aside>Injected</aside><main>'
    '<button data-testid="save" aria-label="Submit">Save</button></main></body></html>')
  clean, seeded = _name_runs(tmp_path, seeded_html=seeded_html,
                             seeded_ax='- complementary: Injected\n- main:\n  - button "Submit"')

  report = validate_case(clean, seeded, _name_contract())

  assert report["overall_status"] == Status.FAIL.value
  assert any(item["kind"] == "element" for item in
             report["states_compared"][0]["dom"]["unexpected_differences"])


def test_unexpected_semantic_change_inside_target_is_rejected(tmp_path: Path) -> None:
  clean_html = '<html><body><main><div data-testid="save"><span>Save</span></div></main></body></html>'
  seeded_html = (
    '<html><body><main><div data-testid="save" aria-label="Submit">'
    '<span aria-label="Hidden change">Save</span></div></main></body></html>')
  clean = _write_run(tmp_path / "clean", [_state("source", clean_html, '- main:\n  - text: Save')])
  seeded = _write_run(tmp_path / "seeded", [_state(
    "source", seeded_html, '- main:\n  - generic "Submit":\n    - text: Hidden change')])

  report = validate_case(clean, seeded, _name_contract())

  assert report["overall_status"] == Status.FAIL.value
  unexpected = report["states_compared"][0]["dom"]["unexpected_differences"]
  assert any(item["path"].endswith(">span[0]") for item in unexpected)


def test_missing_ax_evidence_is_insufficient_not_pass(tmp_path: Path) -> None:
  clean, seeded = _name_runs(tmp_path)
  (seeded / "states" / "state_0000" / "aria_snapshot.json").unlink()

  report = validate_case(clean, seeded, _name_contract())

  assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert report["states_compared"][0]["ax"]["status"] == Status.INSUFFICIENT_EVIDENCE.value


def test_ax_contract_does_not_match_substrings_of_longer_names(tmp_path: Path) -> None:
  clean, seeded = _name_runs(tmp_path)
  (clean / "states" / "state_0000" / "aria_snapshot.json").write_text(
    json.dumps({"raw": '- main:\n  - button "Save now"'}), encoding="utf-8")

  report = validate_case(clean, seeded, _name_contract())

  assert report["overall_status"] == Status.FAIL.value
  assert report["states_compared"][0]["ax"]["error"] == "expected AX evidence was not observed"


def test_contract_cannot_authorize_an_unrelated_target(tmp_path: Path) -> None:
  clean_html = (
    '<html><body><nav data-testid="nav" aria-label="Main"></nav><main>'
    '<button data-testid="save">Save</button></main></body></html>')
  seeded_html = (
    '<html><body><nav data-testid="nav" aria-label="Other"></nav><main>'
    '<button data-testid="save" aria-label="Submit">Save</button></main></body></html>')
  clean = _write_run(tmp_path / "clean", [_state(
    "source", clean_html, '- navigation "Main"\n- main:\n  - button "Save"')])
  seeded = _write_run(tmp_path / "seeded", [_state(
    "source", seeded_html, '- navigation "Other"\n- main:\n  - button "Submit"')])
  base = _name_contract()
  contract = replace(
    base,
    mutation_targets=("save", "nav"),
    states=(replace(
      base.states[0],
      dom_differences=base.states[0].dom_differences + (
        DomDifference("testid:nav", "attribute", "aria-label", "Main", "Other"),),
      ax_replacements=(
        AxReplacement('- navigation "Main"', '- navigation "Other"'),
        *base.states[0].ax_replacements,
      ),
    ),),
  )

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.FAIL.value
  assert report["provenance"]["status"] == Status.FAIL.value


def test_contract_cannot_omit_an_authoritative_target(tmp_path: Path, monkeypatch) -> None:
  clean, seeded = _name_runs(tmp_path)
  contract = _name_contract()
  effect = contract.effects[0]
  authoritative = AuthoritativeMutation(
    contract.profile, (contract.case_id,), contract.effects, ("nav", "save"),
    (SubjectResolution(effect.seed_id, effect.subject_id, True, ("nav", "save")),),
  )
  monkeypatch.setattr(
    artifact_isolation, "_resolve_authoritative_mutation",
    lambda application, profile, repository_root: authoritative)

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.FAIL.value
  assert report["provenance"]["status"] == Status.FAIL.value


def test_duplicate_contract_target_is_rejected(tmp_path: Path) -> None:
  clean, seeded = _name_runs(tmp_path)
  contract = replace(_name_contract(), mutation_targets=("save", "save"))

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.FAIL.value
  assert any("duplicate mutation targets" in error for error in report["provenance"]["errors"])


def test_every_authorized_target_must_account_for_expected_dom_change(
  tmp_path: Path, monkeypatch,
) -> None:
  clean, seeded = _name_runs(tmp_path)
  base = _name_contract()
  contract = replace(base, mutation_targets=("nav", "save"))
  effect = contract.effects[0]
  authoritative = AuthoritativeMutation(
    contract.profile, (contract.case_id,), contract.effects, ("nav", "save"),
    (SubjectResolution(
      effect.seed_id, effect.subject_id, True, ("nav", "save"),
      uses_plural_metadata=True),),
  )
  monkeypatch.setattr(
    artifact_isolation, "_resolve_authoritative_mutation",
    lambda application, profile, repository_root: authoritative)

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.FAIL.value
  assert report["target_coverage"]["missing_targets"] == ["nav"]


def test_ambiguous_authorized_dom_identity_is_rejected(tmp_path: Path) -> None:
  seeded_html = (
    '<html><body><main><button data-testid="save" aria-label="Submit">Save</button>'
    '<button data-testid="save">Duplicate</button></main></body></html>')
  clean, seeded = _name_runs(tmp_path, seeded_html=seeded_html)

  report = validate_case(clean, seeded, _name_contract())

  assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert any("ambiguous DOM identity" in error
             for error in report["states_compared"][0]["dom"]["errors"])


def test_invalid_plural_subject_metadata_is_a_provenance_failure(
  tmp_path: Path, monkeypatch,
) -> None:
  clean, seeded = _name_runs(tmp_path)
  contract = _name_contract()
  effect = contract.effects[0]
  authoritative = AuthoritativeMutation(
    contract.profile, (contract.case_id,), contract.effects, (),
    (SubjectResolution(
      effect.seed_id, effect.subject_id, True, (),
      "validationTargetTestIds must be a nonempty array", True),),
  )
  monkeypatch.setattr(
    artifact_isolation, "_resolve_authoritative_mutation",
    lambda application, profile, repository_root: authoritative)

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.FAIL.value
  assert "validationTargetTestIds" in " ".join(report["provenance"]["errors"])


@pytest.mark.parametrize(("metadata", "expected", "error_fragment"), [
  ({"subject_exists": True, "has_validation_target_dom_path": True,
    "validation_target_dom_path": "document>html[0]",
    "has_validation_targets": False, "has_validation_target": False},
   ("document>html[0]",), None),
  ({"subject_exists": True, "has_validation_target_dom_path": True,
    "validation_target_dom_path": "testid:address-form>label[0]>#text[0]",
    "has_validation_targets": False, "has_validation_target": False},
   ("testid:address-form>label[0]>#text[0]",), None),
  ({"subject_exists": True, "has_validation_target_dom_path": True,
    "validation_target_dom_path": "id:address-email-error>#text[0]",
    "has_validation_targets": False, "has_validation_target": False},
   ("id:address-email-error>#text[0]",), None),
  ({"subject_exists": True, "has_validation_target_dom_path": True,
    "validation_target_dom_path": "", "has_validation_targets": False,
    "has_validation_target": False},
   (), "nonempty string"),
  ({"subject_exists": True, "has_validation_target_dom_path": True,
    "validation_target_dom_path": " html[0]", "has_validation_targets": False,
    "has_validation_target": False},
   (), "canonical document"),
  ({"subject_exists": True, "has_validation_target_dom_path": True,
    "validation_target_dom_path": "id:", "has_validation_targets": False,
    "has_validation_target": False},
   (), "canonical document"),
  ({"subject_exists": True, "has_validation_target_dom_path": True,
    "validation_target_dom_path": "id:error >#text[0]",
    "has_validation_targets": False, "has_validation_target": False},
   (), "canonical document"),
  ({"subject_exists": True, "has_validation_target_dom_path": True,
    "validation_target_dom_path": "id:error>#text", "has_validation_targets": False,
    "has_validation_target": False},
   (), "canonical document"),
  ({"subject_exists": True, "has_validation_target_dom_path": True,
    "validation_target_dom_path": "document>html[0]",
    "has_validation_targets": False, "has_validation_target": True,
    "validation_target": "document-root"},
   (), "cannot both"),
  ({"subject_exists": True, "has_validation_targets": True,
    "validation_targets": ["panel", "trigger"], "has_validation_target": False},
   ("panel", "trigger"), None),
  ({"subject_exists": True, "has_validation_targets": True,
    "validation_targets": [], "has_validation_target": False, "test_id": "fallback"},
   (), "nonempty array"),
  ({"subject_exists": True, "has_validation_targets": True,
    "validation_targets": ["panel", "panel"], "has_validation_target": False},
   (), "unique"),
  ({"subject_exists": True, "has_validation_targets": True,
    "validation_targets": ["panel", ""], "has_validation_target": False},
   (), "nonempty strings"),
  ({"subject_exists": True, "has_validation_targets": True,
    "validation_targets": ["panel"], "has_validation_target": True,
    "validation_target": "trigger"},
   (), "cannot both"),
  ({"subject_exists": True, "has_validation_targets": False,
    "has_validation_target": True, "validation_target": "trigger"},
   ("trigger",), None),
])
def test_subject_target_metadata_resolution_is_strict(
  metadata: dict, expected: tuple[str, ...], error_fragment: str | None,
) -> None:
  targets, error = artifact_isolation._resolved_subject_targets(metadata)

  assert targets == expected
  if error_fragment is None:
    assert error is None
  else:
    assert error_fragment in error


def test_natural_dom_path_scope_does_not_authorize_its_descendants() -> None:
  clean = "<html lang='en'><body><p>Clean</p></body></html>"
  seeded = "<html lang='fr'><body><p>Seeded</p></body></html>"

  differences, scopes, errors = artifact_isolation.compare_dom(clean, seeded)

  assert errors == []
  root_path = "document>html[0]"
  paragraph_path = "document>html[0]>body[0]>p[0]>#text[0]"
  assert root_path in scopes[root_path]
  assert root_path not in scopes[paragraph_path]
  assert {item.path for item in differences} == {root_path, paragraph_path}


def _relationship_contract(
  path: str, clean_text: str, seeded_text: str,
  clean_ax: str, seeded_ax: str,
) -> IsolationContract:
  base = _name_contract()
  return replace(
    base,
    states=(replace(
      base.states[0],
      dom_differences=(DomDifference(
        path, "text", "value", clean_text, seeded_text),),
      ax_replacements=(AxReplacement(clean_ax, seeded_ax),),
    ),),
  )


def _relationship_runs(
  tmp_path: Path, clean_html: str, seeded_html: str,
  clean_ax: str, seeded_ax: str,
) -> tuple[Path, Path]:
  clean = _write_run(
    tmp_path / "clean", [_state("source", clean_html, clean_ax)])
  seeded = _write_run(
    tmp_path / "seeded", [_state("source", seeded_html, seeded_ax)])
  return clean, seeded


@pytest.mark.parametrize("relationship", ["label", "describedby"])
def test_explicit_dom_relationship_scope_passes_production_validation(
  tmp_path: Path, relationship: str,
) -> None:
  if relationship == "label":
    clean_html = (
      '<html><body><form><label for="control"><span>Phone</span></label>'
      '<input id="control" data-testid="save"></form></body></html>')
    seeded_html = clean_html.replace("Phone", "Email")
    path = "document>html[0]>body[0]>form[0]>label[0]>span[0]>#text[0]"
    clean_text, seeded_text = "Phone", "Email"
    clean_ax, seeded_ax = '- textbox "Phone"', '- textbox "Email"'
  else:
    clean_html = (
      '<html><body><input id="control" data-testid="save" '
      'aria-describedby="hint error"><p id="hint">Hint</p>'
      '<p id="error">Phone required</p></body></html>')
    seeded_html = clean_html.replace("Phone required", "Email required")
    path = "id:error>#text[0]"
    clean_text, seeded_text = "Phone required", "Email required"
    clean_ax, seeded_ax = '- text: Phone required', '- text: Email required'
  clean, seeded = _relationship_runs(
    tmp_path, clean_html, seeded_html, clean_ax, seeded_ax)
  contract = _relationship_contract(
    path, clean_text, seeded_text, clean_ax, seeded_ax)

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.PASS.value
  assert report["states_compared"][0]["dom"]["accounted_targets"] == ["save"]


@pytest.mark.parametrize("scenario", [
  "wrong-control", "sibling-label", "missing-id", "ambiguous-id",
  "ambiguous-target", "non-labelable", "hidden-input", "inconsistent-reference",
])
def test_label_relationship_scope_rejects_wrong_or_ambiguous_ownership(
  tmp_path: Path, scenario: str,
) -> None:
  label_for = {
    "wrong-control": "other",
    "missing-id": "missing",
    "ambiguous-id": "shared",
  }.get(scenario, "control")
  labels = f'<label for="{label_for}"><span>Phone</span></label>'
  path = "document>html[0]>body[0]>form[0]>label[0]>span[0]>#text[0]"
  if scenario == "sibling-label":
    labels = (
      '<label for="control"><span>Phone</span></label>'
      '<label for="other"><span>Sibling</span></label>')
    path = "document>html[0]>body[0]>form[0]>label[1]>span[0]>#text[0]"
  if scenario == "ambiguous-id":
    controls = (
      '<input id="shared" data-testid="save">'
      '<input id="shared" data-testid="other">')
  elif scenario == "non-labelable":
    controls = (
      '<div id="control" data-testid="save"></div>'
      '<input id="other" data-testid="other">')
  elif scenario == "hidden-input":
    controls = (
      '<input id="control" data-testid="save" type="hidden">'
      '<input id="other" data-testid="other">')
  else:
    controls = (
      '<input id="control" data-testid="save">'
      '<input id="other" data-testid="other">')
  if scenario == "ambiguous-target":
    controls += '<input id="duplicate" data-testid="save">'
  clean_html = f"<html><body><form>{labels}{controls}</form></body></html>"
  seeded_html = clean_html.replace(
    "Sibling" if scenario == "sibling-label" else "Phone", "Email")
  if scenario == "inconsistent-reference":
    seeded_html = seeded_html.replace('for="control"', 'for="other"', 1)
  clean, seeded = _relationship_runs(
    tmp_path, clean_html, seeded_html, '- textbox "Phone"', '- textbox "Email"')
  contract = _relationship_contract(
    path, "Sibling" if scenario == "sibling-label" else "Phone", "Email",
    '- textbox "Phone"', '- textbox "Email"')

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value
  errors = report["states_compared"][0]["dom"]["errors"]
  if scenario == "ambiguous-target":
    assert any("ambiguous DOM identity" in error for error in errors)
  else:
    assert any("is not traceable to targets" in error for error in errors)


@pytest.mark.parametrize("scenario", [
  "wrong-error", "missing-reference", "nonreferenced-error",
  "ambiguous-owner", "duplicate-reference-id", "removed-reference",
  "inconsistent-reference",
])
def test_describedby_relationship_scope_rejects_invalid_ownership(
  tmp_path: Path, scenario: str,
) -> None:
  reference = {
    "wrong-error": "other-error",
    "missing-reference": "missing-error",
    "nonreferenced-error": "",
  }.get(scenario, "error")
  describedby = f' aria-describedby="{reference}"' if reference else ""
  controls = f'<input id="control" data-testid="save"{describedby}>'
  if scenario == "ambiguous-owner":
    controls += (
      '<input id="other" data-testid="other" aria-describedby="error">')
  if scenario == "duplicate-reference-id":
    errors = (
      '<p id="error" data-testid="error-one">Phone required</p>'
      '<p id="error" data-testid="error-two">Other</p>')
    path = "testid:error-one>#text[0]"
  else:
    errors = '<p id="error">Phone required</p><p id="other-error">Other</p>'
    path = "id:error>#text[0]"
  clean_html = f"<html><body>{controls}{errors}</body></html>"
  seeded_html = clean_html.replace("Phone required", "Email required")
  if scenario == "removed-reference":
    seeded_html = seeded_html.replace(' aria-describedby="error"', "", 1)
  if scenario == "inconsistent-reference":
    seeded_html = seeded_html.replace(
      'aria-describedby="error"', 'aria-describedby="other-error"', 1)
  clean, seeded = _relationship_runs(
    tmp_path, clean_html, seeded_html,
    '- text: Phone required', '- text: Email required')
  contract = _relationship_contract(
    path, "Phone required", "Email required",
    '- text: Phone required', '- text: Email required')

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert any(
    "is not traceable to targets" in error
    for error in report["states_compared"][0]["dom"]["errors"])


@pytest.mark.parametrize("scenario", ["relationship-kind", "referenced-id"])
def test_relationship_signature_rejects_clean_seeded_identity_changes(
  tmp_path: Path, scenario: str,
) -> None:
  if scenario == "relationship-kind":
    clean_html = (
      '<html><body><label data-testid="relation" for="control">Phone</label>'
      '<input id="control" data-testid="save"></body></html>')
    seeded_html = (
      '<html><body><div data-testid="relation" id="error">Email</div>'
      '<input id="control" data-testid="save" '
      'aria-describedby="error"></body></html>')
    path = "testid:relation>#text[0]"
  else:
    clean_html = (
      '<html><body><input id="control" data-testid="save" '
      'aria-describedby="error"><p id="error" '
      'data-testid="message">Phone</p></body></html>')
    seeded_html = (
      '<html><body><input id="control" data-testid="save" '
      'aria-describedby="other-error"><p id="other-error" '
      'data-testid="message">Email</p></body></html>')
    path = "testid:message>#text[0]"
  clean, seeded = _relationship_runs(
    tmp_path, clean_html, seeded_html, '- text: Phone', '- text: Email')
  contract = _relationship_contract(
    path, "Phone", "Email", '- text: Phone', '- text: Email')

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert any(
    "is not traceable to targets" in error
    for error in report["states_compared"][0]["dom"]["errors"])


def test_relationship_scope_does_not_hide_unrelated_dom_mutation(
  tmp_path: Path,
) -> None:
  clean_html = (
    '<html><body><h1>Details</h1><input id="control" data-testid="save" '
    'aria-describedby="error"><p id="error">Phone required</p></body></html>')
  seeded_html = clean_html.replace("Details", "Changed").replace(
    "Phone required", "Email required")
  clean, seeded = _relationship_runs(
    tmp_path, clean_html, seeded_html,
    '- text: Phone required', '- text: Email required')
  contract = _relationship_contract(
    "id:error>#text[0]", "Phone required", "Email required",
    '- text: Phone required', '- text: Email required')

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.FAIL.value
  unexpected = report["states_compared"][0]["dom"]["unexpected_differences"]
  assert any(item["clean"] == "Details" and item["seeded"] == "Changed"
             for item in unexpected)


def test_exact_id_text_target_passes_without_authorizing_parent_or_sibling(
  tmp_path: Path, monkeypatch,
) -> None:
  target = "id:email-error>#text[0]"
  clean_html = (
    '<html><body><label>Email<input id="email"></label>'
    '<p id="email-error">Email is required.</p><p id="other">Other</p></body></html>')
  seeded_html = clean_html.replace("Email is required.", "ZIP code is required.")
  clean = _write_run(tmp_path / "clean", [_state(
    "source", clean_html, '- textbox "Email"\n- text: Email is required.')])
  seeded = _write_run(tmp_path / "seeded", [_state(
    "source", seeded_html, '- textbox "Email"\n- text: ZIP code is required.')])
  base = _name_contract()
  contract = replace(
    base,
    mutation_targets=(target,),
    states=(replace(
      base.states[0],
      dom_differences=(DomDifference(
        target, "text", "value", "Email is required.", "ZIP code is required."),),
      ax_replacements=(AxReplacement(
        "- text: Email is required.", "- text: ZIP code is required."),),
    ),),
  )
  effect = contract.effects[0]
  monkeypatch.setattr(
    artifact_isolation, "_resolve_authoritative_mutation",
    lambda application, profile, repository_root: AuthoritativeMutation(
      contract.profile, (contract.case_id,), contract.effects, (target,),
      (SubjectResolution(effect.seed_id, effect.subject_id, True, (target,)),),
    ),
  )

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.PASS.value
  assert report["states_compared"][0]["dom"]["accounted_targets"] == [target]

  for incorrect in (
    "id:email-error",
    "id:email-error>#text[1]",
    "id:missing-error>#text[0]",
    "id:other>#text[0]",
  ):
    monkeypatch.setattr(
      artifact_isolation, "_resolve_authoritative_mutation",
      lambda application, profile, repository_root, chosen=incorrect:
        AuthoritativeMutation(
          contract.profile, (contract.case_id,), contract.effects, (chosen,),
          (SubjectResolution(
            effect.seed_id, effect.subject_id, True, (chosen,)),),
        ),
    )
    incorrect_contract = replace(contract, mutation_targets=(incorrect,))
    incorrect_report = validate_case(clean, seeded, incorrect_contract)
    assert incorrect_report["overall_status"] != Status.PASS.value

  monkeypatch.setattr(
    artifact_isolation, "_resolve_authoritative_mutation",
    lambda application, profile, repository_root: AuthoritativeMutation(
      contract.profile, (contract.case_id,), contract.effects, (target,),
      (SubjectResolution(effect.seed_id, effect.subject_id, True, (target,)),),
    ),
  )
  unrelated_seeded = seeded_html.replace("Other", "Changed")
  unrelated = _write_run(tmp_path / "unrelated", [_state(
    "source", unrelated_seeded,
    '- textbox "Email"\n- text: ZIP code is required.\n- text: Changed')])
  unrelated_report = validate_case(clean, unrelated, contract)
  assert unrelated_report["overall_status"] == Status.FAIL.value


def test_duplicate_id_anchor_is_ambiguous(tmp_path: Path, monkeypatch) -> None:
  target = "id:email-error>#text[0]"
  clean_html = '<html><body><p id="email-error">Clean</p></body></html>'
  seeded_html = (
    '<html><body><p id="email-error">Seeded</p>'
    '<p id="email-error">Duplicate</p></body></html>')
  clean = _write_run(tmp_path / "clean", [_state("source", clean_html, "- text: Clean")])
  seeded = _write_run(tmp_path / "seeded", [_state("source", seeded_html, "- text: Seeded")])
  base = _name_contract()
  contract = replace(
    base,
    mutation_targets=(target,),
    states=(replace(
      base.states[0],
      dom_differences=(DomDifference(target, "text", "value", "Clean", "Seeded"),),
      ax_replacements=(AxReplacement("- text: Clean", "- text: Seeded"),),
    ),),
  )
  effect = contract.effects[0]
  monkeypatch.setattr(
    artifact_isolation, "_resolve_authoritative_mutation",
    lambda application, profile, repository_root: AuthoritativeMutation(
      contract.profile, (contract.case_id,), contract.effects, (target,),
      (SubjectResolution(effect.seed_id, effect.subject_id, True, (target,)),),
    ),
  )

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert any("ambiguous DOM identity" in error
             for error in report["states_compared"][0]["dom"]["errors"])


@pytest.mark.parametrize("mismatch", ["profile", "seed", "effect", "subject"])
def test_profile_seed_effect_and_subject_mismatches_are_rejected(
  tmp_path: Path, monkeypatch, mismatch: str,
) -> None:
  clean, seeded = _name_runs(tmp_path)
  contract = _name_contract()
  if mismatch == "profile":
    contract = replace(contract, profile="course-portal-wrong")
  elif mismatch == "effect":
    contract = replace(contract, effects=(replace(contract.effects[0], value="Wrong"),))
  elif mismatch == "subject":
    contract = replace(contract, effects=(replace(contract.effects[0], subject_id="other.subject"),))
  else:
    authoritative = AuthoritativeMutation(
      contract.profile, ("other-seed",), contract.effects, contract.mutation_targets,
      (SubjectResolution(
        "other-seed", contract.effects[0].subject_id, True,
        (contract.mutation_targets[0],)),))
    monkeypatch.setattr(
      artifact_isolation, "_resolve_authoritative_mutation",
      lambda application, profile, repository_root: authoritative)

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] != Status.PASS.value
  assert report["provenance"]["status"] != Status.PASS.value


def test_mixed_resolved_and_unknown_subjects_are_insufficient(
  tmp_path: Path, monkeypatch,
) -> None:
  clean, seeded = _name_runs(tmp_path)
  contract = replace(
    _name_contract(),
    effects=(
      ApprovedEffect("sample-name", "sample.save", "accessibleName", "Submit"),
      ApprovedEffect("sample-name", "unknown.subject", "state", True),
    ),
  )
  authoritative = AuthoritativeMutation(
    contract.profile, (contract.case_id,), contract.effects, ("save",),
    (
      SubjectResolution(contract.case_id, "sample.save", True, ("save",)),
      SubjectResolution(contract.case_id, "unknown.subject", False, ()),
    ),
  )
  monkeypatch.setattr(
    artifact_isolation, "_resolve_authoritative_mutation",
    lambda application, profile, repository_root: authoritative)

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert report["provenance"]["status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert report["provenance"]["unresolved_subjects"] == [{
    "seed_id": "sample-name", "subject_id": "unknown.subject",
    "subject_exists": False, "targets": [], "metadata_error": None,
  }]


def test_multiple_valid_subjects_pass_when_every_change_is_approved(
  tmp_path: Path, monkeypatch,
) -> None:
  clean_html = (
    '<html><body><nav data-testid="nav" aria-label="Main"></nav><main>'
    '<button data-testid="save">Save</button></main></body></html>')
  seeded_html = (
    '<html><body><nav data-testid="nav" aria-label="Secondary"></nav><main>'
    '<button data-testid="save" aria-label="Submit">Save</button></main></body></html>')
  clean = _write_run(tmp_path / "clean", [_state(
    "source", clean_html, '- navigation "Main"\n- main:\n  - button "Save"')])
  seeded = _write_run(tmp_path / "seeded", [_state(
    "source", seeded_html, '- navigation "Secondary"\n- main:\n  - button "Submit"')])
  effects = (
    ApprovedEffect("sample-name", "sample.save", "accessibleName", "Submit"),
    ApprovedEffect("sample-name", "sample.nav", "accessibleName", "Secondary"),
  )
  contract = IsolationContract(
    "sample-name", "course-portal", "course-portal-sample-name", effects,
    ("nav", "save"),
    (StateContract(
      "source", "source", "source", "/page", "CP-S001",
      (
        DomDifference("testid:nav", "attribute", "aria-label", "Main", "Secondary"),
        DomDifference("testid:save", "attribute", "aria-label", None, "Submit"),
      ),
      (
        AxReplacement('- navigation "Main"', '- navigation "Secondary"'),
        AxReplacement('  - button "Save"', '  - button "Submit"'),
      ),
    ),),
  )
  authoritative = AuthoritativeMutation(
    contract.profile, (contract.case_id,), effects, ("nav", "save"),
    (
      SubjectResolution(contract.case_id, "sample.save", True, ("save",)),
      SubjectResolution(contract.case_id, "sample.nav", True, ("nav",)),
    ),
  )
  monkeypatch.setattr(
    artifact_isolation, "_resolve_authoritative_mutation",
    lambda application, profile, repository_root: authoritative)

  assert validate_case(clean, seeded, contract)["overall_status"] == Status.PASS.value


def test_unknown_only_subject_is_insufficient(tmp_path: Path, monkeypatch) -> None:
  html, ax = "<html><body><main>Stable</main></body></html>", "- main: Stable"
  clean = _write_run(tmp_path / "clean", [_state("source", html, ax)])
  seeded = _write_run(tmp_path / "seeded", [_state("source", html, ax)])
  effect = ApprovedEffect("sample-name", "unknown.subject", "state", True)
  contract = IsolationContract(
    "sample-name", "course-portal", "course-portal-sample-name",
    (effect,), (), (StateContract(
      "source", "source", "source", "/page", "CP-S001"),))
  authoritative = AuthoritativeMutation(
    contract.profile, (contract.case_id,), (effect,), (),
    (SubjectResolution(contract.case_id, effect.subject_id, False, ()),))
  monkeypatch.setattr(
    artifact_isolation, "_resolve_authoritative_mutation",
    lambda application, profile, repository_root: authoritative)

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert report["provenance"]["status"] == Status.INSUFFICIENT_EVIDENCE.value


def test_contradictory_subject_resolution_fails(tmp_path: Path, monkeypatch) -> None:
  clean, seeded = _name_runs(tmp_path)
  contract = _name_contract()
  authoritative = AuthoritativeMutation(
    contract.profile, (contract.case_id,), contract.effects, ("save",),
    (SubjectResolution(contract.case_id, "other.subject", True, ("save",)),))
  monkeypatch.setattr(
    artifact_isolation, "_resolve_authoritative_mutation",
    lambda application, profile, repository_root: authoritative)

  report = validate_case(clean, seeded, contract)

  assert report["overall_status"] == Status.FAIL.value
  assert report["provenance"]["status"] == Status.FAIL.value


@pytest.mark.parametrize(("application", "profile", "expected_target"), [
  ("course-portal", "course-portal-cp-sem-005", "lesson-caption-track"),
  ("course-portal", "course-portal-cp-sem-006", "lesson-caption-track"),
  ("finance-portal", "finance-portal-fp-sem-007", "transactions-table"),
  ("finance-portal", "finance-portal-fp-sem-008", "transactions-table"),
  ("course-portal", "course-portal-cp-sem-045", "course-document"),
  ("course-portal", "course-portal-cp-sem-007", "lesson-caption-track"),
  ("course-portal", "course-portal-cp-sem-023", "course-document"),
  ("course-portal", "course-portal-cp-sem-024", "course-document"),
  ("course-portal", "course-portal-cp-sem-025", "course-document"),
  ("course-portal", "course-portal-cp-sem-026", "course-document"),
  ("course-portal", "course-portal-cp-sem-044", "course-document"),
  ("course-portal", "course-portal-cp-sem-046", "enroll-code-of-conduct-label"),
  ("course-portal", "course-portal-cp-sem-048", "exercise-upload-label"),
  ("course-portal", "course-portal-cp-sem-049", "enroll-email-error"),
  ("course-portal", "course-portal-cp-sem-050", "enroll-student-id-error"),
  ("course-portal", "course-portal-cp-sem-051", "enroll-email-error"),
  ("finance-portal", "finance-portal-fp-sem-016", "finance-document"),
  ("finance-portal", "finance-portal-fp-sem-017", "finance-document"),
  ("finance-portal", "finance-portal-fp-sem-018", "finance-document"),
  ("finance-portal", "finance-portal-fp-sem-019", "finance-document"),
  ("finance-portal", "finance-portal-fp-sem-035", "finance-document"),
  ("finance-portal", "finance-portal-fp-sem-037", "recipient-account-label"),
  ("finance-portal", "finance-portal-fp-sem-044", "amount"),
  ("finance-portal", "finance-portal-fp-sem-051", "transaction-search-label"),
  ("finance-portal", "finance-portal-fp-sem-052", "new-password-error"),
])
def test_compound_subjects_have_authoritative_validation_boundaries(
  application: str, profile: str, expected_target: str,
) -> None:
  resolved = artifact_isolation._resolve_authoritative_mutation(
    application, profile, Path(__file__).resolve().parents[2])

  assert resolved.targets == (expected_target,)
  assert len(resolved.subject_resolutions) == len(resolved.effects) == 1
  assert resolved.subject_resolutions[0].subject_exists is True
  assert resolved.subject_resolutions[0].targets == (expected_target,)


@pytest.mark.parametrize(("profile", "expected_targets"), [
  ("finance-portal-fp-sem-010", ("export-panel", "filters-panel", "show-filters")),
  ("finance-portal-fp-sem-011", ("download-statement-menu",)),
  ("finance-portal-fp-sem-012", (
    "spending-chart-caption", "spending-chart-image", "spending-legend")),
  ("finance-portal-fp-sem-038", ("amount-error", "error-summary-amount")),
])
def test_compound_finance_subjects_resolve_every_authoritative_target(
  profile: str, expected_targets: tuple[str, ...],
) -> None:
  resolved = artifact_isolation._resolve_authoritative_mutation(
    "finance-portal", profile, Path(__file__).resolve().parents[2])

  assert resolved.targets == expected_targets
  assert len(resolved.subject_resolutions) == len(resolved.effects) == 1
  assert resolved.subject_resolutions[0].targets == expected_targets
  assert resolved.subject_resolutions[0].metadata_error is None


def test_text_moved_around_aria_hidden_child_is_detected(tmp_path: Path) -> None:
  clean_html = (
    '<html><body><main><button data-testid="save">A'
    '<span aria-hidden="true">X</span>B</button></main></body></html>')
  seeded_html = (
    '<html><body><main><button data-testid="save" aria-label="Submit">A B'
    '<span aria-hidden="true">X</span></button></main></body></html>')
  clean = _write_run(tmp_path / "clean", [_state("source", clean_html, '- main:\n  - button "Save"')])
  seeded = _write_run(tmp_path / "seeded", [_state("source", seeded_html, '- main:\n  - button "Submit"')])

  report = validate_case(clean, seeded, _name_contract())

  assert report["overall_status"] == Status.FAIL.value
  assert any(item["kind"] in {"text", "element", "structure"}
             for item in report["states_compared"][0]["dom"]["unexpected_differences"])


def test_structural_sibling_reordering_is_detected(tmp_path: Path) -> None:
  clean_html = (
    '<html><body><main><button data-testid="save"><span data-testid="first">First</span>'
    '<span data-testid="second">Second</span></button></main></body></html>')
  seeded_html = (
    '<html><body><main><button data-testid="save" aria-label="Submit">'
    '<span data-testid="second">Second</span><span data-testid="first">First</span>'
    '</button></main></body></html>')
  clean = _write_run(tmp_path / "clean", [_state("source", clean_html, '- main:\n  - button "Save"')])
  seeded = _write_run(tmp_path / "seeded", [_state("source", seeded_html, '- main:\n  - button "Submit"')])

  report = validate_case(clean, seeded, _name_contract())

  assert report["overall_status"] == Status.FAIL.value
  unexpected = report["states_compared"][0]["dom"]["unexpected_differences"]
  assert {item["path"] for item in unexpected if item["field"] == "position"} == {
    "testid:first", "testid:second"
  }


def test_preformatted_whitespace_change_is_detected(tmp_path: Path) -> None:
  clean_html = (
    '<html><body><main><button data-testid="save">Save</button>'
    '<pre data-testid="sample">A B</pre></main></body></html>')
  seeded_html = (
    '<html><body><main><button data-testid="save" aria-label="Submit">Save</button>'
    '<pre data-testid="sample">A    B</pre></main></body></html>')
  clean = _write_run(tmp_path / "clean", [_state("source", clean_html, '- main:\n  - button "Save"\n  - text: A B')])
  seeded = _write_run(tmp_path / "seeded", [_state("source", seeded_html, '- main:\n  - button "Submit"\n  - text: A B')])

  report = validate_case(clean, seeded, _name_contract())

  assert report["overall_status"] == Status.FAIL.value
  assert any(item["path"].startswith("testid:sample>#text")
             for item in report["states_compared"][0]["dom"]["unexpected_differences"])


def test_approved_image_alt_change_passes_for_finance(tmp_path: Path) -> None:
  clean_html = '<html><body><main><img data-testid="chart" alt="Spending chart"></main></body></html>'
  seeded_html = '<html><body><main><img data-testid="chart" alt="Income chart"></main></body></html>'
  clean = _write_run(tmp_path / "clean", [_state(
    "source", clean_html, '- main:\n  - img "Spending chart"', canonical="FP-S001")],
    app_name="finance-portal")
  seeded = _write_run(tmp_path / "seeded", [_state(
    "source", seeded_html, '- main:\n  - img "Income chart"', canonical="FP-S001")],
    app_name="finance-portal")
  contract = IsolationContract(
    case_id="sample-image", application="finance-portal",
    profile="finance-portal-sample-image",
    effects=(ApprovedEffect("sample-image", "accounts.chart", "alt", "Income chart"),),
    mutation_targets=("chart",),
    states=(StateContract(
      "source", "source", "source", "/page", "FP-S001",
      (DomDifference("testid:chart", "attribute", "alt", "Spending chart", "Income chart"),),
      (AxReplacement('  - img "Spending chart"', '  - img "Income chart"'),),
    ),),
  )

  assert validate_case(clean, seeded, contract)["overall_status"] == Status.PASS.value


def _graph_run(root: Path, *, source_href: str, destination_route: str,
               destination_canonical: str, destination_html: str,
               destination_ax: str, destination_url: str | None = None,
               source_url: str = "http://example.test/transactions") -> Path:
  source_html = (
    '<html><body><main><a data-testid="breadcrumb" href="'
    + source_href + '">Accounts</a></main></body></html>')
  source_ax = '- main:\n  - link "Accounts":\n    - /url: ' + source_href
  trigger = {"data_testid": "breadcrumb", "href": source_href,
             "accessible_name": "Accounts", "tag_name": "a"}
  destination_html = destination_html.replace(
    "<main", '<main data-testid="route-destination"', 1)
  return _write_run(root, [
    _state("source", source_html, source_ax, "/transactions", "FP-S002", source_url),
    _state("destination", destination_html, destination_ax,
           destination_route, destination_canonical, destination_url),
  ], edges=[{"from": "state_0000", "to": "state_0001",
             "action": {"primary_trigger": trigger}}], app_name="finance-portal")


def _different_graph_contract(*, with_invariants: bool = True) -> IsolationContract:
  return IsolationContract(
    case_id="sample-graph", application="finance-portal",
    profile="finance-portal-sample-graph",
    effects=(ApprovedEffect(
      "sample-graph", "transactions.breadcrumb", "activationTarget", "/statements"),),
    mutation_targets=("breadcrumb",),
    states=(StateContract(
      "source", "source", "source", "/transactions", "FP-S002",
      (DomDifference("testid:breadcrumb", "attribute", "href", "/accounts", "/statements"),),
      (AxReplacement("    - /url: /accounts", "    - /url: /statements"),),
    ),),
    transition=TransitionContract(
      "source", "source",
      TransitionSide("destination", "/accounts", "FP-S001",
                     {"data_testid": "breadcrumb", "href": "/accounts"}),
      TransitionSide("destination", "/statements", "FP-S006",
                     {"data_testid": "breadcrumb", "href": "/statements"}),
      destinations_equivalent=False,
      clean_invariant=DestinationInvariant(
        "destination",
        (DomFact("testid:route-destination>#text[0]", "text", "Accounts"),),
        ("- main: Accounts",),
      ) if with_invariants else None,
      seeded_invariant=DestinationInvariant(
        "destination",
        (DomFact("testid:route-destination>#text[0]", "text", "Statements"),),
        ("- main: Statements",),
      ) if with_invariants else None,
    ),
  )


def test_graph_transition_with_intentionally_different_destinations_passes(tmp_path: Path) -> None:
  clean = _graph_run(tmp_path / "clean", source_href="/accounts",
                     destination_route="/accounts", destination_canonical="FP-S001",
                     destination_html="<html><body><main>Accounts</main></body></html>",
                     destination_ax="- main: Accounts")
  seeded = _graph_run(tmp_path / "seeded", source_href="/statements",
                      destination_route="/statements", destination_canonical="FP-S006",
                      destination_html="<html><body><main>Statements</main></body></html>",
                      destination_ax="- main: Statements")
  contract = _different_graph_contract()

  report = validate_case(clean, seeded, contract, {
    "clean": DestinationReference(clean, "destination"),
    "seeded": DestinationReference(seeded, "destination"),
  })

  assert report["overall_status"] == Status.PASS.value
  assert report["transition"]["status"] == Status.PASS.value
  assert report["destination_isolation"]["status"] == Status.PASS.value
  assert report["destination_isolation"]["equality_status"] == Status.PASS.value


def test_different_destinations_without_clean_references_are_insufficient(tmp_path: Path) -> None:
  clean = _graph_run(tmp_path / "clean", source_href="/accounts",
                     destination_route="/accounts", destination_canonical="FP-S001",
                     destination_html="<html><body><main>Accounts</main></body></html>",
                     destination_ax="- main: Accounts")
  seeded = _graph_run(tmp_path / "seeded", source_href="/statements",
                      destination_route="/statements", destination_canonical="FP-S006",
                      destination_html="<html><body><main>Statements</main></body></html>",
                      destination_ax="- main: Statements")

  report = validate_case(clean, seeded, _different_graph_contract())

  assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert report["destination_isolation"]["reference_comparison"]["status"] == (
    Status.INSUFFICIENT_EVIDENCE.value)


@pytest.mark.parametrize("channel", ["dom", "ax"])
def test_destination_reference_rejects_unexpected_secondary_content(
  tmp_path: Path, channel: str,
) -> None:
  clean = _graph_run(tmp_path / "clean", source_href="/accounts",
                     destination_route="/accounts", destination_canonical="FP-S001",
                     destination_html="<html><body><main>Accounts</main></body></html>",
                     destination_ax="- main: Accounts")
  seeded = _graph_run(tmp_path / "seeded", source_href="/statements",
                      destination_route="/statements", destination_canonical="FP-S006",
                      destination_html="<html><body><main>Statements</main></body></html>",
                      destination_ax="- main: Statements")
  reference = _graph_run(tmp_path / "seeded-reference", source_href="/statements",
                         destination_route="/statements", destination_canonical="FP-S006",
                         destination_html="<html><body><main>Statements</main></body></html>",
                         destination_ax="- main: Statements")
  state = seeded / "states" / "state_0001"
  if channel == "dom":
    path = state / "dom.html"
    path.write_text(path.read_text(encoding="utf-8").replace(
      "</body>", '<div data-testid="unexpected">Unexpected</div></body>'), encoding="utf-8")
  else:
    path = state / "aria_snapshot.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["raw"] += "\n- alert: Unexpected"
    path.write_text(json.dumps(data), encoding="utf-8")

  report = validate_case(clean, seeded, _different_graph_contract(), {
    "clean": DestinationReference(clean, "destination"),
    "seeded": DestinationReference(reference, "destination"),
  })

  assert report["overall_status"] == Status.FAIL.value
  assert report["destination_isolation"]["reference_comparison"]["seeded"][channel][
    "status"] == Status.FAIL.value


def test_transition_requires_absent_canonical_identity_when_expected_null(tmp_path: Path) -> None:
  clean = _graph_run(tmp_path / "clean", source_href="/accounts",
                     destination_route="/accounts", destination_canonical="FP-S001",
                     destination_html="<html><body><main>Accounts</main></body></html>",
                     destination_ax="- main: Accounts")
  seeded = _graph_run(tmp_path / "seeded", source_href="/statements",
                      destination_route="/statements", destination_canonical="FP-S999",
                      destination_html="<html><body><main>Statements</main></body></html>",
                      destination_ax="- main: Statements")
  contract = _different_graph_contract()
  transition = replace(
    contract.transition,
    seeded=replace(contract.transition.seeded, expected_canonical_state=None),
  )

  report = validate_case(clean, seeded, replace(contract, transition=transition), {
    "clean": DestinationReference(clean, "destination"),
    "seeded": DestinationReference(seeded, "destination"),
  })

  assert report["overall_status"] == Status.FAIL.value
  assert "unexpectedly declares canonical state" in " ".join(
    report["transition"]["seeded"]["errors"])


def test_transition_requires_canonical_identity_evidence(tmp_path: Path) -> None:
  clean = _graph_run(tmp_path / "clean", source_href="/accounts",
                     destination_route="/accounts", destination_canonical="FP-S001",
                     destination_html="<html><body><main>Accounts</main></body></html>",
                     destination_ax="- main: Accounts")
  seeded = _graph_run(tmp_path / "seeded", source_href="/statements",
                      destination_route="/statements", destination_canonical="",
                      destination_html="<html><body><main>Statements</main></body></html>",
                      destination_ax="- main: Statements")
  for path in (seeded / "run_metadata.json",
               seeded / "states" / "state_0001" / "metadata.json"):
    data = json.loads(path.read_text(encoding="utf-8"))
    if path.name == "run_metadata.json":
      data["states"][1].pop("benchmark_state_id", None)
    else:
      data.pop("benchmark_state_id", None)
      data.get("focused_acquisition", {}).pop("benchmark_state_id", None)
    path.write_text(json.dumps(data), encoding="utf-8")
  contract = _different_graph_contract()
  transition = replace(
    contract.transition,
    seeded=replace(contract.transition.seeded, expected_canonical_state=None),
  )

  report = validate_case(clean, seeded, replace(contract, transition=transition), {
    "clean": DestinationReference(clean, "destination"),
    "seeded": DestinationReference(seeded, "destination"),
  })

  assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert "does not report canonical state identity" in report["transition"]["seeded"]["error"]


def test_transition_rejects_wrong_required_url_fragment(tmp_path: Path) -> None:
  clean = _graph_run(tmp_path / "clean", source_href="#fees",
                     destination_route="/transactions", destination_canonical="FP-S002",
                     destination_html="<html><body><main>Fees</main></body></html>",
                     destination_ax="- main: Fees")
  state_metadata = clean / "states" / "state_0001" / "metadata.json"
  data = json.loads(state_metadata.read_text(encoding="utf-8"))
  data["url"] = "http://example.test/transactions#assessment"
  state_metadata.write_text(json.dumps(data), encoding="utf-8")
  seeded = _graph_run(tmp_path / "seeded", source_href="/statements",
                      destination_route="/statements", destination_canonical="FP-S006",
                      destination_html="<html><body><main>Statements</main></body></html>",
                      destination_ax="- main: Statements")
  contract = _different_graph_contract()
  transition = replace(
    contract.transition,
    clean=replace(contract.transition.clean, expected_route="/transactions",
                  expected_canonical_state="FP-S002",
                  expected_url="/transactions#fees"),
  )

  report = validate_case(clean, seeded, replace(contract, transition=transition), {
    "clean": DestinationReference(clean, "destination"),
    "seeded": DestinationReference(seeded, "destination"),
  })

  assert report["overall_status"] == Status.FAIL.value
  assert "#assessment" in " ".join(report["transition"]["clean"]["errors"])


@pytest.mark.parametrize(
  ("observed", "expected"),
  [
    ("https://wrong.example/", "https://insurance.example/"),
    ("http://insurance.example/", "https://insurance.example/"),
    ("https://insurance.example:444/", "https://insurance.example/"),
    ("https://insurance.example/path?q=2#details",
     "https://insurance.example/path?q=1#details"),
    ("https://insurance.example/path?q=1#other",
     "https://insurance.example/path?q=1#details"),
  ],
)
def test_transition_rejects_wrong_absolute_url_identity(
  tmp_path: Path, observed: str, expected: str,
) -> None:
  route = "/path" if "/path" in expected else "/"
  clean = _graph_run(
    tmp_path / "clean", source_href=expected,
    destination_route=route, destination_canonical="FP-X001",
    destination_html="<html><body><main>Accounts</main></body></html>",
    destination_ax="- main: Accounts", destination_url=observed,
  )
  seeded = _graph_run(
    tmp_path / "seeded", source_href="/statements",
    destination_route="/statements", destination_canonical="FP-S006",
    destination_html="<html><body><main>Statements</main></body></html>",
    destination_ax="- main: Statements",
  )
  base = _different_graph_contract()
  transition = replace(
    base.transition,
    clean=replace(
      base.transition.clean,
      expected_route=route,
      expected_canonical_state="FP-X001",
      expected_url=expected,
      trigger={"data_testid": "breadcrumb", "href": expected},
    ),
  )

  report = validate_case(
    clean, seeded, replace(base, transition=transition), {
      "clean": DestinationReference(clean, "destination"),
      "seeded": DestinationReference(seeded, "destination"),
    })

  assert report["transition"]["clean"]["status"] == Status.FAIL.value
  assert "destination URL" in " ".join(report["transition"]["clean"]["errors"])


def test_relative_destination_rejects_external_same_path(tmp_path: Path) -> None:
  clean = _graph_run(
    tmp_path / "clean", source_href="/accounts",
    destination_route="/accounts", destination_canonical="FP-S001",
    destination_html="<html><body><main>Accounts</main></body></html>",
    destination_ax="- main: Accounts",
    destination_url="https://unrelated.example/accounts",
  )
  seeded = _graph_run(
    tmp_path / "seeded", source_href="/statements",
    destination_route="/statements", destination_canonical="FP-S006",
    destination_html="<html><body><main>Statements</main></body></html>",
    destination_ax="- main: Statements",
  )

  base = _different_graph_contract()
  transition = replace(
    base.transition,
    clean=replace(base.transition.clean, expected_url="/accounts"),
  )
  report = validate_case(clean, seeded, replace(base, transition=transition), {
    "clean": DestinationReference(clean, "destination"),
    "seeded": DestinationReference(seeded, "destination"),
  })

  assert report["transition"]["clean"]["status"] == Status.FAIL.value
  assert "destination URL" in " ".join(report["transition"]["clean"]["errors"])


def test_absolute_url_identity_normalizes_default_ports() -> None:
  assert artifact_isolation.url_matches_expected(
    "https://insurance.example:443/path?q=1#details",
    "https://insurance.example/path?q=1#details",
  )
  assert artifact_isolation.url_matches_expected(
    "http://finance.example:80/accounts",
    "http://finance.example/accounts",
  )


@pytest.mark.parametrize("mutation", ["missing-dom", "reordered-ax"])
def test_destination_reference_rejects_missing_or_reordered_content(
  tmp_path: Path, mutation: str,
) -> None:
  clean = _graph_run(tmp_path / "clean", source_href="/accounts",
                     destination_route="/accounts", destination_canonical="FP-S001",
                     destination_html="<html><body><main>Accounts</main></body></html>",
                     destination_ax="- main: Accounts")
  seeded = _graph_run(tmp_path / "seeded", source_href="/statements",
                      destination_route="/statements", destination_canonical="FP-S006",
                      destination_html=(
                        "<html><body><main>Statements</main><footer>Help</footer></body></html>"),
                      destination_ax="- main: Statements\n- contentinfo: Help")
  reference = _graph_run(tmp_path / "seeded-reference", source_href="/statements",
                         destination_route="/statements", destination_canonical="FP-S006",
                         destination_html=(
                           "<html><body><main>Statements</main><footer>Help</footer></body></html>"),
                         destination_ax="- main: Statements\n- contentinfo: Help")
  state = seeded / "states" / "state_0001"
  if mutation == "missing-dom":
    path = state / "dom.html"
    path.write_text(path.read_text(encoding="utf-8").replace(
      "<footer>Help</footer>", ""), encoding="utf-8")
  else:
    path = state / "aria_snapshot.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["raw"] = "- contentinfo: Help\n- main: Statements"
    path.write_text(json.dumps(data), encoding="utf-8")

  report = validate_case(clean, seeded, _different_graph_contract(), {
    "clean": DestinationReference(clean, "destination"),
    "seeded": DestinationReference(reference, "destination"),
  })

  channel = "dom" if mutation == "missing-dom" else "ax"
  assert report["overall_status"] == Status.FAIL.value
  assert report["destination_isolation"]["reference_comparison"]["seeded"][channel][
    "status"] == Status.FAIL.value


def test_destination_reference_rejects_unrelated_reference(tmp_path: Path) -> None:
  clean = _graph_run(tmp_path / "clean", source_href="/accounts",
                     destination_route="/accounts", destination_canonical="FP-S001",
                     destination_html="<html><body><main>Accounts</main></body></html>",
                     destination_ax="- main: Accounts")
  seeded = _graph_run(tmp_path / "seeded", source_href="/statements",
                      destination_route="/statements", destination_canonical="FP-S006",
                      destination_html="<html><body><main>Statements</main></body></html>",
                      destination_ax="- main: Statements")

  report = validate_case(clean, seeded, _different_graph_contract(), {
    "clean": DestinationReference(clean, "destination"),
    "seeded": DestinationReference(clean, "destination"),
  })

  comparison = report["destination_isolation"]["reference_comparison"]["seeded"]
  assert report["overall_status"] == Status.FAIL.value
  assert comparison["dom"]["status"] == Status.FAIL.value
  assert comparison["ax"]["status"] == Status.FAIL.value


def test_different_destinations_without_invariants_are_insufficient(tmp_path: Path) -> None:
  clean = _graph_run(tmp_path / "clean", source_href="/accounts",
                     destination_route="/accounts", destination_canonical="FP-S001",
                     destination_html="<html><body><main>Accounts</main></body></html>",
                     destination_ax="- main: Accounts")
  seeded = _graph_run(tmp_path / "seeded", source_href="/statements",
                      destination_route="/statements", destination_canonical="FP-S006",
                      destination_html="<html><body><main>Statements</main></body></html>",
                      destination_ax="- main: Statements")

  report = validate_case(clean, seeded, _different_graph_contract(with_invariants=False))

  assert report["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert report["destination_isolation"]["status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert any(item.get("check") == "destination" for item in report["missing_evidence"])


def test_wrong_destination_selector_and_missing_destination_evidence_do_not_pass(tmp_path: Path) -> None:
  clean = _graph_run(tmp_path / "clean", source_href="/accounts",
                     destination_route="/accounts", destination_canonical="FP-S001",
                     destination_html="<html><body><main>Accounts</main></body></html>",
                     destination_ax="- main: Accounts")
  seeded = _graph_run(tmp_path / "seeded", source_href="/statements",
                      destination_route="/statements", destination_canonical="FP-S006",
                      destination_html="<html><body><main>Statements</main></body></html>",
                      destination_ax="- main: Statements")
  base = _different_graph_contract()
  wrong_transition = replace(
    base.transition,
    seeded=replace(base.transition.seeded, destination_state="source"),
    seeded_invariant=replace(base.transition.seeded_invariant, state="source"),
  )

  wrong = validate_case(clean, seeded, replace(base, transition=wrong_transition))
  assert wrong["overall_status"] != Status.PASS.value

  (seeded / "states" / "state_0001" / "aria_snapshot.json").unlink()
  missing = validate_case(clean, seeded, base)
  assert missing["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value


def _equivalent_graph_contract() -> IsolationContract:
  return IsolationContract(
    case_id="sample-equivalent-graph", application="finance-portal",
    profile="finance-portal-sample-equivalent-graph",
    effects=(ApprovedEffect("sample-equivalent-graph", "transactions.breadcrumb", "action", "refresh"),),
    mutation_targets=("breadcrumb",),
    states=(
      StateContract("source", "source", "source", "/transactions", "FP-S002"),
      StateContract("destination", "destination", "destination", "/accounts", "FP-S001"),
    ),
    transition=TransitionContract(
      "source", "source",
      TransitionSide("destination", "/accounts", "FP-S001", {"data_testid": "breadcrumb"}),
      TransitionSide("destination", "/accounts", "FP-S001", {"data_testid": "breadcrumb"}),
      destinations_equivalent=True, destination_comparison_label="destination",
    ),
  )


def test_equivalent_graph_destination_comparison_passes(tmp_path: Path) -> None:
  clean = _graph_run(tmp_path / "clean", source_href="/accounts",
                     destination_route="/accounts", destination_canonical="FP-S001",
                     destination_html="<html><body><main>Accounts</main></body></html>",
                     destination_ax="- main: Accounts")
  seeded = _graph_run(tmp_path / "seeded", source_href="/accounts",
                      destination_route="/accounts", destination_canonical="FP-S001",
                      destination_html="<html><body><main>Accounts</main></body></html>",
                      destination_ax="- main: Accounts")

  report = validate_case(clean, seeded, _equivalent_graph_contract())

  assert report["overall_status"] == Status.PASS.value
  assert report["destination_isolation"]["status"] == Status.PASS.value
  assert report["destination_isolation"]["equality_status"] == Status.PASS.value


def test_unrelated_graph_destination_mutation_is_rejected(tmp_path: Path) -> None:
  clean = _graph_run(tmp_path / "clean", source_href="/accounts",
                     destination_route="/accounts", destination_canonical="FP-S001",
                     destination_html="<html><body><main>Accounts</main></body></html>",
                     destination_ax="- main: Accounts")
  seeded = _graph_run(tmp_path / "seeded", source_href="/accounts",
                      destination_route="/accounts", destination_canonical="FP-S001",
                      destination_html='<html><body><main aria-label="Changed">Accounts</main></body></html>',
                      destination_ax='- main "Changed": Accounts')

  report = validate_case(clean, seeded, _equivalent_graph_contract())

  assert report["overall_status"] == Status.FAIL.value
  assert report["destination_isolation"]["status"] == Status.FAIL.value


def test_destination_comparison_cannot_bind_to_an_unchanged_decoy(tmp_path: Path) -> None:
  source_html = (
    '<html><body><main><a data-testid="breadcrumb" href="/accounts">Accounts</a>'
    '</main></body></html>')
  source_ax = '- main:\n  - link "Accounts":\n    - /url: /accounts'
  decoy_html = '<html><body><aside>Stable</aside></body></html>'
  edge = [{"from": "state_0000", "to": "state_0001",
           "action": {"primary_trigger": {"data_testid": "breadcrumb"}}}]
  clean = _write_run(tmp_path / "clean", [
    _state("source", source_html, source_ax, "/transactions", "FP-S002"),
    _state("destination", '<html><body><main>Accounts</main></body></html>',
           "- main: Accounts", "/accounts", "FP-S001"),
    _state("decoy", decoy_html, "- complementary: Stable", "/decoy", "FP-S003"),
  ], edges=edge, app_name="finance-portal")
  seeded = _write_run(tmp_path / "seeded", [
    _state("source", source_html, source_ax, "/transactions", "FP-S002"),
    _state("destination", '<html><body><main aria-label="Changed">Accounts</main></body></html>',
           '- main "Changed": Accounts', "/accounts", "FP-S001"),
    _state("decoy", decoy_html, "- complementary: Stable", "/decoy", "FP-S003"),
  ], edges=edge, app_name="finance-portal")
  base = IsolationContract(
    case_id="sample-equivalent-graph", application="finance-portal",
    profile="finance-portal-sample-equivalent-graph",
    effects=(ApprovedEffect(
      "sample-equivalent-graph", "transactions.breadcrumb", "action", "refresh"),),
    mutation_targets=("breadcrumb",),
    states=(
      StateContract("source", "source", "source", "/transactions", "FP-S002"),
      StateContract("decoy", "decoy", "decoy", "/decoy", "FP-S003"),
    ),
    transition=TransitionContract(
      "source", "source",
      TransitionSide("destination", "/accounts", "FP-S001", {"data_testid": "breadcrumb"}),
      TransitionSide("destination", "/accounts", "FP-S001", {"data_testid": "breadcrumb"}),
      destinations_equivalent=True, destination_comparison_label="decoy"),
  )

  report = validate_case(clean, seeded, base)

  assert report["overall_status"] == Status.FAIL.value
  assert report["destination_isolation"]["status"] == Status.FAIL.value
  assert report["destination_isolation"]["errors"]


def test_missing_explicit_contract_is_insufficient(tmp_path: Path) -> None:
  clean, seeded = _name_runs(tmp_path)
  contract = IsolationContract(
    case_id="sample", application="course-portal", profile="course-portal-sample",
    effects=(ApprovedEffect("sample", "target", "text", "x"),),
    mutation_targets=(), states=())

  assert validate_case(clean, seeded, contract)["overall_status"] == Status.INSUFFICIENT_EVIDENCE.value


@pytest.mark.parametrize("wrong_field", ["expected_route", "expected_canonical_state"])
def test_state_identity_mismatch_is_rejected(tmp_path: Path, wrong_field: str) -> None:
  clean, seeded = _name_runs(tmp_path)
  contract = _name_contract()
  values = contract.states[0].__dict__.copy()
  values[wrong_field] = "/wrong" if wrong_field == "expected_route" else "CP-WRONG"
  contract = IsolationContract(
    contract.case_id, contract.application, contract.profile, contract.effects,
    contract.mutation_targets, (StateContract(**values),))

  assert validate_case(clean, seeded, contract)["overall_status"] == Status.FAIL.value
