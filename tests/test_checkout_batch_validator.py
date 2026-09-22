from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from scripts.benchmarks.checkout import validate_batch


def test_scoreable_profiles_come_from_benchmark_registry():
  profiles = validate_batch.load_scoreable_profiles()

  assert set(profiles) == {
    "checkout-pilot-001",
    "checkout-hard-pilot-001",
    "checkout-co-sem-006",
    "checkout-co-sem-007",
    "checkout-co-sem-008",
    "checkout-co-sem-009",
    "checkout-co-sem-010",
    "checkout-co-sem-011",
    "checkout-co-sem-012",
    "checkout-co-sem-013",
    "checkout-co-sem-014",
    "checkout-co-sem-015",
    "checkout-co-sem-016",
    "checkout-co-sem-017",
    "checkout-co-sem-018",
    "checkout-co-sem-019",
  }
  assert "checkout-clean-v1" not in profiles


def test_clean_and_unknown_profiles_are_rejected():
  for profile in ("checkout-clean-v1", "checkout-unknown-profile"):
    with pytest.raises(validate_batch.ValidationError, match="not a scoreable seeded batch"):
      validate_batch.validate_scoreable_profile(profile)


def test_child_python_commands_use_current_interpreter():
  run_dir = Path("runs/example")
  commands = [
    validate_batch.build_static_validation_command(),
    validate_batch.build_runner_command(
      profile="checkout-pilot-001",
      run_dir=run_dir,
      skip_build=True,
    ),
    validate_batch.build_candidate_command(run_dir=run_dir),
    validate_batch.build_scorer_command(
      profile="checkout-pilot-001",
      run_dir=run_dir,
      score_run_id="score-example",
    ),
  ]

  for command in commands:
    assert command[0] == sys.executable
    assert command[0] != "python"


def test_runner_command_targets_exact_run_directory():
  run_dir = Path("runs/benchmark/checkout_flow/example/run_1")
  command = validate_batch.build_runner_command(
    profile="checkout-hard-pilot-001",
    run_dir=run_dir,
    skip_build=True,
  )

  assert command[:2] == [
    sys.executable,
    str(validate_batch.RUNNER.relative_to(validate_batch.REPO_ROOT)),
  ]
  assert "--profile" in command
  assert command[command.index("--profile") + 1] == "checkout-hard-pilot-001"
  assert "--run-dir" in command
  assert command[command.index("--run-dir") + 1] == str(run_dir)
  assert "--skip-build" in command


def test_run_dir_and_score_id_are_timestamped_and_profile_scoped():
  generated_at = datetime(2026, 8, 20, 18, 50, 30, 123456, tzinfo=timezone.utc)

  run_dir = validate_batch.make_run_dir(
    "checkout-hard-pilot-001",
    generated_at=generated_at,
  )
  score_run_id = validate_batch.make_score_run_id(generated_at=generated_at)

  assert run_dir.as_posix().endswith(
    "checkout_hard_pilot_001/run_20260820T185030123456Z"
  )
  assert score_run_id == "validate_batch_20260820T185030123456Z"
