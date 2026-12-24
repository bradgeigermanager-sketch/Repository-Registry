# Repository Content Transformation Standard

**Status:** proposed standard, implemented as a pilot in Repository Registry  
**Version:** 1.0.0  
**Scope:** repositories owned by `bradgeigermanager-sketch`, with a reusable design suitable for other GitHub repositories.

## 1. Purpose

Transform a repository from a source-code-oriented directory structure into a polished, accessible, searchable and navigable reading experience. The result is a generated **Repository Portal**: a derived view of the repository's actual contents, not a replacement for the repository and not a manually maintained duplicate.

The transformation must help a reader answer:

- What is this repository for?
- Where should I start?
- What concepts, systems, components, workflows, processes and procedures does it contain?
- How do its documents and artifacts relate?
- How can I inspect the original file, its history and its exact revision?
- What is incomplete, experimental, generated, archived or not yet understood?

## 2. Source-of-truth and derived-view contract

1. The Git repository remains authoritative.
2. The portal is reproducibly generated from a specific commit.
3. Every displayed source item links to its original GitHub path at the exact commit used to build the portal.
4. The portal records repository identity, branch/ref, full commit SHA, generation time, generator version and included/excluded counts.
5. Generated portal output is never written back over source material.
6. A portal must not silently rewrite, summarize away, renumber, merge or delete source content.
7. Generated navigation, groupings and previews are presentation metadata. They do not establish that content is correct, accepted, current or production-ready.

## 3. Standard portal information architecture

Every repository portal should provide these areas when relevant:

- **Overview:** purpose, status, getting-started guidance and key entry points.
- **Browse:** searchable, filterable collection of source files grouped by meaningful content type.
- **Concepts and architecture:** design notes, domain models, schemas, specifications and architecture documents.
- **Workflows:** end-to-end workflows, orchestration models and execution sequences.
- **Processes:** reusable process definitions and process families.
- **Procedures:** actionable step-by-step instructions, operational checklists and runbooks.
- **Guides and references:** explanatory documentation, API references, glossaries and tutorials.
- **Components and artifacts:** code modules, templates, datasets, examples, diagrams and other resources.
- **Tests and quality:** test suites, validation rules, CI, quality gates and known limitations.
- **Change history:** source commit, recent changes and links to repository history.
- **Provenance:** generated manifest and exact source links, including exclusions and warnings.

The generator may expose fewer sections when the repository has no matching content. It must not fabricate empty content or imply that a section was reviewed.

## 4. Content discovery and classification

### 4.1 Deterministic first pass

The generator may classify files using observable signals only:

- file extension and media type;
- path and directory names;
- README and conventional documentation filenames;
- Markdown headings and front matter;
- explicit repository-maintained portal metadata;
- known project configuration, schema, test and workflow locations.

Initial categories include: overview, architecture, specification, concept, workflow, process, procedure, guide, reference, schema, source code, test, data, example, asset, configuration, governance, changelog and other.

Classification is a navigation aid, not a semantic verdict. The portal must show the classification basis or mark it as heuristic. A file may have multiple tags, but should have one primary display category. Unknown files remain discoverable under **Other / unclassified**.

### 4.2 Explicit metadata

Repositories may add `.repository-portal.yml` to provide reviewed metadata:

- repository title and short description;
- welcome text and preferred starting points;
- named sections and curated ordering;
- path-to-category overrides and tags;
- exact-path display-title overrides for files whose source filenames are opaque, numbered or otherwise unsuitable as reader-facing titles;
- files to exclude from the public portal;
- public/draft/experimental/archived status labels;
- related repositories and cross-links;
- glossary terms and navigation aliases.

Explicit metadata must never override source provenance or conceal that content is draft/experimental. Metadata is version-controlled with the repository.

### 4.3 No unsupported inference

Do not infer that a document is approved, complete, safe, executable, authoritative or current merely from its name, directory, file extension or presence in the default branch. Semantic AI-assisted analysis may be added later as a separate, reviewable enrichment layer with evidence and confidence, not as a hidden part of deterministic generation.

## 5. Rendering and accessibility

- Render Markdown as HTML using a maintained Markdown renderer with raw HTML disabled.
- Preserve headings, lists, tables, code fences, links and images where safe.
- Provide a source-file link on every rendered page.
- Display code, JSON, YAML, CSV and other text artifacts as escaped, readable source with language labels; do not execute them.
- Provide responsive layouts, keyboard-accessible navigation, visible focus states, semantic landmarks, descriptive link text and adequate contrast.
- Search must work without a remote search service.
- Include a no-JavaScript fallback for basic navigation.
- Avoid requiring third-party trackers, analytics or external fonts.
- Do not embed active scripts, executable notebooks or arbitrary HTML from source files.

## 6. Safety, privacy and publication controls

The default portal is a **public publication surface** when deployed to public GitHub Pages. Therefore:

- Exclude secrets, credentials, private keys, environment files, tokens, local databases, private user data and files explicitly marked private.
- Never assume a repository is safe to publish merely because a file is tracked.
- Use a denylist for sensitive filename patterns and configurable exclusions, but treat these as safeguards rather than a complete secret scanner.
- Run a secret scan and a publication-scope review before enabling public deployment.
- Do not publish private repositories or private content through a public portal.
- Do not execute source files, scripts, notebooks, macros, workflows or imported content during rendering.
- Escape source text and disable raw HTML in Markdown rendering.
- Limit file size and skip binary/unsupported content with an explicit manifest entry.
- Fail the build on unsafe paths, output path traversal, invalid configuration or detected publication blockers.
- Draft/experimental material is clearly labelled and excluded from the public production portal unless a deliberate, documented approval policy allows it.
- Pull requests build previews/artifacts only. Production deployment is allowed only from the repository's configured production branch and only after repository-specific Pages configuration and publication approval.

## 7. Generated outputs

A standard build produces:

- `index.html`: overview and portal navigation;
- `browse/index.html`: searchable/filterable content catalogue;
- `content/<stable-path>.html`: rendered Markdown or escaped text view;
- `assets/portal.css` and `assets/portal.js`: local presentation and search;
- `repository-portal-manifest.json`: source inventory, classification, status, hashes, exclusions and warnings;
- `repository-portal-provenance.json`: repository, exact source commit, generator version, build time and source links.

The manifest must distinguish:
- included and rendered;
- included as source-only;
- excluded by explicit policy;
- skipped because binary/unsupported/too large;
- blocked due to a safety or validation failure.

## 8. Build lifecycle

1. Identify repository, default branch and intended publication audience.
2. Inspect repository configuration and file tree.
3. Apply explicit exclusions and safety checks.
4. Inventory tracked files and compute content hashes.
5. Classify deterministically; retain unclassified files in the catalogue where safe.
6. Generate pages, browse index and provenance.
7. Validate generated links, output paths, manifest consistency, accessibility basics and absence of unsafe files.
8. Run a local/CI preview build for pull requests.
9. Review the preview, metadata and publication scope.
10. Deploy only from the approved production branch.
11. Record the deployed commit and workflow evidence in the owner registry.
12. Rebuild on relevant source/configuration changes and preserve prior Git history for rollback.

## 9. Owner-wide default adoption

The owner-wide registry should track adoption for every repository visible to the connected account. Each repository receives one status:

- `not_assessed`: portal applicability not assessed;
- `eligible`: suitable for the standard, not yet bootstrapped;
- `configured`: configuration/workflow added, not yet validated;
- `preview_validated`: build succeeds in CI, not published;
- `publication_review_required`: public-scope or content review outstanding;
- `published_verified`: deployment succeeded and public URL was independently checked;
- `blocked`: a concrete blocker is recorded;
- `not_applicable`: documented reason why this repository should not receive a portal.

A repository should receive the standard workflow by default, but public deployment is not automatic merely because it is owned by the account. Private, archived, empty, security-sensitive or otherwise unsuitable repositories may be excluded or use a private preview. Do not mass-edit all repositories in one unreviewed operation: pilot, validate, then roll out in bounded batches through pull requests.


### 9.1 Bounded adoption planner

The Registry includes a deterministic, read-only batch planner at `scripts/plan_repository_portal_adoption.py`. It consumes the adoption ledger, selects only public, non-archived repositories still marked `not_assessed`, requires a repository identity and default branch, sorts by full name, and emits a bounded assessment queue.

Example:

```bash
python scripts/plan_repository_portal_adoption.py \
  --ledger registry/sites/repository-portal-adoption.json \
  --batch-size 5 --offset 0 \
  --output /tmp/portal-adoption-batch-001.json
```

The plan is a work queue, not a bootstrap command: it does not modify repositories, create pull requests, merge changes or deploy sites. Opaque or punctuation-only repository slugs are routed to manual triage rather than automatically queued. Each selected repository must be inspected individually—including existing Pages workflows, source structure and publication risks—before a repository-specific preview PR is prepared. Advance the offset only after recording outcomes for the preceding batch. Private, archived, blocked, already-assessed or incomplete records are not silently forced into the batch.

## 10. Rollout sequence

1. Implement and validate the generator in Repository Registry.
2. Use the Registry portal as the first reference implementation.
3. Pilot on a documentation-rich project and a code-heavy project.
4. Compare generated navigation with actual repository structure and author intent.
5. Add the owner-wide adoption ledger and bootstrap templates.
6. Roll out configuration and CI previews in small batches.
7. Enable Pages only after publication-scope review and repository-specific configuration.
8. Add optional semantic enrichment (workflow/process/procedure extraction, cross-repository relationships and summaries) as a separate evidence-backed layer.

## 11. Acceptance criteria

A repository portal is ready for preview when:

- the build is deterministic for the same commit and configuration, apart from explicitly recorded build metadata;
- all included source items link to the exact source commit;
- all safe, supported tracked files are discoverable;
- exclusions and skipped files are visible in the manifest;
- no raw HTML or source code is executed;
- unsafe paths and malformed configuration fail closed;
- search and navigation work locally;
- keyboard and narrow-screen navigation are usable;
- generated pages preserve source meaning and clearly identify the source;
- CI tests pass.

A portal is **published verified** only after a successful production deployment and an independent public URL check. A successful build alone is not publication verification.
