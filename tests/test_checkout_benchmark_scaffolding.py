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
PILOT_SEED_IDS = ["co-sem-001", "co-sem-002"]
HARD_SEED_IDS = ["co-sem-004", "co-sem-005"]
IMPLEMENTED_DATASET_CASES = {
  "checkout-co-sem-006": {
    "seed_ids": ["co-sem-006"],
    "product_effects": {"imageAltOverrides": {"prod-desk-lamp": "A dog"}},
  },
  "checkout-co-sem-007": {
    "seed_ids": ["co-sem-007"],
    "product_effects": {"imageAltOverrides": {"prod-desk-lamp": "Floor lamp"}},
  },
  "checkout-co-sem-008": {
    "seed_ids": ["co-sem-008"],
    "product_effects": {"imageAltOverrides": {"prod-desk-lamp": "User profile avatar"}},
  },
  "checkout-co-sem-009": {
    "seed_ids": ["co-sem-009"],
    "product_effects": {"imageAltOverrides": {"prod-desk-lamp": "Purple desk lamp"}},
  },
  "checkout-co-sem-010": {
    "seed_ids": ["co-sem-010"],
    "product_effects": {"imageAltOverrides": {"prod-desk-lamp": "Two desk lamps"}},
  },
  "checkout-co-sem-011": {
    "seed_ids": ["co-sem-011"],
    "app_effects": {"rootLang": "en", "rootLangByRoute": {"products": "da"}},
    "product_effects": {},
  },
  "checkout-co-sem-012": {
    "seed_ids": ["co-sem-012"],
    "app_effects": {"rootLang": "en", "rootLangByRoute": {}},
    "product_effects_subset": {
      "productsContentOverrides": {
        "route": {"heading": "Productos"},
        "list": {"heading": "Productos destacados"},
        "products": {
          "prod-desk-lamp": {"name": "Lampara de escritorio"},
        },
        "cartSummary": {"heading": "Resumen del carrito"},
      },
    },
  },
  "checkout-co-sem-013": {
    "seed_ids": ["co-sem-013"],
    "app_effects": {"rootLang": "en", "rootLangByRoute": {"cart": "da"}},
    "product_effects": {},
  },
  "checkout-co-sem-014": {
    "seed_ids": ["co-sem-014"],
    "app_effects": {"rootLang": "en", "rootLangByRoute": {}},
    "cart_effects_subset": {
      "cartContentOverrides": {
        "route": {"heading": "Carrito"},
        "cartSection": {"heading": "Articulos del carrito"},
        "cartSummary": {"heading": "Resumen del carrito"},
      },
    },
    "product_effects": {},
  },
  "checkout-co-sem-015": {
    "seed_ids": ["co-sem-015"],
    "app_effects": {"rootLang": "en", "rootLangByRoute": {"products": "en"}},
    "product_effects": {},
  },
  "checkout-co-sem-016": {
    "seed_ids": ["co-sem-016"],
    "local_language_effects": {
      "localLangOverrides": {"checkout.products.description": "fr"}
    },
    "product_effects": {},
  },
  "checkout-co-sem-017": {
    "seed_ids": ["co-sem-017"],
    "local_language_effects": {
      "localLangOverrides": {"checkout.products.cartSummary": "de"}
    },
    "product_effects": {},
  },
  "checkout-co-sem-018": {
    "seed_ids": ["co-sem-018"],
    "local_language_effects": {
      "localLangOverrides": {"checkout.cart.description": "fr"}
    },
    "product_effects": {},
  },
  "checkout-co-sem-019": {
    "seed_ids": ["co-sem-019"],
    "local_language_effects": {
      "localLangOverrides": {"checkout.products.description": "en"}
    },
    "product_effects": {},
  },
  "checkout-co-sem-020": {
    "seed_ids": ["co-sem-020"],
    "link_effects": {
      "linkTextOverrides": {"checkout.navigation.cart": "Weather forecast"}
    },
    "product_effects": {},
  },
  "checkout-co-sem-021": {
    "seed_ids": ["co-sem-021"],
    "link_effects": {
      "linkAccessibleNameOverrides": {
        "checkout.navigation.cart": "Weather forecast"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-022": {
    "seed_ids": ["co-sem-022"],
    "link_effects": {
      "linkAccessibleNameOverrides": {"checkout.navigation.cart": "Cart"},
      "linkTextOverrides": {"checkout.navigation.cart": "Weather forecast"},
    },
    "product_effects": {},
  },
  "checkout-co-sem-023": {
    "seed_ids": ["co-sem-023"],
    "link_effects": {
      "linkTextOverrides": {"checkout.navigation.cart": "Shipping address"}
    },
    "product_effects": {},
  },
  "checkout-co-sem-024": {
    "seed_ids": ["co-sem-024"],
    "link_effects": {
      "linkAccessibleNameOverrides": {
        "checkout.navigation.cart": "Shipping address"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-025": {
    "seed_ids": ["co-sem-025"],
    "link_effects": {
      "linkAccessibleNameOverrides": {
        "checkout.navigation.cart": "Cart"
      },
      "linkTextOverrides": {
        "checkout.navigation.cart": "Shipping address"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-026": {
    "seed_ids": ["co-sem-026"],
    "link_effects": {
      "linkTextOverrides": {
        "checkout.navigation.cart": "Click here"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-027": {
    "seed_ids": ["co-sem-027"],
    "link_effects": {
      "linkTextOverrides": {
        "checkout.support.returns": "Shipping information"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-028": {
    "seed_ids": ["co-sem-028"],
    "button_effects": {
      "buttonTextOverrides": {
        "checkout.products.notebookSet.addButton": "Weather forecast"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-029": {
    "seed_ids": ["co-sem-029"],
    "button_effects": {
      "buttonAccessibleNameOverrides": {
        "checkout.products.notebookSet.addButton": "Weather forecast"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-030": {
    "seed_ids": ["co-sem-030"],
    "button_effects": {
      "buttonAccessibleNameOverrides": {
        "checkout.products.notebookSet.addButton": "Add Notebook set"
      },
      "buttonTextOverrides": {
        "checkout.products.notebookSet.addButton": "Weather forecast"
      },
    },
    "product_effects": {},
  },
  "checkout-co-sem-031": {
    "seed_ids": ["co-sem-031"],
    "button_effects": {
      "buttonTextOverrides": {
        "checkout.products.notebookSet.addButton": "Remove Notebook set"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-032": {
    "seed_ids": ["co-sem-032"],
    "button_effects": {
      "buttonAccessibleNameOverrides": {
        "checkout.products.notebookSet.addButton": "Remove Notebook set"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-033": {
    "seed_ids": ["co-sem-033"],
    "button_effects": {
      "buttonAccessibleNameOverrides": {
        "checkout.products.notebookSet.addButton": "Add Notebook set"
      },
      "buttonTextOverrides": {
        "checkout.products.notebookSet.addButton": "Remove Notebook set"
      },
    },
    "product_effects": {},
  },
  "checkout-co-sem-034": {
    "seed_ids": ["co-sem-034"],
    "button_effects": {
      "buttonTextOverrides": {
        "checkout.products.notebookSet.addButton": "Submit"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-035": {
    "seed_ids": ["co-sem-035"],
    "button_effects": {
      "buttonTextOverrides": {
        "checkout.products.notebookSet.addButton": "Add Cable organizer"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-036": {
    "seed_ids": ["co-sem-036"],
    "product_effects": {},
    "widget_effects": {
      "widgetTextOverrides": {
        "checkout.products.categoryTabs.deskAccessories": "Fishing supplies"
      }
    },
  },
  "checkout-co-sem-037": {
    "seed_ids": ["co-sem-037"],
    "product_effects": {},
    "widget_effects": {
      "widgetTextOverrides": {
        "checkout.products.categoryTabs.deskAccessories": "Stationery"
      }
    },
  },
  "checkout-co-sem-038": {
    "seed_ids": ["co-sem-038"],
    "product_effects": {},
    "widget_effects": {
      "widgetAccessibleNameOverrides": {
        "checkout.products.categoryTabs.deskAccessories": "Fishing supplies"
      }
    },
  },
  "checkout-co-sem-039": {
    "seed_ids": ["co-sem-039"],
    "product_effects": {},
    "widget_effects": {
      "widgetAccessibleNameOverrides": {
        "checkout.products.categoryTabs.deskAccessories": "Desk accessories"
      },
      "widgetTextOverrides": {
        "checkout.products.categoryTabs.deskAccessories": "Fishing supplies"
      }
    },
  },
  "checkout-co-sem-040": {
    "seed_ids": ["co-sem-040"],
    "heading_effects": {
      "headingTextOverrides": {
        "checkout.products.pageHeading": "Information"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-041": {
    "seed_ids": ["co-sem-041"],
    "heading_effects": {
      "headingTextOverrides": {
        "checkout.products.pageHeading": "Payment details"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-042": {
    "seed_ids": ["co-sem-042"],
    "heading_effects": {
      "headingTextOverrides": {
        "checkout.products.pageHeading": "Fishing techniques"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-043": {
    "seed_ids": ["co-sem-043"],
    "heading_effects": {
      "headingTextOverrides": {
        "checkout.products.featuredProductsHeading": "Details"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-044": {
    "seed_ids": ["co-sem-044"],
    "heading_effects": {
      "headingTextOverrides": {
        "checkout.products.featuredProductsHeading": "Order summary"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-045": {
    "seed_ids": ["co-sem-045"],
    "heading_effects": {
      "headingTextOverrides": {
        "checkout.products.featuredProductsHeading": "Weather forecast"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-046": {
    "seed_ids": ["co-sem-046"],
    "heading_effects": {
      "headingTextOverrides": {
        "checkout.products.featuredProductsHeading": "Desk lamps"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-047": {
    "seed_ids": ["co-sem-047"],
    "heading_effects": {
      "headingTextOverrides": {
        "checkout.cart.pageHeading": "Products"
      }
    },
    "product_effects": {},
  },
  "checkout-co-sem-048": {
    "seed_ids": ["co-sem-048"],
    "product_effects": {},
    "semantic_element_effects": {
      "semanticRoleOverrides": {
        "checkout.app.statusRegion.cartUpdate": "search"
      }
    },
  },
  "checkout-co-sem-049": {
    "seed_ids": ["co-sem-049"],
    "product_effects": {},
    "semantic_element_effects": {
      "semanticRoleOverrides": {
        "checkout.app.statusRegion.cartUpdate": "article"
      }
    },
  },
  "checkout-co-sem-050": {
    "seed_ids": ["co-sem-050"],
    "product_effects": {},
    "semantic_element_effects": {
      "semanticRoleOverrides": {
        "checkout.cart.shippingInformationDialog": "article"
      }
    },
  },
  "checkout-co-sem-051": {
    "seed_ids": ["co-sem-051"],
    "product_effects": {},
    "semantic_element_effects": {
      "semanticRoleOverrides": {
        "checkout.cart.shippingInformationDialog": "status"
      }
    },
  },
  "checkout-co-sem-052": {
    "seed_ids": ["co-sem-052"],
    "landmark_effects": {
      "landmarkAccessibleNameOverrides": {
        "checkout.navigation.routes": "Order totals"
      }
    },
    "product_effects": {},
  },
}
IMPLEMENTED_DATASET_PROFILE_IDS = list(IMPLEMENTED_DATASET_CASES)
IMPLEMENTED_DATASET_SEED_IDS = [
  seed_id
  for case in IMPLEMENTED_DATASET_CASES.values()
  for seed_id in case["seed_ids"]
]
ALL_CHECKOUT_SEED_IDS = [
  *PILOT_SEED_IDS,
  *HARD_SEED_IDS,
  *IMPLEMENTED_DATASET_SEED_IDS,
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
    const appEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "appEffects.js").as_uri())});
    const addressEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "addressEffects.js").as_uri())});
    const buttonEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "buttonEffects.js").as_uri())});
    const cartEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "cartEffects.js").as_uri())});
    const headingEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "headingEffects.js").as_uri())});
    const landmarkEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "landmarkEffects.js").as_uri())});
    const linkEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "linkEffects.js").as_uri())});
    const localLanguageEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "localLanguageEffects.js").as_uri())});
    const paymentEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "paymentEffects.js").as_uri())});
    const productsEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "productsEffects.js").as_uri())});
    const reviewEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "reviewEffects.js").as_uri())});
    const semanticElementEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "semanticElementEffects.js").as_uri())});
    const widgetEffects = await import({json.dumps((CHECKOUT_SRC_ROOT / "benchmark" / "effects" / "widgetEffects.js").as_uri())});

    const pilotActiveSeeds = profiles.getActiveSeeds(profiles.CHECKOUT_PILOT_PROFILE);
    const hardActiveSeeds = profiles.getActiveSeeds(profiles.CHECKOUT_HARD_PILOT_PROFILE);
    const implementedProfileIds = {json.dumps(IMPLEMENTED_DATASET_PROFILE_IDS)};
    const effectsForSeeds = (activeSeeds) => ({{
      appEffects: appEffects.resolveAppEffects(activeSeeds),
      addressEffects: addressEffects.resolveAddressEffects(activeSeeds),
      buttonEffects: buttonEffects.resolveButtonEffects(activeSeeds),
      cartEffects: cartEffects.resolveCartEffects(activeSeeds),
      headingEffects: headingEffects.resolveHeadingEffects(activeSeeds),
      landmarkEffects: landmarkEffects.resolveLandmarkEffects(activeSeeds),
      linkEffects: linkEffects.resolveLinkEffects(activeSeeds),
      localLanguageEffects: localLanguageEffects.resolveLocalLanguageEffects(activeSeeds),
      paymentEffects: paymentEffects.resolvePaymentEffects(activeSeeds),
      productEffects: productsEffects.resolveProductsEffects(activeSeeds),
      reviewEffects: reviewEffects.resolveReviewEffects(activeSeeds),
      semanticElementEffects: semanticElementEffects.resolveSemanticElementEffects(activeSeeds),
      widgetEffects: widgetEffects.resolveWidgetEffects(activeSeeds),
    }});
    const implementedProfiles = Object.fromEntries(
      implementedProfileIds.map((profileId) => {{
        const activeSeeds = profiles.getActiveSeeds(profileId);
        return [profileId, {{
          activeSeeds,
          ...effectsForSeeds(activeSeeds),
        }}];
      }})
    );

    console.log(JSON.stringify({{
      subjectList: subjects.CHECKOUT_SUBJECT_LIST,
      seedIds: seeds.CHECKOUT_BENCHMARK_SEED_IDS,
      profileMap: Object.fromEntries(
        Object.entries(profiles.CHECKOUT_PROFILES).map(([key, value]) => [key, [...value]])
      ),
      cleanProfileId: profiles.CHECKOUT_CLEAN_PROFILE,
      pilotProfileId: profiles.CHECKOUT_PILOT_PROFILE,
      hardProfileId: profiles.CHECKOUT_HARD_PILOT_PROFILE,
      profileGlobal: profiles.CHECKOUT_PROFILE_GLOBAL,
      implementedProfiles,
      noProfileActiveSeeds: profiles.getActiveSeeds(),
      unknownProfileActiveSeeds: profiles.getActiveSeeds("checkout-unknown-profile"),
      cleanProfileActiveSeeds: profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE),
      pilotProfileActiveSeeds: pilotActiveSeeds,
      hardProfileActiveSeeds: hardActiveSeeds,
      noProfileAppEffects: appEffects.resolveAppEffects(profiles.getActiveSeeds()),
      cleanAppEffects: appEffects.resolveAppEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      unknownAppEffects: appEffects.resolveAppEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      pilotAppEffects: appEffects.resolveAppEffects(pilotActiveSeeds),
      hardAppEffects: appEffects.resolveAppEffects(hardActiveSeeds),
      noProfileLocalLanguageEffects: localLanguageEffects.resolveLocalLanguageEffects(profiles.getActiveSeeds()),
      cleanLocalLanguageEffects: localLanguageEffects.resolveLocalLanguageEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      unknownLocalLanguageEffects: localLanguageEffects.resolveLocalLanguageEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      pilotLocalLanguageEffects: localLanguageEffects.resolveLocalLanguageEffects(pilotActiveSeeds),
      hardLocalLanguageEffects: localLanguageEffects.resolveLocalLanguageEffects(hardActiveSeeds),
      noProfileAddressEffects: addressEffects.resolveAddressEffects(profiles.getActiveSeeds()),
      noProfileButtonEffects: buttonEffects.resolveButtonEffects(profiles.getActiveSeeds()),
      noProfileCartEffects: cartEffects.resolveCartEffects(profiles.getActiveSeeds()),
      noProfileHeadingEffects: headingEffects.resolveHeadingEffects(profiles.getActiveSeeds()),
      noProfileLandmarkEffects: landmarkEffects.resolveLandmarkEffects(profiles.getActiveSeeds()),
      noProfileLinkEffects: linkEffects.resolveLinkEffects(profiles.getActiveSeeds()),
      cleanAddressEffects: addressEffects.resolveAddressEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      cleanButtonEffects: buttonEffects.resolveButtonEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      cleanCartEffects: cartEffects.resolveCartEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      cleanHeadingEffects: headingEffects.resolveHeadingEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      cleanLandmarkEffects: landmarkEffects.resolveLandmarkEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      cleanLinkEffects: linkEffects.resolveLinkEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      unknownAddressEffects: addressEffects.resolveAddressEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      unknownButtonEffects: buttonEffects.resolveButtonEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      unknownCartEffects: cartEffects.resolveCartEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      unknownHeadingEffects: headingEffects.resolveHeadingEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      unknownLandmarkEffects: landmarkEffects.resolveLandmarkEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      unknownLinkEffects: linkEffects.resolveLinkEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      pilotAddressEffects: addressEffects.resolveAddressEffects(pilotActiveSeeds),
      pilotButtonEffects: buttonEffects.resolveButtonEffects(pilotActiveSeeds),
      pilotCartEffects: cartEffects.resolveCartEffects(pilotActiveSeeds),
      pilotHeadingEffects: headingEffects.resolveHeadingEffects(pilotActiveSeeds),
      pilotLandmarkEffects: landmarkEffects.resolveLandmarkEffects(pilotActiveSeeds),
      pilotLinkEffects: linkEffects.resolveLinkEffects(pilotActiveSeeds),
      hardAddressEffects: addressEffects.resolveAddressEffects(hardActiveSeeds),
      hardButtonEffects: buttonEffects.resolveButtonEffects(hardActiveSeeds),
      hardCartEffects: cartEffects.resolveCartEffects(hardActiveSeeds),
      hardHeadingEffects: headingEffects.resolveHeadingEffects(hardActiveSeeds),
      hardLandmarkEffects: landmarkEffects.resolveLandmarkEffects(hardActiveSeeds),
      hardLinkEffects: linkEffects.resolveLinkEffects(hardActiveSeeds),
      noProfilePaymentEffects: paymentEffects.resolvePaymentEffects(profiles.getActiveSeeds()),
      cleanPaymentEffects: paymentEffects.resolvePaymentEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      unknownPaymentEffects: paymentEffects.resolvePaymentEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      pilotPaymentEffects: paymentEffects.resolvePaymentEffects(pilotActiveSeeds),
      hardPaymentEffects: paymentEffects.resolvePaymentEffects(hardActiveSeeds),
      noProfileProductEffects: productsEffects.resolveProductsEffects(profiles.getActiveSeeds()),
      cleanProductEffects: productsEffects.resolveProductsEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      unknownProductEffects: productsEffects.resolveProductsEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      pilotProductEffects: productsEffects.resolveProductsEffects(pilotActiveSeeds),
      hardProductEffects: productsEffects.resolveProductsEffects(hardActiveSeeds),
      noProfileReviewEffects: reviewEffects.resolveReviewEffects(profiles.getActiveSeeds()),
      cleanReviewEffects: reviewEffects.resolveReviewEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      unknownReviewEffects: reviewEffects.resolveReviewEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      pilotReviewEffects: reviewEffects.resolveReviewEffects(pilotActiveSeeds),
      hardReviewEffects: reviewEffects.resolveReviewEffects(hardActiveSeeds),
      noProfileSemanticElementEffects: semanticElementEffects.resolveSemanticElementEffects(profiles.getActiveSeeds()),
      cleanSemanticElementEffects: semanticElementEffects.resolveSemanticElementEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      unknownSemanticElementEffects: semanticElementEffects.resolveSemanticElementEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      pilotSemanticElementEffects: semanticElementEffects.resolveSemanticElementEffects(pilotActiveSeeds),
      hardSemanticElementEffects: semanticElementEffects.resolveSemanticElementEffects(hardActiveSeeds),
      noProfileWidgetEffects: widgetEffects.resolveWidgetEffects(profiles.getActiveSeeds()),
      cleanWidgetEffects: widgetEffects.resolveWidgetEffects(
        profiles.getActiveSeeds(profiles.CHECKOUT_CLEAN_PROFILE)
      ),
      unknownWidgetEffects: widgetEffects.resolveWidgetEffects(
        profiles.getActiveSeeds("checkout-unknown-profile")
      ),
      pilotWidgetEffects: widgetEffects.resolveWidgetEffects(pilotActiveSeeds),
      hardWidgetEffects: widgetEffects.resolveWidgetEffects(hardActiveSeeds),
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


def _assert_nested_subset(expected: object, actual: object) -> None:
  if isinstance(expected, dict):
    assert isinstance(actual, dict)
    for key, expected_value in expected.items():
      assert key in actual
      _assert_nested_subset(expected_value, actual[key])
    return

  assert actual == expected


def _testid_is_represented(test_id: str, source_text: str) -> bool:
  if test_id in source_text:
    return True
  dynamic_prefixes = {
    "product-add-": "product-add-${product.id}",
    "product-category-tab-": "product-category-tab-${category.id}",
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
  assert set(payload["implementedProfiles"]) == set(IMPLEMENTED_DATASET_PROFILE_IDS)
  assert payload["noProfileActiveSeeds"] == []
  assert payload["unknownProfileActiveSeeds"] == []
  assert payload["cleanProfileActiveSeeds"] == []
  assert payload["pilotProfileActiveSeeds"] == PILOT_SEED_IDS
  assert payload["hardProfileActiveSeeds"] == HARD_SEED_IDS

  for profile_id, expected_case in IMPLEMENTED_DATASET_CASES.items():
    assert payload["implementedProfiles"][profile_id]["activeSeeds"] == expected_case["seed_ids"]

  for profile_id, profile_seed_ids in payload["profileMap"].items():
    assert profile_id.startswith("checkout-")
    assert set(profile_seed_ids) <= seed_ids


def test_effect_resolvers_keep_clean_and_unknown_profiles_unmutated():
  payload = _node_payload()

  default_app_effects = {"rootLang": "en", "rootLangByRoute": {}}

  assert payload["noProfileAppEffects"] == default_app_effects
  assert payload["cleanAppEffects"] == default_app_effects
  assert payload["unknownAppEffects"] == default_app_effects
  assert payload["noProfileAddressEffects"] == {}
  assert payload["noProfileButtonEffects"] == {}
  assert payload["noProfileCartEffects"] == {}
  assert payload["noProfileHeadingEffects"] == {}
  assert payload["noProfileLandmarkEffects"] == {}
  assert payload["noProfileLinkEffects"] == {}
  assert payload["cleanAddressEffects"] == {}
  assert payload["cleanButtonEffects"] == {}
  assert payload["cleanCartEffects"] == {}
  assert payload["cleanHeadingEffects"] == {}
  assert payload["cleanLandmarkEffects"] == {}
  assert payload["cleanLinkEffects"] == {}
  assert payload["unknownAddressEffects"] == {}
  assert payload["unknownButtonEffects"] == {}
  assert payload["unknownCartEffects"] == {}
  assert payload["unknownHeadingEffects"] == {}
  assert payload["unknownLandmarkEffects"] == {}
  assert payload["unknownLinkEffects"] == {}
  assert payload["noProfileProductEffects"] == {}
  assert payload["cleanProductEffects"] == {}
  assert payload["unknownProductEffects"] == {}
  assert payload["noProfilePaymentEffects"] == {}
  assert payload["cleanPaymentEffects"] == {}
  assert payload["unknownPaymentEffects"] == {}
  assert payload["noProfileReviewEffects"] == {}
  assert payload["cleanReviewEffects"] == {}
  assert payload["unknownReviewEffects"] == {}
  assert payload["noProfileSemanticElementEffects"] == {}
  assert payload["cleanSemanticElementEffects"] == {}
  assert payload["unknownSemanticElementEffects"] == {}
  assert payload["noProfileWidgetEffects"] == {}
  assert payload["cleanWidgetEffects"] == {}
  assert payload["unknownWidgetEffects"] == {}
  assert payload["noProfileLocalLanguageEffects"] == {}
  assert payload["cleanLocalLanguageEffects"] == {}
  assert payload["unknownLocalLanguageEffects"] == {}
  assert payload["pilotAddressEffects"] == {"streetAutocomplete": "email"}
  assert payload["pilotButtonEffects"] == {}
  assert payload["pilotCartEffects"] == {}
  assert payload["pilotHeadingEffects"] == {}
  assert payload["pilotLandmarkEffects"] == {}
  assert payload["pilotLinkEffects"] == {}
  assert payload["pilotLocalLanguageEffects"] == {}
  assert payload["pilotProductEffects"] == {
    "deskLampAddButtonAccessibleName": "Remove Desk lamp"
  }
  assert payload["pilotAppEffects"] == default_app_effects
  assert payload["pilotPaymentEffects"] == {}
  assert payload["pilotReviewEffects"] == {}
  assert payload["pilotSemanticElementEffects"] == {}
  assert payload["pilotWidgetEffects"] == {}
  assert payload["hardAddressEffects"] == {
    "suppressPostalCodeValidationText": True
  }
  assert payload["hardButtonEffects"] == {}
  assert payload["hardCartEffects"] == {}
  assert payload["hardHeadingEffects"] == {}
  assert payload["hardLandmarkEffects"] == {}
  assert payload["hardLinkEffects"] == {}
  assert payload["hardLocalLanguageEffects"] == {}
  assert payload["hardAppEffects"] == default_app_effects
  assert payload["hardProductEffects"] == {}
  assert payload["hardPaymentEffects"] == {
    "cardNumberBeforeCardholderFocus": True
  }
  assert payload["hardReviewEffects"] == {}
  assert payload["hardSemanticElementEffects"] == {}
  assert payload["hardWidgetEffects"] == {}

  for profile_id, expected_case in IMPLEMENTED_DATASET_CASES.items():
    profile_payload = payload["implementedProfiles"][profile_id]
    assert profile_payload["appEffects"] == expected_case.get(
      "app_effects",
      default_app_effects,
    )
    assert profile_payload["addressEffects"] == {}
    assert profile_payload["buttonEffects"] == expected_case.get(
      "button_effects",
      {},
    )
    if "cart_effects_subset" in expected_case:
      _assert_nested_subset(
        expected_case["cart_effects_subset"],
        profile_payload["cartEffects"],
      )
    else:
      assert profile_payload["cartEffects"] == expected_case.get("cart_effects", {})
    assert profile_payload["headingEffects"] == expected_case.get(
      "heading_effects",
      {},
    )
    assert profile_payload["landmarkEffects"] == expected_case.get(
      "landmark_effects",
      {},
    )
    assert profile_payload["linkEffects"] == expected_case.get("link_effects", {})
    assert profile_payload["localLanguageEffects"] == expected_case.get(
      "local_language_effects",
      {},
    )
    assert profile_payload["paymentEffects"] == {}
    assert profile_payload["semanticElementEffects"] == expected_case.get(
      "semantic_element_effects",
      {},
    )
    assert profile_payload["widgetEffects"] == expected_case.get(
      "widget_effects",
      {},
    )
    if "product_effects" in expected_case:
      assert profile_payload["productEffects"] == expected_case["product_effects"]
    else:
      _assert_nested_subset(
        expected_case["product_effects_subset"],
        profile_payload["productEffects"],
      )
    assert profile_payload["reviewEffects"] == {}


def test_checkout_subject_inventory_is_unique_and_maps_to_dom_testids():
  payload = _node_payload()
  subjects = payload["subjectList"]
  subject_ids = [subject["id"] for subject in subjects]
  test_ids = [subject["testId"] for subject in subjects if subject.get("testId")]
  component_text = _component_source_text()
  required_subject_ids = {
    "checkout.page.root",
    "checkout.navigation.routes",
    "checkout.products.pageHeading",
    "checkout.products.featuredProductsHeading",
    "checkout.products.description",
    "checkout.products.cartSummary",
    "checkout.products.categoryTabs.deskAccessories",
    "checkout.cart.pageHeading",
    "checkout.cart.description",
    "checkout.cart.shippingInformationDialog",
    "checkout.products.deskLamp.image",
    "checkout.products.deskLamp.addButton",
    "checkout.products.notebookSet.addButton",
    "checkout.address.street",
    "checkout.app.statusRegion.cartUpdate",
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
    *IMPLEMENTED_DATASET_PROFILE_IDS,
  }
  assert configurations[PILOT_PROFILE_ID]["seed_ids"] == PILOT_SEED_IDS
  assert configurations[PILOT_PROFILE_ID]["planned_seed_count"] == 2
  assert configurations[HARD_PROFILE_ID]["seed_ids"] == HARD_SEED_IDS
  assert configurations[HARD_PROFILE_ID]["planned_seed_count"] == 2
  for profile_id, expected_case in IMPLEMENTED_DATASET_CASES.items():
    assert configurations[profile_id]["seed_ids"] == expected_case["seed_ids"]
    assert configurations[profile_id]["planned_seed_count"] == 1
    assert configurations[profile_id]["status"] == "implemented"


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
      if variant["expected_evidence"].get("bucket") != "page":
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
  for profile_id, expected_case in IMPLEMENTED_DATASET_CASES.items():
    assert profile_id not in accepted_membership
    for seed_id in expected_case["seed_ids"]:
      assert seed_id not in accepted_membership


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

  for state_id in (
    "CO-S001",
    "CO-S002",
    "CO-S003",
    "CO-S004",
    "CO-S005",
    "CO-S006",
    "CO-S007",
    "CO-S009",
    "CO-S010",
  ):
    assert state_id in runner_text

  for forbidden in (
    "EX" + "P-",
    "expected_candidate",
    "expected_evidence",
    "expected_human_judgment",
  ):
    assert forbidden not in runner_text
