# Repository-owned GitHub Pages standard

**Status:** Proposed standard, implemented as a draft in this repository.  
**Scope:** Static sites owned and deployed by their own repositories, with optional content imports from explicitly selected revisions of other repositories.

## 1. Core rule

Each project that needs a public site should publish from its own repository. Its default branch (`main`) owns the production site shell, navigation, deployment workflow, publication manifest and release policy.

A site may include selected content from other repositories or from draft branches, but imported content must be explicitly listed in a publication manifest. The source branch is never deployed directly as the production site.

This is a build-time assembly model:

`publisher main + approved source snapshots → validation/build → Pages artifact → GitHub Pages`

## 2. Branch and publication policy

| Source | Permitted use | Production default |
|---|---|---|
| Publisher repository `main` | Site shell, deployment configuration, manifest, approved content | Published |
| Publisher draft branch | Development and preview validation | Not published |
| Another repository's `main` | Imported content at a pinned commit | Only when manifest-approved |
| Another repository's draft branch | Proposed content at a pinned commit | Only when explicitly approved in manifest |
| Unpinned moving branch or tag | Experimental preview only | Not permitted in production |

A draft branch may be an approved source of content without becoming the publishing branch. Production manifests should pin a full 40-character commit SHA, not a moving branch name. Record the source branch name as descriptive metadata, but use the immutable commit SHA for retrieval.

A draft-source import is a deliberate publication decision: once included in a production build, its selected content is publicly accessible. The manifest must identify it as draft-origin content so the portal can disclose that status.

## 3. Repository responsibilities

Every Pages-enabled repository should own:

- `.github/workflows/pages.yml`: build, validate and deploy workflow.
- `publication-manifest.json`: explicit allowlist of external files to include.
- `schemas/publication-manifest.schema.json`: manifest contract (or a shared schema reference).
- `scripts/assemble_pages.py`: deterministic build-time assembler, where cross-repository imports are needed.
- `docs/GITHUB_PAGES_STANDARD.md` or a link to this standard.
- Site files and content appropriate to that project.

A project with no external imports can use a simpler local-only build. Do not add an external-content system where it adds no value.

## 4. Publication manifest

Each imported file is an individual allowlisted item. Required fields:

- `id`: stable local identifier.
- `repository`: `owner/name`.
- `source_ref`: immutable full commit SHA (40 hexadecimal characters).
- `source_branch`: optional human-readable origin branch, e.g. `draft/proposed-work`.
- `source_path`: exact repository-relative file path.
- `destination`: exact path within the generated site.
- `sha256`: expected SHA-256 of the source file bytes.
- `content_status`: `approved`, `draft-origin-approved`, or `experimental-preview`.
- `purpose` and `reviewed_at`: why the item is included and when it was reviewed.

Only listed files are imported. Do not clone or publish entire repositories, execute imported scripts, import workflow files, or automatically expose arbitrary branch contents. Imported HTML, JavaScript, SVG, documents and data are public web content and must be reviewed for active content, secrets, personal data, licensing, attribution and security risks.

## 5. Build and deployment lifecycle

1. A change to the publisher's main branch or an approved manual dispatch starts the production build.
2. Pull requests to main run the same validation/build but do not deploy.
3. Validate the manifest against its schema and reject duplicate IDs, duplicate destinations, unsafe paths, unpinned refs, malformed hashes or disallowed content status.
4. Fetch only allowlisted files at their pinned commit SHAs.
5. Verify each imported file's SHA-256 before copying it.
6. Assemble a clean site directory from an explicit local-file allowlist plus verified imports.
7. Run link, JSON/schema, accessibility and project-specific checks.
8. Upload the artifact. Deploy only from the publisher's main branch (or an explicitly approved production dispatch on main).
9. Record the publisher commit, manifest version, source repository, source commit, source branch label, source path, destination, hash, review status and deployment run in a build provenance report.
10. If any required import or validation fails, fail the build; do not silently omit content or deploy a partial site.

## 6. Permissions and secrets

Use least privilege. The publishing workflow generally needs `contents: read`, `pages: write` and `id-token: write` for the deployment job. Public source files can be fetched without a credential. Private source repositories require an explicitly configured read-only token or GitHub App credential with access only to the necessary repositories. Never place tokens in the manifest, site output, logs or committed files.

Do not execute imported code. Treat imported material as untrusted data. Pin third-party Actions to reviewed commit SHAs in hardened production workflows; version tags are shown in the initial template for readability and should be upgraded/pinned under the repository's action policy.

## 7. Draft preview and production promotion

Draft branches should use PR validation or a separate preview build artifact. They should not publish to the production Pages environment by default. To promote draft-origin content:

1. Review the source file and its licensing, security and privacy implications.
2. Record the exact source commit SHA and file hash.
3. Add only the required file(s) to the publisher's manifest.
4. Set `content_status` to `draft-origin-approved` and record reviewer/date/rationale.
5. Open a pull request against the publisher's main branch.
6. Review the resulting assembled artifact; merge only after approval.

A pinned draft commit can later be replaced by a newer reviewed commit. Never follow a draft branch head implicitly in production.

## 8. Failure, rollback and provenance

A failed build must not deploy. Keep the last successful Pages deployment intact. Each successful build should publish a machine-readable provenance report with source SHAs and hashes. To roll back, revert the publisher manifest/site commit to the prior known-good revision and redeploy; do not mutate or rewrite source history.

If an imported source disappears, becomes inaccessible, changes license, or fails hash verification, stop publication and record the failure. Do not substitute a similarly named file or latest branch head automatically.

## 9. Standard adoption checklist

- [ ] Site is owned by the repository it represents.
- [ ] Production deployment originates only from publisher main.
- [ ] PRs validate but do not deploy.
- [ ] External imports are explicit and file-level allowlisted.
- [ ] Every production import is pinned to an immutable commit SHA.
- [ ] Every imported file has a verified SHA-256.
- [ ] Draft-origin content has explicit publication approval.
- [ ] Imported content is not executed during build.
- [ ] Site output contains no secrets or unintended private data.
- [ ] Permissions are least-privilege.
- [ ] Failed validation blocks deployment.
- [ ] Provenance and rollback information are retained.
- [ ] Repository Settings → Pages → Build and deployment → Source is set to GitHub Actions.

## 10. Central hub and independent project pages

The Repository Registry should host the central hub at the root Pages URL. It should link to a dedicated page for each project portal and may also link to useful sub-pages within the Registry itself. The hub's project directory is maintained as structured data under `registry/sites/pages-directory.json` and validated against `schemas/pages-directory.schema.json`.

Each directory entry must include the repository, destination URL, project purpose, features and deployment status. Use these statuses consistently:

- `live_verified`: a successful Pages deployment has been confirmed and the destination has been checked.
- `configured_unverified`: deployment configuration exists, but a successful public deployment or availability has not been confirmed.
- `planned`: the portal is an intended destination but deployment has not been established.
- `not_applicable`: no public site is intended.

Never label a site live based only on a predictable GitHub Pages URL or the existence of a workflow file. The hub should visibly distinguish status and should remain usable when an individual destination is unavailable.

The root page is the hub; individual features should have stable subpaths such as `/resources/`, `/workflows/`, `/processes/` or `/graph/` where appropriate. Use relative links for pages within the same site and canonical Pages URLs for separate repositories. Each subpage should provide a clear route back to the hub.

## 11. Adoption order across the repository ecosystem

Adopt first in repositories with an existing or planned user-facing site. Each repository keeps its own site URL and project-specific navigation. The Repository Registry provides the owner-wide central hub and directory linking to those sites; it is a navigation layer, not a mandatory central hosting dependency. The hub should be the default starting point, while project portals remain independently deployable.

Recommended initial candidates include Repository-Registry, State-Machine-and-Heuristics-Rules-Engine, canonical-process-library, Nexus-Contextual-Knowledge-Graph-Engine and Support-Opportunity-Atlas. Their actual Pages configuration and deployment status must be verified individually; this standard does not assert that each is currently deployed.


## 12. Publication operations registry

The Registry maintains a machine-readable operations record at `registry/sites/publication-operations.json`, validated against `schemas/publication-operations.schema.json`, and rendered at `/operations/`. For each project it separates intended destination and planned sections from observed workflow configuration, Pages source settings, deployment run evidence, HTTP checks and blockers. Unknown configuration must remain `unknown`; it must not be interpreted as absent or successful. The `live_verified` state requires a successful deployment run, a public HTTP availability check and a verification timestamp. The dashboard is a status ledger, not an automatic assertion that deployment is configured.


## 13. Observed rollout audit (2026-12-23)

The owner-wide inspection found that the Repository Registry Pages workflow revision at commit `d9e0d6710120eee5ce058f688f1fbee43e4ddfce` triggered on both `main` and `draft/software-resource-portal` and had no main-only deployment guard. Run [51486347005](https://github.com/bradgeigermanager-sketch/Repository-Registry/actions/runs/51486347005) completed successfully from the draft branch, including its `deploy-pages` step. This is recorded as a publication-policy exception; the Registry site is marked `blocked` until the corrected workflow is present on `main` and the public deployment is verified. The current corrected workflow in the draft branch restricts deployment to `main`, but it has not been promoted.

The State Machine repository's observed `portal-preview.yml` run built and uploaded a preview artifact only. Nexus's Pages workflow on `hardening/graph-data-validation` built successfully but skipped its deploy job because the branch was not `main`. Support Opportunity Atlas has a successful Pages deployment run from `main`; its public HTTP response remains unverified. Canonical Process Library had no Pages workflow at the expected path on `main`, and its workflow-runs endpoint returned 404. These findings are evidence snapshots, not proof of Pages source settings or current public reachability.


## Post-merge reconciliation (2026-12-24)

PR #2 was merged into `main` at `8beae330b52caa121a9942b0c99079a86554e816`. The canonical `pages.yml` workflow completed a successful main-branch build and deployment (run 51488360519). A second legacy workflow (`static.yml`) also deployed from the same commit and was subsequently removed in PR #3.

PR #3 was merged at `49cd282a7c8aee5f67edf15526cddf3068e24e82`. The main branch now contains `pages.yml` as the sole Pages deployment workflow alongside `ci.yml`; the competing `static.yml` workflow is absent. The post-PR-3 push triggered run [51488722660](https://github.com/bradgeigermanager-sketch/Repository-Registry/actions/runs/51488722660). Its build job, artifact upload, deploy job and `Deploy to GitHub Pages` step all completed successfully. The GitHub repository API also reports `has_pages: true`.

The public Pages URL could not be independently fetched through the available HTTP inspection path. The Pages source setting remains unknown. Accordingly, the publication status remains `configured_unverified`; do not promote it to `live_verified` until a public HTTP check and source-setting confirmation are recorded.
