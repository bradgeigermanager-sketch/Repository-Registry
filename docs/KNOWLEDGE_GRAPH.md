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


## Explorer navigation controls

The read-only explorer supports:

- Search across node IDs, labels, node types, and recorded attributes; filter the node index by node type.
- Filter the focused neighborhood by relationship predicate and epistemic status (`observed`, `source_claim`, `hypothesis`, and any future values present in the data).
- Explore one-hop or two-hop neighborhoods, with incoming-only, outgoing-only, or bidirectional traversal.
- Inspect each visible relationship's direction, source record, source path, optional source revision, and epistemic status.
- Share a focused view using a URL query string (`?node=<URL-encoded-node-id>&depth=1|2`) and export the currently focused subgraph as JSON.

The view is deliberately bounded to avoid overwhelming the browser on dense neighborhoods. It is a navigation aid, not an analytical assertion: direction and filters change which recorded edges are shown, not the underlying Registry records. The explorer does not write back to the graph or Registry.

## Workstream-centered exploration

The explorer's workstream selector is a navigation projection over existing `attributes.workstream` tags. Selecting a workstream:

- Starts with nodes explicitly tagged to that workstream.
- Expands the visible set by up to two undirected steps across recorded graph edges, allowing tagged coverage, findings, recommendations, changes, and review records to lead to related repositories, components, evidence, and artifacts where those edges exist.
- Shows a per-workstream summary of directly tagged records and the node-type composition of the connected view.
- Keeps the normal relationship and epistemic filters available for focused inspection.

The workstream view does not infer membership from repository names, topics, or similarity. Missing workstream tags and missing graph edges remain missing; they are not silently filled. Shared URLs preserve the workstream and focused node. Reset returns to the full graph.


## Cross-project relationship explorer

The explorer includes a relationship catalog sourced from explicit Registry `relationships` records. Each entry displays its directed source and target repositories, predicate, current lifecycle status, rationale, evidence references, optional confidence, and reuse constraints. The list can be searched and filtered by status and relationship type; selecting an entry also focuses its relationship node in the graph.

The builder preserves optional relationship metadata when present, including `evidence_refs`, artifact references, confidence, constraints, revisions, validation details, timestamps, and append-only `status_history`. The explorer renders lifecycle events only when they are present in the source record. If no history is recorded, it says so rather than inventing a timeline. The same rule applies to workstream scope: it is called cross-workstream only when both endpoint workstream labels are explicitly recorded on the relationship; otherwise the scope is marked unrecorded.

Candidate, accepted, validated, rejected, and superseded remain distinct states. Candidate means a proposed relationship, not an implementation dependency or compatibility claim. Accepted records a planning/design decision only. Validated requires the documented validation record and passed evidence described in the relationship contract. The interface is read-only and never changes relationship status.


## Component reuse and overlap view

A second explorer panel lists component nodes and their explicit `candidate_target_repository` edges. It displays the component's summary, type, maturity, review state, validation notes, source artifact references, reuse constraints, and candidate target repositories. A target-overlap summary groups repositories that have multiple component candidates pointing to them.

This overlap is a prioritization signal for comparative review only. It does not establish that components are duplicates, equivalent, compatible, or safe to merge. A follow-up review should compare source artifacts and implementation details, identify differences in scope and contracts, check licensing/security constraints, and run validation before changing any candidate relationship status.
