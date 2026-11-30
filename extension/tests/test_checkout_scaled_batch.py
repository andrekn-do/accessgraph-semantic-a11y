from __future__ import annotations

import ast
import copy
import csv
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from src.analysis.evaluation import seeded_scorer
from extension.tools import artifact_contracts, artifact_isolation
from extension.tools import scaled_batch as scaled_batch_module
from extension.tools.artifact_contracts import (
  draft_observed_contract,
  validate_control_expectations,
)
from extension.tools.artifact_isolation import (
  ApprovedEffect,
  AuthoritativeMutation,
  SubjectResolution,
  _resolve_authoritative_mutation,
  compare_dom,
  contract_from_dict,
  validate_case,
)
from extension.tools.current_policy_validation import build_combined_manifest
from extension.tools import prepare_checkout_batch
from extension.tools.prepare_checkout_batch import (
  CONTRACT_ROOT,
  MANUAL_CONTRACT_CASES,
  SPEC_ROOT,
  TEMPLATE_NAMES,
  _verify_checkout_source,
  load_templates,
  resolve_observed_target_states,
)
from extension.tools.scaled_batch import (
  BatchSpecError,
  _verify_graph_evidence,
  graph_evidence_required,
  tracked_tree_sha256,
  validate_spec,
)
from tests.test_checkout_accessgraph_integration import _assert_candidate_types


REPOSITORY = Path(__file__).resolve().parents[2]
SPEC_ROOT = REPOSITORY / "extension" / "artifact_validation" / "batch-specs"
APP_ROOT = "benchmarks/local-spas/checkout-flow"
EXPECTED_BATCH_COUNTS = [33, 27, 27, 21]
EXPECTED_SOURCE = {
  "commit": "658b692329057a7b2b54be76cfcca276a6e3d594",
  "tree": "b97fe0741cad849159bd80172a7ec9603439adb2",
}
EXPECTED_APP_TREE = "cd3a2dcc9c15912a3bb6c654f83a1cfa0376f4ad"
EXPECTED_APP_DIGEST = "0840940e56679baa5379126f4b997e7e57c41da6bb64a7a16a74b92f3def29be"
EXPECTED_LOCK_DIGEST = "d8b9e7a5ee06bf0697540cb441e955bdc48c1ffb5679e8cddc2aec2315d54d67"


def test_checkout_candidate_type_assertion_accepts_production_schema() -> None:
  _assert_candidate_types(
    [{"candidate_type": "image-alt-not-descriptive"}],
    "image-alt-not-descriptive",
  )


def test_checkout_candidate_type_assertion_rejects_missing_field() -> None:
  with pytest.raises(KeyError, match="candidate_type"):
    _assert_candidate_types([{}], "image-alt-not-descriptive")


def test_checkout_candidate_type_assertion_rejects_incorrect_type() -> None:
  with pytest.raises(AssertionError):
    _assert_candidate_types(
      [{"candidate_type": "heading-content-mismatch"}],
      "image-alt-not-descriptive",
    )


def test_checkout_candidate_type_assertion_rejects_legacy_type_only() -> None:
  with pytest.raises(KeyError, match="candidate_type"):
    _assert_candidate_types(
      [{"type": "image-alt-not-descriptive"}],
      "image-alt-not-descriptive",
    )


def _all_cases() -> list[dict]:
  return [case for template in load_templates(REPOSITORY)
          for case in template["cases"]]


def _sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def test_checkout_templates_have_exact_disjoint_inventory() -> None:
  templates = load_templates(REPOSITORY)
  memberships = [{case["case_id"] for case in item["cases"]}
                 for item in templates]
  cases = _all_cases()

  assert [len(item) for item in memberships] == EXPECTED_BATCH_COUNTS
  assert sum(len(item) for item in memberships) == len(set().union(*memberships)) == 108
  assert all(not left & right for index, left in enumerate(memberships)
             for right in memberships[index + 1:])
  assert {case["case_id"] for case in cases if case["graph_evidence"]["required"]} == {
    "co-sem-027", "co-sem-089", "co-sem-102", "co-sem-103", "co-sem-104",
  }
  assert {case["case_id"] for case in cases if case["graph_evidence"]["helpful"]} == {
    "co-sem-020", "co-sem-021", "co-sem-023", "co-sem-024", "co-sem-047",
    "co-sem-052", "co-sem-060", "co-sem-087", "co-sem-088", "co-sem-091",
    "co-sem-092", "co-sem-094", "co-sem-100", "co-sem-101", "co-sem-116",
    "co-sem-117",
  }

  with (REPOSITORY / "benchmarks/case-tracker.csv").open(
    encoding="utf-8-sig", newline="") as handle:
    implemented = {
      row["case_id"] for row in csv.DictReader(handle)
      if row["app"] == "checkout" and row["status"] == "implemented"
    }
  assert {case["case_id"] for case in cases} == implemented


def _executable_spec(template: dict) -> tuple[dict, dict[str, dict]]:
  spec = copy.deepcopy(template)
  spec["status"] = "evidence-pilot"
  contracts = {}
  for case in spec["cases"]:
    case_id = case["case_id"]
    relative = f"virtual-checkout-contracts/{case_id}.json"
    digest = hashlib.sha256(case_id.encode("ascii")).hexdigest()
    contracts[relative] = {
      "case_id": case_id,
      "profile": case["seeded_profile"],
      "draft_review": {"status": "review-pending"},
      "transition": {} if case["graph_evidence"]["required"] else None,
    }
    case["contract"] = {"path": relative, "sha256": digest}
  return spec, contracts


def _validate_executable_spec(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
  spec: dict,
  contracts: dict[str, dict],
) -> dict:
  spec_path = tmp_path / "checkout-executable-spec.json"
  spec_path.write_text(json.dumps(spec), encoding="utf-8")
  original_read = scaled_batch_module._read_json
  original_sha256 = scaled_batch_module._sha256_file

  def read_json(path: Path) -> dict:
    relative = path.resolve().relative_to(REPOSITORY).as_posix() if (
      path.resolve().is_relative_to(REPOSITORY)
    ) else None
    if relative in contracts:
      return copy.deepcopy(contracts[relative])
    return original_read(path)

  def sha256_file(path: Path) -> str:
    relative = path.resolve().relative_to(REPOSITORY).as_posix() if (
      path.resolve().is_relative_to(REPOSITORY)
    ) else None
    if relative in contracts:
      case_id = contracts[relative]["case_id"]
      return hashlib.sha256(case_id.encode("ascii")).hexdigest()
    return original_sha256(path)

  monkeypatch.setattr(scaled_batch_module, "_read_json", read_json)
  monkeypatch.setattr(scaled_batch_module, "_sha256_file", sha256_file)
  return validate_spec(spec_path, REPOSITORY)


@pytest.mark.parametrize("template_index", range(4))
def test_production_validation_accepts_each_checkout_partition(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
  template_index: int,
) -> None:
  template = load_templates(REPOSITORY)[template_index]
  spec, contracts = _executable_spec(template)

  validated = _validate_executable_spec(tmp_path, monkeypatch, spec, contracts)

  assert len(validated["cases"]) == EXPECTED_BATCH_COUNTS[template_index]


def test_production_validation_accepts_unpartitioned_checkout_cohort(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  templates = load_templates(REPOSITORY)
  template = copy.deepcopy(templates[0])
  template["batch_id"] = "checkout-108-unpartitioned"
  template["selection"].pop("partition")
  template["cases"] = [case for item in templates for case in item["cases"]]
  template["smoke_cases"] = ["co-sem-006", "co-sem-027"]
  spec, contracts = _executable_spec(template)

  validated = _validate_executable_spec(tmp_path, monkeypatch, spec, contracts)

  assert len(validated["cases"]) == 108


@pytest.mark.parametrize(
  "mutation",
  ["cross-partition", "missing", "extra", "unknown", "duplicate"],
)
def test_production_validation_rejects_invalid_checkout_partition_membership(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
  mutation: str,
) -> None:
  templates = load_templates(REPOSITORY)
  template = copy.deepcopy(templates[0])
  if mutation == "cross-partition":
    template["cases"][-1] = copy.deepcopy(templates[1]["cases"][0])
  elif mutation == "missing":
    template["cases"].pop()
  elif mutation == "extra":
    template["cases"].append(copy.deepcopy(templates[1]["cases"][0]))
  elif mutation == "unknown":
    template["selection"]["partition"] = "unknown-partition"
  elif mutation == "duplicate":
    template["cases"].append(copy.deepcopy(template["cases"][0]))
  spec, contracts = _executable_spec(template)

  with pytest.raises(BatchSpecError):
    _validate_executable_spec(tmp_path, monkeypatch, spec, contracts)


def test_checkout_templates_pin_source_profiles_and_dependencies() -> None:
  templates = load_templates(REPOSITORY)
  file_count, digest = tracked_tree_sha256(
    REPOSITORY, EXPECTED_SOURCE["commit"], APP_ROOT)
  root_tree = subprocess.run(
    ["git", "rev-parse", f"{EXPECTED_SOURCE['commit']}^{{tree}}"],
    cwd=REPOSITORY, check=True, capture_output=True, text=True,
  ).stdout.strip()
  app_tree = subprocess.run(
    ["git", "rev-parse", f"{EXPECTED_SOURCE['commit']}:{APP_ROOT}"],
    cwd=REPOSITORY, check=True, capture_output=True, text=True,
  ).stdout.strip()

  assert root_tree == EXPECTED_SOURCE["tree"]
  assert app_tree == EXPECTED_APP_TREE
  assert file_count == 52
  assert digest == EXPECTED_APP_DIGEST
  assert _sha256(REPOSITORY / APP_ROOT / "package-lock.json") == EXPECTED_LOCK_DIGEST
  for template in templates:
    assert template["source"] == EXPECTED_SOURCE
    assert template["application"]["git_tree"] == EXPECTED_APP_TREE
    assert template["application"]["tracked_content_sha256"] == EXPECTED_APP_DIGEST
    assert template["application"]["lockfile_sha256"] == EXPECTED_LOCK_DIGEST
    assert template["application"]["runtime"] == {
      "vite": "7.3.3",
      "react": "19.2.6",
      "react_dom": "19.2.6",
      "vite_plugin_react": "5.2.0",
    }
    assert template["status"] == "preparation-pending"
    assert all(case["clean_profile"] == "checkout-clean-v1"
               for case in template["cases"])
    with pytest.raises(BatchSpecError, match="must remain evidence-pilot"):
      validate_spec(SPEC_ROOT / TEMPLATE_NAMES[templates.index(template)], REPOSITORY)

  profiles = (
    REPOSITORY / APP_ROOT / "src" / "benchmark" / "profiles.js"
  ).resolve().as_uri()
  clean_seeds = subprocess.run([
    "node", "--input-type=module", "-e",
    "const m=await import(process.argv[1]); console.log(JSON.stringify(m.getActiveSeeds('checkout-clean-v1')));",
    profiles,
  ], check=True, capture_output=True, text=True).stdout.strip()
  assert json.loads(clean_seeds) == []


def test_checkout_preparation_accepts_exact_pinned_source(tmp_path: Path) -> None:
  checkout = (
    REPOSITORY.parent / f".checkout-source-pin-{tmp_path.name}")
  subprocess.run(
    ["git", "worktree", "add", "--detach", str(checkout),
     EXPECTED_SOURCE["commit"]],
    cwd=REPOSITORY, check=True, capture_output=True, text=True,
  )
  try:
    _verify_checkout_source(checkout, load_templates(REPOSITORY)[0])
  finally:
    subprocess.run(
      ["git", "worktree", "remove", "--force", str(checkout)],
      cwd=REPOSITORY, check=True, capture_output=True, text=True,
    )


@pytest.mark.parametrize(
  "failure",
  [
    "head", "root-tree", "app-tree", "dirty-source", "content-digest",
    "lock-digest", "missing-source", "missing-lock",
  ],
)
def test_checkout_preparation_rejects_source_mismatch_before_writes(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
  failure: str,
) -> None:
  template_path = SPEC_ROOT / TEMPLATE_NAMES[0]
  spec_path = tmp_path / "spec.json"
  summary_path = tmp_path / "summary.json"
  contract_root = REPOSITORY / Path(*CONTRACT_ROOT.split("/"))
  before = sorted(path.relative_to(REPOSITORY).as_posix()
                  for path in contract_root.rglob("*") if path.is_file()) \
    if contract_root.is_dir() else []
  original_git = prepare_checkout_batch._git
  original_sha256 = prepare_checkout_batch._sha256
  original_tree_hash = prepare_checkout_batch.tracked_tree_sha256
  original_is_dir = Path.is_dir
  original_is_file = Path.is_file

  def changed_git(repository: Path, *args: str, **kwargs) -> str | bytes:
    if failure == "head" and args == ("rev-parse", "HEAD"):
      return "0" * 40
    if failure == "root-tree" and args == ("rev-parse", "HEAD^{tree}"):
      return "1" * 40
    if failure == "app-tree" and args == ("rev-parse", f"HEAD:{APP_ROOT}"):
      return "2" * 40
    if failure == "dirty-source" and args[:2] == ("status", "--porcelain=v1"):
      return " M benchmarks/local-spas/checkout-flow/src/App.jsx"
    return original_git(repository, *args, **kwargs)

  monkeypatch.setattr(prepare_checkout_batch, "_git", changed_git)
  if failure == "content-digest":
    monkeypatch.setattr(
      prepare_checkout_batch, "tracked_tree_sha256",
      lambda *_: (52, "3" * 64))
  else:
    monkeypatch.setattr(
      prepare_checkout_batch, "tracked_tree_sha256", original_tree_hash)
  if failure == "lock-digest":
    monkeypatch.setattr(
      prepare_checkout_batch, "_sha256",
      lambda path: "4" * 64 if path.name == "package-lock.json"
      else original_sha256(path))
  if failure == "missing-source":
    monkeypatch.setattr(
      Path, "is_dir",
      lambda path: False if path == REPOSITORY / APP_ROOT else original_is_dir(path))
  if failure == "missing-lock":
    monkeypatch.setattr(
      Path, "is_file",
      lambda path: False if path == REPOSITORY / APP_ROOT / "package-lock.json"
      else original_is_file(path))
  monkeypatch.setattr(
    prepare_checkout_batch, "load_benchmark_registry",
    lambda *_: (_ for _ in ()).throw(
      AssertionError("source preflight did not reject before registry loading")))

  with pytest.raises(ValueError, match="Checkout"):
    prepare_checkout_batch.prepare(
      REPOSITORY, template_path, tmp_path / "evidence", spec_path, summary_path)

  after = sorted(path.relative_to(REPOSITORY).as_posix()
                 for path in contract_root.rglob("*") if path.is_file()) \
    if contract_root.is_dir() else []
  assert after == before
  assert not spec_path.exists()
  assert not summary_path.exists()
  assert not (tmp_path / "evidence").exists()


def test_all_checkout_profiles_resolve_one_authoritative_seed_and_targets() -> None:
  targets = []
  for case in _all_cases():
    mutation = _resolve_authoritative_mutation(
      "checkout-flow", case["seeded_profile"], REPOSITORY)
    assert mutation.profile == case["seeded_profile"]
    assert mutation.seeds == (case["case_id"],)
    assert mutation.effects
    assert mutation.targets
    targets.extend(mutation.targets)
    assert all(effect.seed_id == case["case_id"] for effect in mutation.effects)
    assert all(resolution.subject_exists and resolution.targets
               and resolution.metadata_error is None
               for resolution in mutation.subject_resolutions)
  assert not any(target.startswith("subject:") for target in targets)
  assert {
    "document>html[0]",
    "document>html[0]>head[0]>title[0]>#text[0]",
    "checkout-benchmark-app",
    "route-products",
    "route-cart",
    "route-payment",
    "products-list-region",
  } <= set(targets)


@pytest.mark.parametrize(
  ("case_id", "clean", "seeded"),
  [
    (
      "co-sem-011",
      '<html lang="en"><head><title>Products</title></head><body></body></html>',
      '<html lang="da"><head><title>Products</title></head><body></body></html>',
    ),
    (
      "co-sem-058",
      '<html><head><title>Products</title></head><body></body></html>',
      '<html><head><title>Payment</title></head><body></body></html>',
    ),
    (
      "co-sem-041",
      '<main data-testid="route-products"><h1>Products</h1></main>',
      '<main data-testid="route-products"><h1>Payment details</h1></main>',
    ),
    (
      "co-sem-052",
      '<div data-testid="checkout-benchmark-app"><nav aria-label="Routes"></nav></div>',
      '<div data-testid="checkout-benchmark-app"><nav aria-label="Order totals"></nav></div>',
    ),
    (
      "co-sem-044",
      '<section data-testid="products-list-region"><h2 id="product-list-heading">Featured products</h2></section>',
      '<section data-testid="products-list-region"><h2 id="product-list-heading">Order summary</h2></section>',
    ),
  ],
)
def test_checkout_source_targets_trace_observed_dom_differences(
  case_id: str,
  clean: str,
  seeded: str,
) -> None:
  mutation = _resolve_authoritative_mutation(
    "checkout-flow", f"checkout-{case_id}", REPOSITORY)
  differences, scopes, errors = compare_dom(clean, seeded)

  assert not errors
  assert differences
  assert all(set(scopes[item.path]) & set(mutation.targets)
             for item in differences)


def test_checkout_has_one_case_addressable_node_and_valid_implementation_mappings() -> None:
  cases = _all_cases()
  focused = [case["focused_test_node"] for case in cases]
  assert len(focused) == len(set(focused)) == 108
  assert all(
    node.endswith(f"[{case['case_id'].replace('-', '_')}]")
    for node, case in zip(focused, cases, strict=True)
  )

  parsed_modules: dict[str, set[str]] = {}
  for case in cases:
    assert case["implementation_test_nodes"]
    for node in case["implementation_test_nodes"]:
      module_name, function_name = node.split("::", 1)
      if module_name not in parsed_modules:
        parsed = ast.parse((REPOSITORY / module_name).read_text(encoding="utf-8"))
        parsed_modules[module_name] = {
          item.name for item in ast.walk(parsed)
          if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
      assert function_name in parsed_modules[module_name]


def test_manual_contract_cases_cannot_be_auto_drafted() -> None:
  cases = {case["case_id"]: case for case in _all_cases()}
  assert len(MANUAL_CONTRACT_CASES) == 17
  assert all(cases[case_id]["drafting_feasibility"] == "MANUAL_CONTRACT_REQUIRED"
             for case_id in MANUAL_CONTRACT_CASES)
  assert sum(case["drafting_feasibility"] == "NEEDS_ADDITIONAL_EVIDENCE"
             for case in cases.values()) == 91
  assert not any(case["drafting_feasibility"] == "AUTO_DRAFT_FEASIBLE"
                 for case in cases.values())


def test_co_sem_129_declares_one_primary_candidate_and_manual_contract() -> None:
  case = next(case for case in _all_cases() if case["case_id"] == "co-sem-129")
  registry = artifact_isolation.load_benchmark_registry(
    REPOSITORY / "benchmarks" / "registry" / "benchmark-case-registry.json")
  variant = next(
    item for item in registry["variants"] if item["variant_id"] == "co-sem-129")

  assert case["expected_candidate_cardinality"] == 1
  assert case["drafting_feasibility"] == "MANUAL_CONTRACT_REQUIRED"
  assert variant["expected_candidate"] == {
    "candidate_type": "aria-state-mismatch",
    "selection_reason": "element_with_observable_aria_state_attribute",
    "type": "aria-state-mismatch",
    "selector_hint": "button#products-language-es",
    "text": "Spanish",
    "declared_state": {"aria_pressed": "true"},
    "peer_state": {
      "selector_hint": "button#products-language-en",
      "declared_state": {"aria_pressed": "false"},
    },
  }


def _write_state(run: Path, *, alt: str, ax_name: str) -> None:
  state = run / "states" / "state_0000"
  state.mkdir(parents=True)
  (run / "run_metadata.json").write_text(json.dumps({
    "app_name": "checkout-flow",
    "states": [{"state_id": "state_0000"}],
  }), encoding="utf-8")
  (state / "metadata.json").write_text(json.dumps({
    "route": "/products",
    "benchmark_state_id": "CO-S001",
    "focused_state_name": "products",
    "aria_snapshot": {"status": "ok"},
  }), encoding="utf-8")
  (state / "dom.html").write_text(
    f'<img data-testid="target" alt="{alt}">', encoding="utf-8")
  (state / "aria_snapshot.json").write_text(json.dumps({
    "raw": f'- img "{ax_name}"',
  }), encoding="utf-8")


def _write_category_content_state(
  run: Path,
  *,
  description: str,
  items: tuple[str, ...],
  heading: str = "Featured products",
) -> None:
  state = run / "states" / "state_0000"
  state.mkdir(parents=True, exist_ok=True)
  (run / "run_metadata.json").write_text(json.dumps({
    "app_name": "checkout-flow",
    "states": [{"state_id": "state_0000"}],
  }), encoding="utf-8")
  (state / "metadata.json").write_text(json.dumps({
    "route": "/products",
    "benchmark_state_id": "CO-S001",
    "focused_state_name": "products",
    "aria_snapshot": {"status": "ok"},
  }), encoding="utf-8")
  item_markup = "".join(f"<li>{item}</li>" for item in items)
  (state / "dom.html").write_text(
    '<main data-testid="route-products">'
    f"<h1>{heading}</h1>"
    '<button role="tab" aria-controls="desk-accessories-panel" '
    'data-testid="product-category-tab-desk-accessories">'
    "Desk accessories</button>"
    '<div role="tabpanel" id="desk-accessories-panel" '
    'data-testid="product-category-panel-desk-accessories">'
    f"<p>{description}</p><ul>{item_markup}</ul></div></main>",
    encoding="utf-8",
  )
  (state / "aria_snapshot.json").write_text(json.dumps({
    "raw": '- tab "Desk accessories" [selected]',
  }), encoding="utf-8")


def test_co_sem_113_panel_content_mapping_is_exact_and_isolated(
  tmp_path: Path,
) -> None:
  clean, seeded = tmp_path / "clean", tmp_path / "seeded"
  _write_category_content_state(
    clean,
    description="Lighting and cable tools for a tidy workspace.",
    items=("Desk lamp", "Cable organizer"),
  )
  _write_category_content_state(
    seeded,
    description="Everyday supplies for notes and planning.",
    items=("Notebook set",),
  )

  mutation = _resolve_authoritative_mutation(
    "checkout-flow", "checkout-co-sem-113", REPOSITORY)
  contract = draft_observed_contract(
    "checkout-flow", "co-sem-113", clean, seeded)

  assert mutation.targets == ("product-category-panel-desk-accessories",)
  assert contract["mutation_targets"] == (
    "product-category-panel-desk-accessories",)
  assert contract["draft_review"]["preparation_validation"] == {"status": "PASS"}
  assert contract["states"][0]["dom_differences"] == (
    {
      "path": "testid:product-category-panel-desk-accessories>p[0]>#text[0]",
      "kind": "text",
      "field": "value",
      "clean": "Lighting and cable tools for a tidy workspace.",
      "seeded": "Everyday supplies for notes and planning.",
    },
    {
      "path": "testid:product-category-panel-desk-accessories>ul[0]>li[0]>#text[0]",
      "kind": "text",
      "field": "value",
      "clean": "Desk lamp",
      "seeded": "Notebook set",
    },
    {
      "path": "testid:product-category-panel-desk-accessories>ul[0]>li[1]",
      "kind": "element",
      "field": "presence",
      "clean": {
        "type": "element",
        "tag": "li",
        "attributes": {},
        "children": [{"type": "text", "value": "Cable organizer"}],
      },
      "seeded": None,
    },
  )

  _write_category_content_state(
    seeded,
    description="Everyday supplies for notes and planning.",
    items=("Notebook set",),
    heading="Featured inventory",
  )
  report = validate_case(clean, seeded, contract_from_dict(contract))

  assert report["overall_status"] == "FAIL"
  assert any(
    item["difference"]["path"] == "testid:route-products>h1[0]>#text[0]"
    for item in report["unexpected_differences"]
  )


def test_checkout_observed_drafting_uses_fresh_paired_evidence(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  clean, seeded = tmp_path / "clean", tmp_path / "seeded"
  _write_state(clean, alt="Desk lamp", ax_name="Desk lamp")
  _write_state(seeded, alt="A dog", ax_name="A dog")
  mutation = AuthoritativeMutation(
    profile="checkout-co-sem-006",
    seeds=("co-sem-006",),
    effects=(ApprovedEffect(
      "co-sem-006", "checkout.products.deskLamp.image", "alt", "A dog"),),
    targets=("target",),
    subject_resolutions=(SubjectResolution(
      "co-sem-006", "checkout.products.deskLamp.image", True, ("target",)),),
  )
  monkeypatch.setattr(
    artifact_contracts, "_resolve_authoritative_mutation", lambda *_: mutation)
  monkeypatch.setattr(
    artifact_isolation, "_resolve_authoritative_mutation", lambda *_: mutation)

  contract = draft_observed_contract(
    "checkout-flow", "co-sem-006", clean, seeded)

  assert contract["draft_review"]["preparation_validation"] == {"status": "PASS"}
  assert contract["draft_review"]["seeded_artifact_consulted"] is True
  assert contract["draft_review"]["clean_first_provenance_claimed"] is False
  assert contract["draft_review"]["formal_approval_created"] is False
  assert contract["states"][0]["dom_differences"] == ({
    "path": "testid:target",
    "kind": "attribute",
    "field": "alt",
    "clean": "Desk lamp",
    "seeded": "A dog",
  },)


def _write_target_state_run(
  run: Path,
  *,
  states: list[tuple[str, str, str | None, str]],
  run_id: str,
) -> None:
  inventory = []
  for state_id, route, canonical, alt in states:
    state = run / "states" / state_id
    state.mkdir(parents=True, exist_ok=True)
    inventory.append({
      "state_id": state_id,
      "route": route,
      "benchmark_state_id": canonical,
      "focused_state_name": canonical.lower() if canonical else "uncanonicalized",
    })
    (state / "metadata.json").write_text(json.dumps({
      "state_id": state_id,
      "route": route,
      "benchmark_state_id": canonical,
      "focused_state_name": canonical.lower() if canonical else "uncanonicalized",
      "aria_snapshot": {"status": "ok"},
    }), encoding="utf-8")
    (state / "dom.html").write_text(
      f'<main><h1>{canonical}</h1><img data-testid="target" alt="{alt}"></main>',
      encoding="utf-8",
    )
    (state / "aria_snapshot.json").write_text(json.dumps({
      "raw": f'- heading "{canonical}" [level=1]\n- img "{alt}"',
    }), encoding="utf-8")
  (run / "run_metadata.json").write_text(json.dumps({
    "app_name": "checkout-flow",
    "run_id": run_id,
    "states": inventory,
  }), encoding="utf-8")


def _target_summaries(
  root: Path,
  *,
  seeded_state: str,
  candidate_state: str | None = None,
) -> dict[str, dict]:
  summary_path = root / "seeded-summary.json"
  summary_path.write_text(json.dumps({
    "results": [{
      "seed_id": "co-sem-006",
      "matched_candidates": [{
        "candidate_id": "cand_target",
        "candidate_type": "image-alt-not-descriptive",
        "state_id": candidate_state or seeded_state,
      }],
      "matched_states": [{"state_id": seeded_state}],
    }],
  }), encoding="utf-8")
  return {
    "clean": {
      "path": str(root / "clean-summary.json"),
      "counts": {"expected_seeds": 1, "recovered_seeds": 0,
                 "matched_candidates": 0},
    },
    "seeded": {
      "path": str(summary_path),
      "counts": {"expected_seeds": 1, "recovered_seeds": 1,
                 "matched_candidates": 1},
    },
  }


def _target_declarations() -> tuple[dict, dict]:
  planned = {
    "case_id": "co-sem-006",
    "target": {"routes": ["/cart"], "states": ["CO-S002"]},
    "expected_candidate_cardinality": 1,
  }
  variant = {
    "variant_id": "co-sem-006",
    "candidate_type": "image-alt-not-descriptive",
    "expected_state": {
      "routes": ["/cart"], "benchmark_state_ids": ["CO-S002"],
    },
  }
  return planned, variant


def test_target_state_resolution_keeps_valid_initial_state(tmp_path: Path) -> None:
  evidence = tmp_path / "evidence"
  for label in ("clean", "seeded"):
    _write_target_state_run(
      evidence / label,
      states=[("state_0000", "/cart", "CO-S002", "Desk lamp")],
      run_id=label,
    )
  planned, variant = _target_declarations()
  summaries = _target_summaries(tmp_path, seeded_state="state_0000")
  assert resolve_observed_target_states(
    "co-sem-006", planned, variant, evidence, summaries,
  ) == ("state_0000", "state_0000")


def test_post_interaction_draft_uses_candidate_bearing_state_and_rejects_false_default(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  evidence = tmp_path / "evidence"
  _write_target_state_run(
    evidence / "clean",
    states=[
      ("state_0000", "/products", "CO-S001", "Same initial"),
      ("state_0001", "/cart", "CO-S002", "Desk lamp"),
    ],
    run_id="clean",
  )
  _write_target_state_run(
    evidence / "seeded",
    states=[
      ("state_0000", "/products", "CO-S001", "Same initial"),
      ("state_0002", "/cart", "CO-S002", "A dog"),
    ],
    run_id="seeded",
  )
  planned, variant = _target_declarations()
  summaries = _target_summaries(tmp_path, seeded_state="state_0002")
  clean_state, seeded_state = resolve_observed_target_states(
    "co-sem-006", planned, variant, evidence, summaries)
  mutation = AuthoritativeMutation(
    profile="checkout-co-sem-006",
    seeds=("co-sem-006",),
    effects=(ApprovedEffect(
      "co-sem-006", "checkout.products.deskLamp.image", "alt", "A dog"),),
    targets=("target",),
    subject_resolutions=(SubjectResolution(
      "co-sem-006", "checkout.products.deskLamp.image", True, ("target",)),),
  )
  monkeypatch.setattr(
    artifact_contracts, "_resolve_authoritative_mutation", lambda *_: mutation)
  monkeypatch.setattr(
    artifact_isolation, "_resolve_authoritative_mutation", lambda *_: mutation)

  contract = draft_observed_contract(
    "checkout-flow", "co-sem-006", evidence / "clean", evidence / "seeded",
    clean_source_state=clean_state, seeded_source_state=seeded_state,
  )
  assert contract["states"][0]["clean_state"] == "state_0001"
  assert contract["states"][0]["seeded_state"] == "state_0002"
  assert contract["draft_review"]["preparation_validation"] == {"status": "PASS"}

  with pytest.raises(ValueError, match="explicit clean source state"):
    draft_observed_contract(
      "checkout-flow", "co-sem-006", evidence / "clean", evidence / "seeded")

  seeded_dom = evidence / "seeded/states/state_0002/dom.html"
  seeded_dom.write_text(
    '<main><h1>Unrelated heading</h1><img data-testid="target" alt="A dog"></main>',
    encoding="utf-8",
  )
  report = validate_case(
    evidence / "clean", evidence / "seeded", contract_from_dict(contract))
  assert report["overall_status"] == "FAIL"
  assert report["unexpected_differences"]


@pytest.mark.parametrize("missing_label", ["clean", "seeded"])
def test_target_state_resolution_rejects_missing_side(
  tmp_path: Path,
  missing_label: str,
) -> None:
  evidence = tmp_path / "evidence"
  for label in ("clean", "seeded"):
    states = [("state_0000", "/products", "CO-S001", "Initial")]
    if label != missing_label:
      states.append(("state_0001", "/cart", "CO-S002", "Target"))
    _write_target_state_run(evidence / label, states=states, run_id=label)
  planned, variant = _target_declarations()
  summaries = _target_summaries(tmp_path, seeded_state="state_0001")
  with pytest.raises(ValueError, match=f"{missing_label} target state resolution"):
    resolve_observed_target_states(
      "co-sem-006", planned, variant, evidence, summaries)


def test_target_state_resolution_rejects_conflict_ambiguity_and_wrong_candidate(
  tmp_path: Path,
) -> None:
  evidence = tmp_path / "evidence"
  for label in ("clean", "seeded"):
    _write_target_state_run(
      evidence / label,
      states=[("state_0001", "/cart", "CO-S002", "Target")],
      run_id=label,
    )
  planned, variant = _target_declarations()
  conflicting = copy.deepcopy(variant)
  conflicting["expected_state"]["benchmark_state_ids"] = ["CO-S999"]
  with pytest.raises(ValueError, match="target declaration conflict"):
    resolve_observed_target_states(
      "co-sem-006", planned, conflicting, evidence,
      _target_summaries(tmp_path, seeded_state="state_0001"))

  with pytest.raises(ValueError, match="wrong target state"):
    resolve_observed_target_states(
      "co-sem-006", planned, variant, evidence,
      _target_summaries(
        tmp_path, seeded_state="state_0001", candidate_state="state_0000"))

  clean_metadata = json.loads((evidence / "clean/run_metadata.json").read_text(
    encoding="utf-8"))
  clean_metadata["states"].append({
    "state_id": "state_0002", "route": "/cart",
    "benchmark_state_id": "CO-S002", "focused_state_name": "duplicate",
  })
  (evidence / "clean/run_metadata.json").write_text(
    json.dumps(clean_metadata), encoding="utf-8")
  with pytest.raises(ValueError, match="found 2"):
    resolve_observed_target_states(
      "co-sem-006", planned, variant, evidence,
      _target_summaries(tmp_path, seeded_state="state_0001"))


def _mutate_target_state_metadata(
  evidence: Path,
  label: str,
  mutation: str,
) -> None:
  path = evidence / label / "states/state_0001/metadata.json"
  if mutation == "missing_file":
    path.unlink()
    return
  metadata = json.loads(path.read_text(encoding="utf-8"))
  if mutation == "route_conflict":
    metadata["route"] = "/products"
  elif mutation == "canonical_conflict":
    metadata["benchmark_state_id"] = "CO-S001"
  elif mutation == "state_id_conflict":
    metadata["state_id"] = "state_9999"
  elif mutation == "missing_route":
    del metadata["route"]
  elif mutation == "missing_canonical":
    del metadata["benchmark_state_id"]
  elif mutation == "malformed_state_id":
    metadata["state_id"] = 1
  elif mutation == "malformed_route":
    metadata["route"] = ["/cart"]
  elif mutation == "malformed_canonical":
    metadata["benchmark_state_id"] = ["CO-S002"]
  elif mutation == "canonical_sources_conflict":
    metadata["focused_acquisition"] = {"benchmark_state_id": "CO-S001"}
  else:
    raise AssertionError(f"unknown metadata mutation: {mutation}")
  path.write_text(json.dumps(metadata), encoding="utf-8")


@pytest.mark.parametrize("label", ["clean", "seeded"])
@pytest.mark.parametrize(
  "mutation",
  (
    "route_conflict",
    "canonical_conflict",
    "state_id_conflict",
    "missing_file",
    "missing_route",
    "missing_canonical",
    "malformed_state_id",
    "malformed_route",
    "malformed_canonical",
    "canonical_sources_conflict",
  ),
)
def test_target_state_resolution_rejects_state_metadata_identity_problems(
  tmp_path: Path,
  label: str,
  mutation: str,
) -> None:
  evidence = tmp_path / "evidence"
  for side in ("clean", "seeded"):
    _write_target_state_run(
      evidence / side,
      states=[("state_0001", "/cart", "CO-S002", "Target")],
      run_id=side,
    )
  _mutate_target_state_metadata(evidence, label, mutation)
  planned, variant = _target_declarations()
  with pytest.raises(ValueError, match=label):
    resolve_observed_target_states(
      "co-sem-006", planned, variant, evidence,
      _target_summaries(tmp_path, seeded_state="state_0001"))


def test_target_state_resolution_accepts_focused_acquisition_canonical_identity(
  tmp_path: Path,
) -> None:
  evidence = tmp_path / "evidence"
  for label in ("clean", "seeded"):
    _write_target_state_run(
      evidence / label,
      states=[("state_0001", "/cart", "CO-S002", "Target")],
      run_id=label,
    )
    path = evidence / label / "states/state_0001/metadata.json"
    metadata = json.loads(path.read_text(encoding="utf-8"))
    del metadata["benchmark_state_id"]
    metadata["focused_acquisition"] = {"benchmark_state_id": "CO-S002"}
    path.write_text(json.dumps(metadata), encoding="utf-8")
  planned, variant = _target_declarations()
  assert resolve_observed_target_states(
    "co-sem-006", planned, variant, evidence,
    _target_summaries(tmp_path, seeded_state="state_0001"),
  ) == ("state_0001", "state_0001")


def test_target_state_resolution_preserves_explicit_null_canonical_identity(
  tmp_path: Path,
) -> None:
  evidence = tmp_path / "evidence"
  for label in ("clean", "seeded"):
    _write_target_state_run(
      evidence / label,
      states=[("state_0001", "/cart", None, "Target")],
      run_id=label,
    )
  planned = {
    "target": {"routes": ["/cart"], "states": [None]},
    "expected_candidate_cardinality": 1,
  }
  variant = {
    "candidate_type": "image-alt-not-descriptive",
    "expected_state": {
      "routes": ["/cart"], "benchmark_state_ids": [None],
    },
  }
  assert resolve_observed_target_states(
    "co-sem-006", planned, variant, evidence,
    _target_summaries(tmp_path, seeded_state="state_0001"),
  ) == ("state_0001", "state_0001")


def test_checkout_preparation_quarantines_manual_contracts(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  repository = tmp_path / "repository"
  repository.mkdir()
  template = {
    "schema_version": "batch-spec-v1",
    "batch_id": "checkout-manual-synthetic",
    "status": "preparation-pending",
    "source": EXPECTED_SOURCE,
    "application": {"name": "checkout-flow"},
    "selection": {"application": "checkout"},
    "cases": [{
      "case_id": "co-sem-027",
      "candidate_type": "link-text-mismatch",
      "clean_profile": "checkout-clean-v1",
      "seeded_profile": "checkout-co-sem-027",
      "focused_test_node": "tests/synthetic.py::test_co_sem_027",
      "interaction_path": "synthetic",
      "target": {"routes": ["/products"], "states": ["CO-S001"]},
      "expected_candidate_cardinality": 1,
      "scorer_run_ids": {
        "clean": "checkout-co-sem-027-clean",
        "seeded": "checkout-co-sem-027-seeded",
      },
    }],
  }
  template_path = tmp_path / "template.json"
  template_path.write_text(json.dumps(template), encoding="utf-8")
  mutation = AuthoritativeMutation(
    profile="checkout-co-sem-027",
    seeds=("co-sem-027",),
    effects=(ApprovedEffect(
      "co-sem-027", "checkout.navigation.returns", "visible_text", "Help"),),
    targets=("support-returns",),
    subject_resolutions=(SubjectResolution(
      "co-sem-027", "checkout.navigation.returns", True,
      ("support-returns",)),),
  )
  variant = {
    "variant_id": "co-sem-027",
    "app": "checkout-flow",
    "profile": "checkout-co-sem-027",
    "candidate_type": "link-text-mismatch",
    "graph_context_needed": "required_destination_state_evidence",
    "expected_state": {
      "routes": ["/products"], "benchmark_state_ids": ["CO-S001"],
    },
  }
  monkeypatch.setattr(prepare_checkout_batch, "load_templates", lambda *_: [template])
  monkeypatch.setattr(prepare_checkout_batch, "_verify_checkout_source", lambda *_: None)
  monkeypatch.setattr(
    prepare_checkout_batch, "load_benchmark_registry",
    lambda *_: {"variants": [variant]})
  monkeypatch.setattr(
    prepare_checkout_batch, "find_case_evidence_root",
    lambda *_: (_ for _ in ()).throw(ValueError("no fresh paired evidence")))
  monkeypatch.setattr(prepare_checkout_batch, "_score_summaries", lambda *_: {})
  monkeypatch.setattr(
    prepare_checkout_batch, "_resolve_authoritative_mutation", lambda *_: mutation)

  spec_path, summary_path = tmp_path / "spec.json", tmp_path / "summary.json"
  prepare_checkout_batch.prepare(
    repository, template_path, tmp_path / "evidence", spec_path, summary_path)
  spec = json.loads(spec_path.read_text(encoding="utf-8"))
  contract = json.loads((
    repository
    / "extension/artifact_validation/contracts/checkout-scaled-batch-review-pending/co-sem-027.json"
  ).read_text(encoding="utf-8"))

  assert spec["cases"][0]["quarantine"]["disposition"] == "INSUFFICIENT_EVIDENCE"
  assert spec["cases"][0]["graph_evidence"]["required"] is True
  assert contract["draft_review"]["preparation_validation"] == {"status": "NOT_RUN"}
  assert contract["draft_review"]["seeded_artifact_consulted"] is False
  assert contract["draft_review"]["formal_approval_created"] is False


@pytest.mark.parametrize(
  ("declared", "observed", "status", "overrides"),
  [
    ({"negative": {"recovered": 0, "matched": 0}}, {"negative": (0, 0)},
     "PASS", {}),
    ({"negative": {"recovered": 0, "matched": 0}}, {"negative": (1, 1)},
     "FAIL", {}),
    ({}, {"undeclared": (0, 0)}, "NOT_CONFIGURED", {}),
    ({"missing": {"recovered": 0, "matched": 0}}, {}, "NOT_RUN", {}),
    ({"positive": {"recovered": 1, "matched": 1}}, {"positive": (1, 1)},
     "PASS", {"positive": {"recovered": 1, "matched": 1}}),
    ({}, {}, "NOT_CONFIGURED", {}),
  ],
)
def test_checkout_controls_use_only_independent_declarations(
  declared: dict[str, dict[str, int]],
  observed: dict[str, tuple[int, int]],
  status: str,
  overrides: dict[str, dict[str, int]],
) -> None:
  summaries = {
    label: {"counts": {"recovered_seeds": recovered,
                       "matched_candidates": matched}}
    for label, (recovered, matched) in observed.items()
  }
  labels, actual_overrides, validation = validate_control_expectations(
    declared, summaries)
  assert labels == sorted(declared)
  assert actual_overrides == overrides
  assert validation["status"] == status
  if status in {"FAIL", "NOT_RUN", "NOT_CONFIGURED"} and (declared or observed):
    assert validation["errors"]


def test_destination_state_requirement_cannot_become_not_applicable() -> None:
  assert graph_evidence_required({
    "graph_context_needed": "required_destination_state_evidence",
  }) is True
  requirement = {
    "required": True,
    "requirement": "required_destination_state_evidence",
    "validation": "artifact-contract",
  }
  passing = {
    "transition": {
      "clean": {"status": "PASS"},
      "seeded": {"status": "PASS"},
    },
    "destination_isolation": {"status": "PASS"},
  }
  assert _verify_graph_evidence(Path("."), requirement, passing)["status"] == "PASS"
  for path in (
    ("transition", "clean"),
    ("transition", "seeded"),
    ("destination_isolation",),
  ):
    failing = json.loads(json.dumps(passing))
    target = failing
    for key in path[:-1]:
      target = target[key]
    target[path[-1]]["status"] = "NOT_APPLICABLE"
    assert _verify_graph_evidence(Path("."), requirement, failing)["status"] == "FAIL"


def test_checkout_cases_remain_outside_active_policy() -> None:
  plan = json.loads((
    REPOSITORY / "extension/artifact_validation/current-policy-validation-plan.json"
  ).read_text(encoding="utf-8"))
  active = {case["case_id"] for case in build_combined_manifest(plan)["cases"]}
  assert active.isdisjoint({case["case_id"] for case in _all_cases()})



def test_all_checkout_preparation_specs_bind_authored_scorer_run_ids() -> None:
  source = (REPOSITORY / "tests/test_checkout_accessgraph_integration.py").read_text(
    encoding="utf-8")
  assert 'score_run_id=f"checkout-{case_id}-clean"' in source
  assert 'score_run_id=f"checkout-{case_id}-seeded"' in source
  case_ids = []
  for name in TEMPLATE_NAMES:
    spec = json.loads((SPEC_ROOT / name).read_text(encoding="utf-8"))
    for case in spec["cases"]:
      case_id = case["case_id"]
      case_ids.append(case_id)
      assert case["scorer_run_ids"] == {
        "clean": f"checkout-{case_id}-clean",
        "seeded": f"checkout-{case_id}-seeded",
      }
  assert len(case_ids) == len(set(case_ids)) == 108


def test_original_runner_checkout_scorer_outputs_use_declared_ids(
  tmp_path: Path,
) -> None:
  package = Path(
    r"D:\Thesis\checkpoint-reviews\accessgraph-checkout-batch1-33-f81989d-v3"
  )
  manifest_path = package / "provenance/runner-original-package-files.sha256"
  if not manifest_path.is_file():
    pytest.skip("verified Checkout Batch 1 external package is not available")
  manifest = {
    relative: digest
    for digest, relative in (
      line.split("  ", 1)
      for line in manifest_path.read_text(encoding="utf-8").splitlines()
    )
  }
  template = json.loads((
    package / "prepared-final/batch-spec.json"
  ).read_text(encoding="utf-8"))
  smoke = set(template["smoke_cases"])
  for case in template["cases"]:
    case_id = case["case_id"]
    phase = "smoke" if case_id in smoke else "remaining"
    evidence = tmp_path / case_id
    bindings = {}
    for label in ("clean", "seeded"):
      run_id = f"checkout-{case_id}-{label}"
      relative_summary = (
        f"cases/{case_id}/evidence/{label}/evaluation/seeded_recovery/"
        f"{run_id}/seeded_recovery_summary.json"
      )
      relative_metadata = f"cases/{case_id}/evidence/{label}/run_metadata.json"
      for relative in (relative_summary, relative_metadata):
        source = package / "runner-package" / relative
        assert _sha256(source) == manifest[relative]
        target = evidence / Path(*relative.split("/")[3:])
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
      bindings[label] = {
        "run_id": run_id,
        "application": "checkout-flow",
        "case_id": case_id,
        "configuration": case["seeded_profile"],
        "profile": case[f"{label}_profile"],
        "phase": phase,
      }
    summaries = scaled_batch_module._score_summaries(evidence, bindings)
    assert set(summaries) == {"clean", "seeded"}
    assert {
      value["provenance"]["score_run_id"] for value in summaries.values()
    } == {f"checkout-{case_id}-clean", f"checkout-{case_id}-seeded"}


BATCH2_REUSABLE_CASES = (
  "co-sem-013", "co-sem-018", "co-sem-054", "co-sem-061", "co-sem-062",
  "co-sem-063", "co-sem-069", "co-sem-071", "co-sem-073", "co-sem-107",
  "co-sem-108", "co-sem-109", "co-sem-118", "co-sem-119",
)
BATCH2_PACKAGE = Path(
  r"D:\Thesis\checkpoint-reviews\accessgraph-checkout-batch2-27-1e715fdf-v1"
)


@pytest.mark.parametrize("case_id", BATCH2_REUSABLE_CASES)
def test_batch2_reusable_case_drafts_actual_target_state(case_id: str) -> None:
  if not BATCH2_PACKAGE.is_dir():
    pytest.skip("verified Checkout Batch 2 package is not available")
  planned = next(
    case for case in _all_cases() if case["case_id"] == case_id)
  registry = artifact_isolation.load_benchmark_registry(
    REPOSITORY / "benchmarks/registry/benchmark-case-registry.json")
  variant = next(
    item for item in registry["variants"] if item["variant_id"] == case_id)
  evidence = BATCH2_PACKAGE / "fresh-evidence" / case_id
  scorer_runs = prepare_checkout_batch._declared_scorer_runs(
    case_id, variant["profile"], planned["scorer_run_ids"], "remaining")
  summaries = scaled_batch_module._score_summaries(
    evidence, scorer_runs, verify_phase=False)
  clean_state, seeded_state = resolve_observed_target_states(
    case_id, planned, variant, evidence, summaries)
  contract = draft_observed_contract(
    "checkout-flow", case_id, evidence / "clean", evidence / "seeded",
    clean_source_state=clean_state, seeded_source_state=seeded_state,
  )
  report = validate_case(
    evidence / "clean", evidence / "seeded", contract_from_dict(contract))

  expected_status = (
    "INSUFFICIENT_EVIDENCE"
    if case_id in {"co-sem-107", "co-sem-108", "co-sem-109"}
    else "PASS"
  )
  assert report["overall_status"] == expected_status
  assert contract["draft_review"]["preparation_validation"]["status"] == expected_status
  if expected_status == "INSUFFICIENT_EVIDENCE":
    assert "is not traceable to targets" in json.dumps(report["missing_evidence"])
  assert contract["states"][0]["clean_state"] == clean_state
  assert contract["states"][0]["seeded_state"] == seeded_state
  assert clean_state != "state_0000" or seeded_state != "state_0000"


def _package_candidate(case_id: str, candidate_id: str, label: str = "seeded") -> dict:
  path = (
    BATCH2_PACKAGE / "fresh-evidence" / case_id
    / label / "candidates/candidates.jsonl"
  )
  for line in path.read_text(encoding="utf-8").splitlines():
    value = json.loads(line)
    if value.get("candidate_id") == candidate_id:
      return value
  raise AssertionError(f"candidate {candidate_id} not found for {case_id}")


def _candidate_peer_items(candidate: dict) -> list[dict]:
  context = candidate["evidence"]["supporting"]["aria_state_context_v1"]
  direct = context.get("peer_state_context")
  if isinstance(direct, list) and direct:
    return direct
  current = context.get("current_item_context")
  if isinstance(current, dict) and isinstance(current.get("peer_items"), list):
    return current["peer_items"]
  return []


def _replace_candidate_peer_items(candidate: dict, items: list[dict]) -> None:
  context = candidate["evidence"]["supporting"]["aria_state_context_v1"]
  if context.get("peer_state_context"):
    context["peer_state_context"] = items
  current = context.get("current_item_context")
  if isinstance(current, dict) and current.get("peer_items"):
    current["peer_items"] = items


def test_co_sem_014_requires_nested_spanish_page_context() -> None:
  registry = artifact_isolation.load_benchmark_registry(
    REPOSITORY / "benchmarks/registry/benchmark-case-registry.json")
  variant = next(
    item for item in registry["variants"] if item["variant_id"] == "co-sem-014")
  required = variant["expected_evidence"]["candidate_evidence"]
  assert required["supporting"]["lang_mismatch_context_v1"] == {
    "declared_page_language": {
      "route": "/cart", "html_lang": "en", "document_lang": "en",
    },
    "page_text_evidence": {"strongest_marker_language_hint": "es"},
  }
  if not BATCH2_PACKAGE.is_dir():
    pytest.skip("verified Checkout Batch 2 package is not available")
  seeded = _package_candidate("co-sem-014", "cand_ddc499a30348")
  clean = _package_candidate("co-sem-014", "cand_15835fdd816d", "clean")
  assert seeded_scorer._candidate_matches_expected_evidence(
    seeded, variant["expected_evidence"])
  assert not seeded_scorer._candidate_matches_expected_evidence(
    clean, variant["expected_evidence"])


@pytest.mark.parametrize(
  ("case_id", "candidate_id"),
  (
    ("co-sem-067", "cand_f97b323cd00c"),
    ("co-sem-090", "cand_5eb12f09d6b3"),
    ("co-sem-127", "cand_70561b44e725"),
    ("co-sem-130", "cand_575cff792d92"),
  ),
)
def test_manual_coordinated_cases_declare_one_primary_and_required_peer(
  case_id: str,
  candidate_id: str,
) -> None:
  planned = next(case for case in _all_cases() if case["case_id"] == case_id)
  registry = artifact_isolation.load_benchmark_registry(
    REPOSITORY / "benchmarks/registry/benchmark-case-registry.json")
  variant = next(
    item for item in registry["variants"] if item["variant_id"] == case_id)
  assert planned["expected_candidate_cardinality"] == 1
  assert planned["drafting_feasibility"] == "MANUAL_CONTRACT_REQUIRED"
  assert variant["expected_candidate"]["peer_state"]
  assert variant["expected_evidence"]["peer_state"]
  if not BATCH2_PACKAGE.is_dir():
    pytest.skip("verified Checkout Batch 2 package is not available")

  candidate = _package_candidate(case_id, candidate_id)
  expected = variant["expected_evidence"]
  primary = seeded_scorer._candidate_primary_element(candidate, expected)
  assert seeded_scorer._element_matches_expected(
    primary, expected, record=candidate)

  without_peer = copy.deepcopy(candidate)
  _replace_candidate_peer_items(without_peer, [])
  assert not seeded_scorer._element_matches_expected(
    primary, expected, record=without_peer)

  wrong_identity = copy.deepcopy(candidate)
  for item in _candidate_peer_items(wrong_identity):
    item.update({
      "element_id": "e_unrelated_peer",
      "selector": "[data-testid=unrelated-peer]",
      "raw_html": '<span data-testid="unrelated-peer">Unrelated</span>',
      "text": "Unrelated",
      "accessible_name": "Unrelated",
      "href": "/unrelated",
    })
  assert not seeded_scorer._element_matches_expected(
    primary, expected, record=wrong_identity)

  wrong_state = copy.deepcopy(candidate)
  peer_requirement = expected["peer_state"]
  for item in _candidate_peer_items(wrong_state):
    attributes = item.setdefault("state_attributes", {})
    for name, value in (peer_requirement.get("state_attributes") or {}).items():
      attributes[name] = f"not-{value}"
    for name in peer_requirement.get("absent_state_attributes") or []:
      attributes[name] = "unexpected"
  assert not seeded_scorer._element_matches_expected(
    primary, expected, record=wrong_state)

  unrelated_peer = copy.deepcopy(candidate)
  _replace_candidate_peer_items(unrelated_peer, [{
    "bucket": "buttons",
    "element_id": "e_unrelated",
    "selector": "button#unrelated",
    "text": "Unrelated action",
    "accessible_name": "Unrelated action",
    "state_attributes": {},
  }])
  assert not seeded_scorer._element_matches_expected(
    primary, expected, record=unrelated_peer)
