# Derived Knowledge Graph

## Purpose and source-of-truth boundary

The Registry knowledge graph is a generated projection of existing Registry records, review bundles, and append-only ledgers. It is not a second source of truth. Do not hand-edit graph.json; regenerate it from source records. Source records remain authoritative and retain their own revision, provenance, and status.

## Node types

The v1 graph models repositories, components, artifacts, repository relationships, review runs, evidence, findings, recommendations, decisions, changes, ideas, validations, and coverage records. IDs are namespaced by node type so identifiers from separate ledgers cannot collide.

## Edge types

Edges are directed and typed. Current predicates include repository ownership of artifacts; relationship source/target repositories and supporting artifacts; component derivation from artifacts and candidate targeting of repositories; run-to-evidence/finding/recommendation/validation/coverage links; finding/recommendation/validation support by evidence; recommendation targets; change-to-repository; idea-to-project; and review-run-to-inspected-repository.

Edges are emitted only from explicit record references. An absent edge means no relationship is recorded; it does not mean no relationship exists. Shared keywords, names, or model inference alone never create graph edges.

## Provenance and epistemic status

Every edge records its originating record ID, source path, optional source revision, and epistemic status. Evidence links point to evidence nodes, not free-form strings. Repository and artifact IDs retain their source identity. Hypothesis and source-claim edges remain visibly distinct from observed links.

## Generation and validation

From the repository root:

- python scripts/build_knowledge_graph.py
- python scripts/validate_knowledge_graph.py
- pytest

The builder writes registry/graph/graph.json. CI rebuilds to a temporary path and validates the projection without modifying tracked generated files. The graph validator checks schema conformance, unique node and edge IDs, resolvable endpoints, no self-loops, unique typed edges, and evidence references that resolve specifically to evidence nodes.

The graph is read-only and generated. Changes must be made to source records or the builder, reviewed, and regenerated. Candidate relationships and component target suggestions are not validated compatibility claims.


## Interactive explorer

The static explorer at dashboard/graph.html loads registry/graph/graph.json. It supports node-type filtering, text search, a selected-node neighborhood view, and inspection of node attributes and edge provenance. It is read-only. Run the builder before opening it, then serve the repository root over HTTP (for example, python -m http.server 8000).
