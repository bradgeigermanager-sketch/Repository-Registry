# Repository Registry

Canonical inventory and cross-project knowledge layer for the `bradgeigermanager-sketch` GitHub ecosystem.

## Purpose

The registry tracks repositories, components and artifacts, repository relationships, research-paper idea mining, review records, decisions, dependencies, and cross-project contribution candidates. It is intended to support discovery and coordinated improvement across projects without forcing them into a single codebase.

## Initial status

- The repository was initially empty.
- The first inventory includes owner-filtered GitHub repository records plus individually confirmed records for known projects.
- The owner-filtered connected GitHub repository listing returned 195 repositories in one response (page size 250); an independent owner-scoped search cross-check returned the same 195 names (100 + 95 + 0). The canonical registry now contains 195 stable-ID records. The immutable snapshot is marked complete for the repositories visible to the connected account at observation time; all returned records reported public visibility. Semantic purpose/domain classification and repository review are still incomplete.
- Research-Papers currently has 293 tracked files in its Git tree. The artifact index records paths, blob SHAs, formats, and sizes; this is an inventory, not a content review.

## Public portal

The Repository Registry root site is the central navigation hub for the repository ecosystem. Its project directory links to independent project Pages sites and distinguishes verified, configured-but-unverified and planned destinations. The Software & Computational Resources explorer is a separate subpage:

- Central hub: https://bradgeigermanager-sketch.github.io/Repository-Registry/
- Owner-wide repository catalogue: `repositories/` (search, filter and inspect every inventory record)
- Resource explorer: https://bradgeigermanager-sketch.github.io/Repository-Registry/resources/
- Pages operations dashboard: `operations/` (configuration evidence, blockers and planned sections)
- Structured Pages directory: [registry/sites/pages-directory.json](registry/sites/pages-directory.json)
- Publication operations data: [registry/sites/publication-operations.json](registry/sites/publication-operations.json)
- Publication operations schema: [schemas/publication-operations.schema.json](schemas/publication-operations.schema.json)

The Software & Computational Resources portal is designed for GitHub Pages:

- Portal: https://bradgeigermanager-sketch.github.io/Repository-Registry/resources/
- Portal documentation: [docs/SOFTWARE_RESOURCE_PORTAL.md](docs/SOFTWARE_RESOURCE_PORTAL.md)
- Canonical software catalogue: [registry/resources/census-bureau-software.json](registry/resources/census-bureau-software.json)

The site reads catalogue JSON directly; it does not maintain a duplicate hard-coded inventory. Deployment is configured through `.github/workflows/pages.yml`. Set repository Settings → Pages → Build and deployment → Source to **GitHub Actions** if this is not already configured.

## Generated repository reading portal

The Registry Pages build now includes a generated, searchable, source-linked reading portal for this repository at `repository/`. It renders Markdown safely, exposes text artifacts as escaped source, provides content-type navigation, and records source commit, file hashes, exclusions and warnings.

- [Repository content transformation standard](docs/REPOSITORY_CONTENT_TRANSFORMATION_STANDARD.md)
- Generator: `scripts/build_repository_portal.py`
- Repository-specific curation: `.repository-portal.yml`
- Reusable workflow and metadata templates: `templates/repository-portal/`
- Owner-wide adoption ledger: [registry/sites/repository-portal-adoption.json](registry/sites/repository-portal-adoption.json)
- Adoption ledger schema: [schemas/repository-portal-adoption.schema.json](schemas/repository-portal-adoption.schema.json)

The owner-wide ledger currently tracks 195 inventoried repositories as `not_assessed`. This means every repository is in scope for assessment; it does not mean every repository is safe or approved for public publication. Public deployment requires a separate repository-specific review.

## Repository-owned GitHub Pages standard

Each project should own and deploy its own public site from its `main` branch. A site may assemble selected content from other repositories or draft branches, but only through an explicit publication manifest that pins source commits, verifies file hashes, and records provenance. Pull requests validate builds without deploying production.

- [GitHub Pages standard](docs/GITHUB_PAGES_STANDARD.md)
- [Publication manifest](publication-manifest.json)
- [Publication manifest schema](schemas/publication-manifest.schema.json)
- [Pinned-content assembler](scripts/assemble_pages.py)

This standard is currently a draft in this branch. It does not assert that GitHub Pages is enabled or deployed for every repository.

## Capability and method discovery

The portal now separates task-oriented capabilities, analytical methods, and software resources:

- [Capability taxonomy](registry/taxonomy/capabilities.json)
- [Method catalogue](registry/methods/method-catalog.json)
- [Capability/method model and workflow-resolution rules](docs/CAPABILITY_AND_METHOD_MODEL.md)
- [Capability taxonomy schema](schemas/capability-taxonomy.schema.json)
- [Method catalogue schema](schemas/method-catalog.schema.json)

The portal can filter methods by capability and resolve each method to supporting resource records. These are discovery relationships, not method validation or authorization to execute external software.

## Structure

```text
registry/
  registry.json
  inventory/
    snapshots/
      2026-12-24-owner-inventory.json
      2026-12-18-initial.json
  artifacts/
    research-papers-index.json
repositories/
  index.html
schemas/
  registry.schema.json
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
2. The owner-wide inventory is broader than the Pages directory; repositories without sites remain first-class records.
3. Observed metadata is distinct from inferred classifications and user-confirmed intent.
4. Inventory snapshots are additive and never silently overwritten.
5. Missing metadata remains unknown; partial access is not completeness.
6. Artifact records point to exact source paths and revisions; papers are not copied into the registry.
7. Contribution candidates require source attribution, target fit, evidence/validation status, adaptation notes, and explicit disposition.
8. Repository records, artifact records, relationships, reviews, and decisions have separate lifecycles.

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
