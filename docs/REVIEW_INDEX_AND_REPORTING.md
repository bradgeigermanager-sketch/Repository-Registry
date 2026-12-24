# Review Index and Reporting Projections

## Purpose

The evidence bundles and append-only ledgers remain the authoritative records. This layer creates convenient, deterministic projections for navigation and review; it does not replace source records or make unsupported claims stronger.

## Components

- `scripts/review_reporting.py index` rebuilds `registry/indexes/review-index.json` from every directory containing a non-empty `run.json`.
- `scripts/review_reporting.py report <run_id>` renders a run bundle as Markdown.
- `schemas/review-index.schema.json` defines the generated index contract.
- `tests/test_review_reporting.py` checks determinism, report status preservation, and index schema conformance.

## Usage

From the repository root:

```bash
python scripts/review_reporting.py index
python scripts/review_reporting.py report RUN-EXAMPLE-001
python scripts/review_reporting.py report RUN-EXAMPLE-001 --output reports/RUN-EXAMPLE-001.md
pytest
```

The index command writes a derived artifact. Rebuild it after source run bundles change; do not manually edit it. Reports can be emitted to stdout or an explicitly selected output path.

## Integrity and interpretation rules

1. Per-run JSON bundles and the four append-only ledgers are source records.
2. The index contains pointers, counts, coverage, outcomes, and blockers; it does not copy full evidence content.
3. Missing run files are not interpreted as empty successful records. Runs without a readable `run.json` are omitted from the projection and must be surfaced by validation/audit tooling.
4. Partial, blocked, failed, pending, unavailable, and unverified states are preserved verbatim.
5. A generated report cannot upgrade evidence quality, validation status, or coverage completeness.
6. The index is local-checkout-derived. It must not be described as remotely current unless its source revision and successful remote readback are separately recorded.
7. Stable evidence, finding, recommendation, and validation IDs remain the cross-run navigation keys; never infer identity from array position.

## Future extensions

A later version may add repository and artifact relationship projections, but those must retain exact source repository IDs, paths, blob SHAs, and source-run references. Cross-project edges should carry evidence and confidence rather than being inferred solely from shared keywords.


## Read-only dashboard

`dashboard/index.html` provides a dependency-free, read-only browser view over the generated index. It includes:
- Run search across IDs, findings, recommendations, and blockers.
- Outcome, workstream, and coverage-state filters.
- Aggregate counts for complete runs, open findings, open recommendations, and pending/unavailable/skipped validations.
- Per-run links to the authoritative run, coverage, evidence, finding, recommendation, and validation JSON records.
- Explicit display of blockers, inventory completeness, and ledger readback state.

The dashboard does not edit Registry data and does not infer that a run is complete from its presence in the index. It escapes data before rendering and uses static HTML/JavaScript without third-party libraries.

To view it locally, rebuild the index and serve the repository root over HTTP (rather than opening the HTML file directly):

```bash
python scripts/review_reporting.py index
python -m http.server 8000
```

Then open `http://localhost:8000/dashboard/`. The dashboard expects the generated index at `registry/indexes/review-index.json`. If it is absent or cannot be loaded, the page displays an explicit error instead of fabricating an empty dashboard.

The dashboard is a development artifact on the workspace branch. It is not a public deployment; enabling or publishing GitHub Pages is a separate decision.


## Cross-project relationship browser

The dashboard also reads `registry/registry.json` as a separate catalog source and displays the currently recorded repository relationships and reusable components. Relationship entries show source and target repositories, relationship type, status, rationale, evidence-reference count, and expandable evidence identifiers. Component entries show maturity, review status, validation caveats, candidate target repositories, source artifact identifiers, and reuse constraints.

The current catalog contains seven candidate relationships and six component records. These are catalog entries, not independent validation that the proposed transfer is correct or that a target implementation exists. The dashboard preserves each recorded status and the component-specific reuse/validation caveats. The relationship browser is read-only and does not create, accept, or validate edges.
