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
