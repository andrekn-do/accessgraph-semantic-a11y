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


def test_legacy_single_expected_evidence_non_match_does_not_recover(tmp_path):
  run_dir = _write_run(tmp_path)
  registry_path = _write_registry(tmp_path)
  _write_candidate_records(
    run_dir,
    [
      {
        "candidate_id": "cand_wrong_button",
        "candidate_type": "button-label-mismatch",
        "state_id": "state_0000",
        "state_context": {"url": "https://example.test/checkout/review"},
        "evidence": {
          "primary": {
            "button": {
              "element_id": "e_button",
              "selector": "button#place-order",
              "text": "Cancel order",
              "accessible_name": "Cancel order",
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
      score_run_id="score_legacy_non_match",
    ),
    generated_at=datetime(2026, 5, 20, tzinfo=timezone.utc),
  )

  assert result.summary["counts"]["expected_seeds"] == 1
  assert result.summary["counts"]["recovered_seeds"] == 0
  seed_result = result.summary["results"][0]
  assert seed_result["status"] == "candidate_missing"
  assert seed_result["candidate_status"] == "candidate_missing"


def test_scores_seeded_case_with_paired_evidence_targets(tmp_path):
  run_dir = _write_form_label_run(tmp_path)
  registry_path = _write_paired_form_label_registry(tmp_path)
  _write_candidate_records(
    run_dir,
    [
      {
        "candidate_id": "cand_card_number",
        "candidate_type": "form-label-mismatch",
        "state_id": "state_0000",
        "state_context": {"url": "https://example.test/checkout/payment"},
        "evidence": {
          "primary": {
            "form_control": {
              "selector": '[data-testid="payment-card-number"]',
              "id": "payment-cardNumber",
              "name": "cardNumber",
              "label": "Security codeRequired",
              "autocomplete": "cc-number",
            }
          }
        },
      },
      {
        "candidate_id": "cand_security_code",
        "candidate_type": "form-label-mismatch",
        "state_id": "state_0000",
        "state_context": {"url": "https://example.test/checkout/payment"},
        "evidence": {
          "primary": {
            "form_control": {
              "selector": '[data-testid="payment-security-code"]',
              "id": "payment-securityCode",
              "name": "securityCode",
              "label": "Card numberRequired",
              "autocomplete": "cc-csc",
            }
          }
        },
      },
    ],
  )

  result = score_seeded_experiment(
    SeededScorerOptions(
      run_dir=run_dir,
      config_id="checkout-co-sem-086",
      registry_path=registry_path,
      score_run_id="score_paired",
    ),
    generated_at=datetime(2026, 5, 20, tzinfo=timezone.utc),
  )

  assert result.summary["counts"]["expected_seeds"] == 1
  assert result.summary["counts"]["recovered_seeds"] == 1
  seed_result = result.summary["results"][0]
  assert seed_result["status"] == "recovered_to_candidate"
  assert {
    candidate["candidate_id"]
    for candidate in seed_result["matched_candidates"]
  } == {"cand_card_number", "cand_security_code"}


def test_paired_evidence_requires_card_number_target(tmp_path):
  result = _score_paired_form_label_candidates(
    tmp_path,
    [_form_label_candidate("cand_security_code", "payment-security-code")],
    score_run_id="score_paired_missing_card_number",
  )

  assert result.summary["counts"]["expected_seeds"] == 1
  assert result.summary["counts"]["recovered_seeds"] == 0
  seed_result = result.summary["results"][0]
  assert seed_result["status"] == "candidate_missing"
  assert seed_result["candidate_status"] == "candidate_missing"
  assert {
    candidate["candidate_id"]
    for candidate in seed_result["matched_candidates"]
  } == {"cand_security_code"}


def test_paired_evidence_requires_security_code_target(tmp_path):
  result = _score_paired_form_label_candidates(
    tmp_path,
    [_form_label_candidate("cand_card_number", "payment-card-number")],
    score_run_id="score_paired_missing_security_code",
  )

  assert result.summary["counts"]["expected_seeds"] == 1
  assert result.summary["counts"]["recovered_seeds"] == 0
  seed_result = result.summary["results"][0]
  assert seed_result["status"] == "candidate_missing"
  assert seed_result["candidate_status"] == "candidate_missing"
  assert {
    candidate["candidate_id"]
    for candidate in seed_result["matched_candidates"]
  } == {"cand_card_number"}


def test_paired_evidence_recovery_is_clause_order_independent(tmp_path):
  run_dir = _write_form_label_run(tmp_path)
  registry_path = _write_paired_form_label_registry(
    tmp_path,
    reverse_all_of=True,
  )
  _write_candidate_records(
    run_dir,
    [
      _form_label_candidate("cand_security_code", "payment-security-code"),
      _form_label_candidate("cand_card_number", "payment-card-number"),
    ],
  )

  result = score_seeded_experiment(
    SeededScorerOptions(
      run_dir=run_dir,
      config_id="checkout-co-sem-086",
      registry_path=registry_path,
      score_run_id="score_paired_reversed",
    ),
    generated_at=datetime(2026, 5, 20, tzinfo=timezone.utc),
  )

  assert result.summary["counts"]["recovered_seeds"] == 1
  seed_result = result.summary["results"][0]
  assert seed_result["status"] == "recovered_to_candidate"
  assert {
    candidate["candidate_id"]
    for candidate in seed_result["matched_candidates"]
  } == {"cand_card_number", "cand_security_code"}


def test_paired_evidence_ignores_extra_unrelated_candidates(tmp_path):
  result = _score_paired_form_label_candidates(
    tmp_path,
    [
      _form_label_candidate("cand_expiry", "payment-expiry"),
      _form_label_candidate("cand_card_number", "payment-card-number"),
      _form_label_candidate("cand_security_code", "payment-security-code"),
    ],
    score_run_id="score_paired_extra_candidate",
  )

  assert result.summary["counts"]["expected_seeds"] == 1
  assert result.summary["counts"]["recovered_seeds"] == 1
  seed_result = result.summary["results"][0]
  assert seed_result["status"] == "recovered_to_candidate"
  assert {
    candidate["candidate_id"]
    for candidate in seed_result["matched_candidates"]
  } == {"cand_card_number", "cand_security_code"}


def test_table_data_cell_expected_evidence_recovers_matching_cell(tmp_path):
  result = _score_table_header_candidates(
    tmp_path,
    _review_table_cells(_co_sem_074_line_total_cell()),
    score_run_id="score_table_cell_match",
  )

  assert result.summary["counts"]["expected_seeds"] == 1
  assert result.summary["counts"]["recovered_seeds"] == 1
  seed_result = result.summary["results"][0]
  assert seed_result["status"] == "recovered_to_candidate"
  assert seed_result["matched_candidates"][0]["candidate_id"] == "cand_table"


def test_table_data_cell_expected_evidence_rejects_baseline_line_total(tmp_path):
  result = _score_table_header_candidates(
    tmp_path,
    _review_table_cells(_baseline_line_total_cell()),
    score_run_id="score_table_cell_baseline",
  )

  assert result.summary["counts"]["recovered_seeds"] == 0
  seed_result = result.summary["results"][0]
  assert seed_result["status"] == "evidence_missing"
  assert seed_result["matched_candidates"] == []


def test_table_data_cell_expected_evidence_rejects_future_075_collision(tmp_path):
  result = _score_table_header_candidates(
    tmp_path,
    [
      _quantity_cell(
        header_ids=[
          "review-item-header-prod-desk-lamp",
          "review-line-total-header",
        ]
      ),
      _baseline_line_total_cell(),
    ],
    score_run_id="score_table_cell_future_075",
  )

  assert result.summary["counts"]["recovered_seeds"] == 0
  seed_result = result.summary["results"][0]
  assert seed_result["status"] == "evidence_missing"
  assert seed_result["matched_candidates"] == []


def test_table_data_cell_expected_evidence_rejects_wrong_cell_same_table(tmp_path):
  result = _score_table_header_candidates(
    tmp_path,
    [
      _quantity_cell(
        header_ids=[
          "review-item-header-prod-desk-lamp",
          "review-quantity-header",
        ]
      ),
      _baseline_line_total_cell(),
    ],
    score_run_id="score_table_cell_wrong_cell",
  )

  assert result.summary["counts"]["recovered_seeds"] == 0
  seed_result = result.summary["results"][0]
  assert seed_result["status"] == "evidence_missing"
  assert seed_result["matched_candidates"] == []


def test_table_data_cell_expected_evidence_requires_resolved_headers(tmp_path):
  unresolved_line_total = {
    **_co_sem_074_line_total_cell(),
    "headers_all_resolved": False,
  }
  result = _score_table_header_candidates(
    tmp_path,
    _review_table_cells(unresolved_line_total),
    score_run_id="score_table_cell_unresolved",
  )

  assert result.summary["counts"]["recovered_seeds"] == 0
  seed_result = result.summary["results"][0]
  assert seed_result["status"] == "evidence_missing"
  assert seed_result["matched_candidates"] == []


def test_table_data_cell_header_id_order_is_not_semantic(tmp_path):
  reversed_header_ids = {
    **_co_sem_074_line_total_cell(),
    "header_ids": [
      "review-quantity-header",
      "review-item-header-prod-desk-lamp",
    ],
  }
  result = _score_table_header_candidates(
    tmp_path,
    _review_table_cells(reversed_header_ids),
    score_run_id="score_table_cell_header_order",
  )

  assert result.summary["counts"]["recovered_seeds"] == 1
  seed_result = result.summary["results"][0]
  assert seed_result["status"] == "recovered_to_candidate"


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


def _score_table_header_candidates(
  tmp_path: Path,
  data_cells: list[dict[str, object]],
  *,
  score_run_id: str,
):
  run_dir = _write_table_header_run(tmp_path, data_cells)
  registry_path = _write_table_header_registry(tmp_path)
  _write_candidate_records(
    run_dir,
    [_table_header_candidate("cand_table", data_cells)],
  )

  return score_seeded_experiment(
    SeededScorerOptions(
      run_dir=run_dir,
      config_id="checkout-co-sem-074",
      registry_path=registry_path,
      score_run_id=score_run_id,
    ),
    generated_at=datetime(2026, 5, 20, tzinfo=timezone.utc),
  )


def _write_table_header_registry(tmp_path: Path) -> Path:
  registry_path = tmp_path / "table-header-registry.json"
  registry_path.write_text(
    json.dumps(
      {
        "schema_version": "1",
        "variants": [
          {
            "variant_id": "co-sem-074",
            "app": "checkout-flow",
            "candidate_type": "table-header-association-mismatch",
            "expected_human_judgment": "violation",
            "expected_state": {
              "routes": ["/checkout/review"],
              "benchmark_state_ids": ["CO-S005"],
            },
            "expected_candidate": {
              "type": "table-header-association-mismatch",
            },
            "expected_evidence": {
              "bucket": "tables",
              "selector_hint": "table:nth-of-type(1)",
              "primary_evidence_key": "table",
              "attributes": {
                "caption": "Product quantities and totals",
                "header_count": 4,
                "data_cell_count": 2,
              },
              "data_cell": {
                "text": "$32.00",
                "header_ids": [
                  "review-item-header-prod-desk-lamp",
                  "review-quantity-header",
                ],
                "headers_all_resolved": True,
                "row_index": 1,
                "column_index": 2,
              },
            },
          }
        ],
        "seeded_configurations": [
          {
            "configuration_id": "checkout-co-sem-074",
            "app": "checkout-flow",
            "seed_ids": ["co-sem-074"],
          }
        ],
      }
    ),
    encoding="utf-8",
  )
  return registry_path


def _write_table_header_run(
  tmp_path: Path,
  data_cells: list[dict[str, object]],
) -> Path:
  run_dir = tmp_path / "table-header-run"
  state_dir = run_dir / "states" / "state_0000"
  state_dir.mkdir(parents=True)
  payload = {
    "schema_version": "1",
    "state_id": "state_0000",
    "state_context": {"route": "/checkout/review"},
    "page": {"url": "https://example.test/checkout/review", "title": "Review"},
    "tables": [
      _review_table_evidence(data_cells),
    ],
  }
  state_dir.joinpath("accessibility_context.json").write_text(
    json.dumps(payload),
    encoding="utf-8",
  )
  state_dir.joinpath("metadata.json").write_text(
    json.dumps(
      {
        "state_id": "state_0000",
        "url": "https://example.test/checkout/review",
        "route": "/checkout/review",
        "title": "Review",
        "focused_acquisition": {
          "benchmark_state_id": "CO-S005",
          "focused_state_name": "review",
        },
      }
    ),
    encoding="utf-8",
  )
  run_dir.joinpath("graph.json").write_text(json.dumps({"states": ["state_0000"]}), encoding="utf-8")
  run_dir.joinpath("transitions.json").write_text("[]", encoding="utf-8")
  return run_dir


def _table_header_candidate(
  candidate_id: str,
  data_cells: list[dict[str, object]],
) -> dict[str, object]:
  table = _review_table_evidence(data_cells)
  return {
    "candidate_id": candidate_id,
    "candidate_type": "table-header-association-mismatch",
    "state_id": "state_0000",
    "state_context": {
      "url": "https://example.test/checkout/review",
      "title": "Review",
    },
    "evidence": {
      "primary": {
        "table": {
          "element_id": table["element_id"],
          "tag": table["tag"],
          "role": table["role"],
          "selector": table["selector"],
          "accessible_name": table["accessible_name"],
          "caption": table["caption"],
          "header_count": table["header_count"],
          "data_cell_count": table["data_cell_count"],
          "associated_data_cell_count": len(data_cells),
        }
      },
      "supporting": {
        "table_header_association_context_v1": {
          "schema_version": "table_header_association_context_v1",
          "table": {
            "element_id": table["element_id"],
            "tag": table["tag"],
            "role": table["role"],
            "selector": table["selector"],
            "accessible_name": table["accessible_name"],
            "caption": table["caption"],
            "header_count": table["header_count"],
            "data_cell_count": table["data_cell_count"],
            "associated_data_cell_count": len(data_cells),
          },
          "headers": table["headers"],
          "associated_data_cells": [
            _candidate_context_cell(cell)
            for cell in data_cells
          ],
          "relationship_summary": {
            "uses_headers_attribute": True,
            "all_included_associations_resolved": True,
          },
        }
      },
    },
  }


def _candidate_context_cell(cell: dict[str, object]) -> dict[str, object]:
  return {
    key: value
    for key, value in cell.items()
    if key != "headers_all_resolved"
  }


def _review_table_evidence(data_cells: list[dict[str, object]]) -> dict[str, object]:
  return {
    "element_id": "e_table",
    "kind": "table",
    "tag": "table",
    "role": None,
    "selector": "table:nth-of-type(1)",
    "text": "Product quantities and totals Item Quantity Line total Desk lamp 1 $32.00",
    "accessible_name": "Product quantities and totals Item Quantity Line total Desk lamp 1 $32.00",
    "caption": "Product quantities and totals",
    "header_count": 4,
    "data_cell_count": 2,
    "headers": [
      _table_header("review-item-header", "Item", "col", 0, 0),
      _table_header("review-quantity-header", "Quantity", "col", 0, 1),
      _table_header("review-line-total-header", "Line total", "col", 0, 2),
      _table_header("review-item-header-prod-desk-lamp", "Desk lamp", "row", 1, 0),
    ],
    "data_cells": data_cells,
  }


def _review_table_cells(line_total_cell: dict[str, object]) -> list[dict[str, object]]:
  return [
    _quantity_cell(
      header_ids=[
        "review-item-header-prod-desk-lamp",
        "review-quantity-header",
      ]
    ),
    line_total_cell,
  ]


def _co_sem_074_line_total_cell() -> dict[str, object]:
  return _line_total_cell(
    header_ids=[
      "review-item-header-prod-desk-lamp",
      "review-quantity-header",
    ]
  )


def _baseline_line_total_cell() -> dict[str, object]:
  return _line_total_cell(
    header_ids=[
      "review-item-header-prod-desk-lamp",
      "review-line-total-header",
    ]
  )


def _quantity_cell(*, header_ids: list[str]) -> dict[str, object]:
  return _table_data_cell(
    text="1",
    header_ids=header_ids,
    row_index=1,
    column_index=1,
    selector="td:nth-of-type(1)",
  )


def _line_total_cell(*, header_ids: list[str]) -> dict[str, object]:
  return _table_data_cell(
    text="$32.00",
    header_ids=header_ids,
    row_index=1,
    column_index=2,
    selector="td:nth-of-type(2)",
  )


def _table_data_cell(
  *,
  text: str,
  header_ids: list[str],
  row_index: int,
  column_index: int,
  selector: str,
) -> dict[str, object]:
  return {
    "text": text,
    "header_ids": header_ids,
    "headers_all_resolved": True,
    "associated_headers": [
      _associated_header(header_id)
      for header_id in header_ids
    ],
    "row_index": row_index,
    "column_index": column_index,
    "selector": selector,
  }


def _table_header(
  header_id: str,
  text: str,
  scope: str,
  row_index: int,
  column_index: int,
) -> dict[str, object]:
  return {
    "id": header_id,
    "text": text,
    "scope": scope,
    "row_index": row_index,
    "column_index": column_index,
    "selector": f"th#{header_id}",
  }


def _associated_header(header_id: str) -> dict[str, object]:
  headers = {
    "review-item-header-prod-desk-lamp": _table_header(
      "review-item-header-prod-desk-lamp",
      "Desk lamp",
      "row",
      1,
      0,
    ),
    "review-quantity-header": _table_header(
      "review-quantity-header",
      "Quantity",
      "col",
      0,
      1,
    ),
    "review-line-total-header": _table_header(
      "review-line-total-header",
      "Line total",
      "col",
      0,
      2,
    ),
  }
  return headers[header_id]


def _score_paired_form_label_candidates(
  tmp_path: Path,
  candidates: list[dict[str, object]],
  *,
  score_run_id: str,
):
  run_dir = _write_form_label_run(tmp_path)
  registry_path = _write_paired_form_label_registry(tmp_path)
  _write_candidate_records(run_dir, candidates)

  return score_seeded_experiment(
    SeededScorerOptions(
      run_dir=run_dir,
      config_id="checkout-co-sem-086",
      registry_path=registry_path,
      score_run_id=score_run_id,
    ),
    generated_at=datetime(2026, 5, 20, tzinfo=timezone.utc),
  )


def _form_label_candidate(candidate_id: str, test_id: str) -> dict[str, object]:
  form_controls = {
    "payment-card-number": {
      "selector": '[data-testid="payment-card-number"]',
      "id": "payment-cardNumber",
      "name": "cardNumber",
      "label": "Security codeRequired",
      "autocomplete": "cc-number",
    },
    "payment-security-code": {
      "selector": '[data-testid="payment-security-code"]',
      "id": "payment-securityCode",
      "name": "securityCode",
      "label": "Card numberRequired",
      "autocomplete": "cc-csc",
    },
    "payment-expiry": {
      "selector": '[data-testid="payment-expiry"]',
      "id": "payment-expiry",
      "name": "expiry",
      "label": "ExpiryRequired",
      "autocomplete": "cc-exp",
    },
  }
  form_control = form_controls[test_id]
  return {
    "candidate_id": candidate_id,
    "candidate_type": "form-label-mismatch",
    "state_id": "state_0000",
    "state_context": {"url": "https://example.test/checkout/payment"},
    "evidence": {"primary": {"form_control": form_control}},
  }


def _write_paired_form_label_registry(
  tmp_path: Path,
  *,
  reverse_all_of: bool = False,
) -> Path:
  registry_path = tmp_path / "paired-registry.json"
  all_of = [
    {
      "bucket": "form_controls",
      "selector_hint": '[data-testid="payment-card-number"]',
      "control": {"id": "payment-cardNumber", "name": "cardNumber"},
      "attributes": {
        "autocomplete": "cc-number",
      },
      "attribute_contains": {"label": "Security code"},
    },
    {
      "bucket": "form_controls",
      "selector_hint": '[data-testid="payment-security-code"]',
      "control": {"id": "payment-securityCode", "name": "securityCode"},
      "attributes": {
        "autocomplete": "cc-csc",
      },
      "attribute_contains": {"label": "Card number"},
    },
  ]
  if reverse_all_of:
    all_of.reverse()
  registry_path.write_text(
    json.dumps(
      {
        "schema_version": "1",
        "variants": [
          {
            "variant_id": "co-sem-086",
            "app": "checkout-flow",
            "candidate_type": "form-label-mismatch",
            "expected_human_judgment": "violation",
            "expected_state": {
              "routes": ["/checkout/payment"],
              "benchmark_state_ids": ["CO-S004"],
            },
            "expected_candidate": {"type": "form-label-mismatch"},
            "expected_evidence": {
              "bucket": "form_controls",
              "selector_hint": '[data-testid="payment-card-number"]',
              "all_of": all_of,
            },
          }
        ],
        "seeded_configurations": [
          {
            "configuration_id": "checkout-co-sem-086",
            "app": "checkout-flow",
            "seed_ids": ["co-sem-086"],
          }
        ],
      }
    ),
    encoding="utf-8",
  )
  return registry_path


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


def _write_form_label_run(tmp_path: Path) -> Path:
  run_dir = tmp_path / "form-label-run"
  state_dir = run_dir / "states" / "state_0000"
  state_dir.mkdir(parents=True)
  payload = {
    "schema_version": "1",
    "state_id": "state_0000",
    "state_context": {"route": "/checkout/payment"},
    "page": {"url": "https://example.test/checkout/payment", "title": "Payment"},
    "form_controls": [
      {
        "element_id": "e_card_number",
        "selector": '[data-testid="payment-card-number"]',
        "id": "payment-cardNumber",
        "name": "cardNumber",
        "label": "Security codeRequired",
        "autocomplete": "cc-number",
      },
      {
        "element_id": "e_security_code",
        "selector": '[data-testid="payment-security-code"]',
        "id": "payment-securityCode",
        "name": "securityCode",
        "label": "Card numberRequired",
        "autocomplete": "cc-csc",
      },
    ],
  }
  state_dir.joinpath("accessibility_context.json").write_text(
    json.dumps(payload),
    encoding="utf-8",
  )
  state_dir.joinpath("metadata.json").write_text(
    json.dumps(
      {
        "state_id": "state_0000",
        "url": "https://example.test/checkout/payment",
        "route": "/checkout/payment",
        "title": "Payment",
        "focused_acquisition": {
          "benchmark_state_id": "CO-S004",
          "focused_state_name": "payment",
        },
      }
    ),
    encoding="utf-8",
  )
  run_dir.joinpath("graph.json").write_text(json.dumps({"states": ["state_0000"]}), encoding="utf-8")
  run_dir.joinpath("transitions.json").write_text("[]", encoding="utf-8")
  return run_dir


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
