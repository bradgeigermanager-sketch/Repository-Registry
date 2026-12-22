# Review Evidence and Workflow System

## Purpose

This system makes coordinated reviews auditable and machine-checkable. It records what was inspected, which immutable source revision supports each assertion, how deeply an artifact was reviewed, which validations ran, and whether resulting recommendations or changes were persisted.

It supplements the existing Registry model and four append-only ledgers. It does not rewrite prior records or treat historical entries as if they had been created under these schemas.

## Record model

| Record | Responsibility | Stable identity |
|---|---|---|
| Evidence | Exact source, revision, retrieval time, content identity, epistemic status | evidence_id |
| Finding | One review assertion, category, severity, confidence, evidence links | finding_id |
| Coverage | Workstream/repository/artifact review state and depth | coverage_id |
| Validation | A test/check against a precise target revision and method | validation_id |
| Run | Coordinated cycle, lane coverage, inventory completeness, ledger persistence | run_id |
| Recommendation | Actionable proposal with evidence, priority, disposition and implementation refs | recommendation_id |

The four legacy ledgers remain the durable history for changes, recommendations, ideas, and runs. New evidence/finding/coverage/validation records are immutable run artifacts stored under `registry/reviews/<run_id>/`; the run record references them. Derived summaries are rebuildable views, never the sole record.

## Evidence and epistemic discipline

- `observed`: directly returned by a source or inspected artifact; cite its locator and immutable revision where available.
- `externally_verified`: independently checked against an authoritative external source; record the source and date.
- `source_claim`: what a paper, README, skill, or repository author asserts; not independently validated by being quoted.
- `inference`: reasoned conclusion derived from evidence; state limitations.
- `hypothesis`: tentative idea requiring validation.
- `user_assertion`: user-provided intent or context, not an externally verified repository fact.

Observed/source-claim/external-verification findings require at least one evidence reference. An evidence locator should identify repository + path + commit/blob, PR/issue/workflow URL, API operation, or external URL. Record excerpts sparingly and avoid secrets or sensitive personal data.

## Coverage semantics

- `inspected`: required review scope was examined at the declared depth.
- `partially_inspected`: some scope was examined; exclusions and next actions are mandatory.
- `inventory_only`: metadata/tree enumeration only; no content review implied.
- `blocked`: an identified dependency or permission prevented the review.
- `inaccessible`: source could not be accessed.
- `not_attempted`: scope was intentionally not attempted; reason required in run blockers/notes.
- `no_change_after_inspection`: inspection occurred and no justified modification was selected.

Coverage depth is independent of state. For example, a repository can be `partially_inspected` at `deep_content` depth if only selected files were reviewed. Artifact review states distinguish inventoried, metadata-reviewed, content-reviewed, technically validated, externally corroborated, and not reviewed.

## Validation semantics

A validation always identifies its target revision and method. Only `passed` is a successful terminal result. `pending` is not a pass; `unavailable` means the check could not be run or observed; `skipped` requires a reason; `not_applicable` requires an explanation in the record.

A repository schema passing does not establish application correctness. Keep schema validation, semantic/reference validation, unit tests, integration tests, security review, build, and CI as separate checks.

## Run completion gates

A run is `complete` only when all A–G lanes were attempted and appropriately covered, inventory pagination/scope is verified complete, required validations have terminal results, all four ledgers were persisted and read back, and the report reconciles with the records. Otherwise use `partial`, `blocked`, or `failed`. A `no_change` outcome is valid only after actual inspection and successful required logging.

The run schema requires seven lane entries and an explicit inventory coverage statement. The semantic validator checks that evidence references resolve, evidence-linked findings have evidence, and validation/recommendation references are internally consistent.

## Daily workflow

The machine-readable workflow is `workflows/daily-review.workflow.json`. Its ten stages are preflight, baseline, inventory, reconnaissance, content review, analysis, optional implementation, validation, Registry persistence, and reporting. Every stage records limitations rather than silently substituting incomplete data.

## Files

- `schemas/review-evidence.schema.json`
- `schemas/review-finding.schema.json`
- `schemas/review-coverage.schema.json`
- `schemas/review-validation.schema.json`
- `schemas/review-run.schema.json`
- `schemas/recommendation-evidence.schema.json`
- `workflows/daily-review.workflow.json`
- `scripts/validate_review_evidence.py`
- `tests/test_review_evidence.py`
- `fixtures/review-system/`

## Migration and compatibility

Version 1.0.0 is additive. Existing four-ledger records remain intact and continue to be validated by the legacy validator. New daily runs should emit the new structured artifacts and reference them from run records. Historical runs may be progressively backfilled only where source evidence exists; never fabricate missing evidence, revisions, or timestamps. Future schema changes require a version bump, migration notes, and fixtures for both old and new versions.
