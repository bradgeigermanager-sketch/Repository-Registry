# GitHub Pages Deployment

The Registry graph explorer is served from the `workspace/owner-wide-inventory` branch while its pull request remains under review.

- Site root: https://bradgeigermanager-sketch.github.io/Repository-Registry/
- Graph explorer: https://bradgeigermanager-sketch.github.io/Repository-Registry/dashboard/graph.html
- Source data: `registry/graph/graph.json`
- Entry page: `index.html`

The Pages workflow uses the repository's already-enabled GitHub Pages configuration. It builds a static artifact from the workspace branch and deploys that artifact; it does not merge the workspace branch into `main`.

Registry validation remains a separate workflow. The graph is a derived, read-only view of Registry records.
