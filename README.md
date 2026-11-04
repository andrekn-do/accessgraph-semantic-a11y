# AccessGraph

AccessGraph is a research pipeline for studying semantic accessibility problems in Single-Page Applications (SPAs). It explores application states, records a state graph, extracts neutral accessibility evidence, proposes taxonomy-guided candidates, supports optional model judgment, and packages results for review and evaluation.

The central boundary is deliberate: the crawler records observable application facts but does not decide whether a semantic accessibility violation exists. Taxonomy-aware candidate generation, model or researcher judgment, reporting, and benchmark scoring happen later over saved artifacts.

## Pipeline

1. **SPA crawling** discovers bounded application states through browser interactions.
2. **State graph construction** records states, transitions, routes, and restoration metadata.
3. **Neutral evidence extraction** stores DOM, screenshots, accessibility context, names, roles, relationships, language, and nearby content.
4. **Candidate generation** uses the 15-type taxonomy to package evidence-backed hypotheses.
5. **Model judgment** optionally evaluates saved candidates through a fake, Ollama, or OpenAI provider.
6. **Reporting and evaluation** summarize judgments and score controlled benchmark recovery.

See [Project context](docs/architecture/accessgraph-project-context.md) and [Full crawl flow](docs/architecture/full-crawl-flow.md) for the architectural boundaries and artifact lifecycle.

## Current Benchmark Corpus

`benchmarks/case-tracker.csv` is the authoritative design and status tracker. At this checkpoint it contains:

| Scope | Implemented | Planned | Blocked | Rejected | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Checkout | 108 | 2 | 3 | 2 | 115 |
| Booking Scheduler | 27 | 24 | 0 | 0 | 51 |
| **Current development corpus** | **135** | **26** | **3** | **2** | **166** |

The 135 implemented cases comprise 28 easy and 107 hard cases; 46 expose evidence in the initial state and 89 after interaction. Planned, blocked, and rejected rows are designs, not executable cases.

The submitted thesis evaluation remains a separate frozen 30-case study: 10 Checkout, 11 Booking, and 9 Task Manager cases. Current post-submission development does not rewrite those historical results. The accepted dataset manifest also remains separate and currently contains no accepted batches.

## Quick Start

For a fresh clone, follow [Setup and local workflow](docs/getting-started.md). The short version is:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m playwright install chromium

Push-Location benchmarks\local-spas\checkout-flow
npm.cmd ci
Pop-Location

Push-Location benchmarks\local-spas\booking-scheduler
npm.cmd ci
Pop-Location
```

The setup guide continues with a deterministic local Checkout crawl, candidate generation, fake-provider judgment, report generation, artifact inspection, and troubleshooting.

## Benchmark Explorer

Start the local catalogue from the repository root:

```powershell
python scripts\benchmarks\serve_benchmark_explorer.py
```

The Explorer displays all 166 tracked designs. It can launch all 135 implemented variants: 108 Checkout cases and 27 Booking Scheduler cases. Select a case, choose **Open Variant**, and use the displayed interaction path for manual review. Booking deep states are prepared through the normal Services-to-Confirmation workflow; **Stop** closes the active browser and server, while opening another case stops the current session before starting the next one. Planned, blocked, and rejected designs remain visible but are not launchable. The Explorer is an inspection tool; it does not capture runs, generate candidates, score recovery, call a model, or approve dataset membership.

For a supervisor demonstration, search for `co-sem-052` to inspect a Checkout landmark case or `bs-sem-162` to inspect the seeded Review-page document language. See the [Controlled benchmark guide](docs/benchmarks/controlled-benchmark-guide.md) for deterministic validation and artifact inspection.

## Repository Map

| Path | Responsibility |
| --- | --- |
| `src/crawler/` | Browser acquisition, graph construction, restoration, and neutral evidence. |
| `src/analysis/candidates/` | Taxonomy-guided candidate generation from completed runs. |
| `src/analysis/confirmation/` | Prompt construction, context policy, and model-provider clients. |
| `src/analysis/reporting/` | Static HTML, Markdown, and JSON developer reports. |
| `src/analysis/evaluation/` | Registry loading and deterministic benchmark scoring. |
| `benchmarks/local-spas/` | Clean Checkout and Booking applications plus opt-in benchmark profiles. |
| `benchmarks/registry/families/` | Matcher-enforced expected evidence for implemented cases. |
| `benchmarks/case-tracker.csv` | Authoritative case design and implementation status. |
| `scripts/benchmarks/` | Focused acquisition, validation, inspection, and Explorer tooling. |
| `tests/` | Unit, browser, integration, registry, and benchmark regression tests. |

## Developer Guides

- [Setup and local workflow](docs/getting-started.md)
- [Implementing a controlled benchmark case](docs/benchmarks/implementing-benchmark-cases.md)
- [Controlled benchmark lifecycle](docs/benchmarks/controlled-benchmark-guide.md)
- [Current semantic taxonomy](docs/taxonomy/current-semantic-taxonomy.md)
- [Semantic candidate builder](docs/candidates/semantic-candidate-builder.md)
- [Model judgment reference](docs/confirmation/confirmation-reference.md)
- [Developer report reference](docs/reporting/developer-report-reference.md)
- [Checkout benchmark SPA](benchmarks/local-spas/checkout-flow/README.md)
- [Booking Scheduler SPA](benchmarks/local-spas/booking-scheduler/README.md)

## Current Limitations

- Explorer launching supports the implemented Checkout and Booking Scheduler corpus; the two untracked Checkout pilot configurations remain executable outside the tracker catalogue.
- The standalone repository does not contain the historical Task Manager SPA, so that thesis application cannot be started from this checkout.
- Candidate generation is hypothesis generation, not violation confirmation.
- Deterministic clean `0/1` and seeded `1/1` recovery validates benchmark plumbing, not LLM detection accuracy or general precision/recall.
- Historical model smoke summaries do not include all original run artifacts and are not independently reproducible experiments.
- The supervisor-provided Brightlane walkthrough remains at `benchmarks/local-spas/checkout-flow/public/media/brightlane-checkout-walkthrough.mp4`. Its provenance is recorded, but redistribution permission is not claimed as confirmed.
