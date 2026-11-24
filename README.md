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

The repository has two authoritative trackers: `benchmarks/case-tracker.csv` for
Checkout and Booking Scheduler, and
`extension/benchmarks/case-tracker-extension.csv` for Course Portal, Finance
Portal, and Task Manager. Together they contain:

| Scope | Implemented | Planned | Blocked | Rejected | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Checkout | 108 | 2 | 3 | 2 | 115 |
| Booking Scheduler | 50 | 1 | 0 | 0 | 51 |
| Course Portal | 69 | 7 | 0 | 0 | 76 |
| Finance Portal | 57 | 12 | 0 | 0 | 69 |
| Task Manager | 17 | 0 | 0 | 0 | 17 |
| **Current development corpus** | **301** | **22** | **3** | **2** | **328** |

Planned, blocked, and rejected rows are designs, not executable cases. Two
legacy Checkout pilot variants remain runnable fixtures outside the tracker and
are not additional implemented cases.

The broader project therefore covers five benchmark applications: Checkout,
Booking Scheduler, Task Manager, Course Portal, and Finance Portal. The
submitted thesis evaluation remains a separate frozen 30-case study: 10
Checkout, 11 Booking, and 9 Task Manager cases. Twelve taxonomy-compatible
historical Task Manager cases and five additional development cases have separate
profiles in the current tracker; this does not rewrite the submitted thesis
results.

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

npm.cmd ci --prefix extension\apps\course-portal
npm.cmd ci --prefix extension\apps\finance-portal
npm.cmd ci --prefix extension\apps\task-manager
npm.cmd ci --prefix extension\tools
```

The setup guide continues with a deterministic local Checkout crawl, candidate generation, fake-provider judgment, report generation, artifact inspection, and troubleshooting.

## Benchmark Explorer

Start the local catalogue from the repository root:

```powershell
python scripts\benchmarks\serve_benchmark_explorer.py
```

The Explorer displays all 328 development-tracker designs and can launch 301
implemented variants across Checkout, Booking Scheduler, Course Portal,
Finance Portal, and Task Manager. Its **Dataset Coverage** view derives
application totals, taxonomy coverage, the taxonomy-by-application matrix,
interaction requirements, and the 121-case accepted current-policy cohort from
the repository trackers, taxonomy, registries, and active policy manifests.
Use **Refresh** after repository data changes; each request rebuilds the
dashboard from those sources. Implemented counts describe runnable development
cases, while accepted-policy counts describe the independently selected policy
cohort. Matrix cells open the corresponding cases in the existing case browser.
Select **Seeded** or **Clean**, choose **Open Variant**, and use
the displayed initial route, canonical state, and interaction path for manual
review. Opening another case or mode stops the active browser and SPA before
starting its replacement. Install each SPA's locked dependencies before its
first launch; Playwright Chromium is also required.

The Explorer is an inspection tool; it does not capture runs, generate
candidates, score recovery, call a model, or approve dataset membership.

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
| `extension/` | Course and Finance apps, tracker, registries, tests, and validation tooling. |
| `extension/artifact_validation/` | Reviewed isolation contracts, provenance, approvals, and permanent references. |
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
- [Dataset extension](extension/README.md)
- [Artifact-isolation validation](extension/artifact_validation/README.md)
- [Risk-based semantic review](extension/docs/semantic-quality-review.md)

## Reproduce The Validated Integration

On Windows, use a fresh short `--basetemp` path for each full run. The longer
worktree-local path exceeded Windows path limits in 24 tests; the complete
short-path rerun passed without skipping tests.

```powershell
$env:ACCESSGRAPH_EXTENSION_TESTS = "1"
python -m pytest extension/tests --basetemp C:\t\agr-ext-full-20261115 -q -ra
python -m pytest tests --basetemp C:\t\agr-original-full-20261115 -q -ra
python -m extension.tools.current_policy_validation `
  --output-root .validation-artifacts\current-policy-reproduction
```

The verified results are 495 extension tests, 942 original tests, and artifact
isolation of 119 PASS, zero FAIL, and two `INSUFFICIENT_EVIDENCE` cases. Choose
new output and basetemp directories when repeating the commands.

## Current Limitations

- Explorer launching covers Checkout, Booking Scheduler, Course Portal,
  Finance Portal, and Task Manager across the 328-design catalogue, including
  301 implemented cases.
- Candidate generation is hypothesis generation, not violation confirmation.
- Deterministic clean `0/1` and seeded `1/1` recovery validates benchmark plumbing, not LLM detection accuracy or general precision/recall.
- Historical model smoke summaries do not include all original run artifacts and are not independently reproducible experiments.
- The supervisor-provided Brightlane walkthrough remains at `benchmarks/local-spas/checkout-flow/public/media/brightlane-checkout-walkthrough.mp4`. Its provenance is recorded, but redistribution permission is not claimed as confirmed.
