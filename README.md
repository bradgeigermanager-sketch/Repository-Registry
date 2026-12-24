# Repository Registry

Canonical inventory and cross-project knowledge layer for the `bradgeigermanager-sketch` GitHub ecosystem.

## Purpose

The registry tracks repositories, components and artifacts, repository relationships, research-paper idea mining, review records, decisions, dependencies, and cross-project contribution candidates. It is intended to support discovery and coordinated improvement across projects without forcing them into a single codebase.

## Initial status

- The repository was initially empty.
- The first inventory includes owner-filtered GitHub repository records plus individually confirmed records for known projects.
- The connected repository-list operation returned 100 owner-filtered records at offset 0 and none at offset 100. A separate owner-scoped GitHub search returned 191 public repositories (100 on page 1, 91 on page 2, zero on page 3). The registry therefore has a 191-record public baseline, but private repository coverage and search-index completeness remain unverified; the inventory is explicitly **partial**.
- Research-Papers currently has 293 tracked files in its Git tree. The artifact index records paths, blob SHAs, formats, and sizes; this is an inventory, not a content review.

## Structure

```text
registry/
  registry.json
  inventory/
    snapshots/
      2026-12-18-initial.json
  artifacts/
    research-papers-index.json
schemas/
  registry.schema.json
  review-logs.schema.json
  inventory-snapshot.schema.json
  artifact-index.schema.json
scripts/
  validate_registry.py
docs/
  DATA_MODEL.md
  INVENTORY_METHOD.md
  RESEARCH_PAPER_MINING.md
tests/
.github/workflows/ci.yml
```

## Validate

Python 3.11+:

```bash
python -m pip install -e '.[test]'
python scripts/validate_registry.py
pytest
```

## Design principles

1. Stable IDs; repository names and URLs may change.
2. Observed metadata is distinct from inferred classifications and user-confirmed intent.
3. Inventory snapshots are additive and never silently overwritten.
4. Missing metadata remains unknown; partial access is not completeness.
5. Artifact records point to exact source paths and revisions; papers are not copied into the registry.
6. Contribution candidates require source attribution, target fit, evidence/validation status, adaptation notes, and explicit disposition.
7. Repository records, artifact records, relationships, reviews, and decisions have separate lifecycles.

## Review cadence

The coordinated review automation checks the registry, Research-Papers, and related projects every 24 hours. This CI workflow validates repository changes; it does not claim that a complete inventory or full paper review has occurred.

## Create a fresh inventory snapshot

The script follows GitHub pagination links and writes a new timestamped file without overwriting earlier snapshots.

Authenticated owner-only inventory (recommended; token must have repository metadata read access):

```bash
export GH_TOKEN=...
python scripts/inventory_github.py --owner bradgeigermanager-sketch
```

Without a token, the script falls back to public repositories only and warns that the scope may be incomplete. A failed page produces a `partial` snapshot and a non-zero exit status; it never silently reports a partial result as complete.

Validate all snapshots and artifact indexes:

```bash
python scripts/validate_registry.py
pytest
```

## Persistent review logs

Every scheduled cycle records actual changes, actionable recommendations, uncommitted ideas, and a full run/audit record in four append-only ledgers. See [Review Logging](docs/REVIEW_LOGGING.md). The daily automation is instructed to run without a conversational request and to record no-change, blocked, and failed cycles as well as successful ones.


## Structured review evidence system

The Registry now defines versioned evidence, finding, coverage, validation, recommendation, and coordinated-run records. The machine-readable daily workflow is in `workflows/daily-review.workflow.json`; the data contract and epistemic/coverage rules are documented in `docs/REVIEW_EVIDENCE_SYSTEM.md`.

New run artifacts belong under `registry/reviews/<run_id>/` and are linked from the run record. The four append-only ledgers remain authoritative for changelog, recommendations, scratchpad ideas, and review runs.

Validate the new evidence bundles locally:

```bash
python scripts/validate_review_evidence.py
pytest
```

The CI workflow runs both the legacy Registry validator and the review-evidence validator. A complete run requires all seven workstreams, verified-complete inventory pagination, terminal validations, and read-back verification of all four ledgers.


## Review index and generated reports

Rebuild the derived review index and render a run report:

```bash
python scripts/review_reporting.py index
python scripts/review_reporting.py report RUN-EXAMPLE-001
```

The index under `registry/indexes/` is a rebuildable projection; per-run evidence bundles and append-only ledgers remain authoritative. See [Review Index and Reporting](docs/REVIEW_INDEX_AND_REPORTING.md).


## Read-only review dashboard

A dependency-free dashboard is available at `dashboard/index.html`. Rebuild its derived data index first:

```bash
python scripts/review_reporting.py index
python -m http.server 8000
```

Open `http://localhost:8000/dashboard/`. The dashboard is read-only; source run bundles, the Registry catalog, and append-only ledgers remain authoritative. It also displays existing cross-project relationship candidates and reusable component records without promoting them to validated integrations. See `docs/REVIEW_INDEX_AND_REPORTING.md` for its filters, links, and integrity rules.


## Repository relationship integrity

Cross-project repository edges use the contract in [schemas/repository-relationship.schema.json](schemas/repository-relationship.schema.json). Run `python scripts/validate_relationships.py` to check directed edge uniqueness, repository endpoints, source/target artifact ownership, evidence references, and the rule that a `validated` edge must have a passed validation record. The seven current Research Papers relationships remain candidates; the validator does not promote them. See [the relationship contract](docs/REPOSITORY_RELATIONSHIP_CONTRACT.md).


## Derived knowledge graph

A typed, provenance-linked knowledge graph is generated from Registry source records, review bundles, and append-only ledgers. The graph is a read-only projection; do not edit it directly. Run `python scripts/build_knowledge_graph.py` and `python scripts/validate_knowledge_graph.py` to regenerate and validate `registry/graph/graph.json`. Explore it through [the graph dashboard](dashboard/graph.html). See [the graph model and provenance contract](docs/KNOWLEDGE_GRAPH.md).


## Public GitHub Pages graph explorer

The read-only knowledge graph explorer is prepared for GitHub Pages at:

- Intended site URL: https://bradgeigermanager-sketch.github.io/Repository-Registry/
- Explorer path: `/dashboard/graph.html`

Before the first deployment, a repository administrator must enable Pages in **Settings → Pages → Build and deployment → Source → GitHub Actions**. The deployment workflow in `.github/workflows/pages.yml` publishes the Registry branch `workspace/owner-wide-inventory` on pushes to that branch and supports manual dispatch. The workflow cannot enable Pages itself when the GitHub Actions token lacks repository Pages-administration permission. After Pages is enabled, rerun the failed deployment job or push a new commit to the workspace branch. The site will be public, consistent with the repository's public visibility. The graph remains a derived, read-only projection; rebuild and validate it with the commands above before changing its source data.
