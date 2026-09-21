from __future__ import annotations

import csv
import json
import re
import subprocess
from pathlib import Path

from src.analysis.candidates.taxonomy import SUPPORTED_CANDIDATE_TYPES


REPO_ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_ROOT = REPO_ROOT / "benchmarks"
CHECKOUT_ROOT = BENCHMARK_ROOT / "local-spas" / "checkout-flow"
CHECKOUT_SRC_ROOT = CHECKOUT_ROOT / "src"
REGISTRY = BENCHMARK_ROOT / "registry" / "benchmark-case-registry.json"
MANIFEST = BENCHMARK_ROOT / "dataset-manifest.json"
CASE_TRACKER = BENCHMARK_ROOT / "case-tracker.csv"
RUNNER = REPO_ROOT / "scripts" / "benchmarks" / "checkout" / "runner.py"
PILOT_PROFILE_ID = "checkout-pilot-001"
HARD_PROFILE_ID = "checkout-hard-pilot-001"
CO_SEM_006_PROFILE_ID = "checkout-co-sem-006"
CO_SEM_007_PROFILE_ID = "checkout-co-sem-007"
CO_SEM_008_PROFILE_ID = "checkout-co-sem-008"
PILOT_SEED_IDS = ["co-sem-001", "co-sem-002"]
HARD_SEED_IDS = ["co-sem-004", "co-sem-005"]
CO_SEM_006_SEED_IDS = ["co-sem-006"]
CO_SEM_007_SEED_IDS = ["co-sem-007"]
CO_SEM_008_SEED_IDS = ["co-sem-008"]
ALL_CHECKOUT_SEED_IDS = [
  *PILOT_SEED_IDS,
  *HARD_SEED_IDS,
  *CO_SEM_006_SEED_IDS,
  *CO_SEM_007_SEED_IDS,
  *CO_SEM_008_SEED_IDS,
]
CASE_TRACKER_HEADER = [
  "case_id",
  "violation_type",
  "app",
  "short_description",
  "pattern",
  "baseline",
  "mutation",
  "why_unambiguous",
  "interaction_path",
  "batch_id",
  "status",
  "notes",
]
FORBIDDEN_TRACKER_ID_FIELDS = {
  "dataset_no",
  "dataset_case_id",
  "ordinal",
  "display_id",
  "case_number",
}
CASE_TRACKER_STATUSES = {"planned", "implemented", "accepted", "rejected", "blocked"}


def _read_json(path: Path) -> dict:
  return json.loads(path.read_text(encoding="utf-8"))


def _read_tracker_rows() -> tuple[list[str], list[dict[str, str]]]:
  with CASE_TRACKER.open(newline="", encoding="utf-8") as handle:
    reader = csv.DictReader(handle)
    return list(reader.fieldnames or []), list(reader)


def _node_payload() -> dict:
  script = f"""
    const subjects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "subjects.js").as_uri())});
    const seeds = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "seeds.js").as_uri())});
    const profiles = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "profiles.js").as_uri())});
    const addressEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "addressEffects.js").as_uri())});
    const paymentEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "paymentEffects.js").as_uri())});
    const productsEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "productsEffects.js").as_uri())});
    const reviewEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "reviewEffects.js").as_uri())});

    const pilotActiveSeeds = profiles.getActiveSeeds(profiles.CHECKOUT_PILOT_PROFILE);
    const hardActiveSeeds = profiles.getActiveSeeds(profiles.CHECKOUT_HARD_PILOT_PROFILE);
    const coSem006ActiveSeeds = profiles.getActiveSeeds(profiles.CHECKOUT_CO_SEM_006_PROFILE);
    const coSem007ActiveSeeds = profiles.getActiveSeeds(profiles.CHECKOUT_CO_SEM_007_PROFILE);
    const coSem008ActiveSeeds = profiles.getActiveSeeds(profiles.CHECKOUT_CO_SEM_008_PROFILE);

    console.log(JSON.stringify({{
      subjectList: subjects.CHECKOUT_SUBJECT_LIST,
      seedIds: seeds.CHECKOUT_BENCHMARK_SEED_IDS,
      profileMap: Object.fromEntries(
        Object.entries(profiles.CHECKOUT_PROFILES).map(([key, value]) => [key, [...value]])
      ),
      cleanProfileId: profiles.CHECKOUT_CLEAN_PROFILE,
      pilotProfileId: profiles.CHECKOUT_PILOT_PROFILE,
      hardProfileId: profiles.CHECKOUT_HARD_PILOT_PROFILE,
      coSem006ProfileId: profiles.CHECKOUT_CO_SEM_006_PROFILE,
      coSem007ProfileId: profiles.CHECKOUT_CO_SEM_007_PROFILE,
      coSem008ProfileId: profiles.CHECKOUT_CO_SEM_008_PROFILE,
      profileGlobal: profiles.CHECKOUT_PROFILE_GLOBAL,
      noProfileActiveSeeds: profiles.getActiveSeeds(),
      unknownProfileActiveSeeds: profiles.getActiveSeeds("checkout-unknown-profile"),
      cleanProfileActiveSeeds: profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE),
      pilotProfileActiveSeeds: pilotActiveSeeds,
      hardProfileActiveSeeds: hardActiveSeeds,
      coSem006ProfileActiveSeeds: coSem006ActiveSeeds,
      coSem007ProfileActiveSeeds: coSem007ActiveSeeds,
      coSem008ProfileActiveSeeds: coSem008ActiveSeeds,
      noProfileAddressEffects: addressEffects.resolveAddressEffects(profiles.getActiveSeeds()),
      cleanAddressEffects: addressEffects.resolveAddressEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      unknownAddressEffects: addressEffects.resolveAddressEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      pilotAddressEffects: addressEffects.resolveAddressEffects(pilotActiveSeeds),
      hardAddressEffects: addressEffects.resolveAddressEffects(hardActiveSeeds),
      coSem006AddressEffects: addressEffects.resolveAddressEffects(coSem006ActiveSeeds),
      coSem007AddressEffects: addressEffects.resolveAddressEffects(coSem007ActiveSeeds),
      coSem008AddressEffects: addressEffects.resolveAddressEffects(coSem008ActiveSeeds),
      noProfilePaymentEffects: paymentEffects.resolvePaymentEffects(profiles.getActiveSeeds()),
      cleanPaymentEffects: paymentEffects.resolvePaymentEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      unknownPaymentEffects: paymentEffects.resolvePaymentEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      pilotPaymentEffects: paymentEffects.resolvePaymentEffects(pilotActiveSeeds),
      hardPaymentEffects: paymentEffects.resolvePaymentEffects(hardActiveSeeds),
      coSem006PaymentEffects: paymentEffects.resolvePaymentEffects(coSem006ActiveSeeds),
      coSem007PaymentEffects: paymentEffects.resolvePaymentEffects(coSem007ActiveSeeds),
      coSem008PaymentEffects: paymentEffects.resolvePaymentEffects(coSem008ActiveSeeds),
      noProfileProductEffects: productsEffects.resolveProductsEffects(profiles.getActiveSeeds()),
      cleanProductEffects: productsEffects.resolveProductsEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      unknownProductEffects: productsEffects.resolveProductsEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      pilotProductEffects: productsEffects.resolveProductsEffects(pilotActiveSeeds),
      hardProductEffects: productsEffects.resolveProductsEffects(hardActiveSeeds),
      coSem006ProductEffects: productsEffects.resolveProductsEffects(coSem006ActiveSeeds),
      coSem007ProductEffects: productsEffects.resolveProductsEffects(coSem007ActiveSeeds),
      coSem008ProductEffects: productsEffects.resolveProductsEffects(coSem008ActiveSeeds),
      noProfileReviewEffects: reviewEffects.resolveReviewEffects(profiles.getActiveSeeds()),
      cleanReviewEffects: reviewEffects.resolveReviewEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      unknownReviewEffects: reviewEffects.resolveReviewEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      pilotReviewEffects: reviewEffects.resolveReviewEffects(pilotActiveSeeds),
      hardReviewEffects: reviewEffects.resolveReviewEffects(hardActiveSeeds),
      coSem006ReviewEffects: reviewEffects.resolveReviewEffects(coSem006ActiveSeeds),
      coSem007ReviewEffects: reviewEffects.resolveReviewEffects(coSem007ActiveSeeds),
      coSem008ReviewEffects: reviewEffects.resolveReviewEffects(coSem008ActiveSeeds),
    }}));
  """
  completed = subprocess.run(
    ["node", "--input-type=module", "-e", script],
    cwd=REPO_ROOT,
    text=True,
    capture_output=True,
    check=False,
  )
  assert completed.returncode == 0, completed.stderr
  return json.loads(completed.stdout)

def _runtime_source_text() -> str:
  paths = [*CHECKOUT_SRC_ROOT.rglob("*.js"), *CHECKOUT_SRC_ROOT.rglob("*.jsx")]
  return "\n".join(path.read_text(encoding="utf-8") for path in paths)


def _component_source_text() -> str:
  paths = [
    path
    for path in CHECKOUT_SRC_ROOT.rglob("*")
    if path.suffix in {".js", ".jsx"} and "benchmark" not in path.parts
  ]
  return "\n".join(path.read_text(encoding="utf-8") for path in paths)


def _testid_is_represented(test_id: str, source_text: str) -> bool:
  if test_id in source_text:
    return True
  dynamic_prefixes = {
    "product-add-": "product-add-${product.id}",
    "product-image-": "product-image-${product.id}",
    "cart-quantity-": "cart-quantity-${item.id}",
  }
  return any(
    test_id.startswith(prefix) and pattern in source_text
    for prefix, pattern in dynamic_prefixes.items()
  )


def test_checkout_benchmark_paths_are_standalone():
  assert CHECKOUT_ROOT.exists()
  assert REGISTRY.exists()
  assert MANIFEST.exists()
  assert CASE_TRACKER.exists()
  assert not (CHECKOUT_SRC_ROOT / "utils" / "semanticVariants.js").exists()


def test_checkout_profiles_activate_retained_fixtures_and_implemented_cases():
  payload = _node_payload()
  seed_ids = set(payload["seedIds"])

  assert payload["seedIds"] == ALL_CHECKOUT_SEED_IDS
  assert "co-sem-003" not in payload["seedIds"]
  assert all(seed_id.startswith("co-sem-") for seed_id in payload["seedIds"])
  assert payload["cleanProfileId"] == "checkout-clean-v1"
  assert payload["pilotProfileId"] == PILOT_PROFILE_ID
  assert payload["hardProfileId"] == HARD_PROFILE_ID
  assert payload["coSem006ProfileId"] == CO_SEM_006_PROFILE_ID
  assert payload["coSem007ProfileId"] == CO_SEM_007_PROFILE_ID
  assert payload["coSem008ProfileId"] == CO_SEM_008_PROFILE_ID
  assert payload["noProfileActiveSeeds"] == []
  assert payload["unknownProfileActiveSeeds"] == []
  assert payload["cleanProfileActiveSeeds"] == []
  assert payload["pilotProfileActiveSeeds"] == PILOT_SEED_IDS
  assert payload["hardProfileActiveSeeds"] == HARD_SEED_IDS
  assert payload["coSem006ProfileActiveSeeds"] == CO_SEM_006_SEED_IDS
  assert payload["coSem007ProfileActiveSeeds"] == CO_SEM_007_SEED_IDS
  assert payload["coSem008ProfileActiveSeeds"] == CO_SEM_008_SEED_IDS

  for profile_id, profile_seed_ids in payload["profileMap"].items():
    assert profile_id.startswith("checkout-")
    assert set(profile_seed_ids) <= seed_ids


def test_effect_resolvers_keep_clean_and_unknown_profiles_unmutated():
  payload = _node_payload()

  assert payload["noProfileAddressEffects"] == {}
  assert payload["cleanAddressEffects"] == {}
  assert payload["unknownAddressEffects"] == {}
  assert payload["noProfileProductEffects"] == {}
  assert payload["cleanProductEffects"] == {}
  assert payload["unknownProductEffects"] == {}
  assert payload["noProfilePaymentEffects"] == {}
  assert payload["cleanPaymentEffects"] == {}
  assert payload["unknownPaymentEffects"] == {}
  assert payload["noProfileReviewEffects"] == {}
  assert payload["cleanReviewEffects"] == {}
  assert payload["unknownReviewEffects"] == {}
  assert payload["pilotAddressEffects"] == {"streetAutocomplete": "email"}
  assert payload["coSem006AddressEffects"] == {}
  assert payload["coSem007AddressEffects"] == {}
  assert payload["coSem008AddressEffects"] == {}
  assert payload["pilotProductEffects"] == {
    "deskLampAddButtonAccessibleName": "Remove Desk lamp"
  }
  assert payload["coSem006ProductEffects"] == {
    "imageAltOverrides": {"prod-desk-lamp": "A dog"}
  }
  assert payload["coSem007ProductEffects"] == {
    "imageAltOverrides": {"prod-desk-lamp": "Floor lamp"}
  }
  assert payload["coSem008ProductEffects"] == {
    "imageAltOverrides": {"prod-desk-lamp": "User profile avatar"}
  }
  assert payload["pilotPaymentEffects"] == {}
  assert payload["pilotReviewEffects"] == {}
  assert payload["hardAddressEffects"] == {
    "suppressPostalCodeValidationText": True
  }
  assert payload["hardProductEffects"] == {}
  assert payload["hardPaymentEffects"] == {
    "cardNumberBeforeCardholderFocus": True
  }
  assert payload["hardReviewEffects"] == {}
  assert payload["coSem006PaymentEffects"] == {}
  assert payload["coSem006ReviewEffects"] == {}
  assert payload["coSem007PaymentEffects"] == {}
  assert payload["coSem007ReviewEffects"] == {}
  assert payload["coSem008PaymentEffects"] == {}
  assert payload["coSem008ReviewEffects"] == {}


def test_checkout_subject_inventory_is_unique_and_maps_to_dom_testids():
  payload = _node_payload()
  subjects = payload["subjectList"]
  subject_ids = [subject["id"] for subject in subjects]
  test_ids = [subject["testId"] for subject in subjects if subject.get("testId")]
  component_text = _component_source_text()
  required_subject_ids = {
    "checkout.products.deskLamp.image",
    "checkout.products.deskLamp.addButton",
    "checkout.address.street",
    "checkout.payment.cardNumber",
    "checkout.payment.securityCode",
    "checkout.review.content",
    "checkout.review.orderSummary",
  }

  assert subjects
  assert len(subject_ids) == len(set(subject_ids))
  assert len(test_ids) == len(set(test_ids))
  assert required_subject_ids <= set(subject_ids)
  assert all(subject_id.startswith("checkout.") for subject_id in subject_ids)
  assert all(_testid_is_represented(test_id, component_text) for test_id in test_ids)

def test_registry_registers_retained_fixtures_and_implemented_cases():
  registry = _read_json(REGISTRY)
  configurations = {
    configuration["configuration_id"]: configuration
    for configuration in registry["seeded_configurations"]
  }
  variants = {variant["variant_id"]: variant for variant in registry["variants"]}

  assert registry["schema_version"] == "benchmark-case-registry-v1"
  assert registry["benchmark_generation"] == "controlled-local-spas"
  assert list(variants) == ALL_CHECKOUT_SEED_IDS
  assert set(configurations) == {
    PILOT_PROFILE_ID,
    HARD_PROFILE_ID,
    CO_SEM_006_PROFILE_ID,
    CO_SEM_007_PROFILE_ID,
    CO_SEM_008_PROFILE_ID,
  }
  assert configurations[PILOT_PROFILE_ID]["seed_ids"] == PILOT_SEED_IDS
  assert configurations[PILOT_PROFILE_ID]["planned_seed_count"] == 2
  assert configurations[HARD_PROFILE_ID]["seed_ids"] == HARD_SEED_IDS
  assert configurations[HARD_PROFILE_ID]["planned_seed_count"] == 2
  assert configurations[CO_SEM_006_PROFILE_ID]["seed_ids"] == CO_SEM_006_SEED_IDS
  assert configurations[CO_SEM_006_PROFILE_ID]["planned_seed_count"] == 1
  assert configurations[CO_SEM_006_PROFILE_ID]["status"] == "implemented"
  assert configurations[CO_SEM_007_PROFILE_ID]["seed_ids"] == CO_SEM_007_SEED_IDS
  assert configurations[CO_SEM_007_PROFILE_ID]["planned_seed_count"] == 1
  assert configurations[CO_SEM_007_PROFILE_ID]["status"] == "implemented"
  assert configurations[CO_SEM_008_PROFILE_ID]["seed_ids"] == CO_SEM_008_SEED_IDS
  assert configurations[CO_SEM_008_PROFILE_ID]["planned_seed_count"] == 1
  assert configurations[CO_SEM_008_PROFILE_ID]["status"] == "implemented"


def test_registry_profile_and_mutation_targets_are_consistent():
  payload = _node_payload()
  registry = _read_json(REGISTRY)
  subjects = {subject["id"] for subject in payload["subjectList"]}
  runtime_seed_ids = set(payload["seedIds"])
  variants = {variant["variant_id"]: variant for variant in registry["variants"]}
  configurations = {
    configuration["configuration_id"]: configuration
    for configuration in registry["seeded_configurations"]
  }

  assert set(variants) == runtime_seed_ids

  for profile_id, config in configurations.items():
    assert config["seed_ids"] == payload["profileMap"][profile_id]

    mutation_keys = []
    for seed_id in config["seed_ids"]:
      variant = variants[seed_id]
      assert variant["candidate_type"] in SUPPORTED_CANDIDATE_TYPES
      assert "legacy_reference_seed_id" not in variant
      assert variant["profile"] == profile_id
      assert variant["expected_human_judgment"] == "violation"
      assert variant["expected_state"]["benchmark_state_ids"]
      assert variant["expected_state"]["routes"]
      assert variant["expected_candidate"]["candidate_type"] == variant["candidate_type"]
      assert variant["expected_evidence"]["selector_hint"]

      for target in variant["mutation_targets"]:
        assert target["subject"] in subjects
        assert target["mutation_property"]
        mutation_keys.append((target["subject"], target["mutation_property"]))

    assert len(mutation_keys) == len(set(mutation_keys))


def test_dataset_manifest_has_no_accepted_batches_or_cases():
  manifest = _read_json(MANIFEST)

  assert manifest["dataset_id"] == "accessgraph-controlled-local-spa-benchmark"
  assert manifest["version"] == "0.0.0"
  assert manifest["registry_path"] == "benchmarks/registry/benchmark-case-registry.json"
  assert isinstance(manifest["accepted_batches"], list)
  assert manifest["accepted_batches"] == []
  accepted_membership = json.dumps(manifest["accepted_batches"])
  assert PILOT_PROFILE_ID not in accepted_membership
  assert HARD_PROFILE_ID not in accepted_membership
  assert CO_SEM_006_PROFILE_ID not in accepted_membership
  assert CO_SEM_007_PROFILE_ID not in accepted_membership
  assert CO_SEM_008_PROFILE_ID not in accepted_membership
  assert "co-sem-006" not in accepted_membership
  assert "co-sem-007" not in accepted_membership
  assert "co-sem-008" not in accepted_membership


def test_case_tracker_has_minimal_stable_contract():
  header, rows = _read_tracker_rows()
  case_ids = [row["case_id"].strip() for row in rows if row.get("case_id", "").strip()]

  assert header == CASE_TRACKER_HEADER
  assert not (FORBIDDEN_TRACKER_ID_FIELDS & set(header))
  for row in rows:
    assert None not in row
    assert set(row) == set(CASE_TRACKER_HEADER)
  assert len(case_ids) == len(set(case_ids))
  assert {
    row["status"].strip()
    for row in rows
    if row.get("status", "").strip()
  } <= CASE_TRACKER_STATUSES


def test_runtime_source_does_not_depend_on_thesis_seed_machinery():
  source_text = _runtime_source_text()

  for forbidden in (
    "ex" + "p-",
    "EX" + "P-",
    "expand" + "ed",
    "Expand" + "ed",
    "landmark" + "-structural-violation",
    "reviewContent" + "NestedMain",
    "co-ctrl-",
    "checkout-evaluation-v1",
    "checkout-semantic-eval",
    "semanticVariants",
    "data-active-seed-count",
  ):
    assert forbidden not in source_text


def test_runner_profile_global_matches_spa_profile_contract():
  payload = _node_payload()
  runner_text = RUNNER.read_text(encoding="utf-8")
  match = re.search(r'CHECKOUT_PROFILE_GLOBAL = "([^"]+)"', runner_text)

  assert match
  assert match.group(1) == payload["profileGlobal"]
  assert "choices=" not in runner_text


def test_runner_uses_standalone_state_namespace_without_ground_truth_fields():
  runner_text = RUNNER.read_text(encoding="utf-8")

  for state_id in ("CO-S001", "CO-S002", "CO-S003", "CO-S004", "CO-S005", "CO-S006"):
    assert state_id in runner_text

  for forbidden in (
    "EX" + "P-",
    "expected_candidate",
    "expected_evidence",
    "expected_human_judgment",
  ):
    assert forbidden not in runner_text
