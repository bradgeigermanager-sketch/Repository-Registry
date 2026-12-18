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
