# Capability and method model

## Purpose

The resource portal should answer three different questions without conflating them:

1. **Task/capability:** What does a workflow need to accomplish?
2. **Method:** What analytical or operational procedure could accomplish it, and under what assumptions?
3. **Resource:** Which software, library, document set or service supports that method?

The relationships are many-to-many. One capability can be addressed by multiple methods; one method can be implemented by multiple resources; a resource can support multiple capabilities.

## Canonical records

- `registry/taxonomy/capabilities.json`: stable capability identifiers, labels, definitions and parent concepts.
- `registry/methods/method-catalog.json`: method summaries, capability links, resource links, evidence status and assumptions to review.
- `registry/resources/`: external and internal resource catalogues.
- `schemas/`: machine-readable contracts for each record family.

Capability IDs are stable identifiers, not display text. Labels and definitions may evolve. Retired IDs should be mapped to successors rather than reused.

## Evidence and relationship semantics

A link from a resource to a capability or method is a discovery relationship, not a quality rating or guarantee. The initial Census Bureau mappings are based on the source's descriptions and are labelled `source_described` (or historical where appropriate). Inferred mappings must be explicitly marked as inferred in future records and should include rationale and confidence.

Do not infer that a resource supports a method solely because both concern the same broad domain.

## Workflow resolution

A future workflow generator should:

1. Parse requirements into task statements, constraints, data characteristics and desired outputs.
2. Map task statements to one or more capability IDs, preserving ambiguity.
3. Retrieve candidate methods and show their assumptions, data needs and limitations.
4. Retrieve supporting resources and their license, maintenance, platform, dependency and validation status.
5. Identify missing evidence and incompatible constraints.
6. Compose a draft workflow with explicit inputs, outputs, transformations, checks and provenance.
7. Validate the draft; require human approval before external installation or execution.

Candidate ranking must explain its criteria. Unknown metadata should reduce confidence, not be silently treated as acceptable.

## Initial coverage

The initial taxonomy covers population analysis/projection, cohort-component projection, fertility, mortality, migration, survey collection and processing, complex-sample analysis, variance estimation, seasonal adjustment, ARIMA/regARIMA modeling, operational quality assessment and subnational aggregation.

The initial method catalogue is intentionally limited to methods described by the Census Bureau software collection. It is not a complete methods encyclopedia.

## Validation checklist

- Every capability ID is unique.
- Every method ID is unique.
- Every method capability reference resolves to a capability ID.
- Every method resource reference resolves to a resource ID in a registered collection.
- Every resource-to-method mapping is evidence-labelled.
- No record treats catalogue presence as approval to execute.
- Assumptions and validation gaps remain visible in the portal.
