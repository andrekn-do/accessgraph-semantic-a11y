from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from extension.scripts.process_tree import process_group_popen_options, stop_process_tree


def _process_is_running(pid: int) -> bool:
  if os.name == "nt":
    result = subprocess.run(
      ["tasklist.exe", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
      text=True,
      capture_output=True,
      timeout=5,
      check=False,
    )
    return result.returncode == 0 and f'"{pid}"' in result.stdout
  try:
    os.kill(pid, 0)
  except ProcessLookupError:
    return False
  return True


def _wait_until_stopped(pid: int) -> bool:
  deadline = time.monotonic() + 5
  while time.monotonic() < deadline:
    if not _process_is_running(pid):
      return True
    time.sleep(0.05)
  return False


def _tree_command(runtime: str, child_pid_file: Path) -> list[str]:
  if runtime == sys.executable:
    parent_script = (
      "import pathlib, subprocess, sys, time; "
      "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); "
      f"pathlib.Path({str(child_pid_file)!r}).write_text(str(child.pid)); "
      "time.sleep(60)"
    )
    return [runtime, "-c", parent_script]

  child_script = "setInterval(() => {}, 1000)"
  parent_script = (
    "const {spawn} = require('child_process'); const fs = require('fs'); "
    f"const child = spawn(process.execPath, ['-e', {json.dumps(child_script)}], {{stdio: 'ignore'}}); "
    f"fs.writeFileSync({json.dumps(str(child_pid_file))}, String(child.pid)); "
    "setInterval(() => {}, 1000)"
  )
  return [runtime, "-e", parent_script]


def _sleep_command(runtime: str) -> list[str]:
  if runtime == sys.executable:
    return [runtime, "-c", "import time; time.sleep(60)"]
  return [runtime, "-e", "setInterval(() => {}, 1000)"]


@pytest.mark.parametrize("runtime", [sys.executable, shutil.which("node")], ids=["python", "node"])
def test_stop_process_tree_stops_owned_descendants_only(tmp_path: Path, runtime: str | None) -> None:
  assert runtime is not None
  child_pid_file = tmp_path / "child.pid"
  unrelated = subprocess.Popen(_sleep_command(runtime))
  owned = subprocess.Popen(
    _tree_command(runtime, child_pid_file),
    **process_group_popen_options(),
  )
  try:
    deadline = time.monotonic() + 5
    while not child_pid_file.exists() and time.monotonic() < deadline:
      time.sleep(0.05)
    child_pid = int(child_pid_file.read_text())

    stop_process_tree(owned)

    assert owned.poll() is not None
    assert _wait_until_stopped(child_pid)
    assert unrelated.poll() is None
  finally:
    if owned.poll() is None:
      stop_process_tree(owned)
    if unrelated.poll() is None:
      unrelated.terminate()
      unrelated.wait(timeout=5)


def test_stop_process_tree_accepts_an_already_exited_process() -> None:
  process = subprocess.Popen([sys.executable, "-c", "pass"], **process_group_popen_options())
  process.wait(timeout=5)
  stop_process_tree(process)
