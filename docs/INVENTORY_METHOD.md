# Inventory method and completeness rules

## Required procedure

1. Query the connected GitHub account's repository listing across the relevant affiliations: `owner`, `collaborator`, and `organization_member`.
2. Use authenticated `/user/repos?visibility=all&affiliation=owner,collaborator,organization_member` when a token with repository metadata read access is available.
3. Follow every GitHub `Link` header until no `next` link remains. Record page size, pages attempted/retrieved, counts, timestamps, scope, and errors.
4. If authenticated access is unavailable, use the public-owner endpoint only as a discovery fallback and mark the result `partial`, even if all public pages were retrieved.
5. Individually confirm important known repositories absent from the listing, but do not treat those confirmations as proof that the broader inventory is complete.
6. Reconcile stable GitHub repository IDs before matching by name or URL.
7. Fetch repository metadata, default branch, latest commit, languages, topics, license, archived/disabled status, branches, open PRs/issues, and CI status where permissions allow.
8. Preserve each inventory snapshot and calculate deltas against prior snapshots.
9. Report inaccessible or unenumerated scope; never label a partial listing complete.

## Completeness vocabulary

- `complete`: all pages for the defined authenticated account-affiliation scope were retrieved and pagination termination verified, with no detected duplicate records or page errors. This is still bounded by the token's actual permissions and the selected affiliations.
- `partial`: one or more pages, repositories, metadata fields, or endpoint families could not be retrieved or reconciled; or only public-owner fallback was available.
- `unknown`: scope or pagination cannot be established.

Completeness is scoped to the connected account and permissions, not to all GitHub repositories that may exist.

## Authenticated affiliation scope

The inventory script defaults to `owner,collaborator,organization_member`. GitHub's authenticated `/user/repos` endpoint accepts a comma-separated affiliation filter. The script records the requested affiliations and scope in every snapshot. Operators may narrow this with `--affiliations`, but must not describe a narrower result as all accessible repositories.

The authenticated token must have permission to read repository metadata for every intended repository. A successful paginated response cannot prove access to repositories excluded by token permissions.

## Anonymous fallback

Without `GH_TOKEN` or `GITHUB_TOKEN`, the script can list only public repositories owned by the named user. This is always marked `partial`; successful public pagination does not establish coverage of private repositories, collaborator access, or organization-member access.

## Connector pagination and public-search cross-check

The connected `list_repositories` and `list_repositories_by_affiliation` wrappers returned 100 items at offset 0 and zero at offset 100 in the December 19, 2026 observation. That behavior is a connector-pagination limitation or an endpoint-specific result boundary; an empty second response is **not** proof that the account has no additional repositories.

A separate paginated repository-search operation using `user:bradgeigermanager-sketch` returned 100 results on page 1, 91 on page 2, and zero on page 3. All 191 unique GitHub repository IDs matched the Registry's 191 existing stable IDs, with no name, default-branch, or archived-state differences. The results were all public and none were archived.

This establishes a reconciled **public-search inventory of 191 repositories**, not complete account access. It does not establish private repository, collaborator-only, or organization-member coverage. The search endpoint also has a 1,000-result ceiling; if the result set approaches that ceiling, split the query into disjoint, validated partitions or use authenticated `/user/repos` pagination. The direct inventory script uses `/user/repos` and follows `Link` headers when a suitable read token is available.

The exact observations and repository IDs are retained in `registry/inventory/snapshots/2026-12-19-public-search-reconciliation-001.json`.

## Create a fresh snapshot

Authenticated owner and collaborator inventory (token must have repository metadata read access):

```bash
export GH_TOKEN=...
python scripts/inventory_github.py --owner bradgeigermanager-sketch
```

Choose a narrower scope only when intended:

```bash
python scripts/inventory_github.py --owner bradgeigermanager-sketch --affiliations owner
```

A failed page produces a `partial` snapshot and a non-zero exit status. Anonymous fallback also exits non-zero because its scope is necessarily partial. Each run writes a new timestamped snapshot and refuses to overwrite an existing one.


## Repository enrichment engine

The separate enrichment pass reads the canonical registry but does not rewrite it. It collects independently timestamped observations for each repository:

- repository metadata and lifecycle fields;
- paginated branch names (up to 20 pages of 100, with safety-cap truncation explicitly marked);
- latest commit identity and summary;
- open pull requests;
- open issues (pull requests excluded from the issue count);
- recent GitHub Actions runs, including status, conclusion, and head SHA.

Run it with a token that has read access to the intended repositories:

```bash
export GH_TOKEN=...
python scripts/enrich_registry.py --registry registry/registry.json
```

The default batch size is 10 repositories. Use `--limit 20` for a bounded trial, `--batch-size 5` for smaller batches, or `--pause 0.5` to reduce request rate. Each batch is written to a new file under `registry/enrichment/batches/`; existing observation files are never overwritten. A checkpoint tracks repository IDs whose entire endpoint set succeeded. Repositories with any endpoint error or truncated collection remain eligible for retry on the next invocation. The checkpoint is operational resume state and may be updated; it is not the evidence record.

Each endpoint has its own success/error result. Transient network failures, HTTP 429, and GitHub 5xx responses receive bounded exponential-backoff retries; exhausted failures remain endpoint errors, not empty results. Branches, PRs, issues, and workflow runs are fetched in 100-item pages (up to 20 pages by default). The workflow-run completeness marker uses the same 100-item page size as the collection request. A collection that reaches the page safety cap is marked incomplete and does not advance that repository's completion checkpoint. The engine captures recent workflow runs, not every historical run. A successful endpoint observation is still a time-bounded snapshot, not a claim that the underlying repository cannot change immediately afterward.

The enrichment process deliberately does not infer that inaccessible repositories are absent, does not change the canonical registry's repository records, and does not claim full owner-wide coverage. Reconcile successful observations into the registry only in a later, separately reviewed additive step. Never commit a token, checkpoint secret, or credential to the repository.


## Registry reconciliation and coverage reports

The reconciliation pass is deliberately separate from collection. It reads the canonical registry and every immutable enrichment batch, matches records only by stable `repository_id`, and writes a timestamped report under `registry/reconciliation/reports/`. It never updates `registry/registry.json`.

Run it after enrichment:

```bash
python scripts/reconcile_registry.py \
  --registry registry/registry.json \
  --batch-dir registry/enrichment/batches \
  --output-dir registry/reconciliation/reports
```

The report separates:

- **Proposals:** observed metadata or latest-commit values that differ from the current canonical value. These are review candidates, not accepted changes.
- **Conflicts:** two successful observations for the same endpoint and observation timestamp disagree. The affected endpoint is withheld from proposal generation until reviewed.
- **Unavailable:** failed endpoints, partial failures, and truncated collections. Missing or inaccessible data is never interpreted as deletion, zero, or an empty collection.
- **Stale:** successful observations older than the configurable `--stale-after-days` threshold (default 30 days).
- **Unmatched identities:** observations whose stable repository ID is not in the canonical registry. These are quarantined for identity review; names and URLs are not used to auto-attach them.
- **Invalid observations:** malformed records and unknown endpoint names.

Coverage is reported against the full canonical repository set, including repositories with no observations. Endpoint success, error, and incomplete counts are separate. A repository is counted as fully enriched only when all six endpoint families have successful, non-truncated evidence and no failed attempt in the loaded observations.

Reports include their source batch paths, observation timestamps, and proposal-level provenance. Reports are immutable: the command refuses to overwrite an existing output file. The reconciliation stage does not accept or apply proposals. Human review and a separately recorded additive Registry change are required for canonical updates.

A report describes only the batch files present in the selected input directory. It does not imply that the enrichment sweep has run, that all repositories were queried, or that the account-wide inventory is complete.

Reconciliation report structure is defined in `schemas/reconciliation-report.schema.json` and covered by automated schema-validation tests.


## Human review of reconciliation proposals

Review decisions are recorded separately from reconciliation reports and canonical Registry data. Prepare a decision file containing only proposals that have actually been reviewed:

```json
{
  "decisions": [
    {
      "proposal_id": "reconcile:...",
      "decision": "accept",
      "rationale": "Verified against the repository's current metadata."
    },
    {
      "proposal_id": "reconcile:...",
      "decision": "reject",
      "rationale": "The observation is not sufficiently authoritative."
    }
  ]
}
```

Create an immutable review record:

```bash
python scripts/review_reconciliation.py \
  --report registry/reconciliation/reports/REPORT.json \
  --registry registry/registry.json \
  --decisions review-decisions.json \
  --reviewer "reviewer-identifier" \
  --output-dir registry/reconciliation/reviews
```

The reviewer identifier is an audit label supplied by the operator; it is not an authentication claim. Every decision requires a rationale. Unknown and duplicate proposal IDs are rejected. Undecided proposals remain undecided and are not treated as rejected.

An accepted proposal enters the accepted_change_set only if its expected current value still matches the canonical Registry value at review time. If the canonical value has changed since the report was generated, the proposal is blocked as blocked_precondition_changed and must be reconciled again. A missing repository is similarly blocked. The review record includes a SHA-256 digest of the exact reconciliation report, source batch references, and per-decision provenance.

**Acceptance is not application.** The review command writes an append-only decision artifact and proposed change set; it does not update registry/registry.json, merge a pull request, or write to another repository. Applying accepted changes remains a separate controlled operation with its own validation, changelog entry, and approval boundary. The review record schema is schemas/reconciliation-review.schema.json.

Acceptance is also blocked when the proposal's evidence endpoint is marked stale in the source report (`blocked_stale_evidence`). The reviewer must obtain fresh evidence and generate a new reconciliation report rather than override the freshness guard.
