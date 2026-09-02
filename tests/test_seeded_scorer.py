from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from scripts.evaluation.score_seeded_experiment import main as scorer_script_main
from src.analysis.evaluation.seeded_scorer import (
  DEFAULT_REGISTRY_PATH,
  SeededScorerOptions,
  _route_matches,
  _state_matches_expected_constraints,
  score_seeded_experiment,
)


def test_default_registry_path_uses_standalone_benchmark_registry():
  assert DEFAULT_REGISTRY_PATH == Path("benchmarks/registry/benchmark-case-registry.json")


def test_route_matching_and_state_constraints():
  assert _route_matches("/checkout/review", "/checkout")
  assert _route_matches("https://example.test/checkout/review", "/checkout")
  assert not _route_matches("/cart", "/checkout")
  assert _state_matches_expected_constraints(
    has_routes=True,
    route_matches=True,
    has_benchmark_state_ids=True,
    benchmark_matches=True,
  )
  assert not _state_matches_expected_constraints(
    has_routes=True,
    route_matches=True,
    has_benchmark_state_ids=True,
    benchmark_matches=False,
  )


def test_scores_seeded_case_from_temp_registry(tmp_path):
  run_dir = _write_run(tmp_path)
  registry_path = _write_registry(tmp_path)
  _write_candidate_records(
    run_dir,
    [
      {
        "candidate_id": "cand_button",
        "candidate_type": "button-label-mismatch",
        "state_id": "state_0000",
        "state_context": {"url": "https://example.test/checkout/review", "route": "/checkout/review"},
        "evidence": {
          "primary": {
            "button": {
              "element_id": "e_button",
              "selector": "button#place-order",
              "text": "Place order",
              "accessible_name": "Place order",
            }
          }
        },
      }
    ],
  )

  result = score_seeded_experiment(
    SeededScorerOptions(
      run_dir=run_dir,
      config_id="checkout-pilot",
      registry_path=registry_path,
      score_run_id="score_one",
    ),
    generated_at=datetime(2026, 5, 20, tzinfo=timezone.utc),
  )

  assert result.summary["counts"]["expected_seeds"] == 1
  assert result.summary["counts"]["recovered_seeds"] == 1
  seed_result = result.summary["results"][0]
  assert seed_result["status"] == "recovered_to_candidate"
  assert seed_result["matched_candidates"][0]["candidate_id"] == "cand_button"


def test_score_seeded_experiment_script_runs(tmp_path, capsys):
  run_dir = _write_run(tmp_path)
  registry_path = _write_registry(tmp_path)
  _write_candidate_records(
    run_dir,
    [
      {
        "candidate_id": "cand_button",
        "candidate_type": "button-label-mismatch",
        "state_id": "state_0000",
        "state_context": {"url": "https://example.test/checkout/review"},
        "evidence": {"primary": {"button": {"selector": "button#place-order"}}},
      }
    ],
  )

  exit_code = scorer_script_main(
    [
      "--run-dir",
      str(run_dir),
      "--config-id",
      "checkout-pilot",
      "--registry",
      str(registry_path),
      "--score-run-id",
      "script_score",
    ]
  )

  assert exit_code == 0
  assert "Seeded experiment scoring complete" in capsys.readouterr().out


def _write_registry(tmp_path: Path) -> Path:
  registry_path = tmp_path / "registry.json"
  registry_path.write_text(
    json.dumps(
      {
        "schema_version": "1",
        "variants": [
          {
            "variant_id": "co-sem-001",
            "app": "checkout-flow",
            "candidate_type": "button-label-mismatch",
            "expected_human_judgment": "violation",
            "expected_state": {"routes": ["/checkout/review"], "benchmark_state_ids": ["CO-S004"]},
            "expected_candidate": {"type": "button-label-mismatch"},
            "expected_evidence": {
              "bucket": "buttons",
              "selector_hint": "button#place-order",
              "attributes": {"accessible_name": "Place order"},
            },
          }
        ],
        "seeded_configurations": [
          {"configuration_id": "checkout-pilot", "app": "checkout-flow", "seed_ids": ["co-sem-001"]}
        ],
      }
    ),
    encoding="utf-8",
  )
  return registry_path


def _write_run(tmp_path: Path) -> Path:
  run_dir = tmp_path / "run"
  state_dir = run_dir / "states" / "state_0000"
  state_dir.mkdir(parents=True)
  payload = {
    "schema_version": "1",
    "state_id": "state_0000",
    "state_context": {"route": "/checkout/review"},
    "page": {"url": "https://example.test/checkout/review", "title": "Review"},
    "buttons": [
      {
        "element_id": "e_button",
        "selector": "button#place-order",
        "text": "Place order",
        "accessible_name": "Place order",
      }
    ],
  }
  state_dir.joinpath("accessibility_context.json").write_text(json.dumps(payload), encoding="utf-8")
  state_dir.joinpath("metadata.json").write_text(
    json.dumps(
      {
        "state_id": "state_0000",
        "url": "https://example.test/checkout/review",
        "route": "/checkout/review",
        "title": "Review",
        "focused_acquisition": {"benchmark_state_id": "CO-S004", "focused_state_name": "co_s004_review"},
      }
    ),
    encoding="utf-8",
  )
  run_dir.joinpath("graph.json").write_text(json.dumps({"states": ["state_0000"]}), encoding="utf-8")
  run_dir.joinpath("transitions.json").write_text("[]", encoding="utf-8")
  return run_dir


def _write_candidate_records(run_dir: Path, records: list[dict[str, object]]) -> None:
  candidates_dir = run_dir / "candidates"
  candidates_dir.mkdir()
  candidates_dir.joinpath("candidates.jsonl").write_text(
    "".join(json.dumps(record) + "\n" for record in records),
    encoding="utf-8",
  )
