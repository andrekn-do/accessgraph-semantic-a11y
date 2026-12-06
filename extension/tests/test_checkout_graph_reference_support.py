from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit

import pytest

from extension.tools import graph_references
from extension.tools.artifact_isolation import (
  Status,
  TransitionSide,
  _compare_destination_to_reference,
  contract_from_dict,
)
from extension.tools.graph_references import (
  CHECKOUT_CLEAN_PROFILE,
  GraphReferenceError,
  _assert_page_identity,
  _capture_application,
  _checkout_preview_url_matches,
  _open_clean_run,
  _validate_reference_provenance,
  _write_reference_capture,
  load_graph_reference_recipes,
  validate_graph_reference,
)
from scripts.benchmarks.checkout import runner as checkout_runner


CONTRACT_ROOT = (
  Path(__file__).resolve().parents[1]
  / "artifact_validation" / "contracts" / "checkout-scaled-batch-review-pending"
)
CURRENT_PREVIEW_ORIGIN = "http://127.0.0.1:4123"


def _recipe(*, side: str = "clean", route: str = "/cart", url: str | None = None) -> dict:
  if url is None:
    url = (
      f"{checkout_runner.CONTROLLED_SUPPORT_ORIGIN}{route}"
      if route.endswith(".html")
      else f"http://127.0.0.1:{60051 if side == 'seeded' else 58444}{route}"
    )
  return {
    "reference_id": f"checkout-co-sem-104-{side}",
    "case_id": "co-sem-104",
    "application": "checkout-flow",
    "clean_profile": CHECKOUT_CLEAN_PROFILE,
    "contract": "contract.json",
    "contract_invariant": side,
    "source_invariant": {
      "dom_facts": [{"path": "testid:route-products", "field": "text", "value": "Products"}],
      "ax_fragments": ['  - heading "Products" [level=1]'],
    },
    "reference_invariant": {
      "dom_facts": [{"path": "testid:route-cart", "field": "text", "value": "Cart"}],
      "ax_fragments": ['  - heading "Cart" [level=1]'],
    },
    "contract_binding": {
      "dom_fact_paths": ["testid:route-cart"],
      "ax_fragments": ['  - heading "Cart" [level=1]'],
    },
    "output_subdir": f"checkout-co-sem-104-{side}",
    "source": {
      "runner_state": "products",
      "focused_state": "products-source",
      "route": "/products",
      "canonical_state": "CO-S001",
      "h1": "Products",
    },
    "trigger": {
      "data_testid": "nav-cart",
      "text": "Cart",
      "action_text": "Open cart",
    },
    "destination": {
      "focused_state": "cart-destination",
      "route": route,
      "canonical_state": "CO-S002",
      "h1": "Cart",
      "url": url,
    },
  }


def _write_recipes(tmp_path: Path, recipe: dict) -> Path:
  tmp_path.mkdir(parents=True, exist_ok=True)
  (tmp_path / "contract.json").write_text("{}\n", encoding="utf-8")
  path = tmp_path / "recipes.json"
  path.write_text(json.dumps({"recipes": [recipe]}) + "\n", encoding="utf-8")
  return path


def _source_and_tooling(
  runner_path: str = checkout_runner.CHECKOUT_RUNNER_REPOSITORY_PATH,
) -> dict:
  frozen = checkout_runner.TARGETED_CLEAN_FROZEN_SOURCE
  return {
    "tooling": {
      "repository_root": "D:/tooling",
      "repository_commit": "a" * 40,
      "repository_tree": "b" * 40,
      "runner_path": runner_path,
      "runner_sha256": "c" * 64,
    },
    "application_source": {
      "repository_root": "D:/source",
      "repository_commit": "d" * 40,
      "repository_tree": "e" * 40,
      "checkout_subtree": frozen["checkout_subtree"],
      "checkout_source_root": "D:/source/benchmarks/local-spas/checkout-flow",
      "tracked_file_count": frozen["tracked_file_count"],
      "canonical_content_sha256": frozen["canonical_content_sha256"],
      "checkout_lockfile_sha256": frozen["lockfile_sha256"],
      "checkout_source_worktree_clean": True,
      "exact_frozen_repository_match": False,
    },
    "reviewed_frozen_application_source": frozen,
    "reviewed_application_content_match": True,
  }


def _fake_run(
  recipe: dict,
  *,
  support_origin: str | None = None,
  runner_path: str = checkout_runner.CHECKOUT_RUNNER_REPOSITORY_PATH,
) -> SimpleNamespace:
  return SimpleNamespace(
    executed_actions=checkout_runner.CHECKOUT_REFERENCE_SOURCE_ACTIONS[
      recipe["source"]["runner_state"]],
    reached_route=recipe["source"]["route"],
    controlled_support_origin=support_origin,
    verified_preview_origin=CURRENT_PREVIEW_ORIGIN,
    source_and_tooling=_source_and_tooling(runner_path),
  )


def _complete_provenance_run(
  tmp_path: Path,
  recipe: dict,
  *,
  runner_path: str = checkout_runner.CHECKOUT_RUNNER_REPOSITORY_PATH,
) -> Path:
  run_dir = tmp_path / recipe["output_subdir"]
  run_dir.mkdir()
  support = checkout_runner.checkout_reference_requires_controlled_support(recipe)
  destination_url = (
    recipe["destination"]["url"]
    if support
    else f"{CURRENT_PREVIEW_ORIGIN}{recipe['destination']['route']}"
  )
  _write_reference_capture(
    run_dir,
    recipe,
    _fake_run(
      recipe,
      support_origin=(checkout_runner.CONTROLLED_SUPPORT_ORIGIN if support else None),
      runner_path=runner_path,
    ),
    None,
    actual_source_url=f"{CURRENT_PREVIEW_ORIGIN}{recipe['source']['route']}",
    actual_destination_url=destination_url,
  )
  (run_dir / "run_metadata.json").write_text(json.dumps({
    "app_name": "checkout-flow",
    "benchmark_name": f"clean-reference-{recipe['reference_id']}",
    "source_script": "extension/tools/capture_graph_references.py",
    "state_count": 2,
    "transition_count": 1,
  }) + "\n", encoding="utf-8")
  (run_dir / "graph.json").write_text("{}\n", encoding="utf-8")
  (run_dir / "transitions.json").write_text("{}\n", encoding="utf-8")
  return run_dir


def test_checkout_recipe_selection_uses_only_the_clean_profile(tmp_path: Path) -> None:
  recipe = _recipe()
  loaded = load_graph_reference_recipes(_write_recipes(tmp_path, recipe))

  assert loaded[recipe["reference_id"]]["application"] == "checkout-flow"
  assert loaded[recipe["reference_id"]]["clean_profile"] == CHECKOUT_CLEAN_PROFILE
  assert graph_references.SUPPORTED_CLEAN_PROFILES == {
    "course-portal": "course-portal-clean",
    "finance-portal": "finance-portal-clean",
    "checkout-flow": "checkout-clean-v1",
    "booking-scheduler": "booking-clean",
  }


@pytest.mark.parametrize("profile", ["checkout-co-sem-104", "seeded", "unknown"])
def test_checkout_recipe_rejects_nonclean_profiles(tmp_path: Path, profile: str) -> None:
  recipe = _recipe()
  recipe["clean_profile"] = profile

  with pytest.raises(GraphReferenceError, match="must use clean profile"):
    load_graph_reference_recipes(_write_recipes(tmp_path, recipe))


def test_checkout_recipe_rejects_initialized_or_unknown_source_state(tmp_path: Path) -> None:
  initialized = _recipe()
  initialized["initial_state"] = {"cart": []}
  with pytest.raises(GraphReferenceError, match="initial_state is not permitted"):
    load_graph_reference_recipes(_write_recipes(tmp_path / "initialized", initialized))

  unsupported = _recipe()
  unsupported["source"]["runner_state"] = "invented-state"
  with pytest.raises(GraphReferenceError, match="not a supported Checkout"):
    load_graph_reference_recipes(_write_recipes(tmp_path / "unsupported", unsupported))


def test_checkout_dispatch_uses_the_production_runner_entrypoint(monkeypatch) -> None:
  recipe = _recipe()
  sentinel = object()
  observed = {}

  @asynccontextmanager
  async def fake_open_checkout_run(browser, **kwargs):
    observed.update({"browser": browser, **kwargs})
    yield sentinel

  monkeypatch.setattr(checkout_runner, "open_checkout_run", fake_open_checkout_run)

  async def exercise() -> object:
    async with _open_clean_run(
      "browser", "http://checkout", recipe,
      checkout_application_source="source",
      controlled_support_origin=None,
    ) as run:
      return run

  assert asyncio.run(exercise()) is sentinel
  assert observed == {
    "browser": "browser",
    "base_url": "http://checkout",
    "profile": CHECKOUT_CLEAN_PROFILE,
    "target_state": "products",
    "initial_state": None,
    "application_source": "source",
    "controlled_support_origin": None,
  }


def test_reference_capture_writer_preserves_case_side_and_checkout_provenance(
  tmp_path: Path,
) -> None:
  recipe = _recipe(side="seeded")
  path = _write_reference_capture(
    tmp_path,
    recipe,
    _fake_run(recipe),
    None,
    actual_source_url=f"{CURRENT_PREVIEW_ORIGIN}/products",
    actual_destination_url=f"{CURRENT_PREVIEW_ORIGIN}/cart",
  )
  capture = json.loads(path.read_text(encoding="utf-8"))

  assert capture["case_id"] == "co-sem-104"
  assert capture["contract_invariant"] == "seeded"
  assert capture["profile"] == CHECKOUT_CLEAN_PROFILE
  assert capture["seeded_mutations_activated"] is False
  assert capture["checkout_reference_acquisition"]["contract_invariant"] == "seeded"
  assert capture["checkout_reference_acquisition"]["verified_preview_origin"] == (
    CURRENT_PREVIEW_ORIGIN)
  assert capture["checkout_reference_acquisition"]["actual_destination_url"] == (
    f"{CURRENT_PREVIEW_ORIGIN}/cart")
  assert capture["checkout_reference_acquisition"]["destination_origin_role"] == (
    "checkout_preview")
  assert capture["checkout_reference_acquisition"]["source_and_tooling"] == (
    _source_and_tooling())
  assert path.read_bytes().endswith(b"\n")


def test_checkout_writer_serializes_portable_runner_path() -> None:
  source = SimpleNamespace(
    frozen_source_verified=True,
    identities={"source": "preserved"},
  )

  provenance = checkout_runner._targeted_workflow_provenance(source)

  assert provenance["tooling"]["runner_path"] == (
    checkout_runner.CHECKOUT_RUNNER_REPOSITORY_PATH)
  assert "\\" not in provenance["tooling"]["runner_path"]
  assert provenance["application_source"] == source.identities


def test_checkout_provenance_accepts_legacy_windows_runner_path_read_only(
  tmp_path: Path,
) -> None:
  recipe = _recipe(side="seeded")
  run_dir = _complete_provenance_run(
    tmp_path,
    recipe,
    runner_path=graph_references.CHECKOUT_LEGACY_WINDOWS_RUNNER_PATH,
  )
  capture_path = run_dir / "reference_capture.json"
  original = capture_path.read_bytes()

  result = _validate_reference_provenance(run_dir, recipe)

  assert result["status"] == Status.PASS.value, result
  assert capture_path.read_bytes() == original
  capture = json.loads(original)
  assert capture["checkout_reference_acquisition"]["source_and_tooling"][
    "tooling"]["runner_path"] == graph_references.CHECKOUT_LEGACY_WINDOWS_RUNNER_PATH
  assert capture["case_id"] == recipe["case_id"]
  assert capture["contract_invariant"] == recipe["contract_invariant"]
  assert capture["profile"] == CHECKOUT_CLEAN_PROFILE


@pytest.mark.parametrize(
  "runner_path",
  [
    "scripts/benchmarks/checkout/other.py",
    "scripts/benchmarks/other/runner.py",
    "D:\\scripts\\benchmarks\\checkout\\runner.py",
    r"\\server\share\scripts\benchmarks\checkout\runner.py",
    "../scripts/benchmarks/checkout/runner.py",
    "scripts/./benchmarks/checkout/runner.py",
    "/scripts/benchmarks/checkout/runner.py",
    r"scripts\benchmarks/checkout\runner.py",
    "Scripts/benchmarks/checkout/runner.py",
  ],
)
def test_checkout_provenance_rejects_unrelated_runner_paths(
  tmp_path: Path,
  runner_path: str,
) -> None:
  recipe = _recipe()
  run_dir = _complete_provenance_run(
    tmp_path,
    recipe,
    runner_path=runner_path,
  )

  result = _validate_reference_provenance(run_dir, recipe)

  assert result["status"] == Status.FAIL.value
  assert "provenance Checkout runner path is incorrect" in result["errors"]


@pytest.mark.parametrize(
  "tamper",
  ["missing-tooling-field", "seeded-profile", "incorrect-frozen-source"],
)
def test_checkout_runner_compatibility_preserves_other_provenance_checks(
  tmp_path: Path,
  tamper: str,
) -> None:
  recipe = _recipe()
  run_dir = _complete_provenance_run(
    tmp_path,
    recipe,
    runner_path=graph_references.CHECKOUT_LEGACY_WINDOWS_RUNNER_PATH,
  )
  capture_path = run_dir / "reference_capture.json"
  capture = json.loads(capture_path.read_text(encoding="utf-8"))
  acquisition = capture["checkout_reference_acquisition"]
  if tamper == "missing-tooling-field":
    acquisition["source_and_tooling"]["tooling"].pop("runner_sha256")
  elif tamper == "seeded-profile":
    acquisition["application_profile"] = "checkout-co-sem-104"
  else:
    acquisition["source_and_tooling"]["reviewed_frozen_application_source"] = {
      **checkout_runner.TARGETED_CLEAN_FROZEN_SOURCE,
      "checkout_subtree": "0" * 40,
    }
  capture_path.write_text(json.dumps(capture) + "\n", encoding="utf-8")

  result = _validate_reference_provenance(run_dir, recipe)

  assert result["status"] == Status.FAIL.value


def test_checkout_provenance_round_trip_and_ownership_rejection(tmp_path: Path) -> None:
  recipe = _recipe(side="seeded")
  run_dir = _complete_provenance_run(tmp_path, recipe)

  assert _validate_reference_provenance(run_dir, recipe)["status"] == Status.PASS.value

  capture_path = run_dir / "reference_capture.json"
  capture = json.loads(capture_path.read_text(encoding="utf-8"))
  capture["case_id"] = "co-sem-103"
  capture["contract_invariant"] = "clean"
  capture_path.write_text(json.dumps(capture) + "\n", encoding="utf-8")
  rejected = _validate_reference_provenance(run_dir, recipe)
  assert rejected["status"] == Status.FAIL.value
  assert any("case_id" in error for error in rejected["errors"])
  assert any("contract_invariant" in error for error in rejected["errors"])


def test_missing_destination_evidence_is_insufficient(tmp_path: Path) -> None:
  recipe = _recipe()
  run_dir = _complete_provenance_run(tmp_path, recipe)
  (run_dir / "graph.json").unlink()

  result = _validate_reference_provenance(run_dir, recipe)

  assert result["status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert str(run_dir / "graph.json") in result["missing"]


def test_checkout_support_detection_is_limited_to_support_references() -> None:
  cart = _recipe()
  shipping = _recipe(route="/shipping-information.html")
  shipping["trigger"]["data_testid"] = "support-shipping"

  assert checkout_runner.checkout_reference_requires_controlled_support(cart) is False
  assert checkout_runner.checkout_reference_requires_controlled_support(shipping) is True


REAL_CHECKOUT_PREVIEW_URLS = (
  ("co-sem-089", "clean"),
  ("co-sem-089", "seeded"),
  ("co-sem-104", "clean"),
  ("co-sem-104", "seeded"),
  ("co-sem-103", "clean"),
  ("co-sem-103", "seeded"),
)


@pytest.mark.parametrize(("case_id", "side"), REAL_CHECKOUT_PREVIEW_URLS)
def test_real_contract_preview_url_accepts_only_the_verified_current_port(
  case_id: str,
  side: str,
) -> None:
  contract = json.loads((CONTRACT_ROOT / f"{case_id}.json").read_text(encoding="utf-8"))
  historical_url = contract["transition"][side]["expected_url"]
  identity = urlsplit(historical_url)
  actual_url = f"{CURRENT_PREVIEW_ORIGIN}{identity.path}"
  if identity.query:
    actual_url += f"?{identity.query}"
  if identity.fragment:
    actual_url += f"#{identity.fragment}"

  assert _checkout_preview_url_matches(
    actual_url,
    historical_url,
    verified_preview_origin=CURRENT_PREVIEW_ORIGIN,
  )
  assert not _checkout_preview_url_matches(
    actual_url.replace(":4123", ":4124"),
    historical_url,
    verified_preview_origin=CURRENT_PREVIEW_ORIGIN,
  )


@pytest.mark.parametrize(
  "actual_url",
  [
    "http://localhost:4123/cart",
    "https://127.0.0.1:4123/cart",
    "http://127.0.0.1:4123/products",
    "http://127.0.0.1:4123/cart/",
    "http://127.0.0.1:8771/shipping-information.html",
  ],
)
def test_preview_url_rejects_wrong_origin_route_and_support_urls(actual_url: str) -> None:
  assert not _checkout_preview_url_matches(
    actual_url,
    "http://127.0.0.1:58444/cart",
    verified_preview_origin=CURRENT_PREVIEW_ORIGIN,
  )


@pytest.mark.parametrize(
  "actual_url",
  [
    "http://127.0.0.1:4123/cart",
    "http://127.0.0.1:4123/cart?sort=delivery",
    "http://127.0.0.1:4123/cart?sort=delivery#estimate",
    "http://127.0.0.1:4123/cart?sort=delivery&mode=full#estimate",
    "http://127.0.0.1:4123/cart?mode=full&sort=delivery#estimate",
    "http://127.0.0.1:4123/cart?sort=delivery#other",
  ],
)
def test_preview_url_preserves_exact_query_and_fragment(actual_url: str) -> None:
  expected = "http://127.0.0.1:58444/cart?sort=delivery#estimate"
  assert _checkout_preview_url_matches(
    actual_url,
    expected,
    verified_preview_origin=CURRENT_PREVIEW_ORIGIN,
  ) is (actual_url == "http://127.0.0.1:4123/cart?sort=delivery#estimate")


def test_preview_url_requires_verified_runner_origin() -> None:
  with pytest.raises(ValueError, match="verified Checkout preview origin"):
    _checkout_preview_url_matches(
      f"{CURRENT_PREVIEW_ORIGIN}/cart",
      "http://127.0.0.1:58444/cart",
      verified_preview_origin=f"{CURRENT_PREVIEW_ORIGIN}/products",
    )


class _FakeHeading:
  def __init__(self, value: str) -> None:
    self.value = value

  async def inner_text(self) -> str:
    return self.value


class _FakePage:
  def __init__(self, url: str, h1: str) -> None:
    self.url = url
    self.h1 = h1

  def locator(self, selector: str) -> _FakeHeading:
    assert selector == "main h1"
    return _FakeHeading(self.h1)


@pytest.mark.parametrize(
  ("side", "route", "heading"),
  [
    ("clean", "/shipping-information.html", "Shipping information"),
    ("seeded", "/returns-and-refunds.html", "Returns and refunds"),
  ],
)
def test_co_sem_102_support_destinations_remain_strict(
  side: str,
  route: str,
  heading: str,
) -> None:
  contract = json.loads((CONTRACT_ROOT / "co-sem-102.json").read_text(encoding="utf-8"))
  expected_url = contract["transition"][side]["expected_url"]
  expected = {"route": route, "h1": heading, "url": expected_url}

  asyncio.run(_assert_page_identity(
    _FakePage(expected_url, heading), expected, "destination",
    base_url=CURRENT_PREVIEW_ORIGIN,
  ))
  for wrong_url in (
    expected_url.replace(":8771", ":8772"),
    f"{checkout_runner.CONTROLLED_SUPPORT_ORIGIN}/wrong.html",
  ):
    with pytest.raises(GraphReferenceError, match="URL|route"):
      asyncio.run(_assert_page_identity(
        _FakePage(wrong_url, heading), expected, "destination",
        base_url=CURRENT_PREVIEW_ORIGIN,
      ))
  with pytest.raises(GraphReferenceError, match="h1"):
    asyncio.run(_assert_page_identity(
      _FakePage(expected_url, "Wrong support page"), expected, "destination",
      base_url=CURRENT_PREVIEW_ORIGIN,
    ))


def test_co_sem_102_support_destinations_are_not_interchangeable() -> None:
  contract = json.loads((CONTRACT_ROOT / "co-sem-102.json").read_text(encoding="utf-8"))
  clean_url = contract["transition"]["clean"]["expected_url"]
  seeded_url = contract["transition"]["seeded"]["expected_url"]
  seeded_expected = {
    "route": "/returns-and-refunds.html",
    "h1": "Returns and refunds",
    "url": seeded_url,
  }

  with pytest.raises(GraphReferenceError, match="route"):
    asyncio.run(_assert_page_identity(
      _FakePage(clean_url, "Shipping information"),
      seeded_expected,
      "destination",
      base_url=CURRENT_PREVIEW_ORIGIN,
    ))


def test_capture_orchestration_uses_checkout_lifecycle_and_support_server(
  tmp_path: Path,
  monkeypatch,
) -> None:
  support_recipe = _recipe(route="/shipping-information.html")
  support_recipe["destination"]["h1"] = "Shipping information"
  support_recipe["trigger"]["data_testid"] = "support-shipping"
  preview_recipe = _recipe(side="seeded")
  preview_recipe["reference_id"] = "checkout-co-sem-104-seeded"
  contract = tmp_path / "contract.json"
  contract.write_text("{}\n", encoding="utf-8")
  support_recipe["_contract_path"] = contract
  preview_recipe["_contract_path"] = contract
  observed = {}
  server = SimpleNamespace(
    base_url="http://127.0.0.1:4123",
    application_source="verified-source",
    controlled_support_origin=checkout_runner.CONTROLLED_SUPPORT_ORIGIN,
  )

  @contextmanager
  def fake_open_checkout_reference_spa(**kwargs):
    observed["lifecycle"] = kwargs
    yield server

  async def fake_capture(recipes, base_url, output_root, **kwargs):
    observed["capture"] = {
      "recipes": recipes,
      "base_url": base_url,
      "output_root": output_root,
      **kwargs,
    }
    await _assert_page_identity(
      _FakePage(f"{base_url}/cart", "Cart"), preview_recipe["destination"],
      "destination", base_url=base_url, checkout_preview_origin=True)
    await _assert_page_identity(
      _FakePage(
        f"{checkout_runner.CONTROLLED_SUPPORT_ORIGIN}/shipping-information.html",
        "Shipping information",
      ),
      support_recipe["destination"],
      "destination",
      base_url=base_url,
    )

  monkeypatch.setattr(
    checkout_runner, "open_checkout_reference_spa", fake_open_checkout_reference_spa)
  monkeypatch.setattr(graph_references, "_capture_application", fake_capture)
  monkeypatch.setattr(graph_references, "contract_from_dict", lambda _data: object())
  monkeypatch.setattr(
    graph_references,
    "validate_graph_reference",
    lambda *_args, **_kwargs: {"status": Status.PASS.value},
  )

  results = graph_references.capture_graph_references(
    {
      support_recipe["reference_id"]: support_recipe,
      preview_recipe["reference_id"]: preview_recipe,
    },
    tmp_path / "output",
    [support_recipe["reference_id"], preview_recipe["reference_id"]],
  )

  assert all(result["status"] == Status.PASS.value for result in results.values())
  assert observed["lifecycle"] == {"require_controlled_support": True}
  assert observed["capture"]["recipes"] == [support_recipe, preview_recipe]
  assert observed["capture"]["base_url"] == server.base_url
  assert observed["capture"]["checkout_application_source"] == "verified-source"
  assert observed["capture"]["controlled_support_origin"] == (
    checkout_runner.CONTROLLED_SUPPORT_ORIGIN)


@pytest.mark.parametrize("fail_on_preview", [False, True])
def test_mixed_capture_batch_keeps_origins_independent_and_closes_browser(
  tmp_path: Path,
  monkeypatch,
  fail_on_preview: bool,
) -> None:
  from playwright import async_api as playwright_async_api

  support_recipe = _recipe(route="/shipping-information.html")
  support_recipe["trigger"]["data_testid"] = "support-shipping"
  preview_recipe = _recipe(side="seeded")
  calls = []

  class Browser:
    closed = False

    async def close(self) -> None:
      self.closed = True

  browser = Browser()

  class Manager:
    async def __aenter__(self):
      async def launch(**kwargs):
        calls.append(("launch", kwargs))
        return browser

      return SimpleNamespace(chromium=SimpleNamespace(launch=launch))

    async def __aexit__(self, *_args) -> None:
      return None

  async def fake_capture(_browser, base_url, _output_root, recipe, **kwargs):
    calls.append((recipe["reference_id"], base_url, kwargs))
    if fail_on_preview and recipe is preview_recipe:
      raise RuntimeError("simulated preview capture failure")

  monkeypatch.setattr(playwright_async_api, "async_playwright", lambda: Manager())
  monkeypatch.setattr(graph_references, "_capture_recipe", fake_capture)

  exercise = _capture_application(
    [support_recipe, preview_recipe],
    CURRENT_PREVIEW_ORIGIN,
    tmp_path,
    checkout_application_source="verified-source",
    controlled_support_origin=checkout_runner.CONTROLLED_SUPPORT_ORIGIN,
  )
  if fail_on_preview:
    with pytest.raises(RuntimeError, match="simulated preview capture failure"):
      asyncio.run(exercise)
  else:
    asyncio.run(exercise)

  captures = [item for item in calls if item[0] != "launch"]
  assert captures[0][2]["controlled_support_origin"] == (
    checkout_runner.CONTROLLED_SUPPORT_ORIGIN)
  assert captures[1][2]["controlled_support_origin"] is None
  assert all(item[1] == CURRENT_PREVIEW_ORIGIN for item in captures)
  assert all(item[2]["checkout_application_source"] == "verified-source" for item in captures)
  assert browser.closed is True


def test_checkout_reference_spa_reuses_build_support_and_cleanup(monkeypatch) -> None:
  source = SimpleNamespace(
    checkout_dir=Path("checkout"),
    public_dir=Path("checkout/public"),
    frozen_source_verified=True,
  )
  calls = []
  preview = object()
  support = object()
  monkeypatch.setattr(checkout_runner, "_resolve_application_source", lambda *_args, **_kwargs: source)
  monkeypatch.setattr(
    checkout_runner, "_build_app", lambda **kwargs: calls.append(("build", kwargs)))
  monkeypatch.setattr(
    checkout_runner, "_assert_application_source_unchanged",
    lambda value: calls.append(("assert-source", value)))
  monkeypatch.setattr(
    checkout_runner, "_start_controlled_support_server",
    lambda **kwargs: calls.append(("support", kwargs)) or support)
  monkeypatch.setattr(checkout_runner, "_find_free_port", lambda: 4123)
  monkeypatch.setattr(
    checkout_runner, "_start_vite_preview",
    lambda **kwargs: calls.append(("preview", kwargs)) or preview)
  monkeypatch.setattr(
    checkout_runner, "_wait_for_url", lambda url, **kwargs: calls.append(("wait", url)))
  monkeypatch.setattr(
    checkout_runner, "_stop_process", lambda process: calls.append(("stop", process)))

  with checkout_runner.open_checkout_reference_spa(
    require_controlled_support=True,
  ) as server:
    assert server.base_url == "http://127.0.0.1:4123"
    assert server.application_source is source
    assert server.controlled_support_origin == checkout_runner.CONTROLLED_SUPPORT_ORIGIN

  assert ("stop", preview) in calls
  assert ("stop", support) in calls
  assert calls.count(("assert-source", source)) == 2


@pytest.mark.parametrize(
  ("profile", "target_state", "message"),
  [
    ("checkout-co-sem-104", "products", "requires profile"),
    (CHECKOUT_CLEAN_PROFILE, "unknown", "unsupported Checkout"),
  ],
)
def test_checkout_run_rejects_unsafe_selection_before_browser_start(
  profile: str,
  target_state: str,
  message: str,
) -> None:
  class Browser:
    async def new_context(self, **_kwargs):
      raise AssertionError("browser must not start for an unsafe selection")

  async def exercise() -> None:
    async with checkout_runner.open_checkout_run(
      Browser(),
      base_url="http://checkout",
      profile=profile,
      target_state=target_state,
    ):
      raise AssertionError("unsafe selection unexpectedly opened")

  with pytest.raises(ValueError, match=message):
    asyncio.run(exercise())


def _write_reference_state(
  run_dir: Path,
  state_id: str,
  *,
  focused_name: str,
  canonical_state: str,
  url: str,
  html: str,
  ax: str,
) -> None:
  state_dir = run_dir / "states" / state_id
  state_dir.mkdir(parents=True)
  route = urlsplit(url).path
  (state_dir / "metadata.json").write_text(json.dumps({
    "state_id": state_id,
    "url": url,
    "route": route,
    "aria_snapshot": {"status": "ok", "path": "aria_snapshot.json"},
    "focused_acquisition": {
      "benchmark_state_id": canonical_state,
      "focused_state_name": focused_name,
    },
  }) + "\n", encoding="utf-8")
  (state_dir / "dom.html").write_text(html, encoding="utf-8")
  (state_dir / "aria_snapshot.json").write_text(
    json.dumps({"raw": ax}) + "\n", encoding="utf-8")


def _production_reference_fixture(
  tmp_path: Path,
  *,
  recipe_uses_current_url: bool = False,
  runner_path: str = checkout_runner.CHECKOUT_RUNNER_REPOSITORY_PATH,
) -> tuple[dict, str, Path, dict]:
  contract_path = CONTRACT_ROOT / "co-sem-104.json"
  contract_data = json.loads(contract_path.read_text(encoding="utf-8"))
  approved = contract_data["transition"]["clean"]
  invariant = contract_data["transition"]["clean_invariant"]
  recipe_url = (
    f"{CURRENT_PREVIEW_ORIGIN}/cart"
    if recipe_uses_current_url
    else approved["expected_url"]
  )
  reference_id = "checkout-co-sem-104-clean-portable"
  recipe = {
    "reference_id": reference_id,
    "case_id": "co-sem-104",
    "application": "checkout-flow",
    "clean_profile": CHECKOUT_CLEAN_PROFILE,
    "contract": contract_path.as_posix(),
    "contract_invariant": "clean",
    "requires_contract_declaration": False,
    "source_invariant": {
      "dom_facts": [{
        "path": "testid:route-cart>div[0]>h1[0]>#text[0]",
        "field": "text",
        "value": "Cart",
      }],
      "ax_fragments": ['  - heading "Cart" [level=1]'],
    },
    "reference_invariant": invariant,
    "contract_binding": {
      "dom_fact_paths": [fact["path"] for fact in invariant["dom_facts"]],
      "ax_fragments": list(invariant["ax_fragments"]),
    },
    "output_subdir": reference_id,
    "source": {
      "runner_state": "cart-two-items",
      "focused_state": "cart-source",
      "route": "/cart",
      "canonical_state": "CO-S002",
      "h1": "Cart",
    },
    "trigger": {
      "data_testid": "cart-increment-prod-desk-lamp",
      "text": "+",
      "action_text": "Increase Desk lamp quantity",
    },
    "destination": {
      "focused_state": "cart-destination",
      "route": "/cart",
      "canonical_state": approved["expected_canonical_state"],
      "h1": "Cart",
      "url": recipe_url,
    },
    "_contract_path": contract_path,
  }
  run_dir = tmp_path / reference_id
  source_html = (
    '<html><body><main data-testid="route-cart"><div><h1>Cart</h1></div></main>'
    '</body></html>'
  )
  destination_html = (
    '<html><body><main data-testid="route-cart"><div><h1>Cart</h1></div>'
    '<span data-testid="cart-quantity-prod-desk-lamp">2</span>'
    '<span data-testid="cart-quantity-prod-notebook-set">1</span>'
    '</main></body></html>'
  )
  source_url = f"{CURRENT_PREVIEW_ORIGIN}/cart"
  destination_url = f"{CURRENT_PREVIEW_ORIGIN}/cart"
  _write_reference_state(
    run_dir,
    "state_0000",
    focused_name="cart-source",
    canonical_state="CO-S002",
    url=source_url,
    html=source_html,
    ax='- main:\n  - heading "Cart" [level=1]',
  )
  _write_reference_state(
    run_dir,
    "state_0001",
    focused_name="cart-destination",
    canonical_state=approved["expected_canonical_state"],
    url=destination_url,
    html=destination_html,
    ax="- main:\n" + "\n".join(invariant["ax_fragments"]),
  )
  states = [
    {
      "state_id": "state_0000", "focused_state_name": "cart-source",
      "benchmark_state_id": "CO-S002", "route": "/cart",
    },
    {
      "state_id": "state_0001", "focused_state_name": "cart-destination",
      "benchmark_state_id": approved["expected_canonical_state"], "route": "/cart",
    },
  ]
  (run_dir / "run_metadata.json").write_text(json.dumps({
    "app_name": "checkout-flow",
    "benchmark_name": f"clean-reference-{reference_id}",
    "source_script": "extension/tools/capture_graph_references.py",
    "state_count": 2,
    "transition_count": 1,
    "states": states,
  }) + "\n", encoding="utf-8")
  trigger = {"text": "+", "data_testid": "cart-increment-prod-desk-lamp"}
  (run_dir / "graph.json").write_text(json.dumps({
    "states": ["state_0000", "state_0001"],
    "edges": [{
      "from": "state_0000",
      "to": "state_0001",
      "action": {"primary_trigger": trigger},
    }],
  }) + "\n", encoding="utf-8")
  (run_dir / "transitions.json").write_text("{}\n", encoding="utf-8")
  _write_reference_capture(
    run_dir,
    recipe,
    _fake_run(recipe, runner_path=runner_path),
    None,
    actual_source_url=source_url,
    actual_destination_url=destination_url,
  )
  return {reference_id: recipe}, reference_id, tmp_path, contract_data


@pytest.mark.parametrize("recipe_uses_current_url", [False, True])
def test_real_validate_graph_reference_accepts_verified_preview_portability(
  tmp_path: Path,
  recipe_uses_current_url: bool,
) -> None:
  recipes, reference_id, reference_root, contract_data = _production_reference_fixture(
    tmp_path,
    recipe_uses_current_url=recipe_uses_current_url,
  )

  result = validate_graph_reference(
    recipes,
    reference_id,
    reference_root,
    contract_from_dict(contract_data),
    contract_data,
    require_contract_declaration=False,
  )

  assert result["status"] == Status.PASS.value, result
  assert result["provenance"]["status"] == Status.PASS.value
  assert result["transition"]["url"] == f"{CURRENT_PREVIEW_ORIGIN}/cart"


def test_real_validate_graph_reference_accepts_legacy_windows_runner_path(
  tmp_path: Path,
) -> None:
  recipes, reference_id, reference_root, contract_data = _production_reference_fixture(
    tmp_path,
    runner_path=graph_references.CHECKOUT_LEGACY_WINDOWS_RUNNER_PATH,
  )
  capture_path = reference_root / reference_id / "reference_capture.json"
  original = capture_path.read_bytes()

  result = validate_graph_reference(
    recipes,
    reference_id,
    reference_root,
    contract_from_dict(contract_data),
    contract_data,
    require_contract_declaration=False,
  )

  assert result["status"] == Status.PASS.value, result
  assert result["provenance"]["status"] == Status.PASS.value
  assert result["transition"]["status"] == Status.PASS.value
  assert result["transition"]["url"] == f"{CURRENT_PREVIEW_ORIGIN}/cart"
  assert capture_path.read_bytes() == original


def test_real_validate_graph_reference_rejects_unverified_runtime_port(
  tmp_path: Path,
) -> None:
  recipes, reference_id, reference_root, contract_data = _production_reference_fixture(tmp_path)
  run_dir = reference_root / reference_id
  capture_path = run_dir / "reference_capture.json"
  capture = json.loads(capture_path.read_text(encoding="utf-8"))
  capture["checkout_reference_acquisition"]["actual_destination_url"] = (
    "http://127.0.0.1:4124/cart")
  capture_path.write_text(json.dumps(capture) + "\n", encoding="utf-8")
  metadata_path = run_dir / "states" / "state_0001" / "metadata.json"
  metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
  metadata["url"] = "http://127.0.0.1:4124/cart"
  metadata_path.write_text(json.dumps(metadata) + "\n", encoding="utf-8")

  result = validate_graph_reference(
    recipes,
    reference_id,
    reference_root,
    contract_from_dict(contract_data),
    contract_data,
    require_contract_declaration=False,
  )

  assert result["status"] == Status.FAIL.value
  assert any(
    "destination URL" in error
    for error in result["provenance"]["errors"]
  )


def test_recipe_port_substitution_requires_complete_preview_provenance(
  tmp_path: Path,
) -> None:
  recipes, reference_id, reference_root, contract_data = _production_reference_fixture(
    tmp_path,
    recipe_uses_current_url=True,
  )
  capture_path = reference_root / reference_id / "reference_capture.json"
  capture = json.loads(capture_path.read_text(encoding="utf-8"))
  capture["checkout_reference_acquisition"].pop("verified_preview_origin")
  capture_path.write_text(json.dumps(capture) + "\n", encoding="utf-8")

  with pytest.raises(GraphReferenceError, match="URL differs"):
    validate_graph_reference(
      recipes,
      reference_id,
      reference_root,
      contract_from_dict(contract_data),
      contract_data,
      require_contract_declaration=False,
    )


def test_recipe_cannot_substitute_an_unobserved_local_port(tmp_path: Path) -> None:
  recipes, reference_id, reference_root, contract_data = _production_reference_fixture(tmp_path)
  recipe = recipes[reference_id]
  recipe["destination"]["url"] = "http://127.0.0.1:4999/cart"
  capture_path = reference_root / reference_id / "reference_capture.json"
  capture = json.loads(capture_path.read_text(encoding="utf-8"))
  capture["destination"]["url"] = recipe["destination"]["url"]
  capture_path.write_text(json.dumps(capture) + "\n", encoding="utf-8")

  with pytest.raises(GraphReferenceError, match="URL differs"):
    validate_graph_reference(
      recipes,
      reference_id,
      reference_root,
      contract_from_dict(contract_data),
      contract_data,
      require_contract_declaration=False,
    )


def test_production_destination_comparison_requires_an_independent_reference() -> None:
  result = _compare_destination_to_reference(
    Path("observed"),
    "seeded",
    TransitionSide(
      destination_state="state_0001",
      expected_route="/cart",
      expected_canonical_state="CO-S019",
      trigger={"text": "Increase quantity"},
    ),
    {"status": Status.PASS.value, "destination": "state_0001"},
    None,
  )

  assert result["status"] == Status.INSUFFICIENT_EVIDENCE.value
  assert "independently acquired clean reference" in result["error"]
