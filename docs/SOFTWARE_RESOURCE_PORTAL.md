# Software & Computational Resources portal

## Preview

The resource explorer is a dedicated subpage of the Repository Registry hub and is intended to publish at:

https://bradgeigermanager-sketch.github.io/Repository-Registry/resources/

It reads canonical JSON at runtime; records are not duplicated in HTML:

- `registry/resources/` — software and computational resource collections.
- `registry/taxonomy/capabilities.json` — stable, task-oriented capability identifiers.
- `registry/methods/method-catalog.json` — method summaries, capability links, assumptions and supporting resource IDs.

Return to the [Repository Hub](../).

## Features in this first release

- Search by resource name, acronym, description, domain, capability, and platform.
- Filter by domain and resource type.
- Inspect capability, platform, dependency, license, maintenance, and validation metadata.
- Explore a stable capability taxonomy and filter method records by capability.
- Inspect method assumptions and follow links to supporting software resources.
- Follow publisher and source-collection links.
- Responsive layout and keyboard-visible focus indicators.
- Explicit warnings that catalogue inclusion is not endorsement, security review, license determination, or execution authorization.

## Deployment

The workflow `.github/workflows/pages.yml` builds pull requests for validation, and deploys production only from the publisher repository's `main` branch. Draft branches do not deploy to the production Pages environment. See [the repository-owned Pages standard](GITHUB_PAGES_STANDARD.md) and [publication manifest](../publication-manifest.json) for the rules governing approved content imports from other repositories or draft branches.

Repository Settings must have Pages **Build and deployment → Source** set to **GitHub Actions**. The first deployment should be checked in the Actions tab. A successful workflow and Pages configuration are required before the public URL is live.

## Local preview

Serve the repository root over HTTP (do not open the HTML as a `file://` URL, because browser fetch restrictions may block the JSON catalogue):

```bash
python -m http.server 8000
```

Then open http://localhost:8000/.

## Data contract

The page consumes canonical JSON catalogues and does not hard-code resource records. Extend the catalogue and its schema to add further collections. The Pages assembler copies only its local allowlist and individually approved external files pinned to immutable commits; it verifies their SHA-256 hashes and writes a publication provenance report.

## Current limitations

- The initial resource collection is U.S. Census Bureau software; method and capability coverage is also an initial, non-exhaustive set.
- There is no server-side search, authentication, resource execution or installation. External file imports are verified at build time only when explicitly listed in the publication manifest.
- The browser reads the checked-in JSON file; the site is a static catalogue viewer.
- License, maintenance, security, and compatibility fields are source-derived or explicitly unknown and need further verification.
- Capability-to-method and method-to-resource links are discovery relationships, not proof of methodological validity, suitability or software correctness.
- Method records summarize source-described approaches; users must consult original methodological references and review assumptions before use.
