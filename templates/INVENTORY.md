# Repository inventory

- Repository: `OWNER/REPOSITORY`
- Repository ID: `github:...`
- Inventory source ref: `main`
- Resolved commit: `COMMIT_SHA`
- Observed at: `UTC_TIMESTAMP`
- Tree completeness: `unknown`
- Content-review coverage: `not assessed`
- Manifest: [repository-manifest.json](repository-manifest.json)
- Anomaly register: [ANOMALIES.md](ANOMALIES.md)

## Scope and limitations

State exactly what was enumerated, what was not, and why. A complete tree inventory is not a content review.

## Repository purpose and navigation

Describe the confirmed purpose, major directories, entry points, and how to find primary artifacts. Separate confirmed purpose from inferred classification.

## Directory and artifact groups

| Path or group | Purpose / contents | Count | Review status | Notes |
|---|---|---:|---|---|
| `path/` | Unknown pending review | — | Not reviewed | |

## File formats

Report observed counts by extension or detected format. Keep unknown and extensionless files visible.

## Change summary

Compare with the previous manifest. List additions, modifications, removals, and rename candidates separately. Link exact commit/path evidence.

## Validation

- [ ] Recursive tree fully enumerated; truncation/pagination checked.
- [ ] Manifest schema validated.
- [ ] Entry counts reconciled.
- [ ] README/navigation links checked.
- [ ] Delta against previous manifest reconciled.
- [ ] Anomalies triaged.
- [ ] Inventory linked from root README where present.

## Known limitations and next actions

- 
