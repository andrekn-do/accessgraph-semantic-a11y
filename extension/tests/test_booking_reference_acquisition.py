from __future__ import annotations

import asyncio
import errno
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from extension.tools import booking_reference_acquisition as acquisition
from extension.tools import graph_references


EXPECTED_V1_REFERENCE_IDS = [
  "booking-bs-sem-115-clean-schedule",
  "booking-bs-sem-115-clean-services",
  "booking-bs-sem-124-clean-confirmation",
  "booking-bs-sem-124-clean-details",
]

EXPECTED_V2_REFERENCE_IDS = [
  "booking-bs-sem-115-clean-schedule-historical-v2",
  "booking-bs-sem-115-clean-services-historical-v2",
  "booking-bs-sem-124-clean-confirmation-historical-v2",
  "booking-bs-sem-124-clean-details-historical-v2",
]


def _symlink_or_skip(
  target: Path,
  link: Path,
  *,
  target_is_directory: bool = False,
) -> None:
  try:
    os.symlink(target, link, target_is_directory=target_is_directory)
  except NotImplementedError as exc:
    pytest.skip(f"Python does not implement symlink creation: {exc}")
  except OSError as exc:
    if exc.errno in {errno.EACCES, errno.EPERM, errno.ENOTSUP} or (
      getattr(exc, "winerror", None) == 1314
    ):
      pytest.skip(f"filesystem or account cannot create test symlinks: {exc}")
    raise


def _create_source(tmp_path: Path) -> tuple[Path, list[str]]:
  source = tmp_path / "historical-source"
  application = source / acquisition.APPLICATION_RELATIVE_PATH
  relative_files = [
    "package.json",
    "package-lock.json",
    "src/benchmark/effects.js",
    "src/benchmark/subjects.js",
    "src/benchmark/profiles.js",
  ]
  for relative in relative_files:
    path = application / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"fixture:{relative}\n", encoding="utf-8")
  return source, [
    (acquisition.APPLICATION_RELATIVE_PATH / relative).as_posix()
    for relative in relative_files
  ]


def _git_fixture(
  source: Path,
  tracked: list[str],
  *,
  commit: str = acquisition.HISTORICAL_REPOSITORY_COMMIT,
  subtree: str = acquisition.HISTORICAL_BOOKING_SUBTREE,
  status: str = "",
):
  def run_git(root: Path, *args: str) -> str:
    assert root == source.resolve()
    if args == ("rev-parse", "--show-toplevel"):
      return str(source.resolve())
    if args == ("rev-parse", "--is-inside-work-tree"):
      return "true"
    if args == ("rev-parse", "HEAD"):
      return commit
    if args == ("rev-parse", "HEAD^{tree}"):
      return "1" * 40
    if args == (
      "rev-parse",
      f"HEAD:{acquisition.APPLICATION_RELATIVE_PATH.as_posix()}",
    ):
      return subtree
    if args[:4] == (
      "status",
      "--porcelain=v1",
      "--untracked-files=all",
      "--",
    ):
      return status
    if args[:3] == ("ls-files", "-z", "--"):
      return "\0".join(tracked) + "\0"
    raise AssertionError(f"unexpected Git call: {args!r}")

  return run_git


def _dependencies(_: Path) -> dict[str, Any]:
  return {
    "schema_version": "fixture-dependencies-v1",
    "complete": True,
    "node": {"path": "C:/fixture/node.exe", "sha256": "1" * 64},
    "frontend": {
      "vite": {"path": "C:/fixture/vite.js", "sha256": "2" * 64},
    },
    "playwright_runtime": {"sha256": "3" * 64},
    "chromium": {"path": "C:/fixture/chromium.exe", "sha256": "4" * 64},
  }


def _workspace_acl(
  path: Path,
  *,
  require_inherited: bool = False,
) -> dict[str, Any]:
  return {
    "schema_version": "fixture-protected-workspace-acl-v1",
    "path": str(path.resolve(strict=True)),
    "require_inherited": require_inherited,
  }


def _tooling() -> dict[str, Any]:
  return {
    "schema_version": "fixture-tooling-v1",
    "complete": True,
    "repository_commit": "2" * 40,
    "repository_tree": "3" * 40,
    "files": [],
  }


def _original_package() -> dict[str, str]:
  return dict(acquisition.ORIGINAL_V1_IDENTITIES)


def _preflight(source: Path, output: Path) -> acquisition.AcquisitionPreflight:
  return acquisition.preflight(
    source,
    output,
    dependency_checker=_dependencies,
    tooling_checker=_tooling,
    original_package_checker=_original_package,
  )


def _preflight_fixture(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
  **git_overrides: Any,
) -> tuple[Path, Path]:
  source, tracked = _create_source(tmp_path)
  monkeypatch.setattr(
    acquisition,
    "_run_git",
    _git_fixture(source, tracked, **git_overrides),
  )
  monkeypatch.setattr(acquisition, "_protected_workspace_acl", _workspace_acl)
  output = tmp_path / "new-package"
  return source, output


def _tool_git_fixture(
  root: Path,
  relative: str,
  committed: bytes,
  *,
  status: str = "",
  live_blob: str = "a" * 40,
  head_blob: str = "a" * 40,
):
  def run_git(actual_root: Path, *args: str) -> str:
    assert actual_root == root
    if args[:4] == (
      "status",
      "--porcelain=v1",
      "--untracked-files=all",
      "--",
    ):
      return status
    if args == ("ls-files", "--error-unmatch", "--", relative):
      return relative
    if args == ("rev-parse", f"HEAD:{relative}"):
      return head_blob
    if args == ("hash-object", "--", relative):
      return live_blob
    if args == ("ls-tree", "HEAD", "--", relative):
      return f"100644 blob {head_blob}\t{relative}"
    if args == ("rev-parse", "HEAD"):
      return "b" * 40
    if args == ("rev-parse", "HEAD^{tree}"):
      return "c" * 40
    raise AssertionError(f"unexpected Git call: {args!r}")

  def run_git_bytes(actual_root: Path, *args: str) -> bytes:
    assert actual_root == root
    assert args == ("cat-file", "blob", head_blob)
    return committed

  return run_git, run_git_bytes


def _make_junction(link: Path, target: Path) -> None:
  result = subprocess.run(
    ["cmd", "/c", "mklink", "/J", str(link), str(target)],
    check=False,
    capture_output=True,
    text=True,
  )
  if result.returncode != 0:
    pytest.skip(
      "Windows junction creation is unavailable: "
      + (result.stderr or result.stdout).strip()
    )


def _set_protected_workspace_acl(path: Path) -> None:
  if os.name != "nt":
    pytest.skip("Windows ACL test requires Windows")
  current_sid = acquisition._windows_current_user_sid()
  result = subprocess.run(
    [
      "icacls.exe",
      str(path),
      "/inheritance:r",
      "/grant:r",
      f"*{current_sid}:(OI)(CI)F",
      f"*{acquisition.WINDOWS_SYSTEM_SID}:(OI)(CI)F",
      f"*{acquisition.WINDOWS_ADMINISTRATORS_SID}:(OI)(CI)F",
    ],
    check=False,
    capture_output=True,
    text=True,
  )
  assert result.returncode == 0, result.stderr or result.stdout


def test_cli_requires_explicit_source_and_output() -> None:
  parser = acquisition.build_argument_parser()
  with pytest.raises(SystemExit):
    parser.parse_args([])
  with pytest.raises(SystemExit):
    parser.parse_args(["--source-repo-root", "C:/source"])
  with pytest.raises(SystemExit):
    parser.parse_args(["--output-package-root", "C:/output"])

  options = {option for action in parser._actions for option in action.option_strings}
  assert "--source-repo-root" in options
  assert "--output-package-root" in options
  assert not any("commit" in option or "tree" in option for option in options)


def test_preflight_accepts_only_the_fixed_clean_historical_source(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  source, output = _preflight_fixture(tmp_path, monkeypatch)
  result = _preflight(source, output)

  assert result.source_repo_root == source.resolve()
  assert result.output_package_root == output.resolve(strict=False)
  assert result.source_provenance["repository_commit"] == (
    acquisition.HISTORICAL_REPOSITORY_COMMIT
  )
  assert result.source_provenance["application_subtree"] == (
    acquisition.HISTORICAL_BOOKING_SUBTREE
  )
  assert result.source_provenance["tracked_source_worktree_clean"] is True
  assert not output.exists()


@pytest.mark.parametrize(
  ("override", "message"),
  [
    ({"commit": "0" * 40}, "historical source HEAD"),
    ({"subtree": "2" * 40}, "Booking source tree"),
    ({"status": " M benchmarks/local-spas/booking-scheduler/src/App.jsx"},
     "application source is not clean"),
  ],
)
def test_preflight_rejects_source_identity_or_cleanliness_mismatch(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
  override: dict[str, str],
  message: str,
) -> None:
  source, output = _preflight_fixture(tmp_path, monkeypatch, **override)
  with pytest.raises(acquisition.BookingReferenceAcquisitionError, match=message):
    _preflight(source, output)
  assert not output.exists()


def test_preflight_rejects_non_repository_source(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  source, _ = _create_source(tmp_path)

  def fail_git(*_: Any) -> str:
    raise acquisition.BookingReferenceAcquisitionError("not a Git worktree")

  monkeypatch.setattr(acquisition, "_run_git", fail_git)
  with pytest.raises(acquisition.BookingReferenceAcquisitionError, match="Git worktree"):
    _preflight(source, tmp_path / "new-package")


def test_preflight_rejects_missing_application_root(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  source, tracked = _create_source(tmp_path)
  shutil.rmtree(source / acquisition.APPLICATION_RELATIVE_PATH)
  monkeypatch.setattr(acquisition, "_run_git", _git_fixture(source, tracked))
  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="application is incomplete",
  ):
    _preflight(source, tmp_path / "new-package")


def test_dependency_provenance_rejects_missing_dependency(tmp_path: Path) -> None:
  application = tmp_path / "application"
  application.mkdir()
  (application / "package.json").write_text("{}\n", encoding="utf-8")
  (application / "package-lock.json").write_text("{}\n", encoding="utf-8")
  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="frontend dependency is unavailable",
  ):
    acquisition._dependency_provenance(application)


def test_dependency_provenance_rejects_vite_lock_mismatch(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  application = tmp_path / "application"
  vite_root = application / "node_modules/vite"
  (vite_root / "bin").mkdir(parents=True)
  (application / "package.json").write_text("{}\n", encoding="utf-8")
  (application / "package-lock.json").write_text(
    json.dumps({"packages": {"node_modules/vite": {"version": "1.0.0"}}}),
    encoding="utf-8",
  )
  (vite_root / "package.json").write_text(
    json.dumps({"version": "2.0.0"}),
    encoding="utf-8",
  )
  (vite_root / "bin/vite.js").write_text("// fixture\n", encoding="utf-8")
  node = tmp_path / "node.exe"
  node.write_bytes(b"node")
  monkeypatch.setattr(acquisition.shutil, "which", lambda _: str(node))
  monkeypatch.setattr(acquisition, "_run_version", lambda *_: "v1.0.0")
  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="does not match package-lock",
  ):
    acquisition._dependency_provenance(application)


def test_protected_workspace_acl_and_package_inheritance(
  tmp_path: Path,
) -> None:
  workspace = tmp_path / "protected-acquisition-workspace"
  workspace.mkdir()
  _set_protected_workspace_acl(workspace)

  workspace_acl = acquisition._protected_workspace_acl(workspace)
  assert workspace_acl["current_user_sid"] == (
    acquisition._windows_current_user_sid()
  )

  package = workspace / "new-package"
  package.mkdir()
  package_acl = acquisition._protected_workspace_acl(
    package,
    require_inherited=True,
  )
  assert package_acl["owner_sid"] in {
    package_acl["current_user_sid"],
    acquisition.WINDOWS_SYSTEM_SID,
    acquisition.WINDOWS_ADMINISTRATORS_SID,
  }


def test_unprotected_workspace_acl_is_rejected(tmp_path: Path) -> None:
  workspace = tmp_path / "unprotected-acquisition-workspace"
  workspace.mkdir()
  _set_protected_workspace_acl(workspace)
  result = subprocess.run(
    [
      "icacls.exe",
      str(workspace),
      "/grant",
      "*S-1-5-32-545:(OI)(CI)M",
    ],
    check=False,
    capture_output=True,
    text=True,
  )
  assert result.returncode == 0, result.stderr or result.stdout
  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="untrusted SID",
  ):
    acquisition._protected_workspace_acl(workspace)


def test_workspace_acl_must_be_protected_from_parent_inheritance() -> None:
  current_sid = "S-1-5-21-1000"
  trusted = (
    current_sid,
    acquisition.WINDOWS_SYSTEM_SID,
    acquisition.WINDOWS_ADMINISTRATORS_SID,
  )
  acl = {
    "current_user_sid": current_sid,
    "owner_sid": current_sid,
    "dacl_protected": False,
    "aces": [
      {
        "type": "allow",
        "sid": sid,
        "mask": 0x10000000,
        "flags": 0x03,
      }
      for sid in trusted
    ],
  }

  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="protected from parent inheritance",
  ):
    acquisition._validate_protected_workspace_acl(acl)


def test_vite_runtime_provenance_binds_installed_dependency_closure(
  tmp_path: Path,
) -> None:
  application = tmp_path / "application"
  vite = application / "node_modules/vite"
  alpha = application / "node_modules/alpha"
  beta = alpha / "node_modules/beta"
  unrelated = application / "node_modules/unrelated"
  for package, name, version in (
    (vite, "vite", "1.0.0"),
    (alpha, "alpha", "2.0.0"),
    (beta, "beta", "3.0.0"),
    (unrelated, "unrelated", "9.0.0"),
  ):
    package.mkdir(parents=True)
    (package / "package.json").write_text(
      json.dumps({"name": name, "version": version}) + "\n",
      encoding="utf-8",
    )
  (vite / "bin").mkdir()
  (vite / "dist/node").mkdir(parents=True)
  (vite / "bin/vite.js").write_text(
    "import '../dist/node/cli.js'\n",
    encoding="utf-8",
  )
  vite_cli = vite / "dist/node/cli.js"
  vite_cli.write_text("// actual Vite execution code\n", encoding="utf-8")
  (alpha / "index.js").write_text("// alpha\n", encoding="utf-8")
  (beta / "index.js").write_text("// beta\n", encoding="utf-8")
  (unrelated / "index.js").write_text("// unrelated\n", encoding="utf-8")

  lock_data = {
    "lockfileVersion": 3,
    "packages": {
      "node_modules/vite": {
        "version": "1.0.0",
        "dependencies": {"alpha": "2.0.0"},
        "optionalDependencies": {"missing-optional": "1.0.0"},
      },
      "node_modules/alpha": {
        "version": "2.0.0",
        "dependencies": {"beta": "3.0.0"},
      },
      "node_modules/alpha/node_modules/beta": {"version": "3.0.0"},
      "node_modules/unrelated": {"version": "9.0.0"},
    },
  }
  package_lock = application / "package-lock.json"
  package_lock.write_text(json.dumps(lock_data) + "\n", encoding="utf-8")

  provenance = acquisition._vite_runtime_provenance(
    application,
    lock_data,
    package_lock,
  )
  assert provenance["vite_package"]["name"] == "vite"
  assert [
    package["name"] for package in provenance["runtime_dependencies"]
  ] == ["alpha", "beta"]
  assert provenance["runtime_dependency_count"] == 2
  assert all(
    package["name"] != "unrelated"
    for package in provenance["runtime_dependencies"]
  )
  initial_tree = provenance["vite_package"]["installed_package_tree_sha256"]
  vite_cli.write_text("// substituted Vite execution code\n", encoding="utf-8")
  changed = acquisition._vite_runtime_provenance(
    application,
    lock_data,
    package_lock,
  )
  assert changed["vite_package"]["installed_package_tree_sha256"] != initial_tree
  assert changed["runtime_closure_sha256"] != provenance["runtime_closure_sha256"]


def test_preflight_rejects_existing_or_overlapping_output(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  source, _ = _preflight_fixture(tmp_path, monkeypatch)
  existing = tmp_path / "existing"
  existing.mkdir()
  with pytest.raises(acquisition.BookingReferenceAcquisitionError, match="already exists"):
    _preflight(source, existing)

  with pytest.raises(acquisition.BookingReferenceAcquisitionError, match="overlaps"):
    _preflight(source, source / "generated-package")

  maintained_output = acquisition.TOOL_REPOSITORY_ROOT / "generated-package"
  with pytest.raises(acquisition.BookingReferenceAcquisitionError, match="maintained"):
    _preflight(source, maintained_output)


def test_preflight_rejects_original_v1_package_identity(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  source, _ = _preflight_fixture(tmp_path, monkeypatch)
  output = tmp_path / acquisition.ORIGINAL_V1_PACKAGE_ID
  with pytest.raises(acquisition.BookingReferenceAcquisitionError, match="v1 package"):
    _preflight(source, output)


def test_preflight_checks_tooling_before_creating_output(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  source, output = _preflight_fixture(tmp_path, monkeypatch)

  def reject_tooling() -> dict[str, Any]:
    raise acquisition.BookingReferenceAcquisitionError("tooling is not committed")

  with pytest.raises(acquisition.BookingReferenceAcquisitionError, match="tooling"):
    acquisition.preflight(
      source,
      output,
      dependency_checker=_dependencies,
      tooling_checker=reject_tooling,
      original_package_checker=_original_package,
    )
  assert not output.exists()


@pytest.mark.parametrize(
  "relative",
  [
    "scripts/benchmarks/booking/spa_process.py",
    "scripts/benchmarks/booking/runner.py",
    "extension/tools/graph_references.py",
  ],
)
def test_tooling_provenance_rejects_dirty_execution_files(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
  relative: str,
) -> None:
  path = tmp_path / relative
  path.parent.mkdir(parents=True)
  path.write_bytes(b"committed\n")
  run_git, run_git_bytes = _tool_git_fixture(
    tmp_path,
    relative,
    path.read_bytes(),
    status=f" M {relative}",
  )
  monkeypatch.setattr(acquisition, "TOOL_REPOSITORY_ROOT", tmp_path)
  monkeypatch.setattr(acquisition, "REPOSITORY_TOOL_PATHS", (relative,))
  monkeypatch.setattr(acquisition, "REPOSITORY_MODULE_ORIGINS", {})
  monkeypatch.setattr(acquisition, "_run_git", run_git)
  monkeypatch.setattr(acquisition, "_run_git_bytes", run_git_bytes)
  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="not committed and clean",
  ):
    acquisition._tooling_provenance()


def test_tooling_provenance_rejects_wrong_blob_or_sha256(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  relative = "scripts/benchmarks/booking/spa_process.py"
  path = tmp_path / relative
  path.parent.mkdir(parents=True)
  path.write_bytes(b"working\n")
  monkeypatch.setattr(acquisition, "TOOL_REPOSITORY_ROOT", tmp_path)
  monkeypatch.setattr(acquisition, "REPOSITORY_TOOL_PATHS", (relative,))
  monkeypatch.setattr(acquisition, "REPOSITORY_MODULE_ORIGINS", {})

  run_git, run_git_bytes = _tool_git_fixture(
    tmp_path,
    relative,
    b"committed\n",
    live_blob="d" * 40,
  )
  monkeypatch.setattr(acquisition, "_run_git", run_git)
  monkeypatch.setattr(acquisition, "_run_git_bytes", run_git_bytes)
  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="differs from committed HEAD",
  ):
    acquisition._tooling_provenance()

  run_git, run_git_bytes = _tool_git_fixture(
    tmp_path,
    relative,
    b"committed\n",
  )
  monkeypatch.setattr(acquisition, "_run_git", run_git)
  monkeypatch.setattr(acquisition, "_run_git_bytes", run_git_bytes)
  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="SHA-256 differs",
  ):
    acquisition._tooling_provenance()


def test_tooling_provenance_rejects_missing_execution_file(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  relative = "scripts/benchmarks/booking/spa_process.py"
  run_git, run_git_bytes = _tool_git_fixture(tmp_path, relative, b"")
  monkeypatch.setattr(acquisition, "TOOL_REPOSITORY_ROOT", tmp_path)
  monkeypatch.setattr(acquisition, "REPOSITORY_TOOL_PATHS", (relative,))
  monkeypatch.setattr(acquisition, "REPOSITORY_MODULE_ORIGINS", {})
  monkeypatch.setattr(acquisition, "_run_git", run_git)
  monkeypatch.setattr(acquisition, "_run_git_bytes", run_git_bytes)
  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="missing or unsafe",
  ):
    acquisition._tooling_provenance()


def test_tooling_inventory_covers_complete_capture_execution_path() -> None:
  required = {
    "extension/tools/booking_reference_acquisition.py",
    "scripts/benchmarks/booking/runner.py",
    "scripts/benchmarks/booking/spa_process.py",
    "extension/tools/graph_references.py",
    "src/crawler/state/focused_run.py",
    "src/crawler/state/state_extractor.py",
    "src/crawler/evidence/extractor.py",
    "src/crawler/evidence/browser_accessibility_context_extractor.js",
  }
  assert required <= set(acquisition.REPOSITORY_TOOL_PATHS)
  assert len(acquisition.REPOSITORY_TOOL_PATHS) == len(
    set(acquisition.REPOSITORY_TOOL_PATHS)
  )
  python_paths = {
    path for path in acquisition.REPOSITORY_TOOL_PATHS
    if path.endswith(".py")
  }
  assert set(acquisition.REPOSITORY_MODULE_ORIGINS.values()) == python_paths


def test_original_v1_package_integrity_is_reverified() -> None:
  assert acquisition._verify_original_v1_package() == (
    acquisition.ORIGINAL_V1_IDENTITIES
  )


@pytest.mark.parametrize(
  ("section", "field", "replacement"),
  [
    ("node", "sha256", "a" * 64),
    ("frontend.vite", "sha256", "b" * 64),
    ("playwright_runtime", "sha256", "c" * 64),
    ("chromium", "sha256", "d" * 64),
  ],
)
def test_revalidation_rejects_runtime_or_dependency_substitution(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
  section: str,
  field: str,
  replacement: str,
) -> None:
  source, output = _preflight_fixture(tmp_path, monkeypatch)
  checked = _preflight(source, output)
  changed = json.loads(json.dumps(checked.dependency_provenance))
  target = changed
  for part in section.split("."):
    target = target[part]
  target[field] = replacement
  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="dependency identity changed",
  ):
    acquisition._revalidate_preflight(
      checked,
      source_checker=lambda _: checked.source_provenance,
      tooling_checker=lambda: checked.tooling_provenance,
      dependency_checker=lambda _: changed,
      original_package_checker=_original_package,
    )


def test_revalidation_rejects_incomplete_dependency_inventory(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  source, output = _preflight_fixture(tmp_path, monkeypatch)
  checked = _preflight(source, output)
  changed = json.loads(json.dumps(checked.dependency_provenance))
  changed["complete"] = False
  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="dependency identity changed",
  ):
    acquisition._revalidate_preflight(
      checked,
      source_checker=lambda _: checked.source_provenance,
      tooling_checker=lambda: checked.tooling_provenance,
      dependency_checker=lambda _: changed,
      original_package_checker=_original_package,
    )


def test_chromium_launch_uses_verified_executable_without_launching(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  installation_root = tmp_path / "chromium-installation"
  executable = installation_root / "chrome.exe"
  installation_root.mkdir()
  executable.write_bytes(b"verified chromium fixture")
  chromium = {
    **acquisition._file_identity(executable),
    "version": "fixture-version",
    "installation": acquisition._directory_tree_provenance(installation_root),
  }

  options = acquisition._chromium_launch_options({"chromium": chromium})
  assert options == {
    "headless": True,
    "executable_path": str(executable.resolve()),
  }

  observed: dict[str, Any] = {}

  class Browser:
    async def close(self) -> None:
      observed["closed"] = True

  class Chromium:
    async def launch(self, **options: Any) -> Browser:
      observed["options"] = options
      return Browser()

  class Playwright:
    chromium = Chromium()

    async def __aenter__(self) -> Playwright:
      return self

    async def __aexit__(self, *_: Any) -> None:
      return None

  monkeypatch.setattr(
    "playwright.async_api.async_playwright",
    lambda: Playwright(),
  )
  asyncio.run(acquisition._capture(
    "http://127.0.0.1:4173",
    tmp_path / "references",
    [],
    {"chromium": chromium},
  ))
  assert observed == {"options": options, "closed": True}

  executable.write_bytes(b"substituted chromium fixture")
  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="executable changed",
  ):
    acquisition._chromium_launch_options({"chromium": chromium})


def test_preflight_rejects_symlinked_output_parent(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  source, _ = _preflight_fixture(tmp_path, monkeypatch)
  real_parent = tmp_path / "real-parent"
  real_parent.mkdir()
  linked_parent = tmp_path / "linked-parent"
  _symlink_or_skip(real_parent, linked_parent, target_is_directory=True)
  with pytest.raises(acquisition.BookingReferenceAcquisitionError, match="symlink"):
    _preflight(source, linked_parent / "new-package")


def test_actual_acquisition_rejects_parent_replaced_by_windows_junction(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  if os.name != "nt":
    pytest.skip("Windows junction test requires Windows")
  source, _ = _preflight_fixture(tmp_path, monkeypatch)
  output_parent = tmp_path / "output-parent"
  output_parent.mkdir()
  output = output_parent / "new-package"
  checked = _preflight(source, output)
  output_parent.rmdir()
  _make_junction(output_parent, acquisition.TOOL_REPOSITORY_ROOT)
  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="symlink or junction",
  ):
    acquisition._reserve_output_package(checked)
  assert not (acquisition.TOOL_REPOSITORY_ROOT / output.name).exists()


def test_output_parent_is_locked_or_identity_change_is_detected_during_reservation(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  if os.name != "nt":
    pytest.skip("Windows reservation-handle test requires Windows")
  source, _ = _preflight_fixture(tmp_path, monkeypatch)
  output_parent = tmp_path / "output-parent"
  output_parent.mkdir()
  output = output_parent / "new-package"
  checked = _preflight(source, output)
  moved_parent = tmp_path / "moved-parent"
  replacement_succeeded = False

  def replace_parent() -> None:
    nonlocal replacement_succeeded
    try:
      output_parent.rename(moved_parent)
    except PermissionError:
      return
    replacement_succeeded = True
    output_parent.mkdir()

  try:
    reservation = acquisition._reserve_output_package(
      checked,
      before_create_hook=replace_parent,
    )
  except acquisition.BookingReferenceAcquisitionError as exc:
    assert replacement_succeeded
    assert "identity changed" in str(exc)
  else:
    assert not replacement_succeeded
    reservation.close()
    output.rmdir()


def test_output_creation_collision_fails_without_overwrite(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  if os.name != "nt":
    pytest.skip("Windows reservation-handle test requires Windows")
  source, _ = _preflight_fixture(tmp_path, monkeypatch)
  output_parent = tmp_path / "output-parent"
  output_parent.mkdir()
  output = output_parent / "new-package"
  checked = _preflight(source, output)

  def create_collision() -> None:
    output.mkdir()
    (output / "owner.txt").write_text("other process\n", encoding="utf-8")

  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="created after validation",
  ):
    acquisition._reserve_output_package(
      checked,
      before_create_hook=create_collision,
    )
  assert (output / "owner.txt").read_text(encoding="utf-8") == "other process\n"


def test_reserved_package_root_replacement_is_rejected_before_first_write(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  if os.name != "nt":
    pytest.skip("Windows junction test requires Windows")
  source, _ = _preflight_fixture(tmp_path, monkeypatch)
  output_parent = tmp_path / "output-parent"
  output_parent.mkdir()
  output = output_parent / "new-package"
  checked = _preflight(source, output)
  probe_target = tmp_path / "junction-probe-target"
  probe_target.mkdir()
  probe_link = tmp_path / "junction-probe"
  _make_junction(probe_link, probe_target)
  probe_link.rmdir()

  def replace_package_root() -> None:
    output.rmdir()
    result = subprocess.run(
      [
        "cmd", "/c", "mklink", "/J",
        str(output), str(acquisition.TOOL_REPOSITORY_ROOT),
      ],
      check=False,
      capture_output=True,
      text=True,
    )
    assert result.returncode == 0, result.stderr or result.stdout

  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="reparse point",
  ):
    acquisition._reserve_output_package(
      checked,
      after_create_hook=replace_package_root,
    )
  assert not (acquisition.TOOL_REPOSITORY_ROOT / "payload").exists()


def test_nonempty_package_root_substitution_is_rejected_before_first_write(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  if os.name != "nt":
    pytest.skip("Windows reservation-handle test requires Windows")
  source, _ = _preflight_fixture(tmp_path, monkeypatch)
  output_parent = tmp_path / "output-parent"
  output_parent.mkdir()
  output = output_parent / "new-package"
  checked = _preflight(source, output)

  def substitute_package_root() -> None:
    output.rmdir()
    output.mkdir()
    (output / "owner.txt").write_text("replacement\n", encoding="utf-8")

  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="populated before the first trusted write",
  ):
    acquisition._reserve_output_package(
      checked,
      after_create_hook=substitute_package_root,
    )
  assert (output / "owner.txt").read_text(encoding="utf-8") == "replacement\n"


def test_matching_context_recipes_preserve_logical_reference_ids() -> None:
  recipes = acquisition.acquisition_recipes()
  assert [recipe["workflow_selector"] for recipe in recipes] == (
    EXPECTED_V1_REFERENCE_IDS
  )
  assert [recipe["reference_id"] for recipe in recipes] == EXPECTED_V2_REFERENCE_IDS
  assert [recipe["output_subdir"] for recipe in recipes] == (
    EXPECTED_V2_REFERENCE_IDS
  )
  assert set(EXPECTED_V1_REFERENCE_IDS).isdisjoint(EXPECTED_V2_REFERENCE_IDS)
  assert [recipe["case_id"] for recipe in recipes] == [
    "bs-sem-115",
    "bs-sem-115",
    "bs-sem-124",
    "bs-sem-124",
  ]
  assert {recipe["source"]["runner_state"] for recipe in recipes} == {"review"}
  assert {recipe["source"]["route"] for recipe in recipes} == {"/review"}
  assert {recipe["source"]["canonical_state"] for recipe in recipes} == {"BS-S004"}
  assert [recipe["trigger"]["data_testid"] for recipe in recipes] == [
    "change-appointment",
    "change-service",
    "confirm-booking",
    "edit-details",
  ]
  assert [recipe["destination"]["route"] for recipe in recipes] == [
    "/schedule",
    "/services",
    "/confirmation",
    "/details",
  ]
  assert all(recipe["clean_profile"] == "booking-clean" for recipe in recipes)


def test_v2_reference_ids_do_not_inherit_v1_approvals() -> None:
  approval_root = (
    acquisition.TOOL_REPOSITORY_ROOT
    / "extension/artifact_validation/review-evidence/booking-14-contract-recovery"
    / "batch-c/reference-authoritative-approval"
  )
  approved_reference_ids = {
    json.loads(path.read_text(encoding="utf-8"))["reference"]["reference_id"]
    for path in approval_root.glob("*-authoritative-approval.json")
  }
  plan = json.loads(
    (
      acquisition.TOOL_REPOSITORY_ROOT
      / "extension/artifact_validation/current-policy-validation-plan.json"
    ).read_text(encoding="utf-8")
  )
  active_reference_ids = {
    reference_id
    for source in plan["reference_sources"]
    for reference_id in source["references"]
  }
  assert approved_reference_ids == set(EXPECTED_V1_REFERENCE_IDS)
  assert set(EXPECTED_V2_REFERENCE_IDS).isdisjoint(approved_reference_ids)
  assert set(EXPECTED_V2_REFERENCE_IDS).isdisjoint(active_reference_ids)


def test_workflow_selector_cannot_control_or_substitute_output_identity() -> None:
  recipes = json.loads(json.dumps(acquisition.acquisition_recipes()))
  recipes[0]["reference_id"], recipes[1]["reference_id"] = (
    recipes[1]["reference_id"],
    recipes[0]["reference_id"],
  )
  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="wrong v2 reference id",
  ):
    acquisition._validate_recipe_identities(recipes)

  recipes = json.loads(json.dumps(acquisition.acquisition_recipes()))
  recipes[0]["output_subdir"] = recipes[0]["workflow_selector"]
  with pytest.raises(
    acquisition.BookingReferenceAcquisitionError,
    match="wrong output directory",
  ):
    acquisition._validate_recipe_identities(recipes)


def test_packaged_driver_contract_uses_only_required_path() -> None:
  assert acquisition.DRIVER_PACKAGE_PATH == "payload/acquisition_driver.py"
  assert acquisition.DRIVER_PACKAGE_PATH != (
    "payload/booking_reference_acquisition.py"
  )


def test_seal_package_writes_canonical_inventory(
  tmp_path: Path,
) -> None:
  package = tmp_path / "package-v2"
  payload = package / "payload"
  payload.mkdir(parents=True)
  (package / "README.md").write_text("package\n", encoding="utf-8")
  (payload / "example.json").write_text("{}\n", encoding="utf-8")
  driver_copy = package / acquisition.DRIVER_PACKAGE_PATH
  driver_copy.parent.mkdir(parents=True, exist_ok=True)
  shutil.copyfile(Path(acquisition.__file__).resolve(), driver_copy)
  provenance_path = package / acquisition.TOOLING_PROVENANCE_PACKAGE_PATH
  acquisition._write_json(provenance_path, {"complete": True})
  source = {
    "repository_commit": acquisition.HISTORICAL_REPOSITORY_COMMIT,
    "repository_tree": "1" * 40,
    "application_subtree": acquisition.HISTORICAL_BOOKING_SUBTREE,
  }
  tooling = {"repository_commit": "2" * 40, "repository_tree": "3" * 40}
  expected_entries = acquisition._package_files(package)

  manifest = acquisition._seal_package(
    package,
    recipes=acquisition.acquisition_recipes(),
    source_provenance=source,
    tooling_provenance=tooling,
  )

  tree = (package / "package-tree.txt").read_bytes()
  expected_tree = "".join(
    f"{entry['path']}\t{entry['sha256']}\t{entry['size']}\n"
    for entry in expected_entries
  ).encode("utf-8")
  assert tree == expected_tree
  assert manifest["package_tree_sha256"] == __import__("hashlib").sha256(tree).hexdigest()
  assert json.loads((package / "package-manifest.json").read_text(encoding="utf-8")) == manifest
  assert manifest["status"] == "ACQUIRED_PENDING_TECHNICAL_CHECK"
  assert manifest["acquisition_driver"] == {
    "path": "payload/acquisition_driver.py",
    "sha256": acquisition._sha256(driver_copy),
  }
  assert driver_copy.read_bytes() == Path(acquisition.__file__).read_bytes()
  assert not (payload / "booking_reference_acquisition.py").exists()
  assert manifest["lifecycle"]["production_loader_binding_created"] is False


def test_seal_package_rejects_symlinks(tmp_path: Path) -> None:
  package = tmp_path / "package-v2"
  payload = package / "payload"
  payload.mkdir(parents=True)
  target = tmp_path / "outside.json"
  target.write_text("{}\n", encoding="utf-8")
  _symlink_or_skip(target, payload / "linked.json")
  with pytest.raises(acquisition.BookingReferenceAcquisitionError, match="symlink"):
    acquisition._package_files(package)


def test_preflight_only_never_acquires_or_writes(
  tmp_path: Path,
  monkeypatch: pytest.MonkeyPatch,
  capsys: pytest.CaptureFixture[str],
) -> None:
  source = tmp_path / "source"
  source.mkdir()
  output = tmp_path / "output"
  checked = acquisition.AcquisitionPreflight(
    source_repo_root=source,
    application_root=source / acquisition.APPLICATION_RELATIVE_PATH,
    output_package_root=output,
    output_parent_identity=acquisition._directory_identity(output.parent),
    output_workspace_acl=_workspace_acl(output.parent),
    source_provenance={
      "repository_commit": acquisition.HISTORICAL_REPOSITORY_COMMIT,
      "application_subtree": acquisition.HISTORICAL_BOOKING_SUBTREE,
    },
    dependency_provenance={},
    tooling_provenance=_tooling(),
  )
  monkeypatch.setattr(acquisition, "preflight", lambda *_: checked)

  def forbidden(_: Any) -> dict[str, Any]:
    raise AssertionError("acquisition must not run during preflight-only")

  monkeypatch.setattr(acquisition, "acquire", forbidden)
  assert acquisition.main([
    "--source-repo-root", str(source),
    "--output-package-root", str(output),
    "--preflight-only",
  ]) == 0
  assert json.loads(capsys.readouterr().out)["browser_launched"] is False
  assert not output.exists()


def test_existing_v1_production_binding_is_unchanged() -> None:
  package = graph_references.BOOKING_BATCH_C_REFERENCE_PACKAGE
  assert package["package_id"] == (
    "accessgraph-booking-batch-c-four-destination-references-4c1559c2-v1"
  )
  assert package["manifest_sha256"] == (
    "88e43e2e7bb1eb7c8b6e02cde69b4f9b014dd5147f20457445c1a3f0fda8bea1"
  )
  assert package["package_tree_sha256"] == (
    "d60e9b9fdb8cc5e55140fb5e9eb1ab707d0d1b36c392f19e885a5be2d71111c7"
  )
  assert list(package["reference_ids"]) == EXPECTED_V1_REFERENCE_IDS
