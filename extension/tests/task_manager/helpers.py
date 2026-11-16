from __future__ import annotations

import json
import shutil
from pathlib import Path

from extension.scripts.task_manager.runner import (
  TASK_MANAGER_CLEAN_PROFILE,
  TASK_MANAGER_TM_SEM_101_PROFILE,
  capture_task_manager_state,
  open_task_manager_run,
)
from src.analysis.candidates import build_semantic_candidates
from src.analysis.evaluation.benchmark_registry import load_benchmark_registry
from src.analysis.evaluation.seeded_scorer import SeededScorerOptions, score_seeded_experiment


REPO_ROOT = Path(__file__).resolve().parents[3]
REGISTRY = REPO_ROOT / "extension" / "registry" / "task-manager" / "benchmark-case-registry.json"
CLEAN = TASK_MANAGER_CLEAN_PROFILE
PROFILE = TASK_MANAGER_TM_SEM_101_PROFILE


def run_async(browser_fixture, coroutine):
  loop, _ = browser_fixture
  return loop.run_until_complete(coroutine)


def registry_variant(case_id: str) -> dict:
  registry = load_benchmark_registry(REGISTRY)
  matches = [item for item in registry["variants"] if item["variant_id"] == case_id]
  assert len(matches) == 1
  return matches[0]


async def acquire(browser_fixture, base_url: str, run_dir: Path, *, profile, inspect=None):
  _, browser = browser_fixture
  async with open_task_manager_run(
    browser,
    base_url=base_url,
    profile=profile,
    target_state="create-validation",
  ) as run:
    observed = await inspect(run) if inspect is not None else None
    await capture_task_manager_state(run, run_dir)
  return observed


def build_candidates(run_dir: Path) -> list[dict]:
  build = build_semantic_candidates(run_dir, candidate_types=["button-label-mismatch"])
  candidates = [
    json.loads(line)
    for line in (build.output_dir / "candidates.jsonl").read_text(encoding="utf-8").splitlines()
    if line
  ]
  serialized = json.dumps(candidates).casefold()
  assert "tm-sem-101" not in serialized
  assert "task-manager-tm-sem-101" not in serialized
  return candidates


def score(run_dir: Path, case_id: str, label: str, *, registry_path: Path = REGISTRY):
  build_candidates(run_dir)
  result = score_seeded_experiment(SeededScorerOptions(
    run_dir=run_dir,
    config_id=PROFILE,
    registry_path=registry_path,
    score_run_id=f"{case_id}-{label}",
  ))
  counts = result.summary["counts"]
  assert counts["expected_seeds"] == 1
  return counts["recovered_seeds"], counts["matched_candidates"]


def score_counterfactual(
  run_dir: Path,
  case_id: str,
  label: str,
  scratch: Path,
  mutate,
):
  root = scratch / f"registry-{label}"
  shutil.copytree(REGISTRY.parent, root)
  family = root / "families" / "button-label-mismatch.json"
  data = json.loads(family.read_text(encoding="utf-8"))
  variant = next(item for item in data["variants"] if item["variant_id"] == case_id)
  mutate(variant)
  family.write_text(json.dumps(data), encoding="utf-8")
  return score(run_dir, case_id, label, registry_path=root / REGISTRY.name)
