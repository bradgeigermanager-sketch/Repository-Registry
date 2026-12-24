# Software & Computational Resources portal

## Preview

The portal is the repository root site and is intended to publish at:

https://bradgeigermanager-sketch.github.io/Repository-Registry/

It reads canonical JSON at runtime; records are not duplicated in HTML:

- `registry/resources/` — software and computational resource collections.
- `registry/taxonomy/capabilities.json` — stable, task-oriented capability identifiers.
- `registry/methods/method-catalog.json` — method summaries, capability links, assumptions and supporting resource IDs.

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

The workflow `.github/workflows/pages.yml` deploys the repository root to GitHub Pages on pushes to `main` and `draft/software-resource-portal`, and on manual dispatch.

Repository Settings must have Pages **Build and deployment → Source** set to **GitHub Actions**. The first deployment should be checked in the Actions tab. A successful workflow and Pages configuration are required before the public URL is live.

## Local preview

Serve the repository root over HTTP (do not open the HTML as a `file://` URL, because browser fetch restrictions may block the JSON catalogue):

```bash
python -m http.server 8000
```

Then open http://localhost:8000/.

## Data contract

The page consumes the canonical JSON catalogue and does not hard-code resource records. Extend the catalogue and its schema to add further collections; the portal will render their records if they conform to the current record shape.

## Current limitations

- The initial resource collection is U.S. Census Bureau software; method and capability coverage is also an initial, non-exhaustive set.
- There is no server-side search, authentication, resource execution, installation, or automated source verification.
- The browser reads the checked-in JSON file; the site is a static catalogue viewer.
- License, maintenance, security, and compatibility fields are source-derived or explicitly unknown and need further verification.
- Capability-to-method and method-to-resource links are discovery relationships, not proof of methodological validity, suitability or software correctness.
- Method records summarize source-described approaches; users must consult original methodological references and review assumptions before use.
