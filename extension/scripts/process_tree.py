"""Scoped process-group lifecycle helpers for extension SPA servers."""
from __future__ import annotations

import os
import signal
import subprocess
import time
from typing import Any


SHUTDOWN_TIMEOUT_SECONDS = 5
PROCESS_GROUP_POLL_INTERVAL_SECONDS = 0.05


def process_group_popen_options() -> dict[str, Any]:
  if os.name == "nt":
    return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
  return {"start_new_session": True}


def _wait_for_process_exit(process: subprocess.Popen, timeout: float) -> None:
  try:
    process.wait(timeout=timeout)
  except subprocess.TimeoutExpired:
    process.kill()
    process.wait(timeout=timeout)


def _stop_windows_process_tree(process: subprocess.Popen, timeout: float) -> None:
  try:
    result = subprocess.run(
      ["taskkill.exe", "/PID", str(process.pid), "/T", "/F"],
      text=True,
      capture_output=True,
      timeout=timeout,
      check=False,
    )
  except subprocess.TimeoutExpired as exc:
    _wait_for_process_exit(process, timeout)
    raise RuntimeError(
      f"Timed out while stopping process tree {process.pid}."
    ) from exc

  if result.returncode != 0 and process.poll() is None:
    _wait_for_process_exit(process, timeout)
    raise RuntimeError(
      f"Could not stop process tree {process.pid}: "
      f"{result.stderr.strip() or result.stdout.strip()}"
    )
  _wait_for_process_exit(process, timeout)


def _stop_posix_process_group(process: subprocess.Popen, timeout: float) -> None:
  process_group_id = process.pid

  def group_exists() -> bool:
    try:
      os.killpg(process_group_id, 0)
    except ProcessLookupError:
      return False
    except PermissionError:
      return True
    return True

  def wait_for_group_exit() -> bool:
    deadline = time.monotonic() + timeout
    while True:
      process.poll()
      if not group_exists():
        return True
      if time.monotonic() >= deadline:
        return False
      time.sleep(PROCESS_GROUP_POLL_INTERVAL_SECONDS)

  if not group_exists():
    process.poll()
    return

  try:
    os.killpg(process_group_id, signal.SIGTERM)
  except ProcessLookupError:
    process.poll()
    return

  if not wait_for_group_exit():
    try:
      os.killpg(process_group_id, signal.SIGKILL)
    except ProcessLookupError:
      pass
    if not wait_for_group_exit():
      raise RuntimeError(f"Process group {process_group_id} did not stop.")

  process.poll()


def stop_process_tree(
  process: subprocess.Popen,
  *,
  timeout: float = SHUTDOWN_TIMEOUT_SECONDS,
) -> None:
  if os.name == "nt":
    if process.poll() is None:
      _stop_windows_process_tree(process, timeout)
    return
  _stop_posix_process_group(process, timeout)
