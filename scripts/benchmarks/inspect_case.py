from __future__ import annotations

import argparse
import asyncio
import difflib
import json
import sys
from collections.abc import Awaitable, Callable
from pathlib import Path

from playwright.async_api import Page, async_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
  sys.path.insert(0, str(REPO_ROOT))

from scripts.benchmarks.case_metadata import (
  BenchmarkCase,
  CaseConfigurationError,
  CaseMetadataError,
  UnknownBenchmarkCaseError,
  resolve_case,
)
from scripts.benchmarks.checkout.spa_process import (
  CONTROLLED_SUPPORT_ORIGIN,
  CONTROLLED_SUPPORT_RETURNS_URL,
  build_checkout_app,
  find_free_port,
  requires_controlled_support_destination,
  start_controlled_support_server,
  start_vite_preview,
  stop_process,
  wait_for_url,
)


CHECKOUT_APP = "checkout"
CHECKOUT_INITIAL_ROUTE = "/products"
CHECKOUT_PROFILE_GLOBAL = "__ACCESSGRAPH_CHECKOUT_PROFILE__"
CHECKOUT_SUPPORT_ORIGIN_GLOBAL = "__ACCESSGRAPH_CHECKOUT_SUPPORT_ORIGIN__"
VIEWPORT = {"width": 1280, "height": 720}


def main(argv: list[str] | None = None) -> int:
  args = _parse_args(argv)
  try:
    benchmark_case = resolve_case(args.case_id)
  except UnknownBenchmarkCaseError as exc:
    _print_unknown_case(exc)
    return 2
  except CaseMetadataError as exc:
    print(str(exc), file=sys.stderr)
    return 1

  if not benchmark_case.is_launchable:
    _print_non_launchable_case(benchmark_case)
    return 2

  try:
    return launch_case(benchmark_case, skip_build=args.skip_build)
  except KeyboardInterrupt:
    print("\nStopped.")
    return 0
  except CaseMetadataError as exc:
    print(str(exc), file=sys.stderr)
    return 1


def launch_case(benchmark_case: BenchmarkCase, *, skip_build: bool) -> int:
  if benchmark_case.app == CHECKOUT_APP:
    asyncio.run(launch_checkout_case(benchmark_case, skip_build=skip_build))
    return 0

  print(
    f"Benchmark Inspector does not support app {benchmark_case.app!r} yet.",
    file=sys.stderr,
  )
  return 2


async def launch_checkout_case(
  benchmark_case: BenchmarkCase,
  *,
  skip_build: bool,
  wait_for_stop: Callable[[Page], Awaitable[None]] | None = None,
) -> None:
  profile = benchmark_case.executable_profile
  if profile is None:
    raise CaseConfigurationError(
      f"Case {benchmark_case.case_id} has no executable Checkout profile."
    )

  support_server = None
  preview = None
  playwright_manager = None
  playwright = None
  browser = None
  context = None
  try:
    if not skip_build:
      build_checkout_app()

    needs_support_server = requires_controlled_support_destination(profile)
    if needs_support_server:
      support_server = start_controlled_support_server()
      wait_for_url(CONTROLLED_SUPPORT_RETURNS_URL, timeout_seconds=20)

    port = find_free_port()
    preview = start_vite_preview(port=port)
    base_url = f"http://127.0.0.1:{port}"
    initial_url = f"{base_url}{CHECKOUT_INITIAL_ROUTE}"
    wait_for_url(initial_url, timeout_seconds=20)

    print(format_case_summary(benchmark_case, opening_url=initial_url))
    if needs_support_server:
      print(f"Controlled support destination: {CONTROLLED_SUPPORT_RETURNS_URL}")

    playwright_manager = async_playwright()
    playwright = await playwright_manager.start()
    browser = await playwright.chromium.launch(headless=False)
    context = await browser.new_context(viewport=VIEWPORT)
    await context.add_init_script(
      f"window[{json.dumps(CHECKOUT_PROFILE_GLOBAL)}] = {json.dumps(profile)};"
    )
    if needs_support_server:
      await context.add_init_script(
        f"window[{json.dumps(CHECKOUT_SUPPORT_ORIGIN_GLOBAL)}] = "
        f"{json.dumps(CONTROLLED_SUPPORT_ORIGIN)};"
      )
    page = await context.new_page()
    await page.goto(initial_url, wait_until="networkidle")
    print("Browser opened. Press Ctrl+C to stop.")
    if wait_for_stop is None:
      await _wait_until_stopped()
    else:
      await wait_for_stop(page)
  finally:
    if context is not None:
      await context.close()
    if browser is not None:
      await browser.close()
    if playwright is not None:
      await playwright.stop()
    if preview is not None:
      stop_process(preview)
    if support_server is not None:
      stop_process(support_server)


def format_case_summary(benchmark_case: BenchmarkCase, *, opening_url: str) -> str:
  profile = benchmark_case.executable_profile or "(none)"
  return "\n".join(
    [
      f"Case: {benchmark_case.case_id}",
      f"Type: {benchmark_case.violation_type}",
      f"Status: {benchmark_case.status}",
      f"Tier: {benchmark_case.tier}",
      f"Evidence state: {benchmark_case.evidence_state}",
      f"Profile: {profile}",
      "",
      "Baseline:",
      benchmark_case.baseline,
      "",
      "Mutation:",
      benchmark_case.mutation,
      "",
      "Why unambiguous:",
      benchmark_case.why_unambiguous,
      "",
      "Interaction path:",
      benchmark_case.interaction_path or "Products page (initial state)",
      "",
      "Opening:",
      opening_url,
    ]
  )


async def _wait_until_stopped() -> None:
  while True:
    await asyncio.sleep(3600)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
  parser = argparse.ArgumentParser(
    description="Open an implemented benchmark case in a headed local SPA browser."
  )
  parser.add_argument("case_id", help="Benchmark case ID, for example co-sem-052.")
  parser.add_argument(
    "--skip-build",
    action="store_true",
    help="Use the existing Checkout dist output instead of running npm run build.",
  )
  return parser.parse_args(argv)


def _print_unknown_case(exc: UnknownBenchmarkCaseError) -> None:
  print(f"Unknown benchmark case: {exc.case_id}", file=sys.stderr)
  matches = difflib.get_close_matches(exc.case_id, exc.available_case_ids, n=3)
  if matches:
    print(f"Did you mean: {', '.join(matches)}", file=sys.stderr)


def _print_non_launchable_case(benchmark_case: BenchmarkCase) -> None:
  print(
    f"Case {benchmark_case.case_id} exists but is not launchable yet.",
    file=sys.stderr,
  )
  print(f"Status: {benchmark_case.status}", file=sys.stderr)
  if benchmark_case.executable_profile is None:
    print("No executable benchmark profile is available.", file=sys.stderr)
  else:
    print(
      f"Executable profile {benchmark_case.executable_profile!r} exists, "
      "but the tracker status is not implemented/accepted.",
      file=sys.stderr,
    )


if __name__ == "__main__":
  raise SystemExit(main())
