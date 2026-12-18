# Registry data model

## Entity families

- **Repository:** stable GitHub repository identity, current locator, observed metadata, separately maintained purpose/domain classification, completeness, and review status.
- **Inventory snapshot:** append-only observation of the accessible repository set at a point in time, including scope, pagination, source, and completeness.
- **Artifact:** a file or logical component located within a repository at a specific revision/path. Blob SHA identifies the observed file content.
- **Relationship:** typed, directional or symmetric link between repositories (depends_on, integrates_with, implements, documents, supersedes, shares_component_with, derives_from, conflicts_with).
- **Contribution candidate:** proposed reuse from a source artifact/repository to a target repository, with evidence, adaptation, conflict, risk, and disposition.
- **Review:** dated, scope-limited assessment tied to a repository commit or artifact revision.
- **Decision/blocker:** explicit governance outcome and unresolved issue.

## Stable identity

GitHub repository numeric ID is the preferred stable repository identity; the human-readable `owner/name` and URL are mutable locators. Artifact identity should include repository ID plus blob SHA and path. A path alone is not stable across rename/move/edit.

## Evidence separation

Every observed metadata value should retain source and observed_at. Inferred domain, purpose, maturity, and architecture tags must be marked as classifications with rationale/confidence. User-confirmed intent is separate from both.

## Versioning

Inventory snapshots are additive. Do not overwrite historical snapshots. The current registry is a convenient projection and may be regenerated from observations and decisions. Decisions and review outcomes remain append-only.

## Component catalog

A **component** is a reusable logical unit extracted from one or more artifacts. It is not the same as a file: one artifact can contain multiple components, and one component can be supported by multiple artifacts. Component records identify maturity, validation status, potential target repositories, reuse constraints, and exact source artifact IDs. Candidate components are not approved implementations. A contribution candidate records the proposed source-to-target adaptation and its disposition.
