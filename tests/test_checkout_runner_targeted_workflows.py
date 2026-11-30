from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.benchmarks.checkout import runner as checkout_runner
from scripts.benchmarks.checkout import spa_process as checkout_process
from src.crawler.state.focused_run import FocusedStateRecord


EXPECTED_WORKFLOWS = {
  "products-spanish": {
    "state": "CO-S007",
    "route": "/products",
    "actions": (
      "goto /products",
      "click [data-testid=products-language-es]",
    ),
    "cases": ("co-sem-012", "co-sem-015", "co-sem-019", "co-sem-130"),
  },
  "products-spanish-cart": {
    "state": "CO-S002",
    "route": "/cart",
    "actions": (
      "goto /products",
      "click [data-testid=products-language-es]",
      "click [data-testid=nav-cart]",
    ),
    "cases": ("co-sem-014",),
  },
  "products-office-supplies": {
    "state": "CO-S012",
    "route": "/products",
    "actions": (
      "goto /products",
      "click [data-testid=product-category-tab-office-supplies]",
    ),
    "cases": ("co-sem-067",),
  },
  "cart-delivery-estimate": {
    "state": "CO-S013",
    "route": "/cart",
    "actions": (
      "goto /products",
      "click [data-testid=nav-cart]",
      "click [data-testid=delivery-estimate-trigger]",
    ),
    "cases": ("co-sem-068",),
  },
  "cart-gift-receipt": {
    "state": "CO-S014",
    "route": "/cart",
    "actions": (
      "goto /products",
      "click [data-testid=nav-cart]",
      "click [data-testid=gift-receipt-switch]",
    ),
    "cases": ("co-sem-070",),
  },
  "cart-save-cart": {
    "state": "CO-S015",
    "route": "/cart",
    "actions": (
      "goto /products",
      "click [data-testid=nav-cart]",
      "click [data-testid=save-cart-toggle]",
    ),
    "cases": ("co-sem-072",),
  },
  "products-spanish-english": {
    "state": "CO-S020",
    "route": "/products",
    "actions": (
      "goto /products",
      "click [data-testid=products-language-es]",
      "click [data-testid=products-language-en]",
    ),
    "cases": ("co-sem-137",),
  },
  "products-spanish-cart-shipping-information": {
    "state": "CO-S016",
    "route": "/cart",
    "actions": (
      "goto /products",
      "click [data-testid=products-language-es]",
      "click [data-testid=nav-cart]",
      "click [data-testid=shipping-information-trigger]",
    ),
    "cases": ("co-sem-138",),
  },
}


def test_targeted_workflows_match_the_reviewed_eight_workflow_plan():
  assert set(checkout_runner.TARGETED_CLEAN_WORKFLOWS) == set(EXPECTED_WORKFLOWS)
  bound_cases = []
  for workflow_id, expected in EXPECTED_WORKFLOWS.items():
    workflow = checkout_runner.TARGETED_CLEAN_WORKFLOWS[workflow_id]
    assert workflow.workflow_id == workflow_id
    assert workflow.expected_benchmark_state_id == expected["state"]
    assert workflow.expected_route == expected["route"]
    assert workflow.actions == expected["actions"]
    assert workflow.case_bindings == expected["cases"]
    assert checkout_runner._resolve_interaction_workflow(
      checkout_runner.CLEAN_PROFILE,
      workflow_id,
    ) is workflow
    bound_cases.extend(workflow.case_bindings)

  assert len(bound_cases) == 11
  assert len(set(bound_cases)) == 11
  assert set(bound_cases) == {
    "co-sem-012",
    "co-sem-014",
    "co-sem-015",
    "co-sem-019",
    "co-sem-067",
    "co-sem-068",
    "co-sem-070",
    "co-sem-072",
    "co-sem-130",
    "co-sem-137",
    "co-sem-138",
  }
  assert (
    checkout_runner.TARGETED_CLEAN_WORKFLOWS["products-spanish"].case_bindings
    == ("co-sem-012", "co-sem-015", "co-sem-019", "co-sem-130")
  )


@pytest.mark.parametrize("profile", [None, "", "checkout-co-sem-012"])
def test_explicit_workflows_reject_non_clean_application_profiles(profile, tmp_path):
  with pytest.raises(ValueError, match="requires application profile"):
    asyncio.run(
      checkout_runner._run_capture(
        base_url="http://127.0.0.1:1",
        run_dir=tmp_path / "must-not-start",
        profile=profile,
        workflow_id="products-spanish",
      )
    )
  assert not (tmp_path / "must-not-start").exists()


def test_unknown_workflow_rejects_before_browser_launch(tmp_path):
  with pytest.raises(ValueError, match="unknown Checkout interaction workflow"):
    asyncio.run(
      checkout_runner._run_capture(
        base_url="http://127.0.0.1:1",
        run_dir=tmp_path / "must-not-start",
        profile=checkout_runner.CLEAN_PROFILE,
        workflow_id="unknown-workflow",
      )
    )
  assert not (tmp_path / "must-not-start").exists()


def test_profile_injection_uses_only_the_application_profile():
  clean_script = checkout_runner._profile_init_script(checkout_runner.CLEAN_PROFILE)
  assert checkout_runner.CLEAN_PROFILE in clean_script
  assert "products-spanish" not in clean_script

  seeded_script = checkout_runner._profile_init_script("checkout-co-sem-012")
  assert "checkout-co-sem-012" in seeded_script
  assert checkout_runner.CLEAN_PROFILE not in seeded_script

  assert checkout_runner._resolve_interaction_workflow(
    "checkout-co-sem-012", None) is None
  assert checkout_runner._resolve_interaction_workflow(
    checkout_runner.CLEAN_PROFILE, None) is None


def _synthetic_application_source(tmp_path: Path):
  repository_root = tmp_path / "selected-source"
  checkout_dir = repository_root / "benchmarks/local-spas/checkout-flow"
  return checkout_runner.CheckoutApplicationSource(
    repository_root=repository_root,
    checkout_dir=checkout_dir,
    public_dir=checkout_dir / "public",
    explicit=True,
    frozen_source_verified=True,
    identities={"repository_root": str(repository_root)},
  )


def test_cli_passes_profile_workflow_and_source_independently(monkeypatch, tmp_path):
  captured = {}
  preview = object()
  application_source = _synthetic_application_source(tmp_path)
  monkeypatch.setattr(
    checkout_runner,
    "_parse_args",
    lambda: SimpleNamespace(
      profile=checkout_runner.CLEAN_PROFILE,
      workflow="products-spanish",
      source_root=application_source.repository_root,
      run_dir=tmp_path / "run",
      skip_build=True,
      capture_controlled_support_destination=False,
    ),
  )
  monkeypatch.setattr(
    checkout_runner,
    "_resolve_application_source",
    lambda *_args, **_kwargs: application_source,
  )
  monkeypatch.setattr(
    checkout_runner,
    "_assert_application_source_unchanged",
    lambda _source: None,
  )
  monkeypatch.setattr(checkout_runner, "_find_free_port", lambda: 43123)
  preview_arguments = {}

  def start_preview(**kwargs):
    preview_arguments.update(kwargs)
    return preview

  monkeypatch.setattr(checkout_runner, "_start_vite_preview", start_preview)
  monkeypatch.setattr(checkout_runner, "_wait_for_url", lambda *_args, **_kwargs: None)
  monkeypatch.setattr(checkout_runner, "_stop_process", lambda process: None)

  async def run_capture(**kwargs):
    captured.update(kwargs)
    return {"status": "synthetic-success"}

  monkeypatch.setattr(checkout_runner, "_run_capture", run_capture)
  assert checkout_runner.main() == 0
  assert captured["profile"] == checkout_runner.CLEAN_PROFILE
  assert captured["workflow_id"] == "products-spanish"
  assert captured["run_dir"] == tmp_path / "run"
  assert captured["application_source"] is application_source
  assert preview_arguments["checkout_dir"] == application_source.checkout_dir


def test_cli_build_preview_and_public_fixtures_use_selected_source(
  monkeypatch,
  tmp_path,
):
  application_source = _synthetic_application_source(tmp_path)
  observed = {}
  preview = object()
  support = object()
  monkeypatch.setattr(
    checkout_runner,
    "_parse_args",
    lambda: SimpleNamespace(
      profile=checkout_runner.CLEAN_PROFILE,
      workflow="products-spanish",
      source_root=application_source.repository_root,
      run_dir=tmp_path / "run",
      skip_build=False,
      capture_controlled_support_destination=True,
    ),
  )
  monkeypatch.setattr(
    checkout_runner,
    "_resolve_application_source",
    lambda *_args, **_kwargs: application_source,
  )
  monkeypatch.setattr(
    checkout_runner,
    "_assert_application_source_unchanged",
    lambda source: observed.setdefault("verified", []).append(source),
  )
  monkeypatch.setattr(
    checkout_runner,
    "_build_app",
    lambda **kwargs: observed.setdefault("build", kwargs),
  )
  monkeypatch.setattr(
    checkout_runner,
    "_start_controlled_support_server",
    lambda **kwargs: (observed.setdefault("support", kwargs), support)[1],
  )
  monkeypatch.setattr(checkout_runner, "_find_free_port", lambda: 43123)
  monkeypatch.setattr(
    checkout_runner,
    "_start_vite_preview",
    lambda **kwargs: (observed.setdefault("preview", kwargs), preview)[1],
  )
  monkeypatch.setattr(checkout_runner, "_wait_for_url", lambda *_a, **_k: None)
  monkeypatch.setattr(checkout_runner, "_stop_process", lambda _process: None)

  async def run_capture(**kwargs):
    observed["capture"] = kwargs
    return {"status": "synthetic-success"}

  monkeypatch.setattr(checkout_runner, "_run_capture", run_capture)
  assert checkout_runner.main() == 0
  assert observed["build"]["checkout_dir"] == application_source.checkout_dir
  assert observed["preview"]["checkout_dir"] == application_source.checkout_dir
  assert observed["support"]["public_dir"] == application_source.public_dir
  assert observed["capture"]["application_source"] is application_source
  assert observed["verified"] == [application_source, application_source]


def test_process_helpers_accept_explicit_application_paths(monkeypatch, tmp_path):
  checkout_dir = tmp_path / "checkout"
  public_dir = checkout_dir / "public"
  vite = checkout_dir / "node_modules/vite/bin/vite.js"
  vite.parent.mkdir(parents=True)
  vite.write_text("", encoding="utf-8")
  public_dir.mkdir(parents=True)
  for name in ("returns-and-refunds.html", "resource.html"):
    (public_dir / name).write_text("fixture", encoding="utf-8")

  observed = {}
  monkeypatch.setattr(
    checkout_process,
    "run_command",
    lambda command, **kwargs: (
      observed.setdefault("build", (command, kwargs)),
      SimpleNamespace(returncode=0, stdout="", stderr=""),
    )[1],
  )
  processes = []

  def popen(command, **kwargs):
    process = object()
    processes.append((command, kwargs, process))
    return process

  monkeypatch.setattr(checkout_process.subprocess, "Popen", popen)
  checkout_process.build_checkout_app(checkout_dir=checkout_dir)
  preview = checkout_process.start_vite_preview(
    port=43123,
    checkout_dir=checkout_dir,
  )
  support = checkout_process.start_controlled_support_server(
    public_dir=public_dir,
  )
  assert observed["build"][1]["cwd"] == checkout_dir
  assert processes[0][0][1] == str(vite)
  assert processes[0][1]["cwd"] == checkout_dir
  assert preview is processes[0][2]
  assert str(public_dir) in processes[1][0]
  assert processes[1][1]["cwd"] == public_dir
  assert support is processes[1][2]


class _IncompleteRecorder:
  def __init__(self, run_dir: Path, records: list[FocusedStateRecord]):
    self.run_dir = run_dir
    self.records = records
    self.write_called = False

  def write_run_artifacts(self):
    self.write_called = True
    return {"states": []}


@pytest.mark.parametrize(
  ("records", "message"),
  [
    ([], "without a captured state"),
    ([FocusedStateRecord("state_0001", "CO-S001", "products", "/products", None)],
     "ended at benchmark state"),
    ([FocusedStateRecord("state_0001", "CO-S007", "products_spanish", "/cart", None)],
     "ended on route"),
  ],
)
def test_incomplete_or_mismatched_workflows_cannot_write_success(
  records,
  message,
  tmp_path,
):
  recorder = _IncompleteRecorder(tmp_path, records)
  workflow = checkout_runner.TARGETED_CLEAN_WORKFLOWS["products-spanish"]
  with pytest.raises(AssertionError, match=message):
    checkout_runner._write_capture_artifacts(
      recorder,
      profile=checkout_runner.CLEAN_PROFILE,
      workflow=workflow,
    )
  assert not recorder.write_called


class _SyntheticLocator:
  def __init__(self, *, visible: bool, click_error: Exception | None = None):
    self.visible = visible
    self.click_error = click_error

  async def is_visible(self):
    return self.visible

  async def click(self):
    if self.click_error:
      raise self.click_error


class _SyntheticPage:
  def __init__(self, locators):
    self.locators = locators

  def locator(self, selector):
    return self.locators[selector]


def test_missing_workflow_control_rejects():
  page = _SyntheticPage({
    checkout_runner.DELIVERY_ESTIMATE_TRIGGER_SELECTOR: _SyntheticLocator(
      visible=False),
  })
  with pytest.raises(AssertionError, match="should be available"):
    asyncio.run(checkout_runner._capture_delivery_estimate_expanded(page, None))


def test_failed_workflow_action_rejects(monkeypatch):
  page = _SyntheticPage({
    checkout_runner.DELIVERY_ESTIMATE_TRIGGER_SELECTOR: _SyntheticLocator(
      visible=True,
      click_error=RuntimeError("synthetic click failure"),
    ),
    checkout_runner.DELIVERY_ESTIMATE_PANEL_SELECTOR: _SyntheticLocator(
      visible=False),
  })

  async def capture_trigger(*_args, **_kwargs):
    return {"type": "click"}

  monkeypatch.setattr(checkout_runner, "_capture_click_trigger", capture_trigger)
  with pytest.raises(RuntimeError, match="synthetic click failure"):
    asyncio.run(checkout_runner._capture_delivery_estimate_expanded(page, None))


def test_targeted_workflow_provenance_rejects_wrong_source(monkeypatch):
  original = checkout_runner._git_identity

  def changed_subtree(repository_root, reference):
    if reference == "HEAD:benchmarks/local-spas/checkout-flow":
      return "0" * 40
    return original(repository_root, reference)

  monkeypatch.setattr(checkout_runner, "_git_identity", changed_subtree)
  with pytest.raises(RuntimeError, match="does not match the reviewed frozen source"):
    checkout_runner._verify_application_source(
      checkout_runner.REPO_ROOT,
      require_exact_repository=False,
    )


def test_targeted_workflow_provenance_rejects_dirty_source(monkeypatch):
  monkeypatch.setattr(
    checkout_runner,
    "_checkout_source_status",
    lambda _root: " M benchmarks/local-spas/checkout-flow/src/App.jsx",
  )
  with pytest.raises(RuntimeError, match="modified tracked files"):
    checkout_runner._verify_application_source(
      checkout_runner.REPO_ROOT,
      require_exact_repository=False,
    )


def test_explicit_source_requires_exact_frozen_repository_before_browser(tmp_path):
  with pytest.raises(RuntimeError, match="does not match the reviewed frozen source"):
    checkout_runner._resolve_application_source(
      checkout_runner.REPO_ROOT,
      workflow_requested=True,
    )
  assert not (tmp_path / "must-not-start").exists()


def test_targeted_capture_rejects_unverified_source_before_browser(tmp_path):
  source = _synthetic_application_source(tmp_path)
  source = checkout_runner.CheckoutApplicationSource(
    repository_root=source.repository_root,
    checkout_dir=source.checkout_dir,
    public_dir=source.public_dir,
    explicit=False,
    frozen_source_verified=False,
    identities=source.identities,
  )
  with pytest.raises(RuntimeError, match="before browser startup"):
    asyncio.run(
      checkout_runner._run_capture(
        base_url="http://127.0.0.1:1",
        run_dir=tmp_path / "must-not-start",
        profile=checkout_runner.CLEAN_PROFILE,
        workflow_id="products-spanish",
        application_source=source,
      )
    )
  assert not (tmp_path / "must-not-start").exists()


def test_omitted_source_root_preserves_legacy_application_location():
  source = checkout_runner._resolve_application_source(
    None,
    workflow_requested=False,
  )
  assert source.repository_root == checkout_runner.REPO_ROOT
  assert source.checkout_dir == checkout_runner.CHECKOUT_DIR
  assert source.public_dir == checkout_runner.CHECKOUT_PUBLIC_DIR
  assert source.frozen_source_verified is False


def test_selected_source_is_independent_of_current_working_directory(
  monkeypatch,
  tmp_path,
):
  selected = tmp_path / "selected"
  expected = _synthetic_application_source(tmp_path)
  observed = []

  def verify(root, *, require_exact_repository):
    observed.append((root, require_exact_repository, Path.cwd()))
    return expected

  monkeypatch.setattr(checkout_runner, "_verify_application_source", verify)
  unrelated = tmp_path / "unrelated"
  unrelated.mkdir()
  monkeypatch.chdir(unrelated)
  assert checkout_runner._resolve_application_source(
    selected,
    workflow_requested=True,
  ) is expected
  assert observed == [(selected, True, unrelated)]


def test_all_targeted_clean_workflows_reach_observed_states(tmp_path):
  source_root_value = os.environ.get("ACCESSGRAPH_CHECKOUT_PINNED_SOURCE_ROOT")
  if not source_root_value:
    pytest.skip("pinned Checkout source root was not provided")
  application_source = checkout_runner._resolve_application_source(
    Path(source_root_value),
    workflow_requested=True,
  )
  vite = (
    application_source.checkout_dir
    / "node_modules"
    / "vite"
    / "bin"
    / "vite.js"
  )
  dist = application_source.checkout_dir / "dist" / "index.html"
  if not vite.exists() or not dist.exists():
    pytest.skip("Checkout Vite preview dependencies are unavailable")

  preview = None
  try:
    port = checkout_runner._find_free_port()
    preview = checkout_runner._start_vite_preview(
      port=port,
      checkout_dir=application_source.checkout_dir,
    )
    base_url = f"http://127.0.0.1:{port}"
    checkout_runner._wait_for_url(f"{base_url}/products", timeout_seconds=20)

    for workflow_id, expected in EXPECTED_WORKFLOWS.items():
      run_dir = tmp_path / workflow_id
      manifest = asyncio.run(
        checkout_runner._run_capture(
          base_url=base_url,
          run_dir=run_dir,
          profile=checkout_runner.CLEAN_PROFILE,
          workflow_id=workflow_id,
          application_source=application_source,
        )
      )
      observed = manifest["states"][-1]
      assert observed["benchmark_state_id"] == expected["state"]
      assert observed["route"] == expected["route"]
      targeted = manifest["checkout_targeted_acquisition"]
      assert targeted["application_profile"] == checkout_runner.CLEAN_PROFILE
      assert targeted["interaction_workflow"] == workflow_id
      assert targeted["executed_actions"] == list(expected["actions"])
      assert targeted["case_bindings"] == list(expected["cases"])
      assert targeted["observed_final_state_id"] == observed["state_id"]
      assert targeted["observed_final_benchmark_state_id"] == expected["state"]
      assert targeted["observed_final_route"] == expected["route"]
      source = targeted["source_and_tooling"]["application_source"]
      tooling = targeted["source_and_tooling"]["tooling"]
      assert source["checkout_source_root"] == str(application_source.checkout_dir)
      assert source["exact_frozen_repository_match"] is True
      assert source["checkout_source_worktree_clean"] is True
      assert source["checkout_subtree"] == (
        checkout_runner.TARGETED_CLEAN_FROZEN_SOURCE["checkout_subtree"])
      assert source["repository_commit"] == (
        checkout_runner.TARGETED_CLEAN_FROZEN_SOURCE["commit"])
      assert tooling["repository_root"] == str(checkout_runner.REPO_ROOT)
      assert tooling["repository_commit"] != source["repository_commit"]
      assert json.loads((run_dir / "run_metadata.json").read_text(
        encoding="utf-8")) == manifest

    seeded_run = tmp_path / "legacy-seeded-co-sem-012"
    seeded_manifest = asyncio.run(
      checkout_runner._run_capture(
        base_url=base_url,
        run_dir=seeded_run,
        profile="checkout-co-sem-012",
        application_source=application_source,
      )
    )
    assert "checkout_targeted_acquisition" not in seeded_manifest
    seeded_spanish = next(
      state for state in seeded_manifest["states"]
      if state["benchmark_state_id"] == "CO-S007"
    )
    seeded_dom = (
      seeded_run / "states" / seeded_spanish["state_id"] / "dom.html"
    ).read_text(encoding="utf-8")
    assert '<html lang="en"' in seeded_dom
  finally:
    if preview is not None:
      checkout_runner._stop_process(preview)
    checkout_runner._assert_application_source_unchanged(application_source)
