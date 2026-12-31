# Repository-level inventory standard

Status: proposed owner-wide standard; implementation is additive and reviewable.
Applies to: every repository owned by `bradgeigermanager-sketch`, including newly created repositories. Forks, archived repositories, empty repositories, and repositories with restricted access remain in scope but receive explicit classifications.

## Required artifacts

Each repository should contain (or have a registry-recorded, justified exception for):

1. `repository-manifest.json`: machine-readable, revision-specific inventory of every tracked Git tree entry at the declared source ref. Record paths, object types, blob/tree SHAs, sizes when available, and mode. Do not fabricate sizes or hashes.
2. `INVENTORY.md`: human-readable navigation and coverage summary, linked from the root README when one exists. Explain major directories, file groups, generated/vendor/large/binary content, and known limitations.
3. `ANOMALIES.md`: append-only issue register for unexpected, unexplained, ambiguous, missing, duplicated, stale, mislocated, or structurally inconsistent artifacts. An anomaly is a review trigger, not proof of an error or misconduct.

The canonical schemas and starter templates are in `schemas/` and `templates/`.

## Inventory procedure

1. Resolve repository identity by immutable GitHub repository ID; record owner/name as a mutable locator.
2. Record the exact source ref and resolved commit SHA before enumerating files.
3. Enumerate the complete recursive Git tree. Follow pagination or use the Git Trees API recursive response; detect truncation. If truncated, retrieve subtrees separately until coverage is complete.
4. Preserve every path exactly, including case, Unicode, spaces, punctuation, and unusual extensions. Do not normalize away distinctions.
5. Record files, symlinks, submodules, and directories/tree objects distinctly. Capture executable mode and symlink/submodule targets where available.
6. Record blob SHA and byte size for blobs. Do not download every binary merely to inventory it.
7. Classify files conservatively by extension, MIME/signature when available, and role. Mark uncertain classifications as unknown.
8. Compare against the previous manifest by path and blob SHA. Distinguish added, modified, removed, renamed candidates, and unchanged entries. A rename is a hypothesis unless Git history confirms it.
9. Check README/navigation coverage, broken relative links where practical, duplicate names/content, empty or unexplained directories, inconsistent naming, stale generated outputs, and files that appear outside the repository's stated purpose.
10. Validate schema, path uniqueness, tree completeness, counts, and hash formats. Preserve snapshot and validation evidence.
11. Update the human inventory and anomaly register on a separate draft branch. Never delete, move, rename, or rewrite source artifacts merely to make an inventory look tidy.
12. Record inaccessible endpoints, permissions, rate limits, unsupported object types, and incomplete enumeration as blockers.

## Completeness states

- `complete`: the exact commit tree was fully enumerated; no truncation or pagination gap remains; required checks passed or are explicitly marked not applicable.
- `partial`: some paths, metadata, checks, or comparisons remain unavailable or unverified.
- `unknown`: the source ref or enumeration scope cannot be established.
- `not_applicable`: only for a clearly defined check that does not apply; never use it as repository-level completeness.

A complete file-tree inventory does not mean the file contents have been read, understood, validated, or approved. Track tree completeness, metadata completeness, content-review coverage, and quality-validation status separately.

## Anomaly handling

Every anomaly needs a stable ID, observed evidence, source commit/path, severity, confidence, status, owner or next action when known, and resolution evidence. Preserve the original observation and append resolution events; do not erase history. Unknown or undefined values that violate a declared contract are anomalies to investigate, not values to silently default.

Prioritize by consequence, exposure, reversibility, and uncertainty. Avoid treating unusual names, empty files, binary formats, or unfamiliar content as defects without contextual review. Distinguish confirmed defects from questions, hypotheses, and accepted exceptions.

## Owner-wide rollout and registry synchronization

- The Repository Registry is the owner-wide source of coverage status, repository identity, inventory revision, artifact counts, anomaly counts, validation status, and blockers.
- Each repository's local manifest is authoritative for its declared commit tree; the registry stores references and summary projections, not an unverified duplicate.
- Start with a baseline snapshot for every accessible repository. Mark inaccessible or not yet processed repositories explicitly.
- Prioritize repositories with active development, operational/security implications, cross-repository dependencies, or frequent changes; do not omit low-priority repositories from the coverage ledger.
- New repositories enter the queue automatically through the next owner inventory cycle.
- Every cyclic review compares the current tree with the last accepted inventory snapshot and records outcome, including skipped/blocked/failed status and reason.
- Do not change default branches or merge draft inventory changes without review approval.

## Minimum acceptance checks

- Exact source commit SHA is present.
- Recursive tree enumeration is complete and not truncated.
- Paths are unique and preserved exactly.
- Every blob has a valid blob SHA; size is present when returned by GitHub.
- Counts reconcile with enumerated entries.
- Added/modified/removed/rename-candidate deltas reconcile with the previous snapshot.
- README links resolve or are registered as anomalies.
- All unresolved anomalies have a next action or an explicit accepted/waived status with rationale.
- Machine-readable artifacts validate against their schemas.
- Inventory states clearly distinguish file listing from content review.

## Security and privacy

Do not place secrets, access tokens, private personal data, or sensitive file contents in manifests or public anomaly reports. Paths and metadata can themselves disclose sensitive information; repositories with private or restricted content must keep detailed inventories within an appropriately protected location. Record only the minimum metadata needed for auditability.
