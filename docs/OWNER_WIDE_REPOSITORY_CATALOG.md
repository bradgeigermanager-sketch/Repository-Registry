# Owner-wide repository catalogue

## Purpose

The Repository Registry is the canonical catalogue and relationship layer for repositories owned by `bradgeigermanager-sketch`. It is not limited to projects with GitHub Pages sites. Every repository in the owner inventory should have a stable identity record, including repositories that are empty, experimental, archived, source-only, or not yet reviewed.

The catalogue view at `repositories/` is a read-only presentation of `registry/registry.json`. It must not maintain a second manually curated repository list.

## Canonical data model

- `repository_id`: stable registry key derived from the immutable GitHub repository ID.
- `github_repository_id`: GitHub's numeric repository identity.
- `full_name`, `canonical_url`: current locator fields; these may change after rename or transfer.
- Observed GitHub metadata: description, default branch, visibility, archived/disabled state, primary language, license, topics, created/updated/pushed timestamps.
- Curated fields: purpose, domains, technologies, review status, notes, component and relationship references.
- `metadata_source`, `observed_at`, `metadata_completeness`: provenance and confidence about the record itself.

Observed metadata and curated interpretation must remain distinct. Never infer purpose, quality, maturity, or activity from a repository name alone. Unknown values stay null or empty until supported by repository content or user confirmation.

## Inventory reconciliation — 2026-12-24

The connected GitHub account's owner-filtered repository listing returned 195 repositories in one response with a requested page size of 250. An independent owner-scoped repository search returned 195 unique names (100 on its first page, 95 on its second, and zero on its third). Reconciliation against the prior 191-record registry identified four missing repositories:

- `legal-skills-open`
- `legal_eval`
- `ancestry-and-kinship-tools`
- `law-films-syllabus`

The four new records use GitHub repository IDs and direct repository API metadata. Their purpose/domain classification and substantive review remain pending. The immutable snapshot is `registry/inventory/snapshots/2026-12-24-owner-inventory.json`.

The snapshot is marked complete for the owner-filtered repository scope visible to the connected GitHub account at observation time. All 195 returned repositories reported public visibility. This is an enumeration result, not proof that all repositories have been semantically reviewed or that all private repositories outside the connection's permissions are represented.

## Catalogue views

1. **Repository inventory** — every repository and its observed metadata.
2. **Purpose and domain taxonomy** — curated classifications grounded in README, docs, source, and user intent.
3. **Components and artifacts** — reusable modules, schemas, workflows, datasets, documents, and templates.
4. **Relationships** — dependencies, shared components, complementary projects, supersession, duplication, and integration candidates.
5. **Review status** — not reviewed, inventory-only, in review, reviewed, needs attention, archived, or blocked; use the controlled values in the registry as they evolve.
6. **Publication status** — separate Pages directory; absence of a Pages site is not absence from the owner catalogue.

## Relationship semantics

Relationships must be typed and evidence-backed. Recommended types include:

- `depends_on` — runtime, build, or data dependency.
- `uses_component` — consumes a reusable component.
- `shares_schema_with` — compatible or shared data contract.
- `complements` — adjacent capabilities with potential coordinated use.
- `supersedes` — explicit replacement supported by evidence.
- `duplicates_or_overlaps` — possible overlap requiring review, not an automatic merge recommendation.
- `integrates_with` — demonstrated integration.
- `candidate_for_contribution` — reusable idea or artifact that may be adapted.

Do not turn a name similarity into a confirmed dependency or integration. Store rationale and evidence references. Candidate relationships remain provisional until checked against source content and tests.

## Reconciliation rules

- Match repositories by stable GitHub ID first, not name.
- Add newly discovered repositories; do not delete records when a repository disappears from one listing.
- Update observed GitHub metadata without overwriting curated purpose, domain, technology, relationship, or review fields.
- Keep every inventory snapshot immutable and timestamped.
- Record pagination, endpoint, authenticated/public scope, count, errors, and completeness.
- A complete inventory means every page of the defined owner scope was retrieved and pagination termination was verified. It does not mean semantic review is complete.
- If the connected account cannot enumerate private repositories, state that boundary explicitly and do not label the private-inclusive owner inventory complete.

## Next curation passes

Prioritize Repository Registry, State Machine and Heuristics Rules Engine, Canonical Process Library, Universal LLM Operating Principles, Memory City, Research-Papers, Records Search Engine, Nexus Contextual Knowledge Graph Engine, Support Opportunity Atlas, and Statistical Comparison Toolkit. For each, inspect README, directory tree, schemas, tests, workflows, open PRs, and recent commits before assigning purpose, domains, components, or relationships.

Then expand by thematic clusters and identify reusable assets across clusters. Preserve source attribution and distinguish confirmed relationships from hypotheses.
