# AccessGraph

AccessGraph is a state-graph-based pipeline for studying semantic web accessibility in Single-Page Applications.

This standalone research repository contains the AccessGraph acquisition and analysis pipeline, deterministic controlled local-SPA benchmark tooling, semantic candidate generation, model judgment support, and benchmark scoring utilities.

The repository tracks the supervisor-approved semantic taxonomy as 15 in-scope problem types. The current candidate pipeline supports 14 of them; `video-captions-inaccurate` is taxonomy-defined but not yet executable because the standalone pipeline does not acquire or judge caption/audio evidence.

Crawler artifacts stay neutral. Candidate generation proposes evidence-backed semantic hypotheses; model judgment, researcher review, and benchmark scoring operate afterward over saved artifacts.

## Benchmark context

The submitted thesis evaluation used a frozen 30-case controlled benchmark across three SPAs: Checkout (10), Booking (11), and Task Manager (9). The controlled post-thesis Checkout benchmark is frozen at 107 implemented cases, with implemented coverage across 14 of the 15 taxonomy families. The tracker contains 114 designs in total; the remaining seven are retained as 2 planned backlog items, 3 blocked redesign or decision items, and 2 rejected scope candidates. These development counts do not replace the frozen thesis evaluation set; see the controlled benchmark guide and `benchmarks/case-tracker.csv` for details.

## Benchmark SPA Explorer

The local Benchmark SPA Explorer is a review tool for browsing benchmark cases and opening implemented Checkout variants with their seeded SPA profile active. It is for inspection, not semantic evaluation. Non-implemented tracked designs (planned, blocked, or rejected) are visible but not launchable.

```powershell
python scripts\benchmarks\serve_benchmark_explorer.py
```

See the [Controlled benchmark guide](docs/benchmarks/controlled-benchmark-guide.md) for the full workflow.

## Start here

For the current project structure and benchmark workflow, read:

1. [Project context](docs/architecture/accessgraph-project-context.md)
2. [Current semantic taxonomy](docs/taxonomy/current-semantic-taxonomy.md)
3. [Controlled benchmark guide](docs/benchmarks/controlled-benchmark-guide.md)
4. [Semantic candidate builder](docs/candidates/semantic-candidate-builder.md)
5. [Checkout benchmark SPA](benchmarks/local-spas/checkout-flow/README.md)
