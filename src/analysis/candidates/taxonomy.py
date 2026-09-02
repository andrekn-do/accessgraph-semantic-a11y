"""Migrated candidate taxonomy exposure for the standalone AccessGraph pipeline.

This is not the finalized 17-type supervisor taxonomy. Step 3 keeps only the
clearly reusable migrated candidate rules plus one temporary legacy heading rule
that will be converted to ``heading-not-descriptive`` in Step 4.
"""

from __future__ import annotations

SEMANTIC_CATEGORY = "semantic"
SYNTAX_CATEGORY = "syntax"
LAYOUT_CATEGORY = "layout"

CURRENT_REUSABLE_CANDIDATE_TYPES: tuple[str, ...] = (
  "image-alt-not-descriptive",
  "lang-mismatch",
  "link-text-mismatch",
  "button-label-mismatch",
  "form-label-mismatch",
  "landmark-purpose-mismatch",
  "page-title-not-descriptive",
  "autocomplete-purpose-mismatch",
  "color-only-distinction",
  "illogical-focus-order",
)

TEMPORARY_LEGACY_IMPLEMENTATION_TYPES: tuple[str, ...] = (
  "ambiguous-heading",
)

ALL_SEMANTIC_TYPES: tuple[str, ...] = CURRENT_REUSABLE_CANDIDATE_TYPES

SUPPORTED_CANDIDATE_TYPES: tuple[str, ...] = (
  *CURRENT_REUSABLE_CANDIDATE_TYPES,
  *TEMPORARY_LEGACY_IMPLEMENTATION_TYPES,
)

UNSUPPORTED_CURRENT_PIPELINE_TYPES: tuple[str, ...] = ()

EXCLUDED_SYNTAX_TYPES: tuple[str, ...] = (
  "image-alt",
  "button-name",
  "link-name",
  "label",
  "autocomplete-valid",
  "document-title",
  "meta-viewport",
  "tabindex",
)

EXCLUDED_LAYOUT_TYPES: tuple[str, ...] = (
  "color-contrast",
)


def normalize_candidate_type(value: str) -> str:
  return str(value or "").strip().lower().replace("_", "-")


def is_semantic_taxonomy_type(value: str) -> bool:
  return normalize_candidate_type(value) in ALL_SEMANTIC_TYPES


def is_supported_candidate_type(value: str) -> bool:
  return normalize_candidate_type(value) in SUPPORTED_CANDIDATE_TYPES


def is_temporary_legacy_implementation_type(value: str) -> bool:
  return normalize_candidate_type(value) in TEMPORARY_LEGACY_IMPLEMENTATION_TYPES


def is_excluded_taxonomy_type(value: str) -> bool:
  normalized = normalize_candidate_type(value)
  return normalized in EXCLUDED_SYNTAX_TYPES or normalized in EXCLUDED_LAYOUT_TYPES


def require_supported_candidate_type(value: str) -> str:
  normalized = normalize_candidate_type(value)
  if normalized not in SUPPORTED_CANDIDATE_TYPES:
    raise ValueError(f"Unsupported semantic candidate type: {value}")
  return normalized
