# Repository Relationship Contract

## Purpose

Repository relationships are directed, evidence-linked claims about how one registered repository relates to another. They are not inferred from shared names, tags, or keywords alone. The relationship catalog is authoritative; the dashboard is a read-only projection.

## Record semantics

- `from_repository_id` is the source repository; `to_repository_id` is the target.
- `relationship_type` is a controlled-by-convention snake_case predicate (for example, `potential_component_source_for`).
- `evidence_refs` identify registered artifact records supporting the source-side claim. Every reference must resolve, and its artifact must belong to the source repository.
- Optional `source_artifact_ids` and `target_artifact_ids` identify the exact artifacts involved at both endpoints. Their repository ownership is checked.
- `source_revision` and `target_revision` pin the repository revisions when known. Artifact blob SHAs remain the preferred immutable content identity.
- `confidence` is an explicit 0–1 assessment, not a truth probability unless a calibration method is supplied.
- `reuse_constraints` records compatibility, licensing, security, domain, and validation limits.

## Status lifecycle

| Status | Meaning |
|---|---|
| `candidate` | A plausible relationship supported by initial evidence; not accepted for reuse. |
| `accepted` | The relationship is approved as a planning/design dependency; this does not establish implementation compatibility. |
| `validated` | A documented validation record has status `passed` and references registered validation evidence. |
| `rejected` | The relationship was assessed and rejected; retain it for auditability. |
| `superseded` | A newer relationship record replaces this one; retain the old record and link the successor with `supersedes_relationship_id`. |

A dashboard display, a component's apparent usefulness, or a shared vocabulary never promotes a candidate. Status changes must be reasoned, evidenced, and append-only through `status_history`; do not silently overwrite historical decisions. A validated relationship must include a validation method, timestamp, passed status, and evidence references.

## Integrity rules

`python scripts/validate_relationships.py` validates each relationship against `schemas/repository-relationship.schema.json` and checks:

1. Unique relationship IDs and unique directed source/target/type edges.
2. Both repository endpoints resolve to registered repository IDs and are not the same repository.
3. Evidence references resolve to registered artifacts owned by the source repository.
4. Explicit source and target artifact references resolve and belong to their respective endpoints.
5. A `validated` relationship has a `passed` validation record with evidence.
6. Validation/history evidence and supersession/duplicate references resolve.
7. Status history event IDs are unique.

The current seven catalog relationships remain `candidate`. This first contract pass checks their references; it does not validate the proposed reuse itself. Existing relationship records are retained without retroactive status upgrades.

## Extension guidance

Future relationship types should be added as explicit predicates with clear direction and semantics. For component-to-repository and artifact-to-finding links, use stable entity IDs and the relevant source revision. Keep repository edges separate from component and artifact relations rather than overloading a single graph edge. Add richer typed nodes/edges only when their schemas and referential checks are defined.


## Explorer and lifecycle history

The knowledge-graph builder projects relationship evidence references, source/target artifact references, confidence, reuse constraints, revisions, validation metadata, timestamps, and status history when those optional fields exist in the source record. The graph explorer is a read-only view of this information.

When changing lifecycle status, append a new `status_history` event with a unique `event_id`, the new status, timestamp, reason, and supporting evidence references where available. Do not backfill an event unless the historical decision and date are documented. A current status without recorded history remains a current-state fact only; the explorer must not manufacture a timeline.

Workstream labels on relationship endpoints are optional. Do not derive them from repository names, topics, or graph proximity. If either endpoint workstream is absent, the relationship's workstream scope is unrecorded. A relationship is explicitly cross-workstream only when both endpoint workstreams are present and differ.
