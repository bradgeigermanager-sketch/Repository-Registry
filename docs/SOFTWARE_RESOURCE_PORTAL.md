# Software & Computational Resources portal

## Preview

The portal is the repository root site and is intended to publish at:

https://bradgeigermanager-sketch.github.io/Repository-Registry/

It reads `registry/resources/census-bureau-software.json` at runtime. Resource records are not duplicated in HTML.

## Features in this first release

- Search by resource name, acronym, description, domain, capability, and platform.
- Filter by domain and resource type.
- Inspect capability, platform, dependency, license, maintenance, and validation metadata.
- Follow publisher and source-collection links.
- Responsive layout and keyboard-visible focus indicators.
- Explicit warnings that catalogue inclusion is not endorsement, security review, license determination, or execution authorization.

## Deployment

The workflow `.github/workflows/pages.yml` deploys the repository root to GitHub Pages on pushes to `main` and on manual dispatch.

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

- The first release displays one source collection: U.S. Census Bureau software.
- There is no server-side search, authentication, resource execution, installation, or automated source verification.
- The browser reads the checked-in JSON file; the site is a static catalogue viewer.
- License, maintenance, security, and compatibility fields are source-derived or explicitly unknown and need further verification.
