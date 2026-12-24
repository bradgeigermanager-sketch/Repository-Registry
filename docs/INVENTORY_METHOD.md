# Inventory method and completeness rules

## Required procedure

1. Query the connected GitHub account's repository listing filtered to the owner.
2. Page through all available results. Record page size, offsets/cursors, counts, timestamps, and errors.
3. Individually confirm important known repositories absent from the listing.
4. Reconcile stable GitHub repository IDs before matching by name or URL.
5. Fetch repository metadata, default branch, latest commit, languages, topics, license, archived/disabled status, branches, open PRs/issues, and CI status where permissions allow.
6. Preserve each inventory snapshot and calculate deltas against prior snapshots.
7. Report inaccessible or unenumerated scope; never label a partial listing complete.

## Completeness vocabulary

- `complete`: all pages for the defined account/owner scope were retrieved and pagination termination verified.
- `partial`: one or more pages, repositories, metadata fields, or endpoint families could not be retrieved or reconciled.
- `unknown`: scope or pagination cannot be established.

Completeness is scoped to the connected account and permissions, not to all GitHub repositories that may exist.

## Initial snapshot

The initial connected listing returned 100 owner-filtered records at offset 0 and zero at offset 100. However, several known repositories and Repository-Registry itself were individually confirmed through the repository API but absent from the list result. This discrepancy is recorded as a blocker. The initial snapshot is partial and must not be treated as the owner's complete inventory.

## Public search cross-check (2026-12-18)

Owner-scoped GitHub repository search returned 100 results on page 1, 91 on page 2, and zero on page 3: 191 public repository records. This improves discovery coverage over the connected list action's 100-record cap. It does not establish private-repository coverage, and search indexing may not be exhaustive. The current registry therefore retains `partial` completeness. The next authenticated inventory run should use `/user/repos?visibility=all&affiliation=owner` with a token authorized to read repository metadata, follow every `Link` header, and record any permission or rate-limit errors.


## Owner-wide reconciliation (2026-12-24)

The connected GitHub repository listing was queried with an owner filter for `bradgeigermanager-sketch` and a requested page size of 250. It returned 195 repository records in one response. An independent owner-scoped repository search cross-check returned the same 195 unique names (100 on page 1, 95 on page 2, and zero on page 3). The prior canonical registry contained 191 unique records; reconciliation added four missing records: `legal-skills-open`, `legal_eval`, `ancestry-and-kinship-tools`, and `law-films-syllabus`.

The resulting immutable snapshot is `registry/inventory/snapshots/2026-12-24-owner-inventory.json` and is marked `complete` for the owner-filtered scope visible to the connected GitHub account at observation time. All 195 returned repositories reported public visibility. This does not establish semantic review completeness; purpose, domains, technologies, components, and relationships remain separate curation tasks. Do not infer private-repository coverage beyond the connected account's permissions.

The earlier 100-record initial snapshot and 191-record public-search snapshot remain unchanged as historical evidence. New snapshots must be additive, and a missing repository in a later response must be investigated rather than silently deleted from the canonical registry.
