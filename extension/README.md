# AccessGraph dataset extension

New controlled benchmark cases in two new apps. This folder only adds files: no file that exists on `main` is changed, and the existing Checkout and Booking cases are untouched.

| App | Case IDs | Folder |
| --- | --- | --- |
| Course portal (Halden Academy, fictional) | `cp-sem-001` to `cp-sem-054` | `apps/course-portal/` |
| Finance portal (Fennick Bank, fictional) | `fp-sem-001` to `fp-sem-046` | `apps/finance-portal/` |

## Layout

| Path | Content |
| --- | --- |
| `benchmarks/case-tracker-extension.csv` | Case designs and status, same 14 columns as `benchmarks/case-tracker.csv`. |
| `apps/<app>/` | Vite + React app; same subjects/seeds/profiles/effects architecture as Booking Scheduler. |
| `registry/<app>/` | Registry root manifest and family files, same schema as `benchmarks/registry/`. |
| `scripts/<app>/` | SPA process and focused-acquisition runner, built on the existing `src/` pipeline. |
| `tests/<app>/` | One focused test per implemented case plus app baseline tests. |
| `tools/check_case.py` | Clean-vs-seeded single-fault and axe-core equality check. |

Video narration references live in `benchmarks/reference/ext-*/` because the existing media-reference loader only reads that folder; they are new files only.

## Running

Extension tests are hidden from the default `pytest` run by `conftest.py`, so existing test results are unchanged. Run them explicitly:

```bash
ACCESSGRAPH_EXTENSION_TESTS=1 python -m pytest extension/tests
```

## Case standard

Each implemented case follows `docs/benchmarks/implementing-benchmark-cases.md`: one seed, one independent profile, one registry variant, clean recovery `0/1`, seeded recovery `1/1`, zero extra matches, plus a single-fault diff and unchanged axe-core results between clean and seeded states. Cases the existing pipeline cannot support stay `planned`; the pipeline was not modified to make them pass.
